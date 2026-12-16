"""Version 164 : chaque soir, l'image et la vidéo verticales (1080 × 1920) « Le point du soir », prêtes à poster.

Pourquoi : poster tous les jours est ce qui compte le plus sur TikTok, YouTube Shorts et Instagram Reels, et un montage
quotidien à la main n'est pas tenable. Le site les fabrique tout seul à partir du point du jour (les vrais chiffres) :
  partage/point-du-soir.png  (affiche, aussi pour Pinterest)
  partage/point-du-soir.mp4  (15 s, sans musique : sur TikTok, ajouter un son tendance aide la diffusion)
La vidéo n'est fabriquée que si ffmpeg est présent (il l'est sur les serveurs GitHub) ; sinon seule l'image est faite.
"""
import os
import shutil
import subprocess
from functools import lru_cache
from datetime import datetime

from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DUREE = 1080, 1920, 30, 15.0
FOND, CARTE = (8, 14, 30), (19, 29, 52)
BLANC, DOUX, VERT, ROUGE = (240, 244, 250), (160, 172, 195), (52, 211, 153), (248, 113, 113)
_POL = os.path.join(os.path.dirname(__file__), "vendor", "polices")
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre")


@lru_cache(maxsize=64)
def _f(t, poids="Regular"):
    try:
        return ImageFont.truetype(os.path.join(_POL, f"IBMPlexSans-{poids}.ttf"), t)
    except OSError:
        return ImageFont.load_default()


def _ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def _pct(v):
    return (f"{v * 100:+.1f} %").replace(".", ",").replace("-", "−")


def _prix(p, dev):
    if p is None:
        return ""
    s = f"{p:,.2f}" if p >= 1 else f"{p:.4g}"
    return s.replace(",", " ").replace(".", ",") + (" €" if dev in ("EUR", "€") else " $")


def _nom_indice(i):
    nom = str(i.get("nom") or "")
    if nom in ("S&P 500", "Nasdaq 100") and (i.get("prix") or 0) < 3000:
        return nom + " (ETF)"
    return nom


def _centre(d, y, txt, f, coul, a=1.0):
    w = d.textlength(txt, font=f)
    d.text(((W - w) / 2, y), txt, font=f, fill=coul + (int(255 * a),))


def _date_txt(dte):
    d = datetime.strptime(dte, "%Y-%m-%d")
    return f"{JOURS[d.weekday()]} {d.day} {MOIS[d.month - 1]} {d.year}"


_FONDS = {}


def _fond(logo):
    cle = id(logo)
    if cle in _FONDS:
        return _FONDS[cle].copy()
    im = Image.new("RGB", (W, H), FOND)
    d = ImageDraw.Draw(im)
    for k in range(0, H, 60):   # léger quadrillage façon terminal de bourse
        d.line((0, k, W, k), fill=(14, 22, 42))
    for k in range(0, W, 60):
        d.line((k, 0, k, H), fill=(14, 22, 42))
    if logo is not None:
        im.paste(logo, (W // 2 - 60, 90), logo)
    _FONDS[cle] = im
    return im.copy()


def _cadre(r, t, logo, affiche=False):
    """Une image à l'instant t (secondes). affiche=True : tout visible (l'image fixe)."""
    T = 99 if affiche else t
    im = _fond(logo)
    d = ImageDraw.Draw(im, "RGBA")
    _centre(d, 230, "Bourse du " + _date_txt(r["date"]), _f(50, "SemiBold"), BLANC, _ease(T / .4))
    _centre(d, 300, "Le point du soir", _f(84, "Bold"), VERT, _ease((T - .3) / .4))
    lg = r.get("largeur")
    if lg is not None:
        clim = "plutôt optimiste" if lg >= .6 else "plutôt prudent" if lg < .4 else "mitigé"
        _centre(d, 420, f"Climat du marché : {clim}", _f(40), DOUX, _ease((T - .6) / .4))
    # les indices
    y0 = 520
    ind = (r.get("indices") or [])[:5]
    for k, i in enumerate(ind):
        a = _ease((T - (1.6 if not affiche else 0) - k * .35) / .35)
        if a <= 0:
            continue
        y = y0 + k * 140 + int((1 - a) * 40)
        d.rounded_rectangle((90, y, W - 90, y + 128), radius=26, fill=CARTE + (int(255 * a),))
        d.text((130, y + 22), _nom_indice(i), font=_f(38, "SemiBold"), fill=DOUX + (int(255 * a),))
        d.text((130, y + 66), _prix(i.get("prix"), i.get("devise")), font=_f(40, "Bold"), fill=BLANC + (int(255 * a),))
        v = i.get("var")
        if v is not None:
            txt = _pct(v)
            f = _f(52, "Bold")
            d.text((W - 130 - d.textlength(txt, font=f), y + 34), txt, font=f, fill=(VERT if v >= 0 else ROUGE) + (int(255 * a),))
    # les vedettes
    yv = y0 + max(len(ind), 1) * 140 + 20
    t0 = 6.0 if not affiche else 0
    a = _ease((T - t0) / .4)
    if a > 0:
        _centre(d, yv, "Plus fortes hausses et baisses", _f(44, "SemiBold"), BLANC, a)
        lignes = [(x, VERT) for x in (r.get("hausses") or [])[:3]] + [(x, ROUGE) for x in (r.get("baisses") or [])[:3]]
        for k, (x, coul) in enumerate(lignes):
            b = _ease((T - t0 - .3 - k * .25) / .3)
            if b <= 0 or x.get("var") is None:
                continue
            y = yv + 74 + k * 60
            nom = str(x.get("nom") or x.get("ticker") or "")[:24]
            d.text((130, y), nom, font=_f(40), fill=BLANC + (int(255 * b),))
            txt = _pct(x["var"])
            d.text((W - 130 - d.textlength(txt, font=_f(42, "Bold")), y), txt, font=_f(42, "Bold"), fill=coul + (int(255 * b),))
    # fin : l'adresse du site
    c = _ease((T - 11.5) / .4) if not affiche else 1
    if c > 0:
        fl = _f(66, "Bold")
        w = d.textlength("radarbourse.fr", font=fl)
        d.rounded_rectangle(((W - w) / 2 - 40, 1716, (W + w) / 2 + 40, 1816), radius=50, fill=VERT + (int(255 * c),))
        _centre(d, 1724, "radarbourse.fr", fl, FOND, c)
    _centre(d, 1850, "Contenu éducatif. Pas un conseil financier.", _f(30), DOUX, 1 if affiche else _ease((T - 1) / .5))
    return im


def generer(dossier_site: str, r: dict, video: bool = True) -> list:
    """Écrit partage/point-du-soir.png (+ .mp4 si possible). Renvoie la liste des fichiers écrits."""
    if not r or not r.get("date"):
        return []
    sortie = os.path.join(dossier_site, "partage")
    os.makedirs(sortie, exist_ok=True)
    logo = None
    for nom in ("icone-512.png",):
        ch = os.path.join(dossier_site, nom)
        if os.path.isfile(ch):
            logo = Image.open(ch).convert("RGBA").resize((120, 120))
    faits = []
    png = os.path.join(sortie, "point-du-soir.png")
    _cadre(r, 0, logo, affiche=True).save(png)
    faits.append(png)
    # la vidéo du soir est gardée dans le cache des serveurs (dossier .cache_etendu, conservé d'un lancement à l'autre) :
    # les mises à jour de la journée la republient sans la refaire
    cache = os.environ.get("RADAR_CACHE_VIDEO", ".cache_etendu")
    en_cache = os.path.join(cache, f"point-du-soir-{r['date']}.mp4")
    ff = shutil.which("ffmpeg")
    if not ff:
        try:
            import imageio_ffmpeg   # installé seulement le soir sur les serveurs (voir radar.yml)
            ff = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            ff = None
    if not video and os.path.isfile(en_cache):
        mp4 = os.path.join(sortie, "point-du-soir.mp4")
        shutil.copyfile(en_cache, mp4)
        faits.append(mp4)
        return faits
    if video and ff:
        mp4 = os.path.join(sortie, "point-du-soir.mp4")
        tmp = mp4 + ".tmp.mp4"
        p = subprocess.Popen([ff, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                              "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p",
                              "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
        try:
            for k in range(int(DUREE * FPS)):
                p.stdin.write(_cadre(r, k / FPS, logo).tobytes())
            p.stdin.close()
            if p.wait() == 0:
                os.replace(tmp, mp4)
                faits.append(mp4)
                try:
                    os.makedirs(cache, exist_ok=True)
                    for v in os.listdir(cache):
                        if v.startswith("point-du-soir-") and v.endswith(".mp4"):
                            os.remove(os.path.join(cache, v))
                    shutil.copyfile(mp4, en_cache)
                except OSError:
                    pass
        except Exception:
            p.kill()
            if os.path.exists(tmp):
                os.remove(tmp)
    return faits
