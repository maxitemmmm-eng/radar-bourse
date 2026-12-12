"""Radar Bourse — point d'entrée en ligne de commande.

    python -m bourse_bot site                        # génère le site complet et l'ouvre
    python -m bourse_bot site --marches crypto us    # seulement certains marchés
    python -m bourse_bot analyse NVDA                # fiche détaillée d'un titre dans le terminal
    python -m bourse_bot backtest BTC-USD --capital 500 --annees 3
    python -m bourse_bot --demo site                 # données fictives (test sans Internet)
"""
from __future__ import annotations

import re

import argparse
import os
import sys
import webbrowser
from pathlib import Path
import pandas as pd

# Console Windows : forcer l'UTF-8 pour éviter les plantages sur les accents et emojis
for flux in (sys.stdout, sys.stderr):
    try:
        flux.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from rich.console import Console
from rich.table import Table

from . import comprendre, robots, alertes, backtest, config, data, fondamentaux, historique, qualite, seo, indicators, model, news, report, scoring, site, portefeuille_public

console = Console()
COULEUR = {"ACHAT FORT": "bold green", "ACHAT": "green", "NEUTRE": "white",
           "VENTE": "red", "VENTE FORTE": "bold red"}
TOUS_MARCHES = ["fr", "eu", "us", "monde", "crypto", "etf", "tendances"]


def _marche_de(ticker: str) -> str:
    for marche, univers in config.UNIVERS.items():
        if ticker in univers:
            return marche
    if ticker.endswith("-USD"):
        return "crypto"
    if ticker.endswith(".PA"):
        return "fr"
    return "eu" if ticker.endswith(config.SUFFIXES_EU) else "us"


def _univers(marches: list[str]) -> tuple[dict[str, str], dict[str, str]]:
    noms, marche_de = {}, {}
    for m in marches:
        if m == "tendances":
            continue
        for t, n in config.UNIVERS[m].items():
            noms[t], marche_de[t] = n, m
    if "tendances" in marches:
        with console.status("Recherche des titres en tendance…"):
            tend = data.tendances_actions() | data.tendances_crypto()
        # version 56 : pas de doublon (ex. « Pepe » suivi en cryptos sous PEPE24478-USD et en tendance sous PEPE-USD)
        base = lambda tk: re.sub(r"\d+$", "", tk.split("-")[0].split(".")[0]).upper()
        deja_noms = {re.sub(r"[^a-z0-9]", "", str(v).lower()) for v in noms.values()}
        deja_bases = {base(tk) for tk in noms}
        for t, n in tend.items():
            if t in noms or base(t) in deja_bases or re.sub(r"[^a-z0-9]", "", str(n).lower()) in deja_noms:
                continue
            noms[t], marche_de[t] = n, "tendances"
    return noms, marche_de


def _indicateurs_en_parallele(travaux: list) -> dict:
    """Version 67 : les indicateurs de chaque titre sont calculés sur plusieurs cœurs du processeur à la fois
    (résultat identique, 2 à 3 fois plus rapide). Au moindre souci, retour au calcul un par un."""
    res = {}
    n = min(4, os.cpu_count() or 1)
    if n > 1 and len(travaux) > 40 and os.environ.get("RADAR_PARALLELE", "1") != "0":
        try:
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(n) as ex:
                calc = ex.map(indicators.calculer, [b for _, b, _, _ in travaux], [r for _, _, r, _ in travaux],
                              [c for _, _, _, c in travaux], chunksize=8)
                for (t, *_), d in zip(travaux, calc):
                    res[t] = d
            return res
        except Exception as e:
            console.print(f"[dim]Calcul parallèle indisponible ({e}) : calcul un par un.[/dim]")
            res = {}
    for t, b, r, c in travaux:
        res[t] = indicators.calculer(b, r, c)
    return res


def _preparer(noms: dict[str, str], marche_de: dict[str, str]):
    """Télécharge tout en un lot puis calcule les indicateurs. Renvoie (données, bruts)."""
    extra = set(config.BENCHMARK.values()) | {t for t, _ in site.INDICES} | {"EURUSD=X"}
    supplement = config.entrainement_supplementaire()
    apprentissage = [t for liste in supplement.values() for t in liste if t not in noms]
    with console.status(f"Téléchargement des cours ({len(noms)} titres + {len(apprentissage)} pour l'apprentissage)…"):
        bruts = data.telecharger_plusieurs(list(noms) + sorted(extra) + apprentissage)
    with console.status("Contexte économique (VIX, taux, dollar, or, sentiment crypto)…"):
        try:
            contexte = data.macro()
        except Exception:
            contexte = {}
    bruts["__macro__"] = contexte
    donnees, ignores = {}, []
    travaux = []   # version 67 : (ticker, cours, référence, contexte) calculés ensuite en parallèle
    for t in noms:
        brut = bruts.get(t)
        if brut is None or len(brut) < 260:
            ignores.append(t)
            continue
        type_marche = "crypto" if t.endswith("-USD") else marche_de[t]
        # cours figés (titre retiré de la cote, crypto abandonnée) : on ne publie pas de prévision dessus
        if not data.DEMO:
            dernier = pd.Timestamp(brut.index[-1])
            dernier = dernier.tz_localize(None) if dernier.tzinfo else dernier
            age = (pd.Timestamp.now().normalize() - dernier.normalize()).days
            if age > (4 if type_marche == "crypto" else 8):
                ignores.append(f"{t} (cours figés depuis {age} j)")
                continue
        bench = bruts.get(config.BENCHMARK.get(type_marche, "SPY"))
        # le sentiment « Fear & Greed » ne concerne que les cryptos
        ctx = contexte if type_marche == "crypto" else {k: v for k, v in contexte.items() if k != "fng"}
        travaux.append((t, brut, bench, ctx))
    if ignores:
        console.print(f"[dim]{len(ignores)} titre(s) ignoré(s) (introuvable ou moins d'un an "
                      f"d'historique) : {', '.join(ignores[:12])}{'…' if len(ignores) > 12 else ''}[/dim]")
    # Titres servant uniquement à l'apprentissage de l'IA
    travaux_supp = []
    for marche, liste in supplement.items():
        for t in liste:
            brut = bruts.get(t)
            if t in noms or brut is None or len(brut) < 400:
                continue
            bench = bruts.get(config.BENCHMARK.get(marche, "SPY"))
            ctx = contexte if marche == "crypto" else {k: v for k, v in contexte.items() if k != "fng"}
            travaux_supp.append((t, brut, bench, ctx))
            marche_de.setdefault(t, marche)
    with console.status(f"Calcul des indicateurs ({len(travaux) + len(travaux_supp)} titres)…"):
        resultats = _indicateurs_en_parallele(travaux + travaux_supp)
    donnees = {t: resultats[t] for t, *_ in travaux if t in resultats}
    supp = {t: resultats[t] for t, *_ in travaux_supp if t in resultats}
    bruts["__apprentissage__"] = supp
    return donnees, bruts


def _analyser(donnees, noms, marche_de, args):
    analyses = []
    for t, d in donnees.items():
        try:
            analyses.append(scoring.analyser(t, noms[t], marche_de[t], d))
        except Exception as e:  # un titre aux données bizarres ne doit pas bloquer tout le reste
            console.print(f"[dim]{t} : analyse impossible ({e})[/dim]")
    evaluation = None
    if not args.sans_ml and len(donnees) >= 5:
        with console.status("Entraînement et validation du modèle (peut prendre 1 à 2 minutes)…"):
            try:
                supp = getattr(args, "_apprentissage", {}) or {}
                marches = {a.ticker: ("crypto" if a.ticker.endswith("-USD") else a.marche) for a in analyses}
                marches.update({t: ("crypto" if t.endswith("-USD") else marche_de.get(t, "us")) for t in supp})
                probas, evaluation = model.entrainer_et_predire(
                    {a.ticker: donnees[a.ticker] for a in analyses}, marches, supplementaires=supp)
                fiable = evaluation.auc == evaluation.auc and evaluation.auc > 0.5
                for a in analyses:
                    a.proba_hausse = probas.get(a.ticker, float("nan"))
                    a.fiabilite_modele = evaluation.precision
                    a.quantiles = tuple(evaluation.quantiles.get(a.ticker, ()))
                    a.extremes = tuple(evaluation.extremes.get(a.ticker, ()))
                    a.proba_marche = evaluation.proba_marche.get(a.ticker, float("nan"))
                    a.proba_ia1 = evaluation.proba_ia1.get(a.ticker, float("nan"))
                    a.proba_ia2 = evaluation.proba_ia2.get(a.ticker, float("nan"))
                    a.accord_ia = evaluation.accord_titres.get(a.ticker)
                    a.risque_prevu = evaluation.risque_titres.get(a.ticker)
                    a.raisons_ia = evaluation.explications.get(a.ticker, [])
                    a.experts = evaluation.experts_titres.get(a.ticker)   # version 88 : l'avis de chacun des 5 experts
                    a.indice_ref = config.benchmark_de(a.ticker, a.marche)
                    tech = bool(model.technique_haussiere(donnees[a.ticker].iloc[[-1]]).iloc[0])
                    # signal fort : IA confiante, tendance technique haussière ET les deux IA d'accord
                    a.signal_fort = bool(fiable and a.proba_hausse >= model.SEUIL_FORT and tech and a.accord_ia is not False)
            except model.ErreurControle:
                raise
            except Exception as e:
                console.print(f"[yellow]Modèle désactivé pour cette fois : {e}[/yellow]")
    return analyses, evaluation


def _afficher_eval(ev):
    if ev is None or ev.precision != ev.precision:
        return
    console.rule("[bold]Fiabilité du modèle (périodes jamais vues)")
    console.print(f"Bonnes directions à {config.HORIZON_PREDICTION} séances : [bold]{ev.precision*100:.1f} %[/bold]"
                  f"  (référence naïve {ev.precision_base*100:.1f} %)  ·  AUC {ev.auc:.3f}")
    console.print(f"[yellow]{ev.verdict()}[/yellow]")


def _ouvrir(chemin, args):
    console.print(f"\n🌐 [bold]{chemin}[/bold]")
    if not args.pas_de_navigateur:
        webbrowser.open(Path(chemin).resolve().as_uri())


# ----------------------------------------------------------------------------
def cmd_site(args):
    import time as _t
    chrono = [("début", _t.time())]   # version 67 : le temps de chaque étape, affiché à la fin
    noms, marche_de = _univers(args.marches)
    donnees, bruts = _preparer(noms, marche_de)
    chrono.append(("Téléchargement et indicateurs", _t.time()))
    args._apprentissage = bruts.pop("__apprentissage__", {})
    if not donnees:
        console.print("[red]Aucune donnée récupérée. Vérifie ta connexion Internet puis relance.[/red]")
        return 1
    # Garde-fou : si Yahoo n'a renvoyé qu'une partie des titres principaux, on ne publie pas
    # un site à moitié vide (en ligne, l'ancienne version reste affichée).
    principaux = [t for t in noms if marche_de[t] != "tendances"]
    couverture = sum(t in donnees for t in principaux) / max(len(principaux), 1)
    if couverture < 0.6:
        console.print(f"[red]Seulement {couverture:.0%} des titres ont pu être téléchargés : "
                      f"Yahoo bloque sans doute temporairement. Site non mis à jour, réessaie plus tard.[/red]")
        return 2
    try:
        analyses, evaluation = _analyser(donnees, noms, marche_de, args)
        chrono.append(("IA (entraînement et prévisions)", _t.time()))
    except model.ErreurControle as e:
        console.print(f"[red]Contrôle de cohérence échoué : {e}. Site non publié : l'ancienne version reste en ligne.[/red]")
        return 3
    # Apprendre de ses erreurs : les prévisions passées, vérifiées, recalent la confiance des IA
    correction = historique.correction_erreurs(bruts if not args.demo else {})
    for a in analyses:
        a.proba_brute = a.proba_hausse
        a.proba_hausse = historique.appliquer_correction(a.proba_hausse, correction)
        if a.signal_fort and not (a.proba_hausse >= model.SEUIL_FORT):
            a.signal_fort = False
        marge = (getattr(evaluation, "avis_net", None) or {}).get("marge") if evaluation else None
        if a.proba_hausse == a.proba_hausse and evaluation is not None and evaluation.avis_net:
            # « je ne sais pas » : en dessous de la marge prouvée, l'avis n'a pas été plus juste que le hasard
            a.avis_net = bool(marge is not None and abs(a.proba_hausse - 0.5) >= marge)
            # marché où même les avis nets n'ont pas fait mieux que « toujours la même réponse » (ex. cryptos)
            if ("crypto" if a.ticker.endswith("-USD") else a.marche) in (evaluation.avis_net.get("marches_sans_avis") or {}):
                a.avis_net = False
            rn = ((evaluation.relatif or {}).get("avis_net") or {}).get("marge")
            if a.proba_marche == a.proba_marche and "avis_net" in (evaluation.relatif or {}):
                a.marche_net = bool(rn is not None and abs(a.proba_marche - 0.5) >= rn)
            if a.avis_net is False:   # pas de « signal fort » sur un avis qui n'a pas été fiable
                a.signal_fort = False
            a.confiance = comprendre.niveau(a.proba_hausse, a.accord_ia, marge) if a.avis_net else "faible"
            # « baisse » jamais affiché si les « baisse » de l'IA n'ont pas été justes plus d'une fois sur deux, de façon sûre
            fb = evaluation.avis_net.get("baisse")
            if fb is not None and not fb.get("fiable") and a.proba_hausse == a.proba_hausse and a.proba_hausse < 0.5:
                a.avis_net, a.signal_fort, a.confiance = False, False, "faible"
            # prudence par marché : là où l'IA n'a pas fait mieux que la tendance habituelle, on publie cette tendance
            pr = (evaluation.avis_net.get("prudence") or {}).get("crypto" if a.ticker.endswith("-USD") else a.marche)
            if pr and pr.get("taux_hausse") is not None and a.proba_hausse == a.proba_hausse:
                a.proba_ia, a.proba_hausse, a.source_proba = a.proba_hausse, float(pr["taux_hausse"]), "marche"
                a.avis_net, a.signal_fort, a.confiance = False, False, "faible"
    if correction and correction.get("active"):
        console.print(f"Correction d'après les vraies erreurs ({correction['n']} prévisions vérifiées) : {correction['raison']}")
    args._correction = correction
    controle = qualite.controler(donnees)
    qualite.appliquer(analyses, controle)
    r = controle["resume"]
    console.print(f"Qualité des données : {r['ok']} titres vérifiés, {r['a_verifier']} à vérifier"
                  + (f", {r['croisees_ok']}/{r['croisees']} cryptos confirmées par Binance" if r["croisees"] else ""))
    actus_marche = []
    if not args.sans_actus:
        with console.status("Lecture des actualités…"):
            try:
                actus_marche = news.enrichir(analyses)
            except Exception as e:  # les actus sont un bonus : elles ne doivent jamais bloquer le site
                console.print(f"[yellow]Actualités indisponibles cette fois : {e}[/yellow]")
    news.garde_fou(analyses)
    with console.status("Données fondamentales des entreprises…"):
        try:
            fondamentaux.enrichir(analyses)
        except Exception as e:
            console.print(f"[yellow]Fondamentaux indisponibles cette fois : {e}[/yellow]")
    if not args.demo:
        _lignes_jour = historique.enregistrer(analyses)
        if os.environ.get("RADAR_SCELLER") == "1":   # version 92 : le soir (robot de 22 h 30), les prévisions publiées sont scellées
            try:
                from . import registre
                # version 155 : un calcul du soir lancé en retard (après minuit UTC) scelle encore la soirée de la veille,
                # au lieu de prendre la place du lendemain
                import datetime as _dt
                _jour_soir = (_dt.datetime.now(_dt.timezone.utc) - _dt.timedelta(hours=6)).date().isoformat()
                b = registre.sceller(_lignes_jour, getattr(evaluation, "configuration", "") if evaluation else "", _jour_soir)
                if b:
                    console.print(f"Registre : bloc {b['bloc']} scellé ({b['nb']} prévisions, empreinte {b['empreinte_bloc'][:12]}…)")
            except Exception as e:
                console.print(f"[yellow]Registre non scellé : {e}[/yellow]")
        try:
            historique.noter_actus(analyses)
        except Exception:
            pass
    suivi = historique.bilan(bruts if not args.demo else {})

    _afficher_eval(evaluation)
    tab = Table(title="Top 10 du radar", header_style="bold cyan")
    for c in ("Titre", "Nom", "Score", "Signal", f"Proba ↑ {config.HORIZON_PREDICTION}s", "🚀"):
        tab.add_column(c)
    for a in sorted(analyses, key=lambda a: a.score, reverse=True)[:10]:
        p = "–" if a.proba_hausse != a.proba_hausse else f"{a.proba_hausse*100:.0f} %"
        tab.add_row(a.ticker, a.nom[:24], f"{a.score:.0f}", f"[{COULEUR[a.signal]}]{a.signal}[/]", p,
                    "🚀" if a.potentiel_hausse else "")
    console.print(tab)

    chrono.append(("Contrôles, actualités, fondamentaux", _t.time()))
    payload = site.construire(analyses, donnees, evaluation, suivi, bruts, demo=args.demo,
                              actus_marche=actus_marche, qualite=controle)
    payload["correction_erreurs"] = getattr(args, "_correction", None)
    try:   # version 67.4 : préparer les fiches simples dès maintenant (téléchargement une fois par jour) et les compter
        from . import etendu
        marge = ((getattr(evaluation, "avis_net", None) or {}).get("marge") or 0.02) if evaluation else 0.02
        etendu.predire(bruts, max(0.02, float(marge)), payload.get("modele"))   # version 67.5 : l'avis de l'IA pour chaque fiche simple
        _E = etendu.charger()
        payload["nb_etendu"] = len(_E)
        payload["nb_etendu_ia"] = sum(1 for v in _E.values() if (v.get("ia") or {}).get("p") is not None)   # version 92 : compté, jamais supposé
    except Exception:
        payload["nb_etendu"] = 0
        payload["nb_etendu_ia"] = 0
    try:   # version 92 : registre public — performance par modèle, sur les seules prévisions scellées et échues
        from . import registre
        payload["registre"] = registre.performance({} if args.demo else bruts)
    except Exception as e:
        console.print(f"[yellow]Registre illisible : {e}[/yellow]")
    try:   # le portefeuille public « mieux que le marché » : choisi au calcul complet du soir, suivi ensuite chaque heure
        if args.demo or os.environ.get("RADAR_SELECTION") == "1":
            portefeuille_public.choisir(analyses, bruts)
        payload["portefeuille_public"] = portefeuille_public.bilan(bruts)
    except Exception as e:
        console.print(f"[yellow]Portefeuille public indisponible cette fois : {e}[/yellow]")
    try:   # version 47 : suivi public du risque de forte chute (choisi au calcul complet du soir, suivi ensuite)
        from . import suivi_chute
        if args.demo or os.environ.get("RADAR_SELECTION") == "1":
            suivi_chute.choisir(analyses, enregistrer=not args.demo)   # la démo n'écrit jamais dans le vrai historique
        payload["suivi_chute"] = suivi_chute.bilan(bruts)
    except Exception as e:
        console.print(f"[yellow]Suivi du risque de chute indisponible cette fois : {e}[/yellow]")
    try:   # les mini-robots : palmarès sur tout l'historique et signaux du jour
        bot = robots.bilan(donnees, {a.ticker: a.marche for a in analyses}, config.HORIZON_PREDICTION)
        payload["robots"] = bot["robots"]
        for t in payload["titres"]:
            t["robots"] = bot["votes"].get(t["ticker"], {})
    except Exception as e:
        console.print(f"[yellow]Mini-robots indisponibles cette fois : {e}[/yellow]")
    try:   # version 67 : aucune prévision incohérente n'est publiée
        from . import controle
        rc = controle.appliquer(payload)
        console.print(f"Contrôle des prévisions : {rc['verifies']} titres vérifiés"
                      + (f", prévision retirée pour {len(rc['retires'])} : {', '.join(list(rc['retires'])[:8])}" if rc["retires"] else ", aucune anomalie"))
    except Exception as e:
        console.print(f"[yellow]Contrôle des prévisions indisponible : {e}[/yellow]")
    if not args.demo and os.environ.get("RADAR_SELECTION") == "1":
        try:   # version 88 : le journal des experts « entreprise » et « actualités » (pour les tester plus tard)
            from . import moteur2
            moteur2.enregistrer_journal(payload, config.DOSSIER_HISTORIQUE)
        except Exception as e:
            console.print(f"[yellow]Journal des experts non enregistré : {e}[/yellow]")
        seo.archiver_point(payload)   # le point du jour est archivé chaque soir
        try:
            seo.archiver_semaine(payload)   # et le résumé de la semaine en cours
        except Exception:
            pass
    chrono.append(("Préparation des données du site", _t.time()))
    if os.environ.get("RADAR_GARDER_DONNEES"):   # outil de test : garder les données pour regénérer le site sans tout recalculer
        import pickle
        with open(os.environ["RADAR_GARDER_DONNEES"], "wb") as f:
            pickle.dump(payload, f)
    chemin = site.ecrire(payload)
    chrono.append(("Écriture du site", _t.time()))
    try:
        console.print("[dim]Temps : " + " · ".join(f"{chrono[i][0]} {round(chrono[i][1] - chrono[i - 1][1])} s"
                                                    for i in range(1, len(chrono)))
                      + f" · total {round(chrono[-1][1] - chrono[0][1])} s[/dim]")
    except Exception:
        pass
    etat_alertes = alertes.publier_si_active(payload)
    if os.environ.get("RADAR_ALERTES") == "1":
        console.print(f"Alertes Telegram : {etat_alertes}")
    if args.apercu:  # version spéciale pour un aperçu hors du site (bibliothèque via CDN)
        site.ecrire(payload, dossier=args.apercu, pour_artifact=True)
    console.print(f"✅ Site généré : {len(analyses)} titres analysés.")
    _ouvrir(chemin, args)
    return 0


def cmd_analyse(args):
    t = args.ticker.upper()
    marche = _marche_de(t)
    noms, marche_de = dict(config.UNIVERS[marche]), {k: marche for k in config.UNIVERS[marche]}
    noms.setdefault(t, t); marche_de.setdefault(t, marche)
    donnees, _ = _preparer(noms, marche_de)
    if t not in donnees:
        console.print(f"[red]{t} introuvable ou historique trop court (il faut au moins un an).[/red]")
        return 1
    analyses, evaluation = _analyser(donnees, noms, marche_de, args)
    a = next(x for x in analyses if x.ticker == t)
    console.rule(f"[bold]{a.nom} ({t})")
    console.print(f"Cours : [bold]{a.prix:,.2f} {a.devise}[/bold]  ·  Score [bold]{a.score:.0f}/100[/bold]  ·  "
                  f"[{COULEUR[a.signal]}]{a.signal}[/]  ·  Risque {a.risque}")
    if a.proba_hausse == a.proba_hausse:
        console.print(f"Probabilité de hausse à {config.HORIZON_PREDICTION} séances : [bold]{a.proba_hausse*100:.0f} %[/bold]")
    for r in a.alertes: console.print(f"🔔 {r}")
    for r in a.raisons_pour: console.print(f"[green]✓ {r}[/green]")
    for r in a.raisons_contre: console.print(f"[red]✕ {r}[/red]")
    _afficher_eval(evaluation)
    return 0


def _brut(k, v):
    if v != v:
        return "–"
    if k == "nombre de trades":
        return str(int(v))
    return f"{v:.2f}" if k == "ratio de Sharpe" else f"{v*100:+.1f} %"


def cmd_backtest(args):
    t = args.ticker.upper()
    marche = _marche_de(t)
    bruts = data.telecharger_plusieurs([t, config.BENCHMARK[marche]])
    if len(bruts.get(t, [])) < 300:
        console.print(f"[red]{t} : historique insuffisant.[/red]")
        return 1
    d = indicators.calculer(bruts[t], bruts.get(config.BENCHMARK[marche]))
    res = backtest.lancer(t, d, args.capital, args.annees)
    nom = config.UNIVERS.get(marche, {}).get(t, t)
    tab = Table(title=f"Backtest {nom} — {args.capital:,.0f} € sur {args.annees:g} ans", header_style="bold cyan")
    tab.add_column("Mesure"); tab.add_column("Radar"); tab.add_column("Acheter et garder")
    for k in res.stats_buy_hold:
        tab.add_row(k, _brut(k, res.stats_strategie[k]), _brut(k, res.stats_buy_hold[k]))
    tab.add_row("nombre de trades", _brut("nombre de trades", res.stats_strategie["nombre de trades"]), "–")
    console.print(tab)
    console.print(f"Capital final — radar : [bold]{res.courbe_strategie.iloc[-1]:,.2f} €[/bold]   "
                  f"acheter et garder : [bold]{res.courbe_buy_hold.iloc[-1]:,.2f} €[/bold]")
    chemin = report.sauvegarder(f"backtest_{t.replace('^', '')}.html", report.rapport_backtest(res, nom))
    _ouvrir(chemin, args)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="bourse_bot", description="Radar Bourse : analyse et prévisions (éducatif).")
    p.add_argument("--demo", action="store_true", help="données fictives, sans Internet")
    p.add_argument("--sans-ml", action="store_true", help="désactive le modèle de machine learning")
    p.add_argument("--pas-de-navigateur", action="store_true", help="n'ouvre pas la page automatiquement")
    p.add_argument("--sans-actus", action="store_true", help="ne récupère pas les actualités")
    p.add_argument("--apercu", metavar="DOSSIER", help=argparse.SUPPRESS)
    sp = p.add_subparsers(dest="cmd")

    s = sp.add_parser("site", aliases=["scan"], help="analyse les marchés et génère le site")
    s.add_argument("--marches", nargs="+", default=TOUS_MARCHES, choices=TOUS_MARCHES)
    s.set_defaults(f=cmd_site)
    a = sp.add_parser("analyse", help="fiche détaillée d'un titre (ex : AAPL, MC.PA, BTC-USD)")
    a.add_argument("ticker"); a.set_defaults(f=cmd_analyse)
    b = sp.add_parser("backtest", help="teste la stratégie du radar sur l'historique d'un titre")
    b.add_argument("ticker")
    b.add_argument("--capital", type=float, default=1000)
    b.add_argument("--annees", type=float, default=3)
    b.set_defaults(f=cmd_backtest)

    args = p.parse_args(argv)
    if args.cmd is None:  # double-clic / sans argument : on génère le site
        args = p.parse_args((sys.argv[1:] if argv is None else argv) + ["site"])
    data.DEMO = args.demo
    try:
        return args.f(args)
    except KeyboardInterrupt:
        console.print("\nArrêté.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
