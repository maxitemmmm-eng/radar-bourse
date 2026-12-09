"""Version 143 : JavaScript et CSS « minifiés » (espaces et commentaires retirés) avant d'être écrits dans le site.
Semrush signalait 49 fichiers non minifiés. Outils : rjsmin et rcssmin (pur Python, sûrs avec les expressions régulières
et les chaînes). S'ils ne sont pas installés (ancien PC), le fichier est écrit tel quel : rien ne casse."""


def js(code: str) -> str:
    """Désactivé : rjsmin ne comprend pas les gabarits `…${x} ${y}…` du site (il collait « ${W} ${H} » : graphiques cassés).
    Les fichiers JavaScript restent lisibles ; ils sont de toute façon compressés (gzip) par GitHub Pages."""
    return code
    try:
        import rjsmin
        out = rjsmin.jsmin(code, keep_bang_comments=True)
        return out if out.strip() else code
    except Exception:
        return code


def css(code: str) -> str:
    try:
        import rcssmin
        out = rcssmin.cssmin(code, keep_bang_comments=True)
        return out if out.strip() else code
    except Exception:
        return code
