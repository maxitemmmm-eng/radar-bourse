"""Les deux IA du radar : probabilité que le cours soit plus haut dans N séances.

Principes (tous vérifiés à chaque calcul du soir, sur des périodes que les IA n'ont jamais vues) :
- IA n°1 : gradient boosting + régression logistique (repère les combinaisons d'indicateurs) ;
- IA n°2 : forêt d'arbres aléatoires (méthode différente, qui se trompe sur d'autres cas) ;
- la probabilité publiée combine les deux ; on affiche aussi si elles sont d'accord. Un signal
  fort exige leur accord : quand elles divergent, le radar le dit au lieu de trancher ;
- « champion / challenger » : la façon de prévoir n'est remplacée que si la nouvelle fait mieux
  de façon statistiquement prouvée (bootstrap par mois, 95 %), jamais sur un coup de chance ;
- statistiques honnêtes : intervalles de confiance calculés en tirant des mois entiers au hasard
  (les jours d'un même mois se ressemblent, compter chaque ligne comme indépendante exagérerait la
  précision), score de Brier, calibration de Platt ;
- contrôles de cohérence avant chaque publication : si un contrôle critique échoue, rien n'est publié
  et l'ancienne version reste en ligne ;
- fourchettes de prix apprises (quantiles 5, 10, 50, 90 et 95 %) puis corrigées pour tenir leurs
  promesses (correction conformale), et un modèle « mieux que son marché ».
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from . import comprendre, config
from .indicators import FEATURES, TECHNIQUES_MAISON

COLS_RANG = ["ret_21j", "ret_63j", "ret_126j", "vol_20j", "force_relative_63j", "dist_plus_haut"]
# Version 19 : comme les professionnels, les règles du manuel sont aussi utilisées en CLASSEMENT entre titres
# le même jour (« fait partie des 10 % au meilleur momentum »), ce qui les rend comparables d'une époque à l'autre.
COLS_RANG_MANUEL = ["cx_momentum_12m", "cx_momentum_6m", "cx_retournement_1m", "cx_plus_haut_52s_52s",
                    "cx_faible_volatilite_60j", "cx_volatilite_propre_60j", "cx_loterie_1m", "cx_illiquidite_60j",
                    "cx_momentum_regulier_12m", "cx_beta_faible_1an"]
COLS_RANG = COLS_RANG + [c for c in COLS_RANG_MANUEL if c in FEATURES]
# Santé du marché tout entier, calculée chaque jour sur tous les titres suivis :
# part des titres en tendance haussière (« largeur », Zweig) et écart entre gagnants et perdants (« dispersion »)
TRANSVERSAL = ["marche_largeur", "marche_dispersion", "rangm_ret_126j", "rangm_mom_ajuste_126"]
# version 31 : nouveaux indicateurs testés dans les recettes candidates (adoptés seulement si prouvés)
# indicateurs identiques pour tous les titres d'un même jour (économie, calendrier) : jamais « comparés entre titres »
CONSTANTES_JOUR = {"vix", "vix_chg", "taux_chg", "dollar_chg", "fng", "courbe_taux", "petrole_chg", "cuivre_chg",
                   "spread_credit", "spread_credit_chg", "conditions_fin", "chomage_tendance", "vix_structure",
                   "marche_largeur", "marche_dispersion", "marche_tendance", "marche_vol", "est_crypto",
                   "cx_saison_hiver", "cx_effet_janvier_dec_jan", "cx_cycle_halving_cycle"}
NOUVEAUX = ["mom_ajuste_63", "mom_ajuste_126", "rangm_ret_126j", "rangm_mom_ajuste_126"]
VARIABLES = FEATURES + ["est_crypto"] + [f"rang_{c}" for c in COLS_RANG] + TRANSVERSAL
TRANCHES = [0.0, 0.40, 0.45, 0.50, 0.55, 0.60, 1.0]
NOMS_TRANCHES = ["< 40 %", "40–45 %", "45–50 %", "50–55 %", "55–60 %", "> 60 %"]
SEUIL_FORT = 0.55  # probabilité calibrée minimale pour un « signal fort »
N_BOOT = 200       # tirages du bootstrap


class ErreurControle(RuntimeError):
    """Un contrôle de cohérence critique a échoué : on ne publie pas."""


def technique_haussiere(df: pd.DataFrame) -> pd.Series:
    """Tendance technique haussière nette : au-dessus de la moyenne 200 j, moyenne 50 j > 200 j,
    MACD positif et RSI pas en surchauffe. Fonctionne sur les colonnes d'indicateurs."""
    sma50_sur_200 = (1 + df["dist_sma200"]) / (1 + df["dist_sma50"])
    return ((df["dist_sma200"] > 0) & (sma50_sur_200 > 1) & (df["macd_hist_norm"] > 0)
            & (df["rsi"] < 75)).fillna(False)


class CalibrationPlatt:
    """Régression logistique sur le logit de la probabilité brute (courbe lisse et croissante)."""

    def __init__(self):
        self.lr = LogisticRegression(C=1.0)

    @staticmethod
    def _logit(p):
        p = np.clip(np.asarray(p, dtype=float), 1e-4, 1 - 1e-4)
        return np.log(p / (1 - p)).reshape(-1, 1)

    def fit(self, p, y):
        self.lr.fit(self._logit(p), np.asarray(y))
        return self

    def predict(self, p):
        return np.clip(self.lr.predict_proba(self._logit(p))[:, 1], 0.03, 0.97)

    def vers_dict(self):
        return {"coef": float(self.lr.coef_[0][0]), "intercept": float(self.lr.intercept_[0])}

    @classmethod
    def depuis_dict(cls, d):
        if not d:
            return None
        c = cls()
        c.lr.classes_ = np.array([0.0, 1.0])
        c.lr.coef_ = np.array([[d["coef"]]])
        c.lr.intercept_ = np.array([d["intercept"]])
        c.lr.n_features_in_ = 1
        return c


PARAMS_DEFAUT = {"profondeur": 3, "apprentissage": 0.04, "iterations": 250, "feuille": 300, "l2": 2.0, "c_lin": 0.05}


class Ensemble:
    """IA n°1 : moyenne de deux modèles qui se trompent de façons différentes."""

    def __init__(self, params=None):
        P = {**PARAMS_DEFAUT, **(params or {})}
        self.gbm = HistGradientBoostingClassifier(max_depth=int(P["profondeur"]), learning_rate=float(P["apprentissage"]),
                                                  max_iter=int(P["iterations"]), min_samples_leaf=int(P["feuille"]),
                                                  l2_regularization=float(P["l2"]), random_state=0)
        self.lin = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(),
                                 LogisticRegression(C=float(P["c_lin"]), max_iter=500))

    def fit(self, X, y, poids=None):
        self.gbm.fit(X, y, sample_weight=poids)
        self.lin.fit(X, y, logisticregression__sample_weight=poids)
        return self

    def predict_proba(self, X):
        return 0.5 * self.gbm.predict_proba(X)[:, 1] + 0.5 * self.lin.predict_proba(X)[:, 1]


class Foret:
    """IA n°2 : forêt d'arbres très aléatoires. Elle découpe les données autrement que l'IA n°1,
    donc ses erreurs sont en partie différentes : leur accord a plus de valeur que chacune seule."""

    def __init__(self, params=None):
        P = params or {}
        self.m = make_pipeline(SimpleImputer(strategy="median"),
                               ExtraTreesClassifier(n_estimators=120, min_samples_leaf=int(P.get("feuille_foret", 400)), max_features=0.4,
                                                    bootstrap=True, max_samples=0.4,   # chaque arbre voit 40 % des cas : 2 à 3 fois plus rapide
                                                    n_jobs=-1, random_state=1))

    def fit(self, X, y, poids=None):
        self.m.fit(X, y, extratreesclassifier__sample_weight=poids)
        return self

    def predict_proba(self, X):
        return self.m.predict_proba(X)[:, 1]


class EnsembleRang:
    """Variante « classement » de l'IA n°1 (version 31) : au lieu d'apprendre seulement « monte / baisse »,
    elle apprend le RANG du titre parmi tous les autres le même jour (0 = le pire, 1 = le meilleur).
    C'est beaucoup plus d'information par exemple, et c'est ce que font les fonds quantitatifs.
    La note obtenue est ensuite recalée en probabilité, comme les autres."""

    def __init__(self, params=None):
        P = {**PARAMS_DEFAUT, **(params or {})}
        self.gbm = HistGradientBoostingRegressor(max_depth=int(P["profondeur"]), learning_rate=float(P["apprentissage"]),
                                                 max_iter=int(P["iterations"]), min_samples_leaf=int(P["feuille"]),
                                                 l2_regularization=float(P["l2"]), random_state=0)
        self.lin = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=1.0 / max(float(P["c_lin"]), 1e-4)))

    def fit(self, X, y, poids=None):
        self.gbm.fit(X, y, sample_weight=poids)
        self.lin.fit(X, y, ridge__sample_weight=poids)
        return self

    def predict_proba(self, X):
        return np.clip(0.5 * self.gbm.predict(X) + 0.5 * self.lin.predict(X), 0.001, 0.999)


ALGOS = {"ia1": Ensemble, "ia2": Foret, "rang": EnsembleRang}


class Comite:
    """La décision commune des deux IA : au lieu d'une simple moyenne, on apprend (sur des années jamais
    vues) quelle confiance accorder à chacune, et comment réagir quand elles se contredisent."""

    def __init__(self):
        self.lr = LogisticRegression(C=1.0)

    @staticmethod
    def _X(p1, p2):
        z = lambda p: np.log(np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4) / (1 - np.clip(np.asarray(p, float), 1e-4, 1 - 1e-4)))
        z1, z2 = z(p1), z(p2)
        return np.column_stack([z1, z2, z1 * z2])

    def fit(self, p1, p2, y):
        self.lr.fit(self._X(p1, p2), np.asarray(y))
        return self

    def predict(self, p1, p2):
        return self.lr.predict_proba(self._X(p1, p2))[:, 1]

    def poids(self):
        a, b = abs(float(self.lr.coef_[0][0])), abs(float(self.lr.coef_[0][1]))
        return (a / (a + b), b / (a + b)) if a + b > 0 else (0.5, 0.5)

    def vers_dict(self):
        return {"coef": [float(c) for c in self.lr.coef_[0]], "intercept": float(self.lr.intercept_[0]), "type": "comite"}

    @classmethod
    def depuis_dict(cls, d):
        if not d:
            return None
        c = cls()
        c.lr.classes_ = np.array([0.0, 1.0])
        c.lr.coef_ = np.array([d["coef"]])
        c.lr.intercept_ = np.array([d["intercept"]])
        c.lr.n_features_in_ = len(d["coef"])
        return c


class Climat:
    """Couche « climat du marché » (version 33) : l'IA dit presque toujours « hausse », car les marchés montent
    plus souvent qu'ils ne baissent. Cette couche apprend, à partir de l'avis de l'IA ET de l'état du marché
    (tendance de l'indice, VIX, taux, crédit, part des titres en hausse…), quand il vaut mieux dire « baisse ».
    Elle n'est adoptée que si elle fait mieux sur des années qu'elle n'a jamais vues (voir evaluer_climat)."""
    COLS = ["marche_tendance", "marche_vol", "vix", "vix_chg", "vix_structure", "courbe_taux", "taux_chg",
            "spread_credit", "spread_credit_chg", "conditions_fin", "chomage_tendance", "marche_largeur", "est_crypto"]

    def __init__(self):
        self.cols, self.med, self.moy, self.ect, self.lr = [], None, None, None, LogisticRegression(C=0.1, max_iter=500)

    def _X(self, b, df):
        X = np.column_stack([df[c].to_numpy(dtype=float) if c in df else np.full(len(df), np.nan) for c in self.cols]) \
            if self.cols else np.zeros((len(df), 0))
        X = np.where(np.isnan(X), self.med, X)
        X = (X - self.moy) / self.ect
        pb = np.clip(np.asarray(b, float), 1e-4, 1 - 1e-4)
        l = np.log(pb / (1 - pb))
        # l'avis de l'IA croisé avec « est-ce une crypto ? » : la couche peut apprendre que l'IA vaut
        # moins sur les cryptos (ton test sur 5000 cas : 49 % de justes contre 56 % pour « toujours hausse »)
        crypto = df["est_crypto"].to_numpy(dtype=float) if "est_crypto" in df else np.zeros(len(df))
        return np.column_stack([l, X, l * np.nan_to_num(crypto)])

    def fit(self, b, df, y):
        self.cols = [c for c in self.COLS if c in df and df[c].nunique(dropna=True) > 1]
        X = np.column_stack([df[c].to_numpy(dtype=float) for c in self.cols]) if self.cols else np.zeros((len(df), 0))
        self.med = np.nan_to_num(np.nanmedian(X, axis=0)) if self.cols else np.zeros(0)
        X = np.where(np.isnan(X), self.med, X)
        self.moy = X.mean(axis=0) if self.cols else np.zeros(0)
        self.ect = np.where(X.std(axis=0) > 0, X.std(axis=0), 1.0) if self.cols else np.ones(0)
        self.lr.fit(self._X(b, df), np.asarray(y))
        return self

    def predict(self, b, df):
        return self.lr.predict_proba(self._X(b, df))[:, 1]

    def vers_dict(self):
        return {"type": "climat", "cols": self.cols, "med": [float(v) for v in self.med], "moy": [float(v) for v in self.moy],
                "ect": [float(v) for v in self.ect], "coef": [float(c) for c in self.lr.coef_[0]], "intercept": float(self.lr.intercept_[0])}

    @classmethod
    def depuis_dict(cls, d):
        if not d:
            return None
        c = cls()
        c.cols, c.med, c.moy, c.ect = d["cols"], np.array(d["med"]), np.array(d["moy"]), np.array(d["ect"])
        c.lr.classes_ = np.array([0.0, 1.0])
        c.lr.coef_ = np.array([d["coef"]])
        c.lr.intercept_ = np.array([d["intercept"]])
        c.lr.n_features_in_ = len(d["coef"])
        return c


def evaluer_climat(oof, jeu, horizon):
    """Teste la couche « climat » sans tricher : année par année, elle n'apprend que sur les années d'avant
    (avec un écart d'un mois), puis on compare ses bonnes réponses à celles de l'IA seule sur les mêmes cas.
    Renvoie (bilan, prévisions hors échantillon ou None si elle n'est pas adoptée)."""
    if "ticker" not in oof:
        return {}, None
    cols = [c for c in Climat.COLS if c in jeu.columns]
    J = jeu[["ticker"] + cols].copy()
    J["_d"] = pd.to_datetime(J.index)
    O = oof[["ticker", "cible", "proba"]].copy()
    O["_d"] = pd.to_datetime(O.index)
    O["_i"] = np.arange(len(O))
    O = O.merge(J.drop_duplicates(["_d", "ticker"]), on=["_d", "ticker"], how="left").sort_values("_i")
    y, b = O["cible"].to_numpy(), O["proba"].to_numpy()
    p = np.full(len(O), np.nan)
    annees = sorted(O["_d"].dt.year.unique())
    for a in annees[1:]:
        app = (O["_d"] < pd.Timestamp(year=a, month=1, day=1) - pd.Timedelta(days=int(horizon * 1.5))).to_numpy()
        cib = (O["_d"].dt.year == a).to_numpy()
        if app.sum() < 3000 or not cib.any() or len(np.unique(y[app])) < 2:
            continue
        p[cib] = Climat().fit(b[app], O[app], y[app]).predict(b[cib], O[cib])
    ok = np.isfinite(p)
    if ok.sum() < 2000:
        return {"adopte": False, "raison": "pas assez d'années"}, None
    ref = CalibrationPlatt().fit(b, y).predict(b)   # l'IA seule, calibrée (avantage donné à l'IA seule)
    juste_ia, juste_cl = (ref >= 0.5) == (y == 1), (p >= 0.5) == (y == 1)
    d = pd.DataFrame({"gain": (juste_cl.astype(float) - juste_ia.astype(float))[ok]}, index=oof.index[ok])
    boot = bootstrap_mois(d, lambda x: np.array([x["gain"].mean()]), graine=13)
    ic = _ic(boot[:, 0]) if len(boot) else None
    bilan = {"nb": int(ok.sum()), "precision_ia": float(juste_ia[ok].mean()), "precision_climat": float(juste_cl[ok].mean()),
             "auc_ia": _auc(y[ok], ref[ok]), "auc_climat": _auc(y[ok], p[ok]),
             "baisse_ia": float((ref[ok] < 0.5).mean()), "baisse_climat": float((p[ok] < 0.5).mean()), "ic_gain": ic}
    bilan["adopte"] = bool(ic and ic[0] > 0 and bilan["precision_climat"] >= bilan["precision_ia"] + 0.005
                           and bilan["auc_climat"] >= bilan["auc_ia"] - 0.002)
    if not bilan["adopte"]:
        return bilan, None
    sortie = np.where(ok, p, ref)
    return bilan, (sortie, Climat().fit(b, O, y))


def _charger_calibs(d):
    def un(v):
        t = (v or {}).get("type")
        return Comite.depuis_dict(v) if t == "comite" else Climat.depuis_dict(v) if t == "climat" else CalibrationPlatt.depuis_dict(v)
    return {k: un(v) for k, v in (d or {}).items()}


def jours_alternes(jeu, pas=2):
    """Pour aller plus vite pendant les tests : un jour sur deux. Deux jours voisins ont un résultat à un
    mois presque identique (19 jours sur 20 en commun), donc on ne perd presque aucune information."""
    dates = np.array(sorted(jeu.index.unique()))
    if len(dates) < 1500 or pas <= 1:
        return jeu
    return jeu[jeu.index.isin(dates[::pas])]


# ----------------------------------------------------------------------------
# Statistiques robustes
# ----------------------------------------------------------------------------
def wilson(k: float, n: float, z: float = 1.96):
    """Intervalle de confiance à 95 % d'une proportion (méthode de Wilson)."""
    if n <= 0:
        return None, None
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    marge = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return float(max(0.0, centre - marge)), float(min(1.0, centre + marge))


def _groupes_mois(index) -> list:
    mois = pd.Index(pd.to_datetime(index)).to_period("M")
    codes, _ = pd.factorize(mois)
    return [np.flatnonzero(codes == c) for c in range(codes.max() + 1)]


def bootstrap_mois(df: pd.DataFrame, stat, n: int = N_BOOT, graine: int = 0) -> np.ndarray:
    """Recalcule `stat` sur des échantillons formés en tirant des MOIS entiers avec remise.
    Les journées d'un même mois étant liées, c'est la seule façon honnête d'obtenir une marge
    d'erreur réaliste (sinon on se croit bien plus précis qu'on ne l'est)."""
    groupes = _groupes_mois(df.index)
    if len(groupes) < 6:
        return np.array([])
    rng = np.random.default_rng(graine)
    out = []
    for _ in range(n):
        choix = rng.integers(0, len(groupes), len(groupes))
        idx = np.concatenate([groupes[i] for i in choix])
        try:
            v = stat(df.iloc[idx])
        except ValueError:
            continue
        if v is not None and np.all(np.isfinite(v)):
            out.append(v)
    return np.array(out)


def _ic(valeurs):
    if valeurs is None or len(valeurs) < 20:
        return None
    return [float(np.percentile(valeurs, 2.5)), float(np.percentile(valeurs, 97.5))]


def _precision(y, p):
    return float(((p > 0.5) == (y == 1)).mean())


def _auc(y, p):
    return float(roc_auc_score(y, p)) if len(set(np.asarray(y).tolist())) > 1 else float("nan")


# ----------------------------------------------------------------------------
@dataclass
class Evaluation:
    precision: float
    precision_base: float
    auc: float
    nb_tests: int
    calibration: list = field(default_factory=list)
    signaux_forts: dict = field(default_factory=dict)
    top_confiance: dict = field(default_factory=dict)
    fourchette: dict = field(default_factory=dict)
    quantiles: dict = field(default_factory=dict)      # {ticker: (bas 10 %, central, haut 90 %)} log-rendements
    configuration: str = ""
    comparaison: list = field(default_factory=list)
    par_marche: dict = field(default_factory=dict)
    periode: str = ""
    relatif: dict = field(default_factory=dict)
    proba_marche: dict = field(default_factory=dict)
    ic: dict = field(default_factory=dict)             # intervalles de confiance à 95 %
    brier: dict = field(default_factory=dict)
    ia: dict = field(default_factory=dict)             # fiabilité de chaque IA et de leur combinaison
    accord: dict = field(default_factory=dict)         # que valent les cas où les deux IA sont d'accord ?
    champion: dict = field(default_factory=dict)       # décision champion / challenger
    controles: list = field(default_factory=list)      # contrôles de cohérence de ce calcul
    date_evaluation: str = ""
    # par titre (non publiés tels quels dans l'évaluation)
    proba_ia1: dict = field(default_factory=dict)
    proba_ia2: dict = field(default_factory=dict)
    accord_titres: dict = field(default_factory=dict)
    extremes: dict = field(default_factory=dict)       # {ticker: (bas 5 %, haut 95 %)} log-rendements
    risque: dict = field(default_factory=dict)         # fiabilité de la prévision du risque (agitation)
    avis_net: dict = field(default_factory=dict)       # à partir de quel écart à 50 % un avis est fiable
    risque_titres: dict = field(default_factory=dict)  # {ticker: agitation prévue}
    explications: dict = field(default_factory=dict)   # {ticker: [les raisons de l'avis]}
    experts_titres: dict = field(default_factory=dict)  # version 88 : {ticker: {expert: probabilité de hausse}}
    experts_poids: dict = field(default_factory=dict)   # version 88 : poids donné à chaque expert par le juge

    @property
    def avantage(self) -> float:
        return self.precision - self.precision_base

    def niveau_preuve(self) -> str:
        """« prouve » : avantage confirmé à 95 % ; « possible » : chiffre positif mais pas prouvé ; « aucun »."""
        ic_av, ic_auc = (self.ic or {}).get("avantage"), (self.ic or {}).get("auc")
        if ic_auc and ic_auc[0] > 0.5 and ic_av and ic_av[0] > 0:
            return "prouve"
        if not np.isnan(self.auc) and self.auc > 0.51 and self.avantage > 0:
            return "possible"
        return "aucun"

    def verdict(self) -> str:
        n = self.niveau_preuve()
        if n == "prouve":
            return ("Avantage sur le hasard confirmé statistiquement (à 95 %) sur l'historique, mais faible : "
                    "le radar trie un peu mieux que le hasard, il ne devine pas l'avenir.")
        if n == "possible":
            return ("Léger avantage possible, mais pas prouvé : la marge d'erreur inclut le hasard. "
                    "Les probabilités sont indicatives.")
        return "Pas d'avantage mesurable sur le hasard : les probabilités sont indicatives seulement."

    def rendement_attendu(self, proba: float) -> float:
        for t in self.calibration:
            if t["min"] <= proba < t["max"] and t["nb"] >= 30:
                return t["rendement_moyen"]
        return 0.0

    def to_dict(self) -> dict:
        return {"precision": self.precision, "precision_base": self.precision_base, "auc": self.auc,
                "nb_tests": self.nb_tests, "calibration": self.calibration,
                "par_marche": self.par_marche, "periode": self.periode, "verdict": self.verdict(),
                "niveau_preuve": self.niveau_preuve(),
                "signaux_forts": self.signaux_forts, "top_confiance": self.top_confiance,
                "seuil_fort": SEUIL_FORT, "configuration": self.configuration,
                "comparaison": self.comparaison, "fourchette": self.fourchette,
                "relatif": self.relatif, "ic": self.ic, "brier": self.brier, "ia": self.ia,
                "accord": self.accord, "champion": self.champion, "controles": self.controles,
                "experts_poids": self.experts_poids,
                "date_evaluation": self.date_evaluation, "horizon": config.HORIZON_PREDICTION,
                "risque": {k: v for k, v in (self.risque or {}).items() if k != "variables"}, "avis_net": self.avis_net}


CHAMPS_CACHE = ("precision", "precision_base", "auc", "nb_tests", "calibration", "signaux_forts", "top_confiance",
                "fourchette", "configuration", "comparaison", "par_marche", "periode", "relatif", "ic", "brier",
                "ia", "accord", "champion", "date_evaluation", "risque", "avis_net")


def ajouter_transversal(df: pd.DataFrame, par_date: bool = True) -> pd.DataFrame:
    """Classements entre titres et santé du marché : par date (apprentissage) ou entre les dernières lignes."""
    grp = df.groupby(level=0) if par_date else None
    for c in COLS_RANG:
        df[f"rang_{c}"] = grp[c].rank(pct=True) if par_date else df[c].rank(pct=True)
    # rang à l'intérieur de sa famille (actions entre elles, cryptos entre elles)
    for c in ("ret_126j", "mom_ajuste_126"):
        if c in df:
            df[f"rangm_{c}"] = (df.groupby([df.index, df["est_crypto"]])[c].rank(pct=True) if par_date
                                else df.groupby("est_crypto")[c].rank(pct=True))
    haut = (df["dist_sma200"] > 0).astype(float).where(df["dist_sma200"].notna())
    if par_date:
        df["marche_largeur"] = haut.groupby(level=0).transform("mean")
        df["marche_dispersion"] = grp["ret_21j"].transform("std")
    else:
        df["marche_largeur"] = float(haut.mean())
        df["marche_dispersion"] = float(df["ret_21j"].std())
    return df


def _ajouter_rangs(jeu: pd.DataFrame) -> pd.DataFrame:
    return ajouter_transversal(jeu, par_date=True)


def _ajouter_memoire(m: pd.DataFrame, horizon: int) -> None:
    """Version 58 : « mémoire du titre » (voir comprendre.MEMOIRE). Un mois ne compte qu'une fois terminé : décalage de
    `horizon` séances, aucune information du futur."""
    futur = m["rendement_futur"]
    chute = (futur < -0.10).astype(float).where(futur.notna()).shift(horizon)
    lv = m["vol_futur"].where(np.isfinite(m["vol_futur"]))
    v = lv.shift(horizon)
    surprise = (lv - np.log(m["vol_20j"].where(m["vol_20j"] > 0))).shift(horizon)
    m["mem_chute"] = chute.expanding(min_periods=60).mean()
    m["mem_chute_r"] = chute.ewm(halflife=250, min_periods=60).mean()
    m["mem_vol"] = v.expanding(min_periods=60).mean()
    m["mem_vol_r"] = v.ewm(halflife=250, min_periods=60).mean()
    m["mem_surprise"] = surprise.ewm(halflife=120, min_periods=40).mean()


def ajouter_normale(m: pd.DataFrame) -> None:
    """Version 63 : « l'écart à sa normale » — l'agitation récente comparée à celle de l'année passée du même titre
    (médiane sur 250 séances) et des 3 derniers mois. Seulement le passé. Testé sur 257 322 cas jamais vus (2014-2026) :
    « plus ou moins agité ? » 70,25 % → 70,52 % (marge +0,07 à +0,44 point), erreur plus faible 11 années sur 13."""
    lv = np.log(m["vol_20j"].clip(lower=1e-4))
    m["vol_normale"] = lv - np.log(m["vol_20j"].rolling(250, min_periods=120).median().clip(lower=1e-4))
    m["vol_normale_60"] = lv - np.log(m["vol_20j"].rolling(60, min_periods=40).mean().clip(lower=1e-4))


def construire_jeu(donnees: dict[str, pd.DataFrame], marches: dict[str, str], horizon: int) -> pd.DataFrame:
    morceaux = []
    futurs = {t: d["Close"].shift(-horizon) / d["Close"] - 1 for t, d in donnees.items()}
    for ticker, d in donnees.items():
        m = d[FEATURES + [c for c in TECHNIQUES_MAISON if c in d.columns]].copy()   # version 88 : + techniques maison
        m["est_crypto"] = float(marches.get(ticker) == "crypto")
        futur = futurs[ticker]
        m["rendement_futur"] = futur
        m["vol_futur"] = comprendre.vol_futur(d["Close"], horizon)
        m["cible"] = np.where(futur.isna(), np.nan, (futur > 0).astype(float))
        ref = config.benchmark_de(ticker, marches.get(ticker, ""))
        if ref != ticker and ref in futurs:
            ecart = futur - futurs[ref].reindex(futur.index)
            m["cible_rel"] = np.where(ecart.isna(), np.nan, (ecart > 0).astype(float))
            m["ecart_futur"] = ecart
        else:
            m["cible_rel"] = np.nan
            m["ecart_futur"] = np.nan
        m["ticker"] = ticker
        m["marche"] = marches.get(ticker, "?")
        _ajouter_memoire(m, horizon)
        ajouter_normale(m)
        morceaux.append(m.iloc[252:])
    jeu = pd.concat(morceaux).sort_index()
    # rang du rendement futur parmi tous les titres du même jour (cible des IA « classement »)
    jeu["rang_futur"] = jeu.groupby(level=0)["rendement_futur"].rank(pct=True)
    return _ajouter_rangs(jeu)


VARIABLES_BASE = FEATURES[:21] + ["est_crypto"] + [f"rang_{c}" for c in COLS_RANG]
# jeu plus sobre proposé à l'IA n°2 (sur les vrais cours, « tous les indicateurs » faisait moins bien que la base)
VARIABLES_IA2_SOBRE = VARIABLES_BASE + [v for v in NOUVEAUX + ["vix", "vix_structure", "marche_largeur", "robots_consensus"]
                                        if v in VARIABLES]
_ECONOMIE = ["vix", "vix_chg", "taux_chg", "dollar_chg", "courbe_taux", "spread_credit", "conditions_fin", "vix_structure",
             "marche_largeur", "marche_dispersion"]
CONFIGS = [   # (nom, variables, un modèle par marché ?, réglages)
    ("Un seul modèle, tous les indicateurs", VARIABLES, False, {}),
    ("Un seul modèle, indicateurs de base", VARIABLES_BASE, False, {}),
    ("Un modèle par marché (actions / cryptos)", VARIABLES, True, {}),
    # version 27 : variantes autour de la meilleure recette réelle (indicateurs de base), adoptées seulement si prouvées
    ("Indicateurs de base + avis des mini-robots", VARIABLES_BASE + ["robots_consensus"], False, {}),
    ("Indicateurs de base + économie", VARIABLES_BASE + [v for v in _ECONOMIE if v in VARIABLES], False, {}),
    # version 31 : apprendre à classer les titres, et une IA par ambiance de marché (calme / nerveux)
    ("Classement des titres, indicateurs de base", VARIABLES_BASE, False, {"cible": "rang"}),
    ("Classement des titres, indicateurs de base + nouveaux", VARIABLES_BASE + [v for v in NOUVEAUX if v in VARIABLES], False, {"cible": "rang"}),
    ("Une IA par ambiance (calme / nerveux), indicateurs de base", VARIABLES_BASE + ["vix"], False, {"groupes": "ambiance"}),
    ("Indicateurs de base comparés entre titres du même jour", VARIABLES_BASE, False, {"rangs_jour": True}),
]
# ---------------------------------------------------------------------------------------------------------------
# Version 88 : « Prediction Engine 2.0 » — un comité de 5 experts spécialisés et un juge.
# Chaque expert ne voit qu'une famille d'informations. Le juge apprend, sur la période la plus RÉCENTE de
# l'apprentissage (jamais vue par les experts), quel poids donner à chacun : un expert qui se trompe en ce moment
# perd du poids. Le comité n'est utilisé sur le site que s'il bat le modèle en place de façon prouvée (95 %).
# Les experts « entreprise » (comptes) et « actualités » n'ont pas d'historique fiable sur les années passées :
# ils sont affichés et leurs chiffres sont enregistrés chaque soir (voir experts.py), pour être testés plus tard.
# ---------------------------------------------------------------------------------------------------------------
GROUPES_EXPERTS = {
    "technique": ["dist_sma50", "dist_sma200", "pente_sma50", "adx", "rsi", "macd_hist_norm", "bb_position", "dist_ema50_200", "stoch_k",
                  "aroon", "donchian_pos", "supertrend", "ichimoku", "roc_10", "div_rsi", "cx_croisement_moyennes_50_200", "cx_croisement_moyennes_10mois"],
    "statistique": ["ret_5j", "ret_21j", "ret_63j", "ret_126j", "vol_20j", "atr_pct", "bb_largeur", "drawdown", "dist_plus_haut", "mom_ajuste_63",
                    "mom_ajuste_126", "cx_asymetrie_60j", "cx_faible_volatilite_60j", "cx_volatilite_propre_60j", "cx_loterie_1m", "rang_ret_126j", "rang_vol_20j"],
    "sentiment": ["volume_ratio", "obv_pente", "mfi", "cmf", "dist_vwap20", "fng", "robots_consensus", "cx_choc_volume_5j", "force_relative_63j",
                  "marche_tendance", "marche_vol", "marche_largeur", "marche_dispersion", "rang_force_relative_63j"],
    "economie": ["vix", "vix_chg", "vix_structure", "taux_chg", "dollar_chg", "courbe_taux", "petrole_chg", "cuivre_chg", "spread_credit",
                 "spread_credit_chg", "conditions_fin", "chomage_tendance", "marche_tendance", "marche_vol"],
    "maison": TECHNIQUES_MAISON + ["cx_momentum_regulier_12m", "cx_cassure_6m", "cx_retournement_1m", "cx_plus_haut_52s_52s", "cx_nuit_12m"],
}
NOMS_EXPERTS = {"technique": "Analyse technique", "statistique": "Analyse statistique", "sentiment": "Sentiment du marché",
                "economie": "Économie et événements", "maison": "Techniques maison"}
CONFIG_EXPERTS = ("Comité de 5 experts et un juge (Prediction Engine 2.0)",
                  sorted({v for g in GROUPES_EXPERTS.values() for v in g} | {"est_crypto"}), False,
                  {"experts": {k: v + ["est_crypto"] for k, v in GROUPES_EXPERTS.items()}})
CONFIGS.append(CONFIG_EXPERTS)

NOM_RECETTE = "Recette de l'entraînement approfondi"


def recette_vers_config(r: dict):
    """Recette trouvée par entrainement_ia.py (enregistrée dans historique/modele.json)."""
    if r.get("membres"):
        membres = [{**m, "variables": [v for v in m.get("variables", []) if v in VARIABLES] or VARIABLES} for m in r["membres"]]
        tout = sorted({v for m in membres for v in m["variables"]})
        return (NOM_RECETTE, tout, False, {"membres": membres})
    variables = [v for v in r.get("variables", []) if v in VARIABLES] or VARIABLES
    return (NOM_RECETTE, variables, bool(r.get("par_marche")), dict(r.get("params") or {}))


def configs_disponibles() -> list:
    """Les façons de prévoir testées chaque soir, plus la recette de l'entraînement approfondi s'il y en a une."""
    out = list(CONFIGS)
    m = _lire_fichier_modele() or {}
    if m.get("recette"):
        try:
            out.append(recette_vers_config(m["recette"]))
        except Exception:
            pass
    return out


class Predicteur:
    """Une IA entraînée soit sur tout le marché, soit séparément pour les actions et les cryptos."""

    def __init__(self, variables, par_marche=False, algo="ia1", params=None):
        self.variables, self.par_marche, self.algo, self.params = variables, par_marche, algo, params or {}
        self.commun, self.groupes = None, {}

    @staticmethod
    def _utiles(df, variables):
        """Retire les colonnes vides ou constantes (ex : sentiment crypto pour les actions)."""
        return [v for v in variables if df[v].nunique(dropna=True) > 1]

    def _poids(self, df):
        """Mémoire qui s'estompe : les années récentes comptent plus que les anciennes (si la recette le demande).
        Les marchés changent ; une demi-vie de 6 ans veut dire qu'une année d'il y a 6 ans compte moitié moins."""
        dv = self.params.get("demi_vie")
        if not dv:
            return None
        dates = pd.to_datetime(df.index)
        age = (dates.max() - dates).days.to_numpy() / 365.25
        return np.power(0.5, age / float(dv))

    def _comparer_jour(self, df):
        """Option « comparer les titres entre eux » (version 32) : chaque indicateur propre au titre est remplacé
        par sa place parmi les titres du même jour (0 = le plus bas, 1 = le plus haut). L'IA ne voit plus
        « RSI = 71 » mais « RSI parmi les plus hauts du jour » : ça marche pareil en marché calme ou agité."""
        if not self.params.get("rangs_jour"):
            return df
        cols = [v for v in self.variables if v in df.columns and v not in CONSTANTES_JOUR
                and not v.startswith(("rang_", "rangm_"))]
        if not cols:
            return df
        out = df.copy()
        cle = [pd.Index(df.index).rename("_d"), df["est_crypto"].to_numpy() if "est_crypto" in df else np.zeros(len(df))]
        out[cols] = df[cols].groupby(cle).rank(pct=True).to_numpy()
        return out

    def _zone_morte(self, df):
        """Option « ignorer les petits mouvements » (version 32) : à l'entraînement seulement, on retire les cas où
        le titre a fini presque pareil que les autres. Ces cas-là sont du bruit : « monte » ou « baisse » s'y joue
        à pile ou face, et ils brouillent l'apprentissage. La part retirée est réglable (ex. 0,3 = les 30 % les plus plats)."""
        z = float(self.params.get("zone_morte") or 0)
        if not z or "rendement_futur" not in df or len(df) < 5000:
            return df
        ecart = (df["rendement_futur"] - df.groupby(level=0)["rendement_futur"].transform("median")).abs()
        place = ecart.groupby(level=0).rank(pct=True)
        garde = df[(place >= z).to_numpy() | ecart.isna().to_numpy()]
        return garde if garde["cible"].nunique() == 2 else df

    def _fit_experts(self, df):
        """Version 88 : chaque expert apprend sur les 80 % les plus anciens de la période ; le juge apprend sur les
        20 % les plus récents (avec un trou d'un mois entre les deux, pour qu'aucun résultat futur ne fuie).
        Puis, sauf pendant les tests (experts_refit=False), les experts réapprennent sur toute la période."""
        groupes = {k: [v for v in vs if v in df.columns] for k, vs in self.params["experts"].items()}
        groupes = {k: vs for k, vs in groupes.items() if len(vs) >= 2}
        prm = {k: v for k, v in self.params.items() if k not in ("experts", "experts_refit")}
        prm.setdefault("iterations", 160)
        dates = np.array(sorted(pd.Index(df.index).unique()))
        coupe = int(len(dates) * 0.8)
        self.experts, self.juge = {}, None
        if coupe > 60:
            a = df[df.index <= dates[max(coupe - 25, 1)]]
            b = df[df.index > dates[coupe]]
            if len(a) >= 3000 and len(b) >= 1000 and b["cible"].nunique() == 2:
                exp_a = {k: Predicteur(vs, False, self.algo, prm).fit(a) for k, vs in groupes.items()}
                # juge prudent : chaque expert pèse selon sa réussite récente (au-dessus du hasard), jamais en négatif.
                # (Un juge « libre » testé sur les vraies données était instable : il inversait parfois un expert.)
                yb = b["cible"].to_numpy()
                self.juge = {k: max(0.0, _auc(yb, e.predict_proba(b)) - 0.5) for k, e in exp_a.items()}
                if not sum(self.juge.values()):
                    self.juge = None
                self.experts = exp_a
        if self.params.get("experts_refit", True) or not self.experts:
            self.experts = {k: Predicteur(vs, False, self.algo, prm).fit(df) for k, vs in groupes.items()}
        self.vars_commun = sorted({v for e in self.experts.values() for v in e.vars_commun})
        return self

    @staticmethod
    def _logits(avis):
        cles = sorted(avis)
        P = np.clip(np.column_stack([avis[k] for k in cles]), 1e-4, 1 - 1e-4)
        return np.log(P / (1 - P))

    def avis_experts(self, df) -> dict:
        """Ce que dit chaque expert (probabilité de hausse), et le poids que le juge lui donne."""
        if not getattr(self, "experts", None):
            return {}
        avis = {k: e.predict_proba(df) for k, e in self.experts.items()}
        brut = self.juge or {k: 1.0 for k in avis}
        tot = sum(brut.values()) or 1.0
        return {"avis": avis, "poids": {k: brut.get(k, 0.0) / tot for k in avis}}

    def fit(self, df):
        if self.params.get("experts"):
            return self._fit_experts(df)
        membres = self.params.get("membres")
        if membres:   # comité de plusieurs recettes : on fait la moyenne de leurs avis
            self.sous = [Predicteur([v for v in m["variables"] if v in df.columns], bool(m.get("par_marche")), self.algo,
                                    dict(m.get("params") or {})).fit(df) for m in membres]
            self.vars_commun = sorted({v for p in self.sous for v in p.vars_commun})
            return self
        df = self._zone_morte(self._comparer_jour(df))
        self.vars_commun = self._utiles(df, self.variables)
        algo, col = self._algo_cible(df)
        self.commun = ALGOS[algo](self.params).fit(df[self.vars_commun], df[col], self._poids(df))
        if self.par_marche or self.params.get("groupes") == "ambiance":
            for g, sous in df.groupby(self._groupe(df)):
                if len(sous) >= 3000 and sous["cible"].nunique() == 2:
                    vs = self._utiles(sous, self.variables)
                    self.groupes[g] = (vs, ALGOS[algo](self.params).fit(sous[vs], sous[col], self._poids(sous)))
        return self

    def _algo_cible(self, df):
        """IA « classement » : on apprend le rang du rendement futur (seulement pour l'IA n°1)."""
        if self.params.get("cible") == "rang" and self.algo == "ia1" and "rang_futur" in df:
            return "rang", "rang_futur"
        return self.algo, "cible"

    def _groupe(self, df):
        """Une IA par marché (actions / cryptos), ou par ambiance (marché calme / nerveux, version 31)."""
        if self.params.get("groupes") == "ambiance":
            vix = df["vix"] if "vix" in df else pd.Series(np.nan, index=df.index)
            return np.where(vix.to_numpy() >= 22, 1.0, 0.0)
        return df["est_crypto"].to_numpy()

    def predict_proba(self, df):
        if getattr(self, "experts", None):
            avis = {k: e.predict_proba(df) for k, e in self.experts.items()}
            if self.juge:
                tot = sum(self.juge.values())
                return sum(self.juge[k] * avis[k] for k in avis) / tot
            return np.mean(list(avis.values()), axis=0)
        if getattr(self, "sous", None):
            return np.mean([p.predict_proba(df) for p in self.sous], axis=0)
        df = self._comparer_jour(df)
        p = self.commun.predict_proba(df[self.vars_commun])
        if self.groupes:
            g = self._groupe(df)
            for cle, (vs, mod) in self.groupes.items():
                masque = g == cle
                if masque.any():
                    p[masque] = mod.predict_proba(df[vs][masque])
        return p


def _plis(etiquete, horizon, n_plis):
    dates = np.array(sorted(etiquete.index.unique()))
    bornes = np.linspace(len(dates) * 0.4, len(dates), n_plis + 1).astype(int)
    for i in range(n_plis):
        debut, fin = dates[bornes[i]], dates[bornes[i + 1] - 1]
        fin_train = dates[max(bornes[i] - horizon - 2, 0)]  # purge anti-fuite du futur
        yield etiquete[etiquete.index <= fin_train], etiquete[(etiquete.index >= debut) & (etiquete.index <= fin)]


def predictions_hors_echantillon(jeu, horizon, variables, par_marche, n_plis=6, algos=("ia1",), params=None,
                                 garder_ticker=False):
    """Prévisions « walk-forward » : chaque période n'est prédite que par des IA entraînées avant elle."""
    etiquete = jeu.dropna(subset=["cible"])
    if params and params.get("experts"):
        params = {**params, "experts_refit": False}
    morceaux = []
    for train, test in _plis(etiquete, horizon, n_plis):
        if len(train) < 2000 or test.empty or train["cible"].nunique() < 2:
            continue
        t = test[["cible", "rendement_futur", "marche"] + (["ticker"] if garder_ticker else [])].copy()
        t["technique"] = technique_haussiere(test).to_numpy()
        for algo in algos:
            t[f"proba_{algo}"] = Predicteur(variables, par_marche, algo, params).fit(train).predict_proba(test)
        t["proba"] = t[f"proba_{algos[0]}"]
        morceaux.append(t)
    return pd.concat(morceaux) if morceaux else None


def _evaluation(oof):
    """Calibre les prévisions hors échantillon et calcule toutes les mesures de fiabilité,
    avec leurs marges d'erreur."""
    oof = oof.copy()
    calibreur = None
    if len(oof) >= 2000:
        calibreur = CalibrationPlatt().fit(oof["proba"], oof["cible"])
        oof["proba"] = calibreur.predict(oof["proba"])
    y, p = oof["cible"].to_numpy(), oof["proba"].to_numpy()

    calibration = []
    for (a, b), nom in zip(zip(TRANCHES[:-1], TRANCHES[1:]), NOMS_TRANCHES):
        sel = oof[(oof["proba"] >= a) & (oof["proba"] < b)]
        lo, hi = wilson(sel["cible"].sum(), len(sel)) if len(sel) else (None, None)
        calibration.append({"tranche": nom, "min": a, "max": b, "nb": int(len(sel)),
                            "taux_hausse": float(sel["cible"].mean()) if len(sel) else None,
                            "ic": [lo, hi] if lo is not None else None,
                            "rendement_moyen": float(sel["rendement_futur"].median()) if len(sel) else 0.0})
    par_marche = {}
    for m, g in oof.groupby("marche"):
        par_marche[m] = {"precision": _precision(g["cible"].to_numpy(), g["proba"].to_numpy()),
                         "base": float(max(g["cible"].mean(), 1 - g["cible"].mean())), "nb": int(len(g))}
    periode = f"{oof.index.min():%m/%Y} – {oof.index.max():%m/%Y}"

    # marges d'erreur : bootstrap par mois
    def stats(d):
        yy, pp = d["cible"].to_numpy(), d["proba"].to_numpy()
        base = max(yy.mean(), 1 - yy.mean())
        return np.array([_precision(yy, pp), _auc(yy, pp), _precision(yy, pp) - base])
    boot = bootstrap_mois(oof, stats)
    ic = {}
    if len(boot):
        ic = {"precision": _ic(boot[:, 0]), "auc": _ic(boot[:, 1]), "avantage": _ic(boot[:, 2]),
              "p_hasard": float((boot[:, 1] <= 0.5).mean()), "nb_mois": len(_groupes_mois(oof.index))}

    base_h = float(y.mean())
    brier = float(np.mean((p - y) ** 2))
    ref = base_h * (1 - base_h)
    brier_d = {"brier": brier, "reference": ref, "progres": float(1 - brier / ref) if ref else None}

    def resume(sel):
        if len(sel) < 30:
            return {"nb": int(len(sel)), "precision": None, "rendement_median": None}
        b = bootstrap_mois(sel, lambda d: np.array([d["cible"].mean()]), graine=1)
        return {"nb": int(len(sel)), "precision": float(sel["cible"].mean()),
                "ic": _ic(b[:, 0]) if len(b) else None,
                "rendement_median": float(sel["rendement_futur"].median()), "part": float(len(sel) / len(oof))}
    masque_fort = (oof["proba"] >= SEUIL_FORT) & oof["technique"]
    if "accord" in oof:
        masque_fort &= oof["accord"]
    forts = resume(oof[masque_fort])
    forts["base"] = base_h
    top = resume(oof[oof["proba"] >= oof["proba"].quantile(0.9)])
    ev = Evaluation(precision=_precision(y, p), precision_base=float(max(base_h, 1 - base_h)), auc=_auc(y, p),
                    nb_tests=len(y), calibration=calibration, par_marche=par_marche, periode=periode,
                    signaux_forts=forts, top_confiance=top, ic=ic, brier=brier_d)
    return ev, calibreur


# ----------------------------------------------------------------------------
# Fourchettes de prix : quantiles appris puis corrigés (méthode conformale)
# ----------------------------------------------------------------------------
NIVEAUX = (0.05, 0.1, 0.5, 0.9, 0.95)
CIBLE_COUVERTURE = 0.80
CIBLE_EXTREME = 0.90


def _modeles_quantiles(train, variables):
    vs = Predicteur._utiles(train, variables)
    y = np.log1p(train["rendement_futur"].clip(lower=-0.95))
    mods = {q: HistGradientBoostingRegressor(loss="quantile", quantile=q, max_depth=3, learning_rate=0.05,
                                             max_iter=200, min_samples_leaf=300, random_state=0).fit(train[vs], y)
            for q in NIVEAUX}
    return vs, mods


def _predire_quantiles(vs, mods, df):
    Q = np.column_stack([mods[q].predict(df[vs]) for q in NIVEAUX])
    Q.sort(axis=1)  # garantit bas ≤ central ≤ haut
    return Q        # colonnes : q05, q10, q50, q90, q95


def _ajustement_conformal(bas, haut, y, cible):
    """Élargissement minimal pour atteindre la couverture visée (méthode CQR)."""
    e = np.maximum(bas - y, y - haut)
    niveau = min(1.0, cible * (1 + 1 / len(e)))
    return float(np.quantile(e, niveau))


def fiabilite_fourchettes(jeu, horizon, variables, n_plis=6):
    """Mesure honnête : correction apprise sur la première moitié des périodes de test, couverture
    mesurée sur la seconde moitié, jamais vue par la correction."""
    etiquete = jeu.dropna(subset=["cible"])
    morceaux = []
    for train, test in _plis(etiquete, horizon, n_plis):
        if len(train) < 2000 or test.empty:
            continue
        vs, mods = _modeles_quantiles(train, variables)
        Q = _predire_quantiles(vs, mods, test)
        morceaux.append(pd.DataFrame(Q, columns=["q05", "q10", "q50", "q90", "q95"], index=test.index)
                        .assign(y=np.log1p(test["rendement_futur"].clip(lower=-0.95)).to_numpy(),
                                nerv=nervosite_marche(test),   # version 132
                                crypto=(test["est_crypto"].fillna(0).to_numpy() > 0.5) if "est_crypto" in test else False))
    if not morceaux:
        return {}
    oof = pd.concat(morceaux).sort_index()
    y = oof["y"].to_numpy()
    moitie = len(oof) // 2
    out = {"cible": CIBLE_COUVERTURE, "cible_extreme": CIBLE_EXTREME, "nb": int(len(oof))}
    for nom, (b, h, cible) in {"": ("q10", "q90", CIBLE_COUVERTURE), "_extreme": ("q05", "q95", CIBLE_EXTREME)}.items():
        B, Hh = oof[b].to_numpy(), oof[h].to_numpy()
        adj_1 = _ajustement_conformal(B[:moitie], Hh[:moitie], y[:moitie], cible)
        dedans = (y[moitie:] >= B[moitie:] - adj_1) & (y[moitie:] <= Hh[moitie:] + adj_1)
        partie = oof.iloc[moitie:].assign(dedans=dedans.astype(float))
        boot = bootstrap_mois(partie, lambda d: np.array([d["dedans"].mean()]), graine=2)
        out[f"couverture_brute{nom}"] = float(((y >= B) & (y <= Hh)).mean())
        out[f"couverture{nom}"] = float(dedans.mean())
        out[f"ic{nom}"] = _ic(boot[:, 0]) if len(boot) else None
        out[f"ajustement{nom}"] = _ajustement_conformal(B, Hh, y, cible)
    out["largeur_mediane"] = float(np.median(np.expm1(oof["q90"]) - np.expm1(oof["q10"])))
    try:   # version 132 : candidate « fourchettes selon la nervosité du marché »
        idx = oof.index.get_level_values(0) if isinstance(oof.index, pd.MultiIndex) else oof.index
        out["regime"] = regime_fourchettes(oof["q10"].to_numpy(), oof["q90"].to_numpy(), y, oof["nerv"].to_numpy(dtype=float),
                                           oof["crypto"].to_numpy(dtype=bool), pd.DatetimeIndex(idx).year.to_numpy())
    except Exception as e:
        out["regime"] = {"adopte": False, "raison": f"test impossible ({str(e)[:80]})"}
    try:   # version 134 : candidate « fourchettes v2 » (par marché, bas et haut réglés à part)
        out["v2"] = fourchettes_v2(oof["q10"].to_numpy(), oof["q90"].to_numpy(), y, oof["nerv"].to_numpy(dtype=float),
                                   oof["crypto"].to_numpy(dtype=bool), pd.DatetimeIndex(idx).year.to_numpy())
    except Exception as e:
        out["v2"] = {"adopte": False, "raison": f"test impossible ({str(e)[:80]})"}
    return out



# ----------------------------------------------------------------------------
# Version 132 : fourchettes selon la nervosité du marché (piste n° 2 du grand bilan)
# En octobre 2026, une baisse générale des cryptos a cassé toutes les fourchettes en même temps : quand tout un
# marché s'agite, les erreurs ne sont plus indépendantes. Idée : un élargissement appris séparément pour les jours
# « nerveux » (agitation médiane du marché du titre, ce jour-là, au-dessus de son 70e centile) et les autres.
# Adoptée SEULEMENT si, sur la moitié jamais vue, les fourchettes tiennent mieux leurs 80 % jours calmes ET jours
# nerveux comptés à part, sans recul au total, ET qu'aucune année ne fait moins bien (règle : aucune année ne recule).
# ----------------------------------------------------------------------------
REGIME_CENTILE = 0.70


def nervosite_marche(df) -> np.ndarray:
    """Agitation médiane (vol_20j) du marché du titre (cryptos d'un côté, le reste de l'autre), ce jour-là."""
    if "vol_20j" not in df or len(df) == 0:
        return np.full(len(df), np.nan)
    groupe = (df["est_crypto"].fillna(0).to_numpy() > 0.5) if "est_crypto" in df else np.zeros(len(df), bool)
    cle = pd.DataFrame({"d": np.asarray(df.index.get_level_values(0) if isinstance(df.index, pd.MultiIndex) else df.index),
                        "g": groupe, "v": pd.to_numeric(df["vol_20j"], errors="coerce").to_numpy()})
    return cle.groupby(["d", "g"])["v"].transform("median").to_numpy()


def regime_fourchettes(B, H, y, nerv, crypto, annees, cible=CIBLE_COUVERTURE) -> dict:
    """Compare, sur la seconde moitié (jamais vue), l'élargissement unique actuel et l'élargissement par régime.
    Les tableaux sont dans l'ordre du temps. Renvoie le bilan et, si adopté, les réglages finaux."""
    n = len(y)
    ok = np.isfinite(nerv)
    if n < 4000 or ok.mean() < 0.9:
        return {"adopte": False, "raison": "pas assez de données"}
    m = n // 2
    seuils = {}
    for g in (False, True):
        sel = (crypto[:m] == g) & ok[:m]
        seuils[g] = float(np.quantile(nerv[:m][sel], REGIME_CENTILE)) if sel.sum() > 200 else np.inf
    nerveux = np.array([ok[i] and nerv[i] > seuils[bool(crypto[i])] for i in range(n)])
    a_unique = _ajustement_conformal(B[:m], H[:m], y[:m], cible)
    a_reg = {}
    for k in (False, True):
        sel = nerveux[:m] == k
        a_reg[k] = _ajustement_conformal(B[:m][sel], H[:m][sel], y[:m][sel], cible) if sel.sum() > 300 else a_unique
    adj_new = np.where(nerveux[m:], a_reg[True], a_reg[False])
    dedans_old = (y[m:] >= B[m:] - a_unique) & (y[m:] <= H[m:] + a_unique)
    dedans_new = (y[m:] >= B[m:] - adj_new) & (y[m:] <= H[m:] + adj_new)
    an, nv = np.asarray(annees)[m:], nerveux[m:]

    def ecart(dedans, sel):
        """Écart moyen à 80 %, jours calmes et jours nerveux comptés à part : une fourchette doit tenir sa promesse
        AUSSI quand le marché s'agite, pas seulement en moyenne."""
        e = [abs(float(dedans[sel & (nv == k)].mean()) - cible) for k in (False, True) if (sel & (nv == k)).sum() >= 100]
        return float(np.mean(e)) if e else None

    tout = np.ones(len(an), bool)
    par_annee, recul = [], False
    for a in sorted(set(an.tolist())):
        s = an == a
        eo, en = ecart(dedans_old, s), ecart(dedans_new, s)
        if eo is None or en is None:
            continue
        par_annee.append({"annee": int(a), "ecart_actuel": eo, "ecart_nouveau": en, "n": int(s.sum())})
        if en > eo + 0.005:   # tolérance d'un demi-point (bruit d'échantillon)
            recul = True
    e_old, e_new = ecart(dedans_old, tout), ecart(dedans_new, tout)
    co, cn = float(dedans_old.mean()), float(dedans_new.mean())
    # fourchettes plus larges seulement quand il le faut : largeur moyenne comparée aussi
    l_old = float(np.mean(H[m:] - B[m:] + 2 * a_unique))
    l_new = float(np.mean(H[m:] - B[m:] + 2 * adj_new))
    nerv_dedans = float(dedans_new[nerveux[m:]].mean()) if nerveux[m:].any() else None
    nerv_avant = float(dedans_old[nerveux[m:]].mean()) if nerveux[m:].any() else None
    adopte = bool(par_annee) and not recul and e_old is not None and e_new is not None and e_new < e_old - 0.01 \
        and abs(cn - cible) <= abs(co - cible) + 0.01
    out = {"adopte": adopte, "couverture_actuelle": co, "couverture_nouvelle": cn, "par_annee": par_annee,
           "ecart_actuel": e_old, "ecart_nouveau": e_new,
           "jours_nerveux_actuelle": nerv_avant, "jours_nerveux_nouvelle": nerv_dedans,
           "largeur_actuelle": l_old, "largeur_nouvelle": l_new, "part_nerveux": float(nerveux.mean()),
           "raison": ("plus juste au total et aucune année ne recule" if adopte else
                      ("une année au moins recule" if recul else "pas plus juste que la méthode actuelle (jours calmes et nerveux)"))}
    if adopte:   # réglages finaux appris sur toutes les données (comme l'élargissement actuel)
        seuils_f = {}
        for g in (False, True):
            sel = (crypto == g) & ok
            seuils_f[g] = float(np.quantile(nerv[sel], REGIME_CENTILE)) if sel.sum() > 200 else None
        nerv_f = np.array([ok[i] and seuils_f[bool(crypto[i])] is not None and nerv[i] > seuils_f[bool(crypto[i])] for i in range(n)])
        out["seuil_actions"], out["seuil_cryptos"] = seuils_f[False], seuils_f[True]
        out["ajust_nerveux"] = _ajustement_conformal(B[nerv_f], H[nerv_f], y[nerv_f], cible) if nerv_f.sum() > 300 else None
        out["ajust_calme"] = _ajustement_conformal(B[~nerv_f], H[~nerv_f], y[~nerv_f], cible) if (~nerv_f).sum() > 300 else None
        if out["ajust_nerveux"] is None or out["ajust_calme"] is None:
            out["adopte"], out["raison"] = False, "pas assez de jours nerveux pour un réglage final"
    return out


def ajustements_regime(F: dict, actuel) -> np.ndarray | None:
    """Pour la prédiction du jour : l'élargissement de chaque titre selon la nervosité de son marché (si adoptée)."""
    R = (F or {}).get("regime") or {}
    if not R.get("adopte"):
        return None
    nerv = nervosite_marche(actuel)
    crypto = (actuel["est_crypto"].fillna(0).to_numpy() > 0.5) if "est_crypto" in actuel else np.zeros(len(actuel), bool)
    out = np.empty(len(actuel))
    for i in range(len(actuel)):
        seuil = R.get("seuil_cryptos") if crypto[i] else R.get("seuil_actions")
        nerveux = seuil is not None and np.isfinite(nerv[i]) and nerv[i] > seuil
        out[i] = max(0.0, float(R["ajust_nerveux"] if nerveux else R["ajust_calme"]))
    return out

# ----------------------------------------------------------------------------
# Version 134 : fourchettes « v2 » (par marché, et bas / haut corrigés séparément)
# Constat sur les VRAIES prévisions (20 octobre → 14 novembre 2026, ~3 300 vérifiées) : fourchettes tenues 79 % du
# temps pour les actions (promis 80 %) mais 56 % pour les cryptos, et quand ça rate le prix finit presque toujours
# EN DESSOUS (30 % des cas sous la fourchette, 2 % au-dessus). Deux défauts de la correction actuelle :
#   1. un seul élargissement pour tout le monde : les actions « paient » pour les cryptos et inversement ;
#   2. le même élargissement en bas et en haut, alors que les ratés ne sont pas symétriques.
# Candidate : un élargissement par case (marché crypto ou non × jour calme ou nerveux), le bas et le haut réglés à
# part (chacun vise 10 % de ratés). Adoptée SEULEMENT si, sur la moitié jamais vue : plus juste dans les 4 cases,
# pas de recul au total, aucune année qui recule, et ni les actions ni les cryptos ne s'éloignent de 80 %.
# ----------------------------------------------------------------------------
def _ajust_cote(e, cible_cote):
    """Élargissement d'un seul côté (e = dépassement de ce côté) pour que ce côté rate au plus 1 - cible_cote."""
    if len(e) == 0:
        return 0.0
    niveau = min(1.0, cible_cote * (1 + 1 / len(e)))
    return float(np.quantile(e, niveau))


def _cases(crypto, nerveux):
    return crypto.astype(int) * 2 + nerveux.astype(int)   # 0 actions calmes, 1 actions nerveuses, 2 cryptos calmes, 3 cryptos nerveuses


def _reglages_cases(B, H, y, cases, asym, cible, mini=300):
    """Réglages (bas, haut) pour chaque case ; repli sur le réglage commun quand une case a trop peu de cas."""
    cote = 1 - (1 - cible) / 2
    if asym:
        commun = (_ajust_cote(B - y, cote), _ajust_cote(y - H, cote))
    else:
        a = _ajustement_conformal(B, H, y, cible)
        commun = (a, a)
    out = {}
    for c in range(4):
        s = cases == c
        if s.sum() < mini:
            out[c] = commun
        elif asym:
            out[c] = (_ajust_cote(B[s] - y[s], cote), _ajust_cote(y[s] - H[s], cote))
        else:
            a = _ajustement_conformal(B[s], H[s], y[s], cible)
            out[c] = (a, a)
    return out


def _dedans(B, H, y, cases, R):
    lo = np.array([R[int(c)][0] for c in cases])
    hi = np.array([R[int(c)][1] for c in cases])
    return (y >= B - lo) & (y <= H + hi), lo, hi


def fourchettes_v2(B, H, y, nerv, crypto, annees, cible=CIBLE_COUVERTURE) -> dict:
    n = len(y)
    ok = np.isfinite(nerv)
    if n < 4000 or ok.mean() < 0.9:
        return {"adopte": False, "raison": "pas assez de données"}
    m = n // 2
    seuils = {}
    for g in (False, True):
        sel = (crypto[:m] == g) & ok[:m]
        seuils[g] = float(np.quantile(nerv[:m][sel], REGIME_CENTILE)) if sel.sum() > 200 else np.inf
    nerveux = np.array([ok[i] and nerv[i] > seuils[bool(crypto[i])] for i in range(n)])
    cases = _cases(crypto, nerveux)

    def ecart(dedans, sel):
        e = [abs(float(dedans[sel & (cs == c)].mean()) - cible) for c in range(4) if (sel & (cs == c)).sum() >= 100]
        return float(np.mean(e)) if e else None

    # 1) choisir la variante (symétrique ou bas/haut séparés) SANS toucher à la moitié de test :
    #    apprise sur le 1er quart, comparée sur le 2e quart
    q = m // 2
    cs = cases[q:m]
    tout_q = np.ones(m - q, bool)
    scores = {}
    for asym in (False, True):
        R = _reglages_cases(B[:q], H[:q], y[:q], cases[:q], asym, cible)
        d, _, _ = _dedans(B[q:m], H[q:m], y[q:m], cases[q:m], R)
        scores[asym] = ecart(d, tout_q)
    asym = bool(scores[True] is not None and scores[False] is not None and scores[True] < scores[False])
    # 2) verdict sur la seconde moitié, jamais vue
    a_unique = _ajustement_conformal(B[:m], H[:m], y[:m], cible)
    R = _reglages_cases(B[:m], H[:m], y[:m], cases[:m], asym, cible)
    cs = cases[m:]
    dedans_old = (y[m:] >= B[m:] - a_unique) & (y[m:] <= H[m:] + a_unique)
    dedans_new, lo, hi = _dedans(B[m:], H[m:], y[m:], cs, R)
    an = np.asarray(annees)[m:]
    par_annee, recul = [], False
    for a in sorted(set(an.tolist())):
        s = an == a
        eo, en = ecart(dedans_old, s), ecart(dedans_new, s)
        if eo is None or en is None:
            continue
        par_annee.append({"annee": int(a), "ecart_actuel": eo, "ecart_nouveau": en, "n": int(s.sum())})
        if en > eo + 0.005:
            recul = True
    tout = np.ones(n - m, bool)
    e_old, e_new = ecart(dedans_old, tout), ecart(dedans_new, tout)
    co, cn = float(dedans_old.mean()), float(dedans_new.mean())
    cr = crypto[m:]
    par_marche, marche_recule = {}, False
    for nom, s in (("actions", ~cr), ("cryptos", cr)):
        if s.sum() < 100:
            continue
        o, nn = float(dedans_old[s].mean()), float(dedans_new[s].mean())
        par_marche[nom] = {"actuelle": o, "nouvelle": nn, "n": int(s.sum()),
                           "sous_actuelle": float((y[m:][s] < B[m:][s] - a_unique).mean()),
                           "sous_nouvelle": float((y[m:][s] < B[m:][s] - lo[s]).mean())}
        if abs(nn - cible) > abs(o - cible) + 0.005:
            marche_recule = True
    adopte = bool(par_annee) and not recul and not marche_recule and e_old is not None and e_new is not None \
        and e_new < e_old - 0.01 and abs(cn - cible) <= abs(co - cible) + 0.01
    out = {"adopte": adopte, "asymetrique": asym, "couverture_actuelle": co, "couverture_nouvelle": cn,
           "ecart_actuel": e_old, "ecart_nouveau": e_new, "par_annee": par_annee, "par_marche": par_marche,
           "largeur_actuelle": float(np.mean(H[m:] - B[m:] + 2 * a_unique)),
           "largeur_nouvelle": float(np.mean(H[m:] - B[m:] + lo + hi)),
           "raison": ("plus juste dans chaque marché et aucune année ne recule" if adopte else
                      "une année au moins recule" if recul else
                      "les actions ou les cryptos s'éloigneraient de 80 %" if marche_recule else
                      "pas plus juste que la méthode actuelle")}
    if adopte:   # réglages finaux appris sur toutes les données
        seuils_f = {}
        for g in (False, True):
            sel = (crypto == g) & ok
            seuils_f[g] = float(np.quantile(nerv[sel], REGIME_CENTILE)) if sel.sum() > 200 else None
        nerv_f = np.array([ok[i] and seuils_f[bool(crypto[i])] is not None and nerv[i] > seuils_f[bool(crypto[i])] for i in range(n)])
        Rf = _reglages_cases(B, H, y, _cases(crypto, nerv_f), asym, cible)
        out["seuil_actions"], out["seuil_cryptos"] = seuils_f[False], seuils_f[True]
        out["reglages"] = {str(c): [float(v[0]), float(v[1])] for c, v in Rf.items()}
    return out


def ajustements_v2(F: dict, actuel):
    """Pour la prédiction du jour : (élargissement du bas, du haut) de chaque titre, si la candidate v2 a gagné."""
    V = (F or {}).get("v2") or {}
    if not V.get("adopte") or not V.get("reglages"):
        return None
    nerv = nervosite_marche(actuel)
    crypto = (actuel["est_crypto"].fillna(0).to_numpy() > 0.5) if "est_crypto" in actuel else np.zeros(len(actuel), bool)
    lo, hi = np.empty(len(actuel)), np.empty(len(actuel))
    for i in range(len(actuel)):
        seuil = V.get("seuil_cryptos") if crypto[i] else V.get("seuil_actions")
        nerveux = seuil is not None and np.isfinite(nerv[i]) and nerv[i] > seuil
        r = V["reglages"][str(int(crypto[i]) * 2 + int(nerveux))]
        lo[i], hi[i] = max(0.0, float(r[0])), max(0.0, float(r[1]))
    return lo, hi

# ----------------------------------------------------------------------------
# Modèle « fera mieux que son marché ? »
# ----------------------------------------------------------------------------
def _jeu_relatif(jeu, classement=False):
    rel = jeu.dropna(subset=["cible_rel"]).copy()
    rel["cible"] = rel["cible_rel"]
    if classement and "ecart_futur" in rel:   # rang de l'écart avec son marché, parmi les titres du jour
        rel["rang_futur"] = rel.groupby(level=0)["ecart_futur"].rank(pct=True)
    return rel


PARAMS_RELATIF = {"classique": None, "classement": {"cible": "rang"}, "compare": {"rangs_jour": True},
                  "classement_compare": {"cible": "rang", "rangs_jour": True}}


def evaluer_relatif(jeu, horizon, variables, par_marche):
    rel = _jeu_relatif(jeu)
    if len(rel) < 5000:
        return {}, None
    oof = predictions_hors_echantillon(rel, horizon, variables, par_marche)
    if oof is None or oof["cible"].nunique() < 2 or len(oof) < 2000:
        return {}, None
    # version 31 : candidate « classement » (apprend le rang de l'écart au marché), gardée seulement si elle fait mieux
    methode = "classique"
    # version 33 : « comparé » = chaque indicateur vu comme une place parmi les titres du jour, idéal pour une question
    # relative (« mieux que les autres ? ») ; gardée seulement si elle fait mieux, comme les autres
    for nom_m in ("classement", "compare", "classement_compare"):
        try:
            classement = nom_m.startswith("classement")
            oof_c = predictions_hors_echantillon(_jeu_relatif(jeu, classement), horizon, variables, par_marche,
                                                 params=PARAMS_RELATIF[nom_m])
            if (oof_c is not None and len(oof_c) == len(oof)
                    and _auc(oof_c["cible"].to_numpy(), oof_c["proba"].to_numpy()) > _auc(oof["cible"].to_numpy(), oof["proba"].to_numpy()) + 0.002):
                oof, methode = oof_c, nom_m
        except Exception:
            pass
    calib = CalibrationPlatt().fit(oof["proba"], oof["cible"])
    oof["proba"] = calib.predict(oof["proba"])
    p, y = oof["proba"].to_numpy(), oof["cible"].to_numpy()
    boot = bootstrap_mois(oof, lambda d: np.array([_auc(d["cible"].to_numpy(), d["proba"].to_numpy()),
                                                   _precision(d["cible"].to_numpy(), d["proba"].to_numpy())]), graine=3)
    confiants = p >= 0.55
    try:
        from . import comprendre as _c
        net = _c.seuil_avis_net(pd.DataFrame({"cible": y, "proba": p}, index=oof.index))
    except Exception:
        net = {}
    return {"methode": methode, "avis_net": net, "auc": _auc(y, p), "precision": _precision(y, p),
            "precision_base": float(max(y.mean(), 1 - y.mean())), "nb": int(len(y)),
            "ic_auc": _ic(boot[:, 0]) if len(boot) else None, "ic_precision": _ic(boot[:, 1]) if len(boot) else None,
            "precision_confiants": float(y[confiants].mean()) if confiants.sum() >= 30 else None,
            "nb_confiants": int(confiants.sum())}, calib


# ----------------------------------------------------------------------------
# Sélection (le soir) et mémoire du modèle
# ----------------------------------------------------------------------------
FICHIER_MODELE = os.path.join(config.DOSSIER_HISTORIQUE, "modele.json")


def _lire_fichier_modele():
    try:
        with open(FICHIER_MODELE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _charger_selection():
    """Résultat de la dernière sélection (faite le soir), réutilisé pendant la journée."""
    m = _lire_fichier_modele()
    try:
        age_h = (datetime.now() - datetime.fromisoformat(m["date"])).total_seconds() / 3600
        if age_h > 48 or m.get("horizon") != config.HORIZON_PREDICTION or m.get("version", 1) < 2:
            return None
        if m["configuration"] not in {c[0] for c in configs_disponibles()}:
            return None
        return m
    except Exception:
        return None


def _sauver_selection(evaluation, calibs, mode, recette=None, entrainements=None):
    os.makedirs(config.DOSSIER_HISTORIQUE, exist_ok=True)
    m = {"version": 2, "recette": recette, "entrainements": entrainements or [], "date": datetime.now().isoformat(timespec="seconds"), "horizon": config.HORIZON_PREDICTION,
         "configuration": evaluation.configuration, "mode": mode, "evaluation": evaluation.to_dict(),
         "platt": {k: (c.vers_dict() if c is not None else None) for k, c in calibs.items()}}
    with open(FICHIER_MODELE, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=1, default=lambda v: None)


def _decision_champion(resultats, champion_nom):
    """Garde le modèle en place sauf si un autre fait mieux de façon prouvée (95 %)."""
    meilleur = resultats[0]
    if not champion_nom or champion_nom not in {r[1] for r in resultats} or champion_nom == meilleur[1]:
        return meilleur, {"actuel": meilleur[1], "change": False,
                          "raison": "Premier choix ou même modèle qu'avant." if not champion_nom else "Le modèle en place reste le meilleur."}
    champ = next(r for r in resultats if r[1] == champion_nom)
    a, b = meilleur[4], champ[4]
    if len(a) != len(b) or not np.array_equal(a.index.values, b.index.values):
        return champ, {"actuel": champ[1], "change": False, "raison": "Comparaison impossible : modèle en place conservé."}
    duo = pd.DataFrame({"cible": a["cible"].to_numpy(), "pa": a["proba"].to_numpy(), "pb": b["proba"].to_numpy()}, index=a.index)
    boot = bootstrap_mois(duo, lambda d: np.array([_auc(d["cible"].to_numpy(), d["pa"].to_numpy())
                                                   - _auc(d["cible"].to_numpy(), d["pb"].to_numpy())]), graine=4)
    ic = _ic(boot[:, 0]) if len(boot) else None
    if ic and ic[0] > 0:
        return meilleur, {"actuel": meilleur[1], "ancien": champ[1], "change": True, "ic_gain_auc": ic,
                          "raison": "Le nouveau modèle fait mieux de façon prouvée (95 %) : il remplace l'ancien."}
    return champ, {"actuel": champ[1], "challenger": meilleur[1], "change": False, "ic_gain_auc": ic,
                   "raison": "Un autre modèle a eu un meilleur score, mais l'écart peut venir du hasard : le modèle en place est gardé."}


def entrainer_et_predire(donnees, marches, horizon: int = config.HORIZON_PREDICTION,
                         supplementaires: dict | None = None, selection: bool | None = None):
    """Renvoie ({ticker: probabilité de hausse}, Evaluation). Le soir : sélection complète, tests et
    mémoire ; dans la journée : réutilise la sélection du soir et refait les contrôles."""
    supplementaires = supplementaires or {}
    tous = {**supplementaires, **donnees}
    jeu = construire_jeu(tous, marches, horizon)
    if selection is None:
        selection = os.environ.get("RADAR_SELECTION") == "1"
    cache = None if selection else _charger_selection()

    if cache is not None:
        _, variables, par_marche, params = {c[0]: c for c in configs_disponibles()}[cache["configuration"]]
        ev = cache["evaluation"]
        evaluation = Evaluation(**{k: ev[k] for k in CHAMPS_CACHE if k in ev})
        calibs = _charger_calibs(cache.get("platt"))
        mode = cache.get("mode", "commun")
    else:
        resultats = []
        jeu_eval = jours_alternes(jeu)   # tests plus rapides ; le modèle final apprend sur tous les jours
        for nom, variables, par_marche, params in configs_disponibles():
            oof = predictions_hors_echantillon(jeu_eval, horizon, variables, par_marche, params=params, garder_ticker=True)
            if oof is None or oof["cible"].nunique() < 2:
                continue
            resultats.append((_auc(oof["cible"].to_numpy(), oof["proba"].to_numpy()), nom, variables, par_marche, oof, params))
        if not resultats:
            return {}, Evaluation(np.nan, np.nan, np.nan, 0)
        resultats.sort(key=lambda r: r[0], reverse=True)
        ancien = _lire_fichier_modele() or {}
        choix, champion = _decision_champion(resultats, ancien.get("configuration"))
        _, nom, variables, par_marche, oof, params = choix

        # IA n°2 sur les mêmes périodes de test, puis combinaison des deux
        # L'IA n°2 connaît TOUTES les techniques (tous les indicateurs, l'économie et tout le manuel de Bourse),
        # quelle que soit la sélection de l'IA n°1 : deux points de vue différents qui se complètent.
        oof2 = predictions_hors_echantillon(jeu_eval, horizon, VARIABLES, par_marche, algos=("ia2",))
        # version 31 : l'IA n°2 essaie aussi un jeu d'indicateurs plus sobre ; on garde le meilleur des deux
        vars_ia2 = "toutes"
        try:
            oof2b = predictions_hors_echantillon(jeu_eval, horizon, VARIABLES_IA2_SOBRE, par_marche, algos=("ia2",))
            if (oof2 is not None and oof2b is not None and len(oof2b) == len(oof2)
                    and _auc(oof2b["cible"].to_numpy(), oof2b["proba"].to_numpy()) > _auc(oof2["cible"].to_numpy(), oof2["proba"].to_numpy()) + 0.002):
                oof2, vars_ia2 = oof2b, "sobre"
        except Exception:
            pass
        calibs = {"ia1": None, "ia2": None, "final": None, "relatif": None, "comite": None}
        mode = "ia1"
        ia = {}
        if oof2 is not None and len(oof2) == len(oof) and np.array_equal(oof2.index.values, oof.index.values):
            oof = oof.copy()
            oof["proba_ia2"] = oof2["proba_ia2"].to_numpy()
            y = oof["cible"].to_numpy()
            calibs["ia1"] = CalibrationPlatt().fit(oof["proba_ia1"], y)
            calibs["ia2"] = CalibrationPlatt().fit(oof["proba_ia2"], y)
            c1, c2 = calibs["ia1"].predict(oof["proba_ia1"]), calibs["ia2"].predict(oof["proba_ia2"])
            comb = 0.5 * (oof["proba_ia1"] + oof["proba_ia2"])
            for cle, pp in (("ia1", c1), ("ia2", c2), ("commun", comb)):
                ia[cle] = {"auc": _auc(y, pp), "precision": _precision(y, CalibrationPlatt().fit(pp, y).predict(pp))}
            # la moyenne n'est retenue que si elle ne fait pas moins bien que l'IA n°1 seule
            if ia["commun"]["auc"] >= ia["ia1"]["auc"] - 0.002:
                mode = "commun"
                oof["proba"] = comb
            # Décision commune apprise : entraînée sur la 1re moitié des années, jugée sur la 2de (jamais vue)
            dates_o = np.array(sorted(oof.index.unique()))
            m_ = oof.index < dates_o[len(dates_o) // 2]
            if m_.sum() > 2000 and (~m_).sum() > 2000:
                essai = Comite().fit(c1[m_], c2[m_], y[m_])
                a_comite = _auc(y[~m_], essai.predict(c1[~m_], c2[~m_]))
                a_ref = _auc(y[~m_], np.asarray(oof["proba"])[~m_])
                ia["comite"] = {"auc_test": a_comite, "auc_reference_test": a_ref}
                if a_comite >= a_ref:
                    calibs["comite"] = Comite().fit(c1, c2, y)
                    mode = "comite"
                    oof["proba"] = calibs["comite"].predict(c1, c2)
                    ia["comite"]["poids"] = calibs["comite"].poids()
            oof["accord"] = (c1 > 0.5) == (c2 > 0.5)
        # version 33 : couche « climat du marché », adoptée seulement si elle fait mieux sur des années jamais vues
        climat_bilan = {}
        try:
            climat_bilan, adopte = evaluer_climat(oof, jeu_eval, horizon)
            if adopte is not None:
                oof = oof.copy()
                oof["proba"], calibs["climat"] = adopte
        except Exception as e:
            climat_bilan = {"adopte": False, "raison": str(e)[:120]}
        evaluation, calibs["final"] = _evaluation(oof)
        evaluation.configuration = nom
        evaluation.comparaison = [{"nom": n, "auc": a} for a, n, *_ in resultats]
        evaluation.champion = champion
        evaluation.ia = {**ia, "mode": mode, "variables_ia2": vars_ia2, "climat": climat_bilan}
        if "accord" in oof:
            pf = calibs["final"].predict(oof["proba"]) if calibs["final"] else oof["proba"]
            y = oof["cible"].to_numpy()
            acc = oof["accord"].to_numpy()
            juste = ((pf > 0.5) == (y == 1)).astype(float)
            d = pd.DataFrame({"juste": juste, "accord": acc.astype(float)}, index=oof.index)
            boot = bootstrap_mois(d, lambda x: np.array([x.loc[x["accord"] == 1, "juste"].mean(),
                                                         x.loc[x["accord"] == 0, "juste"].mean()]), graine=5)
            evaluation.accord = {"part": float(acc.mean()), "precision_accord": float(juste[acc].mean()) if acc.any() else None,
                                 "precision_desaccord": float(juste[~acc].mean()) if (~acc).any() else None,
                                 "ic_accord": _ic(boot[:, 0]) if len(boot) else None,
                                 "ic_desaccord": _ic(boot[:, 1]) if len(boot) else None}
        try:
            evaluation.fourchette = fiabilite_fourchettes(jeu_eval, horizon, variables)
        except Exception:
            evaluation.fourchette = {}
        try:
            evaluation.relatif, calibs["relatif"] = evaluer_relatif(jeu_eval, horizon, variables, par_marche)
        except Exception:
            evaluation.relatif, calibs["relatif"] = {}, None
        # savoir dire « je ne sais pas » : marge à partir de laquelle un avis a vraiment été fiable
        try:
            pc = calibs["final"].predict(oof["proba"]) if calibs.get("final") is not None else oof["proba"].to_numpy()
            evaluation.avis_net = comprendre.seuil_avis_net(pd.DataFrame({"cible": oof["cible"].to_numpy(), "proba": pc},
                                                                         index=oof.index))
            d_niv = pd.DataFrame({"cible": oof["cible"].to_numpy(), "proba": pc}, index=oof.index)
            if "accord" in oof:
                d_niv["accord"] = oof["accord"].to_numpy()
            evaluation.avis_net["niveaux"] = comprendre.niveaux_confiance(d_niv, evaluation.avis_net.get("marge"))
            d_niv["marche"] = oof["marche"].to_numpy()
            evaluation.avis_net["marches_sans_avis"] = comprendre.marches_sans_avis(d_niv, evaluation.avis_net.get("marge"))
            evaluation.avis_net["prudence"] = comprendre.prudence_par_marche(d_niv)
            # version 36 : les « baisse » de l'IA ont-ils vraiment été justes ? (ton test : 45,8 % seulement)
            evaluation.avis_net["baisse"] = comprendre.fiabilite_baisse(d_niv, evaluation.avis_net.get("marge"))
            # jeu « Remonte le temps » : moments du passé jamais vus par l'IA, tirés au hasard
            # (renouvelé une fois par semaine seulement, pour ne pas alourdir l'historique GitHub)
            f_jeu = os.path.join(config.DOSSIER_HISTORIQUE, "jeu_temps.json")
            try:
                with open(f_jeu, encoding="utf-8") as f:
                    date_jeu = json.load(f).get("date", "")
            except (OSError, ValueError, AttributeError):
                date_jeu = ""
            if date_jeu < (datetime.now() - pd.Timedelta(days=7)).isoformat():
                items = comprendre.echantillon_jeu(oof, pc, donnees, horizon, n=200, avant=90)
                if items:
                    os.makedirs(config.DOSSIER_HISTORIQUE, exist_ok=True)
                    with open(f_jeu, "w", encoding="utf-8") as f:
                        json.dump({"date": datetime.now().isoformat(timespec="minutes"), "items": items}, f,
                                  ensure_ascii=False, separators=(",", ":"))
        except Exception:
            evaluation.avis_net = {}
        # prévoir le risque (l'agitation du mois prochain), jugé face à la méthode naïve
        try:
            evaluation.risque = comprendre.evaluer_risque(jeu_eval, horizon, VARIABLES_BASE)
        except Exception:
            evaluation.risque = {}
        try:   # version 33 : le risque de forte chute (plus de 10 % en un mois)
            evaluation.risque["chute"] = comprendre.evaluer_chute(jeu_eval, horizon, VARIABLES_BASE)
        except Exception as e:
            evaluation.risque["chute"] = {"prouve": False, "raison": str(e)[:120]}
        evaluation.date_evaluation = datetime.now().isoformat(timespec="minutes")
        _sauver_selection(evaluation, calibs, mode, ancien.get("recette"), ancien.get("entrainements"))

    probas = _predire(jeu, tous, donnees, marches, variables, par_marche, calibs, mode, evaluation, params)
    evaluation.controles = controler(probas, evaluation, marches, nouvelle_methode=cache is None)
    return probas, evaluation


DOSSIER_MODELES = ".cache_modeles"
_POUR_ETENDU: dict | None = None


def predire_autres(lignes: list) -> dict:
    """Version 67.5 : l'avis des IA du site pour des titres qu'elles ne suivent pas (fiches simples).
    lignes : une ligne d'indicateurs par titre (dernier jour). Les classements entre titres sont calculés comme si
    chaque titre faisait partie des titres du site, sans changer l'avis donné à ces derniers. La « mémoire » du titre
    (son passé de prévisions) n'existe pas pour eux : elle est laissée vide, comme pour un titre nouveau."""
    P = _POUR_ETENDU
    if not P or not lignes:
        return {}
    actuel = P["actuel"]
    X = pd.concat(lignes).reset_index(drop=True)
    X["est_crypto"] = 0.0
    for c in COLS_RANG:
        if c in actuel.columns and c in X.columns:
            ref = np.sort(actuel[c].dropna().to_numpy(dtype=float))
            v = X[c].to_numpy(dtype=float)
            X[f"rang_{c}"] = np.where(np.isfinite(v), (np.searchsorted(ref, v, "right") + 1) / (len(ref) + 1), np.nan) if len(ref) else np.nan
    for c in ("ret_126j", "mom_ajuste_126"):
        if c in actuel.columns and c in X.columns:
            ref = np.sort(actuel.loc[actuel["est_crypto"] == 0, c].dropna().to_numpy(dtype=float))
            v = X[c].to_numpy(dtype=float)
            X[f"rangm_{c}"] = np.where(np.isfinite(v), (np.searchsorted(ref, v, "right") + 1) / (len(ref) + 1), np.nan) if len(ref) else np.nan
    for c in ("marche_largeur", "marche_dispersion"):
        if c in actuel.columns:
            X[c] = float(actuel[c].iloc[0])
    for c in actuel.columns:
        if c not in X.columns:
            X[c] = np.nan
    X = X[list(actuel.columns)]
    final, _q1, _q2 = P["decision"](X)
    out = {}
    for t, p in zip(X["ticker"], final):
        if np.isfinite(p):
            out[t] = {"proba": float(p)}
    if P.get("risque"):
        try:
            modele, vs = P["risque"]
            lp = modele.predict(X[vs])
            for t, l in zip(X["ticker"], lp):
                if t in out and np.isfinite(l):
                    out[t]["vol"] = float(np.exp(l))
        except Exception:
            pass
    return out


def _signature_risque():
    try:
        from . import autoreglage
        return autoreglage.signature()
    except Exception:
        return ""


def _cle_modeles(variables, par_marche, params, mode, calibs, evaluation):
    """Les IA ne sont réentraînées qu'une fois par jour (ou quand la méthode change) : dans la journée,
    les mises à jour horaires réutilisent les IA du matin avec les cours de l'heure. Gain : plusieurs minutes."""
    import hashlib
    sig = json.dumps([sorted(variables), bool(par_marche), params or {}, mode, sorted(k for k, v in calibs.items() if v is not None),
                      getattr(evaluation, "date_evaluation", ""), datetime.now().strftime("%Y-%m-%d"),
                      bool((evaluation.risque or {}).get("prouve")), sorted(VARIABLES), _signature_risque()], sort_keys=True, default=str)
    return hashlib.sha256(sig.encode()).hexdigest()[:20]


def _lire_modeles(cle):
    import pickle
    try:
        with open(os.path.join(DOSSIER_MODELES, "modeles.pkl"), "rb") as f:
            m = pickle.load(f)
        return m if m.get("cle") == cle else None
    except Exception:
        return None


def _sauver_modeles(m):
    import pickle
    try:
        os.makedirs(DOSSIER_MODELES, exist_ok=True)
        with open(os.path.join(DOSSIER_MODELES, "modeles.pkl"), "wb") as f:
            pickle.dump(m, f, protocol=pickle.HIGHEST_PROTOCOL)
    except Exception:
        pass


def _predire(jeu, tous, donnees, marches, variables, par_marche, calibs, mode, evaluation, params=None):
    etiquete = jeu.dropna(subset=["cible"])
    cle = _cle_modeles(variables, par_marche, params, mode, calibs, evaluation)
    cache = _lire_modeles(cle)
    if cache:
        ia1, ia2, vs_q, mods_q, modele_rel = cache["ia1"], cache["ia2"], cache["vs_q"], cache["mods_q"], cache["rel"]
    else:
        ia1 = Predicteur(variables, par_marche, "ia1", params).fit(etiquete)
        v2 = VARIABLES_IA2_SOBRE if (evaluation.ia or {}).get("variables_ia2") == "sobre" else VARIABLES
        ia2 = Predicteur(v2, par_marche, "ia2").fit(etiquete) if calibs.get("ia2") is not None else None
        try:
            vs_q, mods_q = _modeles_quantiles(etiquete, variables)
        except Exception:
            vs_q, mods_q = None, None
        modele_rel = None
        if calibs.get("relatif") is not None:
            try:
                meth = (evaluation.relatif or {}).get("methode") or "classique"
                modele_rel = Predicteur(variables, par_marche, params=PARAMS_RELATIF.get(meth)).fit(
                    _jeu_relatif(jeu, meth.startswith("classement")))
            except Exception:
                modele_rel = None

    # dernière ligne de chaque titre, classements recalculés entre ces dernières lignes
    dernieres = []
    for ticker, d in tous.items():
        ligne = d[FEATURES + [c for c in TECHNIQUES_MAISON if c in d.columns]].iloc[[-1]].copy()
        ligne["est_crypto"] = float(marches.get(ticker) == "crypto")
        ligne["ticker"] = ticker
        try:    # version 63 : écart à sa normale, au dernier jour
            n = d[["vol_20j"]].iloc[-260:].copy()
            ajouter_normale(n)
            ligne["vol_normale"], ligne["vol_normale_60"] = float(n["vol_normale"].iloc[-1]), float(n["vol_normale_60"].iloc[-1])
        except Exception:
            ligne["vol_normale"], ligne["vol_normale_60"] = np.nan, np.nan
        dernieres.append(ligne)
    actuel = pd.concat(dernieres).reset_index(drop=True)
    for c in comprendre.MEMOIRE:   # version 58 : la mémoire de chaque titre, à jour au dernier mois terminé
        if c in jeu.columns:
            actuel[c] = actuel["ticker"].map(jeu.groupby("ticker")[c].last())
    ajouter_transversal(actuel, par_date=False)
    garde = actuel["ticker"].isin(list(donnees)).to_numpy()
    tks = actuel["ticker"].to_numpy()

    def decision(df):
        """L'avis final des deux IA, du calcul brut à la probabilité calibrée."""
        q1 = ia1.predict_proba(df)
        q2 = ia2.predict_proba(df) if ia2 is not None else None
        if mode == "comite" and q2 is not None and calibs.get("comite") is not None:
            b = calibs["comite"].predict(calibs["ia1"].predict(q1), calibs["ia2"].predict(q2))
        else:
            b = 0.5 * (q1 + q2) if (mode == "commun" and q2 is not None) else q1
        if calibs.get("climat") is not None:   # couche « climat du marché » (si elle a fait ses preuves)
            b = calibs["climat"].predict(b, df)
        return (calibs["final"].predict(b) if calibs.get("final") is not None else b), q1, q2

    final, p1, p2 = decision(actuel)
    mod_exp = (cache or {}).get("experts_info")
    try:   # version 88 : ce que dit chacun des 5 experts (affiché sur les fiches ; ne vote que si le comité a fait ses preuves)
        if getattr(ia1, "experts", None):
            info = ia1.avis_experts(actuel)
        else:
            if mod_exp is None:
                mod_exp = Predicteur(CONFIG_EXPERTS[1], False, "ia1", dict(CONFIG_EXPERTS[3])).fit(etiquete)
            info = mod_exp.avis_experts(actuel)
        # chaque expert est recentré sur son avis médian du jour : on montre s'il est plus optimiste ou plus pessimiste
        # pour CE titre que pour les autres (ses chiffres bruts penchent tous un peu vers la hausse, comme le marché sur la durée)
        med = {k: float(np.median(np.asarray(v)[garde])) for k, v in info["avis"].items()}
        evaluation.experts_titres = {t: {k: float(0.5 + v[i] - med[k]) for k, v in info["avis"].items()} for i, (t, g) in enumerate(zip(tks, garde)) if g}
        evaluation.experts_poids = {k: float(v) for k, v in info["poids"].items()}
    except Exception:
        evaluation.experts_titres, evaluation.experts_poids = {}, {}
    try:   # les raisons de chaque avis
        refs = cache["refs"] if cache and cache.get("refs") else comprendre.references(etiquete, actuel.columns)
        evaluation.explications = comprendre.expliquer(lambda df: decision(df)[0], actuel, refs, garde)
    except Exception:
        evaluation.explications = {}
    try:   # l'agitation prévue pour le mois prochain (IA seulement si elle bat la méthode naïve de façon prouvée)
        evaluation.risque_titres, mod_risque = comprendre.predire_risque(
            jeu, actuel, donnees, config.HORIZON_PREDICTION, VARIABLES_BASE,
            utiliser_ia=bool((evaluation.risque or {}).get("prouve")), mod=(cache or {}).get("risque"))
    except Exception:
        evaluation.risque_titres, mod_risque = {}, None
    try:   # version 63 : avis sûrs (écart net entre l'agitation prévue et l'agitation récente)
        av = (evaluation.risque or {}).get("avis_surs") or {}
        seuil, seuil_t = av.get("seuil"), (av.get("tres") or {}).get("seuil")
        if seuil and np.isfinite(seuil):
            for r in evaluation.risque_titres.values():
                if r.get("recent"):
                    r["sur"] = bool(abs(np.log(r["recent"])) >= seuil)
                    if seuil_t and np.isfinite(seuil_t):
                        r["tres_sur"] = bool(abs(np.log(r["recent"])) >= seuil_t)
                        if (av.get("tres") or {}).get("accord"):   # version 66 : accord avec la règle « retour vers sa normale »
                            nm = r.get("normale")
                            r["tres_sur"] = bool(r["tres_sur"] and nm is not None and (nm < 0) == (r["recent"] > 1))
    except Exception:
        pass
    try:   # version 48 : l'agitation sur une semaine (modèle simple, testé sur les vrais cours)
        for t, mv in comprendre.agitation_semaine(donnees).items():
            if t in evaluation.risque_titres:
                evaluation.risque_titres[t]["semaine"] = mv
    except Exception:
        pass
    mod_chute = (cache or {}).get("chute")
    try:   # risque de forte chute, seulement s'il a fait ses preuves sur des années jamais vues
        if ((evaluation.risque or {}).get("chute") or {}).get("prouve"):
            chutes, mod_chute = comprendre.predire_chute(jeu, actuel, VARIABLES_BASE, mod=mod_chute)
            for t, pv in chutes.items():
                if t in evaluation.risque_titres:
                    evaluation.risque_titres[t]["chute"] = pv
    except Exception:
        mod_chute = None
    global _POUR_ETENDU   # version 67.5 : de quoi donner l'avis de la même IA aux 2 000+ actions des fiches simples
    _POUR_ETENDU = {"decision": decision, "actuel": actuel,
                    "risque": mod_risque if bool((evaluation.risque or {}).get("prouve")) else None}
    if not cache:
        _sauver_modeles({"cle": cle, "ia1": ia1, "ia2": ia2, "vs_q": vs_q, "mods_q": mods_q, "rel": modele_rel,
                         "risque": mod_risque, "refs": locals().get("refs"), "chute": mod_chute, "experts_info": mod_exp})
    if p2 is not None:
        c1, c2 = calibs["ia1"].predict(p1), calibs["ia2"].predict(p2)
        evaluation.proba_ia1 = {t: float(v) for t, v, g in zip(tks, c1, garde) if g}
        evaluation.proba_ia2 = {t: float(v) for t, v, g in zip(tks, c2, garde) if g}
        evaluation.accord_titres = {t: bool((a > 0.5) == (b > 0.5)) for t, a, b, g in zip(tks, c1, c2, garde) if g}
    F = evaluation.fourchette or {}
    if mods_q is not None:
        Q = _predire_quantiles(vs_q, mods_q, actuel)
        a, ax = max(0.0, float(F.get("ajustement") or 0.0)), max(0.0, float(F.get("ajustement_extreme") or 0.0))
        try:   # version 132 : élargissement selon la nervosité du marché, seulement si la candidate a gagné
            A = ajustements_regime(F, actuel)
        except Exception:
            A = None
        try:   # version 134 : fourchettes v2 (prioritaires si adoptées)
            A2 = ajustements_v2(F, actuel)
        except Exception:
            A2 = None
        for i, (t, q, g) in enumerate(zip(tks, Q, garde)):
            if g:
                if A2 is not None:
                    alo, ahi = float(A2[0][i]), float(A2[1][i])
                else:
                    alo = ahi = float(A[i]) if A is not None else a
                evaluation.quantiles[t] = (float(q[1] - alo), float(q[2]), float(q[3] + ahi))
                evaluation.extremes[t] = (float(min(q[0] - ax, q[1] - alo)), float(max(q[4] + ax, q[3] + ahi)))
    if modele_rel is not None:
        pr = calibs["relatif"].predict(modele_rel.predict_proba(actuel))
        evaluation.proba_marche = {t: float(v) for t, v, g in zip(tks, pr, garde)
                                   if g and config.benchmark_de(t, marches.get(t, "")) != t}
    return {t: float(v) for t, v, g in zip(tks, final, garde) if g}


# ----------------------------------------------------------------------------
# Contrôles de cohérence avant publication (« l'IA teste ses compétences à chaque fois »)
# ----------------------------------------------------------------------------
def _dernieres_publiees():
    try:
        h = pd.read_csv(os.path.join(config.DOSSIER_HISTORIQUE, "predictions.csv"), usecols=["date", "ticker", "proba"])
        h = h.dropna(subset=["proba"])
        h["date"] = pd.to_datetime(h["date"])
        recentes = h[h["date"] >= h["date"].max() - pd.Timedelta(days=5)]
        return recentes.sort_values("date").groupby("ticker")["proba"].last().to_dict()
    except Exception:
        return {}


def controler(probas: dict, evaluation: Evaluation, marches: dict, nouvelle_methode: bool = False) -> list:
    """Vérifie le calcul avant de publier. Un contrôle critique en échec lève ErreurControle :
    le site n'est pas republié et l'ancienne version reste en ligne."""
    res = []

    def ajoute(nom, ok, detail, critique=False):
        res.append({"nom": nom, "ok": bool(ok), "detail": detail, "critique": critique})

    p = np.array(list(probas.values()), dtype=float)
    ajoute("Probabilités valides", len(p) > 0 and np.all(np.isfinite(p)) and np.all((p >= 0) & (p <= 1)),
           f"{len(p)} probabilités calculées, toutes entre 0 et 100 %", critique=True)
    ajoute("Avis variés selon les titres", len(p) > 3 and float(np.std(p)) > 0.004,
           f"écart-type {np.std(p) * 100:.1f} points (une IA qui dit la même chose partout est en panne)" if len(p) else "aucune", critique=True)
    q = list(evaluation.quantiles.values())
    ordre = all(b <= m <= h and (h - b) < np.log(20) for b, m, h in q)
    ajoute("Fourchettes cohérentes", ordre, f"{len(q)} fourchettes : bas ≤ central ≤ haut, largeur plausible", critique=bool(q))
    precedentes = _dernieres_publiees()
    communs = [t for t in probas if t in precedentes]
    if len(communs) >= 5:
        sauts = np.abs(np.array([probas[t] - precedentes[t] for t in communs]))
        med = float(np.median(sauts))
        ajoute("Pas de changement brutal inexpliqué", med < 0.12,
               f"changement médian {med * 100:.1f} points depuis les dernières prévisions ({len(communs)} titres)"
               + (" ; normal après un nouveau test complet du soir" if nouvelle_methode and med >= 0.12 else ""),
               # bloquant seulement en journée : le soir, un nouveau test complet peut légitimement tout recaler
               critique=med >= 0.2 and not nouvelle_methode)
    else:
        ajoute("Pas de changement brutal inexpliqué", True, "pas encore assez d'historique pour comparer")
    auc = evaluation.auc
    ajoute("Meilleure que le hasard sur l'historique", auc == auc and auc > 0.5,
           f"AUC {auc:.3f} (0,5 = hasard)".replace(".", ",", 1) if auc == auc else "non évaluée")
    if evaluation.accord_titres:
        part = float(np.mean(list(evaluation.accord_titres.values())))
        ajoute("Les deux IA souvent d'accord", part >= 0.5, f"d'accord sur {part * 100:.0f} % des titres aujourd'hui")
    critiques = [r for r in res if r["critique"] and not r["ok"]]
    if critiques:
        raise ErreurControle("; ".join(f"{r['nom']} : {r['detail']}" for r in critiques))
    return res
