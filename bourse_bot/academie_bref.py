"""Version 162 : « En bref » en tête de certains chapitres de l'Académie.

Pourquoi : dans Bing, la leçon « Lire un DIC » est la page du site que Copilot cite le plus, et des recherches précises
arrivent sur l'Académie (« frais entrée fond dic », « actions défensives définition exemples », « imposition des gains
en bourse »). Une réponse courte et exacte, visible dès l'ouverture de la leçon (et en données structurées FAQ), aide
les moteurs et les IA à citer la bonne page, et aide le visiteur pressé.

Chaque réponse reprend uniquement ce que le chapitre lui-même enseigne (mêmes chiffres, mêmes sources).
"""
from html import escape as _e

# id du chapitre -> (titre pour Google, [(question, réponse en texte simple)])
BREF = {
    "lire-un-dic": (
        "Lire un DIC : risque de 1 à 7, frais d'entrée et frais courants d'un fonds",
        [("Qu'est-ce que le DIC d'un fonds ?",
          "Le document d'informations clés (DIC, ou KID en anglais) est une fiche gratuite et obligatoire de quelques pages. "
          "Il résume le risque, les scénarios de performance, les coûts et la durée de placement conseillée d'un fonds, d'un ETF ou d'un produit d'assurance."),
         ("Où trouver les frais d'entrée dans un DIC ?",
          "Dans la section « Que va me coûter cet investissement ? ». Elle détaille les coûts ponctuels (frais d'entrée et de sortie) "
          "et les coûts récurrents prélevés chaque année (frais courants). Un frais d'entrée affiché est un maximum : le courtier peut en prendre moins."),
         ("Comment lire l'indicateur de risque du DIC ?",
          "Il va de 1 (risque le plus faible) à 7 (le plus élevé). Il compare les produits entre eux mais ne promet pas de plafond de perte : "
          "un ETF actions classé 4 peut perdre 30 % ou 40 % lors d'un krach."),
         ("Comment trouver le DIC d'un fonds ?",
          "Tape le code ISIN du fonds (12 caractères, par exemple FR… ou IE…) suivi de « DIC » ou « KID » dans un moteur de recherche, "
          "ou ouvre la fiche du produit chez ton courtier.")]),
    "fiscalite-2026": (
        "Impôts sur les gains en Bourse 2026 : flat tax 31,4 %, PEA, assurance-vie",
        [("Quel est l'impôt sur les gains en Bourse en 2026 ?",
          "Sur un compte-titres, les plus-values et les dividendes sont taxés par défaut au prélèvement forfaitaire unique (PFU, ou flat tax) : "
          "31,4 % en 2026 (12,8 % d'impôt sur le revenu + 18,6 % de prélèvements sociaux), contre 30 % avant."),
         ("Les gains dans un PEA sont-ils imposés ?",
          "Tant que l'argent reste dans le PEA, achats, ventes et dividendes ne sont pas taxés. "
          "Au retrait après 5 ans, seuls les prélèvements sociaux s'appliquent sur les gains."),
         ("L'assurance-vie est-elle concernée par la hausse de 2026 ?",
          "Non : les prélèvements sociaux de l'assurance-vie restent à 17,2 %. Après 8 ans, un abattement annuel s'applique sur les gains retirés."),
         ("Les moins-values réduisent-elles l'impôt ?",
          "Oui : sur un compte-titres, les moins-values se déduisent des plus-values de la même année, puis des dix années suivantes. "
          "Par exemple, 2 000 € de plus-values et 500 € de moins-values donnent 1 500 € imposables.")]),
    "secteurs-cycliques-defensifs": (
        "Actions défensives et cycliques : définition et exemples de secteurs",
        [("Qu'est-ce qu'une action défensive ?",
          "C'est l'action d'une entreprise dont l'activité dépend peu de la conjoncture : on continue d'acheter ses produits même en crise. "
          "Exemples de secteurs défensifs : la santé, l'alimentation, l'énergie de réseau (électricité, gaz, eau)."),
         ("Qu'est-ce qu'une action cyclique ?",
          "C'est l'action d'une entreprise dont les ventes suivent de près l'économie : elle profite des reprises et souffre en général davantage en récession. "
          "Exemples : automobile, matériaux de construction, voyages."),
         ("Actions de croissance ou « value » : quelle différence ?",
          "Les actions de croissance ont des bénéfices qui progressent vite et sont souvent chères (beaucoup de valeurs technologiques). "
          "Les actions value sont des entreprises plus mûres, aux ratios plus bas, versant souvent des dividendes. Les deux styles dominent tour à tour, parfois pendant des années."),
         ("Faut-il investir dans un seul secteur ?",
          "Un ETF sectoriel concentre le risque : tout dépend d'un seul moteur. Il se garde en petite part, rarement comme cœur de portefeuille.")]),
}


def titre(ch_id: str):
    b = BREF.get(ch_id)
    return b[0] if b else None


def bloc(ch_id: str) -> str:
    b = BREF.get(ch_id)
    if not b:
        return ""
    return (f"<style>{CSS}</style><div class='l-bref'><p class='l-bref-t'>En bref</p>"
            + "".join(f"<details{' open' if k == 0 else ''}><summary>{_e(q)}</summary><p>{_e(r)}</p></details>" for k, (q, r) in enumerate(b[1]))
            + "</div>")


CSS = (".l-bref{margin:14px 0 4px;padding:12px 14px;border-radius:12px;border:1px solid var(--a-line,#2a3550);font-size:15px;line-height:1.5}"
       ".l-bref-t{margin:0 0 6px;font-weight:600}.l-bref details{border-top:1px solid var(--a-line,#2a3550);padding:8px 0}"
       ".l-bref details:first-of-type{border-top:0}.l-bref summary{cursor:pointer;font-weight:600}.l-bref details p{margin:6px 0 0}")


def faq_jsonld(ch_id: str):
    b = BREF.get(ch_id)
    if not b:
        return None
    return {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in b[1]]}
