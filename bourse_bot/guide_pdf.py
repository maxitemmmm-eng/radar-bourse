"""Version 171 : page « Le guide PDF Débuter en Bourse » (vendu 3 € minimum sur Ko-fi, prix libre).
Le contenu du guide existe aussi gratuitement dans l'Académie : la page le dit clairement."""
import os
import shutil

LIEN = "https://ko-fi.com/s/c7efb41562"
CHEMIN = "guide-debuter-en-bourse.html"
_DOSSIER_IMG = os.path.join(os.path.dirname(__file__), "vendor", "guide")

CSS = """<style>
.gp-hero{display:grid;grid-template-columns:1.05fr 1fr;gap:28px;align-items:center;margin:8px 0 22px}
.gp-hero img{width:100%;height:auto;border-radius:18px;box-shadow:0 18px 50px rgba(0,0,0,.28);display:block}
.gp-prix{display:flex;align-items:baseline;gap:10px;margin:14px 0 6px}.gp-prix b{font-size:40px;line-height:1}
.gp-btn{display:inline-block;padding:14px 26px;border-radius:999px;font-weight:700;font-size:17px;background:#3ddc84;color:#0d1530;text-decoration:none}
.gp-btn:hover,.gp-btn:focus-visible{filter:brightness(1.08)}
.gp-liste{list-style:none;padding:0;margin:14px 0;display:grid;gap:8px}.gp-liste li{padding-left:28px;position:relative}
.gp-liste li::before{content:"";position:absolute;left:4px;top:.55em;width:12px;height:12px;border-radius:50%;background:#3ddc84}
.gp-galerie{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin:10px 0 20px}
.gp-galerie img{width:100%;height:auto;border-radius:14px;display:block;border:1px solid var(--line)}
@media (max-width:760px){.gp-hero{grid-template-columns:1fr}.gp-galerie{grid-template-columns:1fr}}
</style>"""

_FAQ = [
    ("Que contient le guide ?",
     "10 pages : les 6 mots de base, PEA / compte-titres / assurance-vie avec la fiscalité 2026, les frais, les intérêts composés, "
     "le piège des pertes, la diversification, comment repérer une arnaque et une checklist avant le premier achat."),
    ("Comment je le reçois ?",
     "Le paiement se fait sur Ko-fi. Juste après, le PDF est disponible au téléchargement, et tu recevras aussi ses futures mises à jour."),
    ("Est-ce que le contenu existe gratuitement ?",
     "Oui : le guide résume des chapitres de l'Académie, qui reste entièrement gratuite sur le site. Le PDF est un format pratique "
     "à garder ou imprimer, et l'acheter aide le projet à rester gratuit."),
    ("Est-ce un conseil en investissement ?",
     "Non. C'est un contenu éducatif. Il ne te dit pas quoi acheter, et investir comporte un risque de perte en capital."),
]


def _copier_images(dossier: str) -> None:
    cible = os.path.join(dossier, "images", "guide")
    os.makedirs(cible, exist_ok=True)
    for n in os.listdir(_DOSSIER_IMG):
        if n.endswith(".jpg"):
            shutil.copyfile(os.path.join(_DOSSIER_IMG, n), os.path.join(cible, n))


def bouton(texte: str = "Obtenir le guide PDF (3 €)") -> str:
    return (f"<a class='gp-btn' href='{LIEN}' target='_blank' rel='noopener' "
            f"data-goatcounter-click='guide-pdf/achat' data-goatcounter-title='Guide PDF : achat'>{texte}</a>")


def generer(base: str, dossier: str, csp: str) -> list:
    from . import seo
    _copier_images(dossier)
    e = seo._e
    themes = ["Les 6 mots de base : action, obligation, indice, ETF, dividende, volatilité",
              "PEA, compte-titres ou assurance-vie : laquelle choisir (fiscalité 2026)",
              "Les frais : le coût qu'on oublie", "Les intérêts composés : pourquoi commencer tôt",
              "Le piège des pertes : perdre 50 %, c'est devoir gagner 100 %", "Diversifier sans se compliquer la vie",
              "Repérer une arnaque avant qu'il ne soit trop tard", "La checklist avant ton premier achat"]
    corps = (CSS +
             "<div class='gp-hero'><div>"
             "<p class='muted' style='margin:0'>Guide PDF · 10 pages · fiscalité 2026</p>"
             "<h1 style='margin:6px 0 10px'>Débuter en Bourse : le guide PDF</h1>"
             "<p>Tout ce qu'il faut savoir avant ton premier achat, simplement et sans jargon, dans un PDF à garder ou à imprimer.</p>"
             "<div class='gp-prix'><b>3 €</b><span class='muted'>minimum, prix libre</span></div>"
             + bouton() +
             "<p class='muted' style='font-size:14px;margin-top:10px'>Paiement sécurisé sur Ko-fi, téléchargement immédiat.</p></div>"
             "<img src='images/guide/illustration.jpg' width='1200' height='900' alt='Couverture et pages du guide PDF Débuter en Bourse'></div>"
             "<div class='carte'><h2>Au programme</h2><ul class='gp-liste'>"
             + "".join(f"<li>{e(t)}</li>" for t in themes) + "</ul></div>"
             "<h2>Un aperçu des pages</h2><div class='gp-galerie'>"
             + "".join(f"<img src='images/guide/apercu-{i}.jpg' width='1200' height='900' loading='lazy' alt='{e(a)}'>"
                       for i, a in [(1, "Pages sur les enveloppes et les frais"), (2, "Pages sur les intérêts composés et le piège des pertes"),
                                    (3, "Pages sur les arnaques et la checklist"), (4, "Pages sur les mots de base et la diversification")]) +
             "</div>"
             "<div class='carte' style='text-align:center'><h2>Prêt à commencer ?</h2>" + bouton() +
             "<p class='muted' style='font-size:14px;margin-top:12px'>Tu préfères apprendre en ligne ? Toute l'<a href='formation.html'>Académie</a> "
             "reste gratuite, avec exercices et examen final.</p></div>"
             "<h2>Questions fréquentes</h2>"
             + "".join(f"<details class='carte'><summary><b>{e(q)}</b></summary><p>{e(r)}</p></details>" for q, r in _FAQ) +
             "<p class='muted' style='font-size:13px'>Contenu éducatif, pas un conseil en investissement. Investir comporte un risque de perte en capital.</p>")
    jl = {"@context": "https://schema.org", "@graph": [
        {"@type": "Product", "name": "Débuter en Bourse : le guide PDF", "image": base + "images/guide/illustration.jpg",
         "description": "Guide PDF de 10 pages pour débuter en Bourse : mots de base, PEA, compte-titres, assurance-vie, frais, "
                        "intérêts composés, diversification, arnaques et checklist.",
         "brand": {"@type": "Brand", "name": seo.NOM},
         "offers": {"@type": "Offer", "price": "3.00", "priceCurrency": "EUR", "availability": "https://schema.org/InStock", "url": LIEN,
                    # version 180 : la Search Console demandait la livraison : un PDF est livré tout de suite, sans frais
                    "shippingDetails": {"@type": "OfferShippingDetails",
                                        "shippingRate": {"@type": "MonetaryAmount", "value": "0", "currency": "EUR"},
                                        "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "FR"},
                                        "deliveryTime": {"@type": "ShippingDeliveryTime",
                                                         "handlingTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 0, "unitCode": "DAY"},
                                                         "transitTime": {"@type": "QuantitativeValue", "minValue": 0, "maxValue": 0, "unitCode": "DAY"}}}}},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}} for q, r in _FAQ]}]}
    html = seo._page(base, f"Guide PDF Débuter en Bourse : 10 pages pour bien commencer | {seo.NOM}",
                     "Un guide PDF de 10 pages pour débuter en Bourse : PEA, compte-titres, assurance-vie (fiscalité 2026), frais, "
                     "intérêts composés, arnaques et checklist. 3 €, prix libre.",
                     CHEMIN, corps, jsonld=jl, csp=csp, image="images/guide/partage.jpg")
    with open(os.path.join(dossier, CHEMIN), "w", encoding="utf-8") as f:
        f.write(html)
    return [(CHEMIN, "monthly", "0.6")]
