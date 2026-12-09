"""Suivi en conditions réelles : chaque prédiction est enregistrée, puis vérifiée une fois
l'horizon écoulé. C'est la seule preuve qui compte vraiment (aucun recalcul possible après coup).
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from . import config
from .model import wilson

FICHIER = os.path.join(config.DOSSIER_HISTORIQUE, "predictions.csv")
COLS = ["date", "ticker", "prix", "proba", "score", "signal", "fort", "bas", "haut", "proba_marche", "indice", "accord",
        "proba_brute", "confiance", "mouvement"]
TRANCHES = [(0.0, 0.45, "< 45 %"), (0.45, 0.50, "45–50 %"), (0.50, 0.55, "50–55 %"), (0.55, 0.60, "55–60 %"),
            (0.60, 1.01, "> 60 %")]


def nettoyer(hist: pd.DataFrame) -> pd.DataFrame:
    """Retire les lignes « fantômes » : un titre retiré de la cote garde un cours figé, et sa prévision était
    enregistrée à la date de son DERNIER cours (parfois des mois plus tôt). Un vrai jour de calcul enregistre
    des dizaines de titres à la même date : une date qui n'apparaît que pour 1 à 4 titres est un cours figé."""
    if hist.empty or "date" not in hist:
        return hist
    nb = hist["date"].astype(str).map(hist["date"].astype(str).value_counts())
    return hist[nb >= 5].copy()


def _num(v):
    try:
        v = float(v)
        return v if np.isfinite(v) else np.nan
    except (TypeError, ValueError):
        return np.nan


def enregistrer(analyses) -> list:
    os.makedirs(config.DOSSIER_HISTORIQUE, exist_ok=True)
    lignes = []
    aujourd_hui = pd.Timestamp.now().normalize()
    for a in analyses:
        try:
            if (aujourd_hui - pd.Timestamp(a.date_cours).normalize()).days > 10:
                continue   # cours figé (titre retiré de la cote) : pas de prévision à vérifier
        except (ValueError, TypeError):
            pass
        q = tuple(a.quantiles or ())
        lignes.append({
            "date": a.date_cours, "ticker": a.ticker, "prix": a.prix, "proba": a.proba_hausse,
            "score": a.score, "signal": a.signal, "fort": int(bool(a.signal_fort)),
            # fourchette « 8 chances sur 10 » à l'horizon, telle qu'affichée sur le site
            "bas": a.prix * np.exp(q[0]) if len(q) == 3 else np.nan,
            "haut": a.prix * np.exp(q[2]) if len(q) == 3 else np.nan,
            "proba_marche": getattr(a, "proba_marche", np.nan), "indice": getattr(a, "indice_ref", "") or "",
            "accord": {True: 1, False: 0}.get(getattr(a, "accord_ia", None), np.nan),
            "proba_brute": getattr(a, "proba_brute", np.nan),
            "confiance": getattr(a, "confiance", "") or "",
            "mouvement": (getattr(a, "risque_prevu", None) or {}).get("mouvement", np.nan)})
    nouvelles = pd.DataFrame(lignes, columns=COLS)
    if os.path.exists(FICHIER):
        anciennes = pd.read_csv(FICHIER)
        tout = pd.concat([anciennes, nouvelles], ignore_index=True)
    else:
        tout = nouvelles
    for c in COLS:   # anciens fichiers : colonnes ajoutées depuis
        if c not in tout.columns:
            tout[c] = np.nan
    # une seule prédiction par titre et par jour de cotation (on garde la plus récente)
    tout = tout.drop_duplicates(subset=["date", "ticker"], keep="last")
    tout[COLS].to_csv(FICHIER, index=False)
    return lignes   # version 92 : le soir, ces mêmes lignes sont scellées dans le registre public


def _type(ticker: str) -> str:
    if ticker.endswith("-USD"):
        return "Cryptos"
    if ticker.endswith(".PA"):
        return "Actions françaises"
    if ticker.endswith((".DE", ".AS", ".MC", ".MI")):
        return "Actions européennes"
    if ticker.startswith("^"):
        return "Indices"
    return "Actions et ETF américains"


def _prix_apres(d: pd.DataFrame, date, horizon: int):
    apres = d.index[d.index > pd.Timestamp(date)]
    if len(apres) < horizon:
        return None, None
    jour = apres[horizon - 1]
    return float(d.loc[jour, "Close"]), jour


def bilan(donnees: dict[str, pd.DataFrame], horizon: int = config.HORIZON_PREDICTION) -> dict:
    """Compare les anciennes prédictions à ce qui s'est réellement passé."""
    vide = {"nb_verifiees": 0, "nb_en_attente": 0, "precision": None, "precision_signaux_achat": None,
            "dernieres": [], "detail": None}
    if not os.path.exists(FICHIER):
        return vide
    hist = nettoyer(pd.read_csv(FICHIER))
    if hist.empty:
        return vide
    for c in COLS:
        if c not in hist.columns:
            hist[c] = np.nan

    verifiees, attente, attente_mois, douteuses = [], 0, {}, 0
    for r in hist.itertuples(index=False):
        d = donnees.get(r.ticker)
        if d is None or len(d) == 0:
            continue
        prix_fin, jour_fin = _prix_apres(d, r.date, horizon)
        if prix_fin is None:
            attente += 1
            attente_mois[str(r.date)[:7]] = attente_mois.get(str(r.date)[:7], 0) + 1
            continue
        prix, proba = _num(r.prix), _num(r.proba)
        if not prix or np.isnan(prix):
            continue
        reel = prix_fin / prix - 1
        if not np.isfinite(reel) or reel > 5 or reel < -0.99:
            # version 145 : une variation de plus de +500 % en un mois est presque toujours une donnée cassée (changement de
            # jeton, de symbole ou d'unité chez Yahoo ; ex. JUP-USD « +115 839 % ») : elle n'entre pas dans les résultats
            douteuses += 1
            continue
        prevu_hausse = (proba > 0.5) if not np.isnan(proba) else _num(r.score) >= 60
        mv = _num(getattr(r, "mouvement", np.nan))
        ligne = {"date": r.date, "ticker": r.ticker, "type": _type(r.ticker), "proba": None if np.isnan(proba) else proba,
                 "mouvement": None if np.isnan(mv) else mv, "confiance": r.confiance if isinstance(getattr(r, "confiance", None), str) else "",
                 "signal": r.signal, "fort": bool(_num(r.fort) == 1), "rendement_reel": reel,
                 "juste": bool(prevu_hausse == (reel > 0)), "dans_fourchette": None, "juste_marche": None,
                 "accord": None if np.isnan(_num(r.accord)) else bool(_num(r.accord) == 1)}
        bas, haut = _num(r.bas), _num(r.haut)
        if not np.isnan(bas) and not np.isnan(haut):
            ligne["dans_fourchette"] = bool(bas <= prix_fin <= haut)
            ligne["sous_fourchette"] = bool(prix_fin < bas)   # version 134 : de quel côté ça rate
        pm, ind = _num(r.proba_marche), str(r.indice) if isinstance(r.indice, str) else ""
        di = donnees.get(ind) if ind else None
        if not np.isnan(pm) and di is not None and len(di):
            try:
                p0 = float(di["Close"][di.index <= pd.Timestamp(r.date)].iloc[-1])
                p1 = float(di["Close"][di.index <= jour_fin].iloc[-1])
                ligne["juste_marche"] = bool((pm > 0.5) == (reel > p1 / p0 - 1))
            except (IndexError, KeyError, ZeroDivisionError):
                pass
        verifiees.append(ligne)
    if not verifiees:
        return {**vide, "nb_en_attente": attente}
    v = pd.DataFrame(verifiees)
    achats = v[v["signal"].astype(str).str.startswith("ACHAT")]
    taux = lambda s: float(s.mean()) if len(s) else None

    def groupe(col):
        # version 145 : pour chaque groupe, la référence « répondre toujours la même chose » (sinon 97 % sur des cryptos
        # qui ont toutes baissé ensemble a l'air d'un exploit alors que « toujours baisse » faisait aussi bien)
        return [{"nom": str(k), "nb": int(len(g)), "precision": float(g["juste"].mean()),
                 "base": float(max((g["rendement_reel"] > 0).mean(), 1 - (g["rendement_reel"] > 0).mean())),
                 "rendement_median": float(g["rendement_reel"].median())} for k, g in v.groupby(col)]

    def calibration(sel_v):
        out = []
        ap = sel_v.dropna(subset=["proba"])
        for a, b, nom in TRANCHES:
            sel = ap[(ap["proba"] >= a) & (ap["proba"] < b)]
            out.append({"tranche": nom, "nb": int(len(sel)), "taux_hausse": float((sel["rendement_reel"] > 0).mean()) if len(sel) else None})
        return out
    v["mois"] = v["date"].astype(str).str[:7]
    calib = []
    avec_p = v.dropna(subset=["proba"])
    for a, b, nom in TRANCHES:
        sel = avec_p[(avec_p["proba"] >= a) & (avec_p["proba"] < b)]
        calib.append({"tranche": nom, "nb": int(len(sel)),
                      "taux_hausse": float((sel["rendement_reel"] > 0).mean()) if len(sel) else None})
    fourch = v.dropna(subset=["dans_fourchette"])
    rel = v.dropna(subset=["juste_marche"])
    forts = v[v["fort"]]
    acc = v.dropna(subset=["accord"])
    ic = lambda s: list(wilson(int(s.sum()), len(s))) if len(s) else None
    detail = {
        "base_hausse": float((v["rendement_reel"] > 0).mean()),   # « dire toujours hausse » aurait eu raison X %
        "par_mois": sorted(groupe("mois"), key=lambda x: x["nom"]),
        "par_type": sorted(groupe("type"), key=lambda x: -x["nb"]),
        "calibration": calib,
        # version 145 : actions et cryptos à part (les cryptos bougent toutes ensemble et faussent le total)
        "calibration_actions": calibration(v[v["type"] != "Cryptos"]),
        "calibration_cryptos": calibration(v[v["type"] == "Cryptos"]),
        "hors_cryptos": ({"nb": int((v["type"] != "Cryptos").sum()),
                          "precision": float(v.loc[v["type"] != "Cryptos", "juste"].mean()),
                          "base": float(max((v.loc[v["type"] != "Cryptos", "rendement_reel"] > 0).mean(),
                                            1 - (v.loc[v["type"] != "Cryptos", "rendement_reel"] > 0).mean())),
                          "ic": ic(v.loc[v["type"] != "Cryptos", "juste"])} if (v["type"] != "Cryptos").any() else None),
        "douteuses": douteuses,
        "fourchette": {"nb": int(len(fourch)), "taux": taux(fourch["dans_fourchette"].astype(float))},
        # version 134 : la fourchette, marché par marché (les cryptos et les actions ne se comportent pas pareil)
        "fourchette_par_marche": _fourchette_par_marche(fourch),
        "marche": {"nb": int(len(rel)), "precision": taux(rel["juste_marche"].astype(float))},
        "forts": {"nb": int(len(forts)), "precision": taux((forts["rendement_reel"] > 0).astype(float)),
                  "ic": ic((forts["rendement_reel"] > 0)),
                  "rendement_median": float(forts["rendement_reel"].median()) if len(forts) else None},
        "accord": {"nb": int(acc["accord"].astype(bool).sum()), "precision": taux(acc.loc[acc["accord"].astype(bool), "juste"].astype(float)),
                   "nb_desaccord": int((~acc["accord"].astype(bool)).sum()),
                   "precision_desaccord": taux(acc.loc[~acc["accord"].astype(bool), "juste"].astype(float))},
        "ic_precision": ic(v["juste"]), "nb_jours": int(v["date"].nunique()),
        "premiere": str(v["date"].min()), "derniere": str(v["date"].max()),
        # palmarès par titre : [prévisions vérifiées, justes]
        "par_titre": {str(t): [int(len(g)), int(g["juste"].sum())] for t, g in v.groupby("ticker")},
        # version 112 : fourchette tenue, titre par titre (pour l'analyse approfondie) : [vérifiées, tenues]
        "fourchette_par_titre": {str(t): [int(len(g)), int(g["dans_fourchette"].astype(bool).sum())] for t, g in fourch.groupby("ticker")},
        # version 135 : les dernières prévisions vérifiées de chaque titre, une par semaine environ (contenu propre à chaque fiche)
        "historique_par_titre": _historique_par_titre(v),
        "mois": {m: _bilan_mois(g, attente_mois.get(m, 0)) for m, g in v.groupby("mois") if len(g) >= 30},
    }
    colonnes = ["date", "ticker", "proba", "signal", "fort", "rendement_reel", "juste", "dans_fourchette"]
    return {
        "nb_verifiees": len(v), "nb_en_attente": attente,
        "precision": float(v["juste"].mean()),
        "precision_signaux_achat": float((achats["rendement_reel"] > 0).mean()) if len(achats) else None,
        "dernieres": v.sort_values("date", ascending=False).head(15)[colonnes[:2] + ["proba", "signal", "rendement_reel", "juste"]].to_dict("records"),
        "toutes": v.sort_values("date", ascending=False).head(300)[colonnes].to_dict("records"),
        "detail": detail,
    }


def _historique_par_titre(v: pd.DataFrame, nb: int = 6, ecart_jours: int = 7) -> dict:
    out = {}
    if v.empty:
        return out
    d = v.assign(jour_=pd.to_datetime(v["date"], errors="coerce")).dropna(subset=["jour_"]).sort_values("jour_", ascending=False)
    for tk, g in d.groupby("ticker", sort=False):
        lignes, derniere = [], None
        for r in g.itertuples(index=False):
            if derniere is not None and (derniere - r.jour_).days < ecart_jours:
                continue
            derniere = r.jour_
            lignes.append([str(r.jour_.date()), None if r.proba is None or r.proba != r.proba else round(float(r.proba), 3),
                           round(float(r.rendement_reel), 4), bool(r.juste),
                           None if r.dans_fourchette is None or r.dans_fourchette != r.dans_fourchette else bool(r.dans_fourchette)])
            if len(lignes) >= nb:
                break
        out[str(tk)] = lignes
    return out


def _fourchette_par_marche(fourch: pd.DataFrame) -> dict:
    out = {}
    if fourch.empty:
        return out
    cr = fourch["ticker"].astype(str).str.endswith("-USD")
    for nom, sel in (("actions", fourch[~cr]), ("cryptos", fourch[cr])):
        if len(sel) < 50:
            continue
        dans = sel["dans_fourchette"].astype(float)
        sous = sel["sous_fourchette"].astype(float) if "sous_fourchette" in sel else pd.Series(dtype=float)
        out[nom] = {"nb": int(len(sel)), "taux": float(dans.mean()),
                    "sous": float(sous.mean()) if len(sous.dropna()) else None,
                    "dessus": float(1 - dans.mean() - sous.mean()) if len(sous.dropna()) else None}
    return out


def _bilan_mois(g: pd.DataFrame, attente: int) -> dict:
    """Le bilan d'un mois de prévisions (page « bilan du mois ») : chiffres honnêtes + les plus beaux coups et les pires ratés."""
    hausse = float((g["rendement_reel"] > 0).mean())
    out = {"nb": int(len(g)), "attente": int(attente), "precision": float(g["juste"].mean()),
           "reference": max(hausse, 1 - hausse), "part_hausse": hausse, "nb_jours": int(g["date"].nunique()),
           "rendement_median": float(g["rendement_reel"].median())}
    rel = g.dropna(subset=["juste_marche"])
    if len(rel) >= 20:
        out["marche"] = {"nb": int(len(rel)), "precision": float(rel["juste_marche"].astype(float).mean())}
    ag = g.dropna(subset=["mouvement"])
    ag = ag[ag["mouvement"] > 0]
    if len(ag) >= 20:   # agitation : le prix a-t-il bougé à peu près autant que prévu ?
        ratio = ag["rendement_reel"].abs() / ag["mouvement"]
        out["agitation"] = {"nb": int(len(ag)), "dans": float((ratio <= 1).mean()), "ratio_median": float(ratio.median())}
    fo = g.dropna(subset=["dans_fourchette"])
    if len(fo) >= 20:
        out["fourchette"] = {"nb": int(len(fo)), "taux": float(fo["dans_fourchette"].astype(float).mean())}
    out["par_type"] = [{"nom": str(k), "nb": int(len(x)), "precision": float(x["juste"].mean())} for k, x in g.groupby("type")]
    conf = []
    for niv in ("faible", "moyenne", "forte"):
        x = g[g["confiance"] == niv]
        if len(x):
            conf.append({"nom": niv, "nb": int(len(x)), "precision": float(x["juste"].mean())})
    out["confiance"] = conf
    # un seul cas par titre : la prévision la plus tranchée du mois
    gp = g.dropna(subset=["proba"]).copy()
    if len(gp):
        gp["tranche"] = (gp["proba"] - 0.5).abs()
        gp = gp.sort_values("tranche", ascending=False).drop_duplicates("ticker")
        cols = ["date", "ticker", "proba", "rendement_reel"]
        out["beaux_coups"] = gp[gp["juste"]].head(5)[cols].to_dict("records")
        out["rates"] = gp[~gp["juste"]].head(5)[cols].to_dict("records")
    return out


def correction_erreurs(donnees: dict, horizon: int = config.HORIZON_PREDICTION) -> dict | None:
    """Apprendre de ses erreurs réelles : on compare les probabilités publiées à ce qui s'est vraiment passé.
    Si les IA ont été trop sûres d'elles, leurs prochaines probabilités sont rendues moins tranchées.
    Par prudence, la correction ne peut que RAPPROCHER les probabilités de 50 %, jamais les exagérer."""
    if not os.path.exists(FICHIER):
        return None
    try:
        h = nettoyer(pd.read_csv(FICHIER))
    except (OSError, ValueError):
        return None
    if "proba_brute" not in h.columns:
        h["proba_brute"] = np.nan
    h["p"] = pd.to_numeric(h["proba_brute"], errors="coerce").fillna(pd.to_numeric(h["proba"], errors="coerce"))
    h = h.dropna(subset=["p"])
    p_l, y_l, dates = [], [], set()
    for r in h.itertuples(index=False):
        d = donnees.get(r.ticker)
        if d is None or len(d) == 0:
            continue
        fin, _ = _prix_apres(d, r.date, horizon)
        prix = _num(r.prix)
        if fin is None or not prix or np.isnan(prix):
            continue
        p_l.append(float(r.p))
        y_l.append(1.0 if fin > prix else 0.0)
        dates.add(r.date)
    n = len(p_l)
    if n < 300 or len(dates) < 15:
        return {"n": n, "jours": len(dates), "active": False,
                "raison": "pas encore assez de prévisions vérifiées (il en faut au moins 300 sur 15 jours)"}
    p, y = np.clip(np.array(p_l), 0.02, 0.98), np.array(y_l)
    z = np.log(p / (1 - p))
    from sklearn.linear_model import LogisticRegression
    lr = LogisticRegression(C=1.0).fit(z.reshape(-1, 1), y)
    a = float(np.clip(lr.coef_[0][0], 0.3, 1.0))
    b = float(np.clip(lr.intercept_[0], -0.25, 0.25))
    pc = 1 / (1 + np.exp(-(a * z + b)))
    perte = lambda q: float(-np.mean(y * np.log(q) + (1 - y) * np.log(1 - q)))
    avant, apres = perte(p), perte(pc)
    active = apres < avant - 1e-4
    return {"n": n, "jours": len(dates), "a": a, "b": b, "active": bool(active),
            "perte_avant": avant, "perte_apres": apres,
            "raison": ("les vraies erreurs montrent que les IA étaient trop sûres d'elles : leurs probabilités sont adoucies"
                       if active and a < 0.98 else "corrigé d'un léger biais constaté sur les vrais résultats" if active
                       else "les vrais résultats ne demandent aucune correction")}


def appliquer_correction(p: float, corr: dict | None) -> float:
    if not corr or not corr.get("active") or p is None or p != p:
        return p
    q = min(max(p, 0.02), 0.98)
    z = np.log(q / (1 - q))
    return float(1 / (1 + np.exp(-(corr["a"] * z + corr["b"]))))


FICHIER_ACTUS = os.path.join(config.DOSSIER_HISTORIQUE, "actus_journal.csv")


def noter_actus(analyses) -> None:
    """Journal quotidien du ton des actualités de chaque titre (version 31).
    Il n'existe pas d'archive gratuite des actus passées : on commence donc à la constituer nous-mêmes.
    Dans 6 à 12 mois, l'IA pourra tester si le ton des actus l'aide vraiment (gardé seulement si prouvé)."""
    lignes = [{"date": a.date_cours, "ticker": a.ticker, "tonalite": _num(a.tonalite), "nb": len(a.actus or [])}
              for a in analyses if a.actus]
    if not lignes:
        return
    os.makedirs(config.DOSSIER_HISTORIQUE, exist_ok=True)
    nouv = pd.DataFrame(lignes)
    try:
        tout = pd.concat([pd.read_csv(FICHIER_ACTUS), nouv], ignore_index=True)
    except (OSError, ValueError):
        tout = nouv
    tout.drop_duplicates(subset=["date", "ticker"], keep="last").to_csv(FICHIER_ACTUS, index=False)
