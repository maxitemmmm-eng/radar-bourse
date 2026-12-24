"""Arène de l'IA (version 180) : l'IA du site contre des IA concurrentes, sur les mêmes années jamais vues.

Double-clic sur arene_ia.bat. Utilise les cours déjà téléchargés par l'entraînement (.cache_entrainement) :
rien n'est envoyé sur le site, rien n'est modifié. À la fin, un rapport ARENE_IA.md dit qui gagne.
Règle (la même que le site) : une concurrente n'est « meilleure » que si son avance est prouvée
(marge d'erreur à 95 % au-dessus de zéro) ET présente sur les deux moitiés de la période testée.
"""
import glob, os, sys, time
ICI = os.path.dirname(os.path.abspath(__file__)); os.chdir(ICI); sys.path.insert(0, ICI)
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
from bourse_bot import config, indicators, model

SRC = os.path.join(ICI, ".cache_entrainement")
H = config.HORIZON_PREDICTION
MACRO = {"vix": "_VIX", "taux": "_TNX", "dollar": "DX-Y.NYB", "or": "GC_F", "petrole": "CL_F", "cuivre": "HG_F",
         "taux_court": "_IRX", "vix3m": "_VIX3M"}
BENCH = {"^FCHI": "_FCHI", "^STOXX50E": "_STOXX50E", "SPY": "SPY", "BTC-USD": "BTC-USD", "VEU": "VEU"}


def lire(nom):
    d = pd.read_csv(os.path.join(SRC, nom + ".csv"), index_col=0, parse_dates=True)
    return d[~d.index.duplicated()].sort_index().dropna(subset=["Close"])


def preparer():
    fich = {os.path.basename(p)[:-4] for p in glob.glob(SRC + "/*.csv")}
    if len(fich) < 50:
        raise SystemExit("Pas assez de cours en mémoire : lance d'abord entrainement_ia.bat une fois.")
    ctx = {k: lire(v)["Close"] for k, v in MACRO.items() if v in fich}
    benchs = {k: lire(v) for k, v in BENCH.items() if v in fich}
    mde = {t: m for m, u in config.UNIVERS.items() for t in u}
    marche = lambda t: mde.get(t) or ("crypto" if t.endswith("-USD") else "fr" if t.endswith(".PA") else "eu" if "." in t else "us")
    calc, fut = {}, {}
    for nom in sorted(fich - set(MACRO.values()) - {"_FCHI", "_STOXX50E"}):
        b = lire(nom)
        if len(b) < 400:
            continue
        m = marche(nom); tm = "crypto" if nom.endswith("-USD") else m
        try:
            calc[nom] = indicators.calculer(b, benchs.get(config.BENCHMARK.get(tm, "SPY")), ctx)
        except Exception:
            continue
        c = b["Close"]; fut[nom] = pd.DataFrame({"r10": c.shift(-10) / c - 1, "r40": c.shift(-40) / c - 1})
    marches = {t: ("crypto" if t.endswith("-USD") else marche(t)) for t in calc}
    jeu = model.construire_jeu(calc, marches, H)
    cols = list(dict.fromkeys(model.VARIABLES_BASE + ["cible", "rendement_futur", "marche", "ticker"]))
    jeu = jeu[cols].dropna(subset=["cible"])
    for c in jeu.columns:
        if jeu[c].dtype == np.float64:
            jeu[c] = jeu[c].astype(np.float32)
    F = pd.concat([f.assign(ticker=t) for t, f in fut.items()]).rename_axis("Date").reset_index()
    k = jeu.reset_index()[[jeu.reset_index().columns[0], "ticker"]]; k.columns = ["Date", "ticker"]
    m = k.merge(F, on=["Date", "ticker"], how="left")
    jeu["r10"], jeu["r40"] = m["r10"].to_numpy(np.float32), m["r40"].to_numpy(np.float32)
    print(f"{len(calc)} titres, {len(jeu):,} journées d'apprentissage".replace(",", " "), flush=True)
    return jeu


VB = model.VARIABLES_BASE
def ia_site(tr, te):
    return model.Predicteur(VB, False, "ia1", {}).fit(tr).predict_proba(te)

def multi_horizon(tr, te):
    """La même IA apprise sur 10, 20 et 40 jours, puis la moyenne (meilleure concurrente du 24/12/2026)."""
    ps = [ia_site(tr, te)]
    for col, purge in (("r10", 0), ("r40", 40 - H + 2)):
        d = tr.dropna(subset=[col]).copy(); d["cible"] = (d[col] > 0).astype(np.float32)
        if purge:
            d = d[d.index <= np.array(sorted(d.index.unique()))[-purge]]
        ps.append(model.Predicteur(VB, False, "ia1", {}).fit(d).predict_proba(te))
    return np.mean(ps, axis=0)

def quatre_graines(tr, te):
    mois = tr.index.to_period("M"); um = np.array(sorted(mois.unique())); ps = []
    for s in range(4):
        garde = np.random.default_rng(s).choice(um, int(len(um) * .75), replace=False)
        ps.append(ia_site(tr[np.isin(mois, garde)], te))
    return np.mean(ps, axis=0)

CANDIDATES = {"IA du site": ia_site, "Multi-horizon": multi_horizon, "4 graines": quatre_graines}


def main():
    t0 = time.time(); jeu = preparer(); res = {k: [] for k in CANDIDATES}
    for i, (tr, te) in enumerate(model._plis(jeu, H, 6)):
        for k, f in CANDIDATES.items():
            res[k].append(pd.Series(f(tr, te), index=te.index)); print(f"période {i+1}/6 · {k} ✔", flush=True)
        res.setdefault("_y", []).append(te["cible"])
    ys = pd.concat(res.pop("_y")); y = ys.to_numpy(); idx = ys.index
    P = {k: pd.concat(v).to_numpy() for k, v in res.items()}
    mois = idx.to_period("M").astype(str).to_numpy(); G = [g for g in (np.where(mois == m)[0] for m in np.unique(mois)) if len(np.unique(y[g])) == 2]
    auc_m = lambda p: np.array([roc_auc_score(y[g], p[g]) for g in G]); base = auc_m(P["IA du site"])
    L = ["# Arène de l'IA", "", f"Le {pd.Timestamp.now():%d/%m/%Y} · {len(y):,} prévisions jamais vues · {len(G)} mois · toujours « hausse » = {y.mean():.1%}".replace(",", " "), "",
         "| IA | Bonnes directions | AUC | Écart avec le site (95 %) | Verdict |", "|---|---|---|---|---|"]
    for k, p in P.items():
        d = auc_m(p) - base; se = d.std(ddof=1) / np.sqrt(len(d)) if k != "IA du site" else 0; h = len(d) // 2
        ok = k != "IA du site" and d.mean() - 1.96 * se > 0 and d[:h].mean() > 0 and d[h:].mean() > 0
        v = "référence" if k == "IA du site" else ("**meilleure, prouvé**" if ok else "pas mieux (pas prouvé)")
        L.append(f"| {k} | {((p > .5) == (y > .5)).mean():.1%} | {roc_auc_score(y, p):.4f} | {d.mean():+.4f} [{d.mean()-1.96*se:+.4f} ; {d.mean()+1.96*se:+.4f}] | {v} |")
    L += ["", f"Durée : {(time.time()-t0)/60:.0f} min. Rien n'a été changé sur le site."]
    open("ARENE_IA.md", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
