"""Version 174 : page « Prévision bourse demain » (requête vue dans Search Console : « prevision bourse pour demain »).
Réponse honnête : personne ne prévoit sérieusement le sens d'une seule journée ; voici ce qu'on peut savoir, et où le trouver."""
import os

CHEMIN = "prevision-bourse-demain.html"

_FAQ = [
    ("Peut-on prévoir la Bourse pour demain ?",
     "Pas de façon fiable. Sur une seule journée, les mouvements sont dominés par les nouvelles et le hasard : même les meilleurs "
     "modèles font à peine mieux que pile ou face. Méfie-toi de quiconque promet le contraire."),
    ("Que peut-on quand même savoir pour demain ?",
     "L'agitation probable (un marché nerveux le reste souvent quelques jours), les rendez-vous connus (résultats d'entreprises, "
     "décisions des banques centrales, chiffres de l'emploi) et la tendance de fond. Radar Bourse affiche l'agitation prévue sur chaque fiche."),
    ("Pourquoi l'IA de Radar Bourse prévoit-elle à un mois ?",
     "Parce qu'à un mois, les tendances et l'agitation laissent une trace mesurable, ce qui n'est pas le cas d'un jour sur l'autre. "
     "Chaque prévision est vérifiée publiquement un mois plus tard, ratés compris."),
    ("Où voir ce qui s'est passé aujourd'hui ?",
     "Le point Bourse du jour résume chaque soir le CAC 40, l'Euro Stoxx 50, le S&P 500 et les actions qui ont le plus bougé."),
]


def generer(base: str, dossier: str, csp: str) -> list:
    from . import seo
    e = seo._e
    carte = lambda titre, txt, lien, lib: (f"<a class='chemin' href='{lien}'><b>{e(titre)}</b><span>{e(txt)}</span>"
                                           f"<span style='color:var(--accent);font-weight:600'>{e(lib)} ›</span></a>")
    css = ("<style>.chemins-grille{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));gap:10px}"
           ".chemin{display:flex;flex-direction:column;gap:4px;padding:14px 16px;border:1px solid var(--line);border-radius:14px;"
           "background:var(--surface);color:var(--ink);text-decoration:none;transition:border-color .15s,transform .15s}"
           ".chemin:hover,.chemin:focus-visible{border-color:var(--accent);transform:translateY(-1px)}.chemin b{font-size:16.5px}"
           ".chemin span{font-size:14px;color:var(--muted);line-height:1.4}</style>")
    corps = (css + "<h1>Prévision Bourse pour demain : ce qu'on peut vraiment savoir</h1>"
             "<p><b>La réponse courte :</b> personne ne peut prévoir de façon fiable si le CAC 40 ou le S&amp;P 500 montera ou "
             "baissera demain. En revanche, on peut savoir si la séance risque d'être agitée, quels rendez-vous sont prévus, "
             "et dans quel sens va la tendance sur plusieurs semaines.</p>"
             "<div class='chemins-grille' style='margin:18px 0'>"
             + carte("Le point Bourse du jour", "Ce qui a bougé aujourd'hui, chaque soir de cotation.", "point.html", "Lire le point")
             + carte("L'avis de l'IA à un mois", "Les chances de hausse ou de baisse, vérifiées en public.", "prediction-bourse.html", "Voir les prévisions")
             + carte("Le calendrier des résultats", "Les entreprises qui publient leurs comptes cette semaine.", "calendrier-resultats.html", "Voir le calendrier")
             + carte("La Bourse cette semaine", "Le résumé de la semaine et ce que l'IA surveille.", "bourse-cette-semaine.html", "Lire le résumé")
             + "</div>"
             "<h2>Pourquoi un jour, c'est trop court</h2>"
             "<p>Sur une journée, le cours d'une action ou d'un indice réagit surtout aux nouvelles du moment : un chiffre d'inflation, "
             "une déclaration, un résultat d'entreprise. Ces nouvelles sont imprévisibles par définition. C'est pour ça que l'IA de "
             "Radar Bourse travaille à <b>un mois</b>, un horizon où les tendances et l'agitation laissent une trace mesurable, et "
             "qu'elle publie tous ses résultats, ratés compris, sur la page <a href='avis-surs-verifies.html'>avis vérifiés</a>.</p>"
             "<h2>Ce qui peut faire bouger la séance de demain</h2><ul class='liste'>"
             "<li><b>Les résultats d'entreprises</b> publiés le soir ou avant l'ouverture.</li>"
             "<li><b>Les banques centrales</b> (BCE, Réserve fédérale américaine) et leurs taux d'intérêt.</li>"
             "<li><b>Les chiffres économiques</b> : inflation, emploi, croissance.</li>"
             "<li><b>L'agitation récente</b> : un marché nerveux le reste souvent quelques jours.</li></ul>"
             "<h2>Questions fréquentes</h2>"
             + "".join(f"<details class='carte'><summary><b>{e(q)}</b></summary><p>{e(r)}</p></details>" for q, r in _FAQ) +
             "<p class='muted' style='font-size:13px'>Contenu éducatif, pas un conseil en investissement. Investir comporte un risque de perte en capital.</p>")
    jl = {"@context": "https://schema.org", "@type": "FAQPage",
          "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in _FAQ]}
    html = seo._page(base, f"Prévision Bourse demain : ce qu'on peut vraiment savoir | {seo.NOM}",
                     "Peut-on prévoir la Bourse pour demain ? La réponse honnête, ce qui peut faire bouger la séance, et où suivre "
                     "le point du jour et les prévisions à un mois vérifiées.", CHEMIN, corps, jsonld=jl, csp=csp)
    with open(os.path.join(dossier, CHEMIN), "w", encoding="utf-8") as f:
        f.write(html)
    return [(CHEMIN, "weekly", "0.6")]
