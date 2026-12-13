"""Version 157 : un seul emplacement de publicité AdSense, ÉTEINT par défaut.

Il ne s'allume que si la variable RADAR_PUB_EMPLACEMENT contient le numéro d'emplacement (« data-ad-slot ») qu'AdSense
donne une fois le compte validé. Rien d'autre ne change tant qu'elle est vide : pas de script Google, pas de cookie.
Règles choisies pour la confiance : une seule pub par page, en bas des fiches, marquée « Publicité », jamais au milieu
d'un avis de l'IA. Dans AdSense, bloquer les catégories trading à effet de levier, crypto « gagne vite » et jeux d'argent.
"""
import os
import html

EMPLACEMENT = (os.environ.get("RADAR_PUB_EMPLACEMENT", "") or "").strip()


def actif() -> bool:
    from . import seo
    return bool(EMPLACEMENT.isdigit() and seo.ADSENSE_ID.startswith("ca-pub-"))


def csp(c: str) -> str:
    """Ajoute à la politique de sécurité les adresses de Google nécessaires, seulement si la pub est allumée."""
    if not (c and actif()):
        return c
    g = "https://pagead2.googlesyndication.com https://*.googlesyndication.com https://*.doubleclick.net https://*.google.com https://*.gstatic.com https://*.adtrafficquality.google"
    c = c.replace("script-src 'self' 'unsafe-inline'", f"script-src 'self' 'unsafe-inline' {g}", 1)
    c = c.replace("img-src 'self' data:", f"img-src 'self' data: {g}", 1)
    c = c.replace("connect-src 'self'", f"connect-src 'self' {g}", 1)
    if "frame-src" in c:
        c = c.replace("frame-src", f"frame-src {g}", 1)
    else:
        c = c.rstrip("; ") + f"; frame-src {g}"
    return c


def bloc() -> str:
    """L'emplacement lui-même (vide si la pub est éteinte)."""
    if not actif():
        return ""
    from . import seo
    e = lambda x: html.escape(str(x), quote=True)
    return ("<aside class='pub' aria-label='Publicité'><p class='pub-t'>Publicité</p>"
            f"<script async src='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={e(seo.ADSENSE_ID)}' crossorigin='anonymous'></script>"
            f"<ins class='adsbygoogle' style='display:block;min-height:100px' data-ad-client='{e(seo.ADSENSE_ID)}' data-ad-slot='{e(EMPLACEMENT)}' "
            "data-ad-format='auto' data-full-width-responsive='true'></ins>"
            "<script>(adsbygoogle=window.adsbygoogle||[]).push({});</script></aside>"
            "<style>.pub{margin:28px 0;padding:10px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}"
            ".pub-t{margin:0 0 6px;font-size:12px;color:var(--muted)}</style>")
