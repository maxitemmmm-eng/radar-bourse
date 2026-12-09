"""Version 141 : les pages de l'année, pour les recherches qui explosent en décembre et en janvier.

1. « Bourse 2026 : le palmarès » (bourse-2026-palmares.html, et en anglais en/stock-market-2026-winners-losers.html) :
   les actions, ETF et cryptos suivis qui ont le plus monté et le plus baissé depuis le 1er janvier, marché par marché,
   avec les grands repères (CAC 40, S&P 500, bitcoin, or). Les chiffres viennent des cours du site (dernier cours de
   l'année précédente → dernier cours connu). Chaque jour, le résultat est gardé dans historique/palmares_<année>.json :
   au 1er janvier, la page de l'année écoulée reste en ligne avec ses chiffres définitifs.
2. « Bourse 2027 : que peut-on attendre ? » (bourse-2027.html) : personne ne connaît l'année qui vient, mais les années
   passées du CAC 40, du S&P 500, du bitcoin et de l'or disent ce qui est normal : combien d'années en hausse, la pire,
   la meilleure, et combien de fois l'indice a baissé de 10 % en cours d'année même quand l'année a fini en hausse.
   Les historiques longs sont téléchargés une fois par semaine (cache .cache_etendu/annees_indices.json).

Règles du site : rien n'est inventé, aucun conseil, le passé ne prédit pas l'avenir et c'est écrit.
"""
from __future__ import annotations

import json
import math
import os
import time
from datetime import datetime

from . import config

MARCHES = [("fr", "Actions françaises", "French stocks"), ("eu", "Actions européennes", "European stocks"),
           ("us", "Actions américaines", "US stocks"), ("monde", "Actions du reste du monde", "Rest of the world"),
           ("etf", "ETF", "ETFs"), ("crypto", "Cryptos", "Crypto")]
REPERES = [("^FCHI", "CAC 40", "CAC 40"), ("SPY", "S&P 500", "S&P 500"), ("BTC-USD", "Bitcoin", "Bitcoin"), ("GC=F", "Or", "Gold")]
HISTOS = [("^FCHI", "CAC 40", "CAC 40"), ("^GSPC", "S&P 500", "S&P 500"), ("BTC-USD", "Bitcoin", "Bitcoin"), ("GC=F", "Or", "Gold")]
ARTICLE = {"CAC 40": "le CAC 40", "S&P 500": "le S&P 500", "Bitcoin": "le bitcoin", "Or": "l'or"}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MOIS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
CACHE = os.path.join(".cache_etendu", "annees_indices.json")


# ------------------------------------------------------------------ calculs
def _num(v):
    return isinstance(v, (int, float)) and math.isfinite(v) and v > 0


def perf_annee(t: dict, annee: int):
    """(cours de départ, cours final, date finale, variation) depuis le dernier cours de l'année précédente, ou None."""
    s = t.get("serie") or {}
    dates, closes = s.get("t") or [], s.get("c") or []
    if len(dates) != len(closes) or len(dates) < 20:
        return None
    debut = f"{annee}-01-01"
    fin = f"{annee + 1}-01-01"
    i0 = None
    for i, d in enumerate(dates):
        if str(d)[:10] < debut:
            i0 = i
        else:
            break
    if i0 is None:   # la série commence après le 1er janvier : pas de point de départ fiable
        return None
    i1 = None
    for i in range(len(dates) - 1, i0, -1):
        if str(dates[i])[:10] < fin and _num(closes[i]):
            i1 = i
            break
    if i1 is None or not _num(closes[i0]) or str(dates[i1])[:10] < debut:
        return None
    a, b = float(closes[i0]), float(closes[i1])
    v = b / a - 1
    if not math.isfinite(v) or v < -0.9999 or v > 200:   # garde-fou contre une donnée cassée
        return None
    return a, b, str(dates[i1])[:10], v


def calculer(payload: dict, annee: int) -> dict | None:
    T = [t for t in payload.get("titres", []) if isinstance(t, dict)]
    lignes, reperes, derniere = [], {}, ""
    for t in T:
        tk = str(t.get("ticker", ""))
        r = perf_annee(t, annee)
        if not r:
            continue
        a, b, d, v = r
        derniere = max(derniere, d)
        if tk in {x[0] for x in REPERES}:
            reperes[tk] = {"v": round(v, 5), "debut": a, "fin": b, "devise": t.get("devise", "")}
        if tk.startswith("^") or tk.endswith("=F") or t.get("marche") not in {m[0] for m in MARCHES}:
            continue
        lignes.append({"tk": tk, "nom": t.get("nom") or tk, "m": t.get("marche"), "dev": t.get("devise", ""),
                       "debut": a, "fin": b, "v": round(v, 5)})
    if len(lignes) < 20:
        return None
    return {"annee": annee, "au": derniere, "genere": datetime.now().strftime("%Y-%m-%d"), "reperes": reperes,
            "lignes": sorted(lignes, key=lambda x: -x["v"]), "nb": len(lignes)}


def _fichier(annee: int) -> str:
    return os.path.join(config.DOSSIER_HISTORIQUE, f"palmares_{annee}.json")


def palmares(payload: dict) -> list:
    """Calcule l'année en cours, la garde, et renvoie toutes les années gardées (la plus récente d'abord)."""
    try:
        aujourd = datetime.strptime(str(payload.get("date_donnees", ""))[:10], "%Y-%m-%d")
    except ValueError:
        aujourd = datetime.now()
    an = aujourd.year
    out = {}
    if not payload.get("demo"):
        r = calculer(payload, an)
        if r and r["au"] >= f"{an}-01-08":   # assez de séances pour que l'année veuille dire quelque chose
            try:
                os.makedirs(config.DOSSIER_HISTORIQUE, exist_ok=True)
                with open(_fichier(an), "w", encoding="utf-8") as f:
                    json.dump(r, f, ensure_ascii=False, separators=(",", ":"))
            except OSError:
                pass
        # l'année passée : finie seulement si on n'a pas déjà son bilan, et si les données couvrent encore son début
        if not os.path.exists(_fichier(an - 1)):
            r1 = calculer(payload, an - 1)
            if r1 and r1["au"] >= f"{an - 1}-12-20":
                try:
                    with open(_fichier(an - 1), "w", encoding="utf-8") as f:
                        json.dump(r1, f, ensure_ascii=False, separators=(",", ":"))
                except OSError:
                    pass
    else:   # site de démonstration : on calcule sans rien garder
        r = calculer(payload, an)
        if r:
            out[an] = r
    try:
        for nom in os.listdir(config.DOSSIER_HISTORIQUE):
            if nom.startswith("palmares_") and nom.endswith(".json"):
                try:
                    with open(os.path.join(config.DOSSIER_HISTORIQUE, nom), encoding="utf-8") as f:
                        d = json.load(f)
                    if isinstance(d, dict) and isinstance(d.get("lignes"), list) and int(d.get("annee", 0)) <= an:
                        out[int(d["annee"])] = d
                except (OSError, ValueError, TypeError):
                    continue
    except OSError:
        pass
    return [out[k] for k in sorted(out, reverse=True)]


# ------------------------------------------------------------------ mise en forme
def _pc(v, signe=True):
    if v is None:
        return "–"
    s = f"{abs(v) * 100:,.1f}".replace(",", "\u202f").replace(".", ",")
    return (("+" if v > 0 else "−" if v < 0 else "") if signe else "") + s + " %"


def _pc_en(v):
    if v is None:
        return "–"
    return ("+" if v > 0 else "−" if v < 0 else "") + f"{abs(v) * 100:.1f}%"


def _date_fr(iso: str) -> str:
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{'1er' if d.day == 1 else d.day} {MOIS[d.month - 1]} {d.year}"


def _date_en(iso: str) -> str:
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{MOIS_EN[d.month - 1]} {d.day}, {d.year}"


def _fini(P: dict) -> bool:
    return P["au"] >= f"{P['annee']}-12-29"


CSS = (".an-k{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:14px 0}"
       ".an-k div{padding:12px 14px;border:1px solid var(--line);border-radius:14px;background:var(--surface)}"
       ".an-k span{display:block;font-size:13px;color:var(--muted)}.an-k b{display:block;font-size:24px;font-family:var(--m)}"
       ".an-2{display:grid;grid-template-columns:1fr 1fr;gap:14px}.an-2>div{min-width:0}"
       ".an-t{width:100%;border-collapse:collapse;font-size:15px}.an-t td,.an-t th{padding:7px 6px;border-bottom:1px solid var(--line);text-align:left}"
       ".an-t td.m,.an-t th.m{text-align:right;font-family:var(--m);white-space:nowrap}"
       ".an-part{height:10px;border-radius:6px;background:color-mix(in srgb,var(--down) 55%,transparent);overflow:hidden;margin:6px 0 2px}"
       ".an-part i{display:block;height:100%;background:var(--up)}"
       "@media (max-width:700px){.an-k{grid-template-columns:1fr 1fr}.an-2{grid-template-columns:1fr}}")


def _lien(seo, l, fr=True, dossier=""):
    e = seo._e
    if fr:
        return f"<a href='titres/{seo.slug(l['tk'])}.html'>{e(l['nom'])}</a>"
    chemin = f"en/stocks/{seo.slug(l['tk'])}.html"
    if dossier and os.path.exists(os.path.join(dossier, chemin)):
        return f"<a href='stocks/{seo.slug(l['tk'])}.html'>{e(l['nom'])}</a>"
    return e(l["nom"])


def _tableau(seo, L, fr=True, dossier=""):
    e = seo._e
    pc = _pc if fr else _pc_en
    tete = ("<tr><th>Titre</th><th class='m'>1er janv.</th><th class='m'>Dernier cours</th><th class='m'>Sur l'année</th></tr>" if fr else
            "<tr><th>Asset</th><th class='m'>Jan 1</th><th class='m'>Last price</th><th class='m'>Year to date</th></tr>")
    px = (lambda v, d: seo._px(v, d)) if fr else (lambda v, d: (f"{v:,.2f}" if v >= 1 else f"{v:.4g}") + f" {d}")
    return ("<div style='overflow-x:auto'><table class='an-t'>" + tete + "".join(
        f"<tr><td>{_lien(seo, l, fr, dossier)} <span class='muted'>({e(seo.aff_tk(l['tk']))})</span></td>"
        f"<td class='m'>{px(l['debut'], l['dev'])}</td><td class='m'>{px(l['fin'], l['dev'])}</td>"
        f"<td class='m {'up' if l['v'] > 0 else 'down' if l['v'] < 0 else ''}'><b>{pc(l['v'])}</b></td></tr>" for l in L) + "</table></div>")


def _contenu_fr(seo, P: dict, suivant: str | None) -> tuple[str, list]:
    from .hebdo import barres
    e = seo._e
    an, fini = P["annee"], _fini(P)
    L = P["lignes"]
    quand = "sur toute l'année" if fini else f"depuis le 1er janvier (au {_date_fr(P['au'])})"
    m = []
    rep = [(lib, P["reperes"][tk]) for tk, lib, _ in REPERES if tk in P["reperes"]]
    if rep:
        m.append("<div class='an-k'>" + "".join(
            f"<div><span>{e(lib)}</span><b class='{'up' if r['v'] > 0 else 'down'}'>{_pc(r['v'])}</b></div>" for lib, r in rep) + "</div>")
    hausse = sum(1 for l in L if l["v"] > 0)
    m.append(f"<p><b>{hausse} des {len(L)}</b> actions, ETF et cryptos suivis par Radar Bourse sont en hausse {quand}, "
             f"soit {round(hausse / len(L) * 100)} %.</p><div class='an-part' role='img' aria-label='{round(hausse / len(L) * 100)} % en hausse'>"
             f"<i style='width:{hausse / len(L) * 100:.1f}%'></i></div>")
    faq = []
    meilleur = L[0]
    pire = L[-1]
    faq.append((f"Quelle action ou crypto a le plus monté en {an} ?",
                f"Parmi les {len(L)} titres suivis par Radar Bourse, {meilleur['nom']} ({seo.aff_tk(meilleur['tk'])}) a le plus monté {quand} : "
                f"{_pc(meilleur['v'])}. La plus forte baisse est celle de {pire['nom']} ({seo.aff_tk(pire['tk'])}) : {_pc(pire['v'])}."))
    for code, lib, _ in MARCHES:
        G = [l for l in L if l["m"] == code]
        if len(G) < 6:
            continue
        n = min(10, len(G) // 2)
        hauts, bas = G[:n], G[-n:][::-1]
        part = sum(1 for l in G if l["v"] > 0)
        m.append(f"<h2>{e(lib)} : les plus fortes hausses et baisses de {an}</h2>"
                 f"<p class='muted'>{part} sur {len(G)} en hausse {quand}.</p>"
                 + barres([(f"{e(l['nom'])}", l["v"]) for l in hauts + bas[::-1]], centre=True)
                 + f"<div class='an-2'><div><h3>Les {n} plus fortes hausses</h3>{_tableau(seo, hauts)}</div>"
                 f"<div><h3>Les {n} plus fortes baisses</h3>{_tableau(seo, bas)}</div></div>")
        if code == "fr":
            faq.append((f"Quelle action française a le plus monté en {an} ?",
                        f"Parmi les actions françaises suivies, {G[0]['nom']} a le plus monté {quand} ({_pc(G[0]['v'])}), "
                        f"et {G[-1]['nom']} a le plus baissé ({_pc(G[-1]['v'])})."))
        if code == "crypto":
            faq.append((f"Quelle crypto a le plus monté en {an} ?",
                        f"Parmi les {len(G)} cryptos suivies, {G[0]['nom']} a le plus monté {quand} ({_pc(G[0]['v'])}) "
                        f"et {G[-1]['nom']} a le plus baissé ({_pc(G[-1]['v'])})."))
    for tk, lib, _ in REPERES:
        r = P["reperes"].get(tk)
        if r:
            art = ARTICLE.get(lib, lib)
            art = art[0].upper() + art[1:]
            faq.append((f"{art} a-t-il monté en {an} ?",
                        f"{art} est {'en hausse' if r['v'] > 0 else 'en baisse'} de {_pc(r['v'], False)} {quand}."))
    m.append("<h2>Et l'année prochaine ?</h2><p>Un palmarès dit ce qui s'est passé, pas ce qui va se passer. Les grands gagnants d'une année "
             "ne le sont souvent plus l'année suivante, et une forte hausse rend aussi un titre plus agité. "
             + (f"Pour savoir ce qui est « normal » sur une année entière, lis <a href='{suivant}'>ce que disent des dizaines d'années de Bourse</a>. " if suivant else "")
             + "L'IA de Radar Bourse, elle, ne regarde qu'un mois à l'avance, et <a href='resultats.html'>ses résultats sont vérifiés publiquement</a>.</p>")
    m.append("<p class='muted' style='font-size:14px'>Calcul : dernier cours de l'année précédente comparé au dernier cours connu, dividendes non compris, "
             "dans la devise de cotation. Seuls les titres suivis par Radar Bourse sont classés : ce n'est pas tout le marché. "
             "Projet éducatif, pas un conseil en investissement.</p>")
    m.append("<h2>Questions fréquentes</h2>" + "".join(f"<h3>{e(q)}</h3><p>{e(r)}</p>" for q, r in faq))
    return "".join(m), faq


def _contenu_en(seo, P: dict, dossier: str) -> str:
    from .hebdo import barres
    e = seo._e
    an, fini = P["annee"], _fini(P)
    L = P["lignes"]
    quand = "over the full year" if fini else f"since January 1 (as of {_date_en(P['au'])})"
    m = []
    rep = [(lib, P["reperes"][tk]) for tk, _, lib in REPERES if tk in P["reperes"]]
    if rep:
        m.append("<div class='an-k'>" + "".join(
            f"<div><span>{e(lib)}</span><b class='{'up' if r['v'] > 0 else 'down'}'>{_pc_en(r['v'])}</b></div>" for lib, r in rep) + "</div>")
    hausse = sum(1 for l in L if l["v"] > 0)
    m.append(f"<p><b>{hausse} of the {len(L)}</b> stocks, ETFs and cryptos tracked by Radar Bourse are up {quand} "
             f"({round(hausse / len(L) * 100)}%).</p>")
    fmt = lambda v: _pc_en(v)
    for code, _, lib in MARCHES:
        G = [l for l in L if l["m"] == code]
        if len(G) < 6:
            continue
        n = min(10, len(G) // 2)
        hauts, bas = G[:n], G[-n:][::-1]
        m.append(f"<h2>{e(lib)}: biggest winners and losers of {an}</h2>"
                 + barres([(e(l["nom"]), l["v"]) for l in hauts + bas[::-1]], fmt=fmt, centre=True)
                 + f"<div class='an-2'><div><h3>Top {n} gainers</h3>{_tableau(seo, hauts, False, dossier)}</div>"
                 f"<div><h3>Top {n} losers</h3>{_tableau(seo, bas, False, dossier)}</div></div>")
    m.append("<h2>What about next year?</h2><p>A ranking tells you what happened, not what will happen: last year's big winners often "
             "aren't next year's. Radar Bourse's AI only looks one month ahead, and <a href='verified-calls.html'>its results are checked in public</a>.</p>"
             "<p class='muted' style='font-size:14px'>Method: last close of the previous year vs. latest close, dividends excluded, in the trading currency. "
             "Only assets tracked by Radar Bourse are ranked. Educational project, not investment advice.</p>")
    return "".join(m)


def _image(seo, P: dict, chemin_png: str, fr: bool = True) -> bool:
    try:
        from PIL import ImageDraw
        from .visuels import fond, _police, signer, coller_logo, TEXTE, GRIS
    except Exception:
        return False
    try:
        W, H = 1200, 630
        img = fond(W, H)
        dr = ImageDraw.Draw(img)
        for x in range(W):
            k = x / W
            dr.line((x, 0, x, 5), fill=(int(115 + (53 - 115) * k), int(152 + (194 - 152) * k), int(255 + (125 - 255) * k)))
        if not coller_logo(img, 66, 46, 46):
            pass
        dr.text((124, 50), "Radar Bourse", font=_police(34, True), fill=TEXTE)
        an = P["annee"]
        titre = (f"Bourse {an} : le palmarès" if fr else f"Markets {an}: winners & losers")
        dr.text((66, 118), titre, font=_police(58, True), fill=TEXTE)
        sous = ((f"Sur toute l'année" if _fini(P) else f"Depuis le 1er janvier, au {_date_fr(P['au'])}") if fr else
                ("Full year" if _fini(P) else f"Year to date, as of {_date_en(P['au'])}"))
        dr.text((68, 192), sous, font=_police(28), fill=GRIS)
        L = [l for l in P["lignes"] if l["m"] != "crypto"]
        hauts, bas = L[:4], L[-4:][::-1]
        pc = _pc if fr else _pc_en
        f_nom, f_v = _police(30, True), _police(30, True)
        for col, (lib, G, coul) in enumerate(((("Plus fortes hausses" if fr else "Top gainers"), hauts, "#35c27d"),
                                               (("Plus fortes baisses" if fr else "Top losers"), bas, "#ff6b6b"))):
            x0 = 66 + col * 560
            dr.text((x0, 256), lib, font=_police(26), fill=GRIS)
            for i, l in enumerate(G):
                y = 300 + i * 56
                nom = l["nom"]
                while dr.textlength(nom, font=f_nom) > 360 and len(nom) > 4:
                    nom = nom[:-2].rstrip() + "…" if not nom.endswith("…") else nom[:-2].rstrip() + "…"
                dr.text((x0, y), nom, font=f_nom, fill=TEXTE)
                v = pc(l["v"])
                dr.text((x0 + 500 - dr.textlength(v, font=f_v), y), v, font=f_v, fill=coul)
        bas_txt = "Chiffres réels · gratuit · sans compte" if fr else "Real data · free · no sign-up"
        dr.rounded_rectangle((66, H - 92, 66 + dr.textlength(bas_txt, font=_police(26)) + 40, H - 42), radius=25, fill="#16264a", outline="#26406f", width=2)
        dr.text((86, H - 82), bas_txt, font=_police(26), fill=TEXTE)
        signer(dr, W, H, _police, H - 92)
        os.makedirs(os.path.dirname(chemin_png), exist_ok=True)
        img.save(chemin_png, optimize=True)
        return True
    except Exception as ex:
        print(f"Image du palmarès non dessinée : {ex}")
        return False


# ------------------------------------------------------------------ « que peut-on attendre de l'année ? »
def historiques(demo: bool) -> dict:
    """{ticker: {"t": [dates], "c": [clôtures]}} sur des décennies, téléchargé au plus une fois par semaine."""
    try:
        with open(CACHE, encoding="utf-8") as f:
            d = json.load(f)
        if time.time() - d.get("_le", 0) < 7 * 86400 and all(tk in d for tk, _, _ in HISTOS):
            return d
    except (OSError, ValueError):
        d = None
    if demo:
        return d or {}
    out = {"_le": time.time()}
    try:
        import contextlib
        import io
        import yfinance as yf
        for tk, _, _ in HISTOS:
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    df = yf.Ticker(tk).history(period="max", interval="1d", auto_adjust=False)
                s = df["Close"].dropna()
                s = s[s > 0]
                if len(s) > 500:
                    out[tk] = {"t": [x.strftime("%Y-%m-%d") for x in s.index], "c": [round(float(v), 4) for v in s.values]}
            except Exception:
                continue
    except Exception:
        return d or {}
    if len(out) > 1:
        try:
            os.makedirs(os.path.dirname(CACHE), exist_ok=True)
            with open(CACHE, "w", encoding="utf-8") as f:
                json.dump(out, f, separators=(",", ":"))
        except OSError:
            pass
        return out
    return d or {}


def annees(serie: dict, jusqua: int) -> list:
    """[(année, variation de l'année, pire baisse en cours d'année depuis le 1er janvier)] pour les années complètes < jusqua."""
    T, C = serie.get("t") or [], serie.get("c") or []
    par = {}
    for d, c in zip(T, C):
        par.setdefault(int(d[:4]), []).append(float(c))
    out = []
    ans = sorted(par)
    for i in range(1, len(ans)):
        a, prec = ans[i], ans[i - 1]
        if a >= jusqua or prec != a - 1 or len(par[a]) < 150 or len(par[prec]) < 150:
            continue
        depart = par[prec][-1]
        v = par[a][-1] / depart - 1
        creux = min(par[a]) / depart - 1
        out.append((a, v, min(0.0, creux)))
    return out


def _contenu_attendre(seo, H: dict, cible: int, payload: dict) -> tuple[str, list] | None:
    from .hebdo import barres
    e = seo._e
    blocs, faq = [], []
    resume = []
    for tk, lib, _ in HISTOS:
        s = H.get(tk)
        if not s:
            continue
        A = annees(s, datetime.now().year)   # années complètes seulement
        if len(A) < 8:
            continue
        n = len(A)
        hausse = sum(1 for _, v, _ in A if v > 0)
        moy = sorted(v for _, v, _ in A)[n // 2] if n % 2 else (sorted(v for _, v, _ in A)[n // 2 - 1] + sorted(v for _, v, _ in A)[n // 2]) / 2
        best = max(A, key=lambda x: x[1])
        worst = min(A, key=lambda x: x[1])
        creux10 = sum(1 for _, v, c in A if c <= -0.10)
        creux10_hausse = sum(1 for _, v, c in A if c <= -0.10 and v > 0)
        apres_h = [(A[i][1] > 0) for i in range(1, n) if A[i - 1][0] == A[i][0] - 1 and A[i - 1][1] > 0]
        recents = A[-10:]
        resume.append((lib, hausse, n))
        blocs.append(
            f"<h2>{e(lib)} : {A[0][0]} à {A[-1][0]}</h2>"
            f"<p>Sur ces <b>{n} années</b>, {e(ARTICLE.get(lib, lib))} a fini l'année en hausse <b>{hausse} fois</b> ({round(hausse / n * 100)} %). "
            f"Année « du milieu » (médiane) : <b>{_pc(moy)}</b>. Meilleure année : {best[0]} ({_pc(best[1])}). "
            f"Pire année : {worst[0]} ({_pc(worst[1])}).</p>"
            f"<p>En cours d'année, il a baissé d'au moins 10 % sous son niveau du 1er janvier <b>{creux10} années sur {n}</b>"
            + ((f", et {creux10_hausse} de ces années a quand même fini en hausse" if creux10_hausse == 1 else
                f", et {creux10_hausse} de ces années ont quand même fini en hausse") if creux10_hausse else "") + ".</p>"
            + (f"<p>Après une année de hausse, l'année suivante a aussi monté {sum(apres_h)} fois sur {len(apres_h)}. "
               "C'est un constat sur le passé, pas une règle.</p>" if len(apres_h) >= 5 else "")
            + "<h3>Les 10 dernières années</h3>" + barres([(str(a), v) for a, v, _ in recents], centre=True))
        art = ARTICLE.get(lib, lib)
        faq.append((f"{art[0].upper() + art[1:]} va-t-il monter en {cible} ?",
                    f"Personne ne le sait. Sur les {n} années de {A[0][0]} à {A[-1][0]}, il a fini en hausse {hausse} fois ({round(hausse / n * 100)} %), "
                    f"avec une pire année à {_pc(worst[1])} ({worst[0]}) et une meilleure à {_pc(best[1])} ({best[0]})."))
    if len(blocs) < 2:
        return None
    t = {x.get("ticker"): x for x in payload.get("titres", []) if isinstance(x, dict)}
    ia = ""
    try:
        from .hebdo import avis_ia
        cac = t.get("^FCHI")
        if cac:
            p, _sens, conf = avis_ia(cac, payload.get("modele"))
            faible = conf == "faible"
            if p is not None:
                ch = round((p if p >= .5 else 1 - p) * 100)
                ia = (f"<p>Pour le mois qui vient seulement, l'IA de Radar Bourse voit le CAC 40 plutôt "
                      f"{'en hausse' if p >= .5 else 'en baisse'} ({ch} chances sur 100{', avis faible' if faible else ''}). "
                      "Elle ne fait aucune prévision à un an : à cet horizon, personne n'a de vraie méthode. "
                      "<a href='titres/fchi.html'>Voir son avis détaillé</a>.</p>")
    except Exception:
        ia = ""
    intro = (f"<p>Personne ne connaît la Bourse de {cible} : ni les banques, ni les experts, ni l'IA. Ce qu'on peut savoir, c'est ce qui "
             "est <b>normal</b> sur une année, d'après des dizaines d'années de cours réels : combien de fois les marchés ont monté, "
             "de combien ils ont baissé en route, et les pires années. De quoi garder la tête froide quoi qu'il arrive.</p>"
             "<div class='an-k'>" + "".join(f"<div><span>{e(lib)}</span><b>{round(h / n * 100)} %</b><span>des années en hausse ({n} ans)</span></div>"
                                             for lib, h, n in resume) + "</div>")
    fin = ("<h2>Ce qu'il faut en retenir</h2><ul><li>Une année de hausse n'est jamais garantie, même pour un grand indice.</li>"
           "<li>Les baisses de 10 % en cours d'année sont fréquentes : elles font partie du jeu, même les bonnes années.</li>"
           "<li>Plus l'horizon est long, plus le passé a été favorable aux indices diversifiés ; sur un an, tout reste possible.</li>"
           "<li>Les prévisions « CAC 40 à X points fin d'année » des banques se trompent souvent : traite-les comme des opinions.</li></ul>"
           "<p>Pour aller plus loin : <a href='krach-boursier.html'>le risque de krach aujourd'hui</a>, "
           "<a href='formation/krachs-et-cycles.html'>les krachs et les cycles</a>, <a href='bourse-en-janvier.html'>la Bourse en janvier</a>.</p>"
           "<p class='muted' style='font-size:14px'>Sources : cours de clôture quotidiens (Yahoo Finance), indices hors dividendes ; "
           "l'or en dollars par once. Le passé ne prédit pas l'avenir. Projet éducatif, pas un conseil en investissement.</p>")
    corps = intro + ia + "".join(blocs) + fin + "<h2>Questions fréquentes</h2>" + "".join(f"<h3>{e(q)}</h3><p>{e(r)}</p>" for q, r in faq)
    return corps, faq


# ------------------------------------------------------------------ génération
def generer(seo, anglais, base, dossier, csp, payload) -> list:
    urls = []
    e = seo._e
    try:
        P_tous = palmares(payload)
    except Exception as ex:
        print(f"Palmarès de l'année non calculé : {ex}")
        P_tous = []
    maintenant = datetime.now()
    cible = maintenant.year + 1 if maintenant.month >= 10 else maintenant.year
    page_suivante = f"bourse-{cible}.html"
    try:
        H = historiques(bool(payload.get("demo")))
        r = _contenu_attendre(seo, H, cible, payload) if H else None
    except Exception as ex:
        print(f"Page « Bourse {cible} » non générée : {ex}")
        r = None
    if r:
        corps, faq = r
        jsonld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
        with open(os.path.join(dossier, page_suivante), "w", encoding="utf-8") as f:
            f.write(seo._page(base, f"Bourse {cible} : que peut-on attendre ? Ce que disent des dizaines d'années de chiffres | {seo.NOM}",
                              f"CAC 40, S&P 500, bitcoin, or : combien d'années en hausse, les pires baisses, ce qui est normal sur un an. "
                              f"Les vrais chiffres pour aborder {cible} sans se faire peur.",
                              page_suivante, f"<style>{CSS}</style><h1>Bourse {cible} : que peut-on attendre ?</h1>" + corps,
                              jsonld=jsonld, csp=csp, mots=f"bourse {cible}, prévision bourse {cible}, CAC 40 {cible}, bitcoin {cible}, krach {cible}"))
        urls.append((page_suivante, "weekly", "0.7"))
    else:
        page_suivante = None
    for P in P_tous:
        an = P["annee"]
        chemin = f"bourse-{an}-palmares.html"
        chemin_en = f"en/stock-market-{an}-winners-losers.html"
        try:
            contenu, faq = _contenu_fr(seo, P, page_suivante)
            img = f"partage/palmares-{an}.png"
            img_ok = _image(seo, P, os.path.join(dossier, img), True)
            img_en = f"partage/palmares-{an}-en.png"
            img_en_ok = _image(seo, P, os.path.join(dossier, img_en), False)
            fini = _fini(P)
            sous = ("Le bilan de toute l'année" if fini else f"Depuis le 1er janvier, mis à jour chaque jour (au {_date_fr(P['au'])})")
            jsonld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}
            corps = (f"<style>{CSS}</style><h1>Bourse {an} : les actions et cryptos qui ont le plus monté (et chuté)</h1>"
                     f"<p class='muted'>{e(sous)}. {P['nb']} actions, ETF et cryptos suivis par Radar Bourse, classés par variation.</p>"
                     + contenu
                     + (f"<h2>L'image à partager</h2><p><img src='{img}' alt='Bourse {an} : les plus fortes hausses et baisses' width='1200' height='630' "
                        "loading='lazy' style='width:100%;height:auto;border-radius:14px'></p>"
                        f"<p><a class='btn' href='{img}' download='bourse-{an}-palmares.png'>Télécharger l'image</a></p>" if img_ok else ""))
            with open(os.path.join(dossier, chemin), "w", encoding="utf-8") as f:
                f.write(seo._page(base, f"Bourse {an} : les actions et cryptos qui ont le plus monté et baissé | {seo.NOM}",
                                  f"Palmarès {an} : meilleures et pires actions françaises, européennes, américaines et cryptos "
                                  f"{'sur l’année' if fini else 'depuis le 1er janvier'}. CAC 40, S&P 500, bitcoin et or. Chiffres réels, mis à jour chaque jour.",
                                  chemin, corps, jsonld=jsonld, csp=csp, image=img if img_ok else "partage.png",
                                  alternates={"fr": chemin, "en": chemin_en, "x-default": chemin},
                                  mots=f"meilleures actions {an}, bourse {an}, palmarès {an}, CAC 40 {an}, bitcoin {an}, actions qui ont le plus monté en {an}"))
            urls.append((chemin, "daily" if not fini else "monthly", "0.7"))
        except Exception as ex:
            print(f"Palmarès {an} non généré : {ex}")
            continue
        try:
            corps_en = (f"<style>{CSS}</style><h1>Stock market {an}: the biggest winners and losers</h1>"
                        f"<p class='muted'>{'Full-year review' if _fini(P) else 'Year to date, updated daily (as of ' + _date_en(P['au']) + ')'}. "
                        f"{P['nb']} stocks, ETFs and cryptos tracked by Radar Bourse, ranked by performance.</p>"
                        + _contenu_en(seo, P, dossier)
                        + (f"<h2>Share this</h2><p><img src='../{img_en}' alt='Markets {an}: top gainers and losers' width='1200' height='630' loading='lazy' "
                           "style='width:100%;height:auto;border-radius:14px'></p>" if img_en_ok else ""))
            os.makedirs(os.path.join(dossier, "en"), exist_ok=True)
            html_en = anglais._page(base, f"Stock market {an}: best and worst performing stocks and cryptos | Radar Bourse",
                                    f"{an} winners and losers: best and worst French, European and US stocks, ETFs and cryptos "
                                    f"{'over the year' if _fini(P) else 'year to date'}, plus the CAC 40, S&P 500, bitcoin and gold. Real data, updated daily.",
                                    chemin_en, corps_en, csp, {"fr": chemin, "en": chemin_en, "x-default": chemin},
                                    mots=f"best stocks {an}, stock market {an}, top performing stocks {an}, best crypto {an}, worst stocks {an}")
            if img_en_ok:
                html_en = html_en.replace(f"{base}partage.png", f"{base}{img_en}") if base else html_en
            with open(os.path.join(dossier, chemin_en), "w", encoding="utf-8") as f:
                f.write(html_en)
            urls.append((chemin_en, "daily" if not _fini(P) else "monthly", "0.6"))
        except Exception as ex:
            print(f"Palmarès {an} (anglais) non généré : {ex}")
    return urls


def _liens_annee() -> list:
    """[(libellé, chemin)] des pages de l'année, pour le menu et les liens internes."""
    m = datetime.now()
    cible = m.year + 1 if m.month >= 10 else m.year
    an_palm = m.year if m.month >= 2 or m.day >= 15 else m.year - 1
    return [(f"Bourse {an_palm} : le palmarès", f"bourse-{an_palm}-palmares.html"), (f"Bourse {cible} : que peut-on attendre ?", f"bourse-{cible}.html")]
