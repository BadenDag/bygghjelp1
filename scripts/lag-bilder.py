#!/usr/bin/env python3
"""Lager lette nettbilder og oppdaterer <img>-taggene.

Bruk (fra rota av repoet):  python3 scripts/lag-bilder.py

Originalene ligger i assets/external/. Skriptet finner hver <img src="assets/external/...">
i HTML-filene, lager nedskalerte sRGB-kopier i assets/img/ (flere bredder), og bytter taggen
til src + srcset + sizes + width/height. Tagger som allerede peker på assets/img/ røres ikke,
så skriptet kan kjøres flere ganger. Nytt bilde: legg originalen i assets/external/, skriv
<img src="assets/external/navn.jpg" alt="..."> i HTML-en, og kjør skriptet.

Krever Pillow (pip install pillow). Bildene i assets/img/ har ett års hurtiglager (_headers),
så et endret bilde må få nytt filnavn.
"""
import glob, io, os, re, sys
from PIL import Image, ImageCms, ImageOps

KILDE, MAL = "assets/external", "assets/img"
BREDDER = {  # rolle -> bredder i piksler
    "hero": [800, 1200, 1600, 2400],
    "split": [640, 960, 1280, 1920],
    "kort2": [480, 640, 960, 1280],
    "kort4": [480, 640, 960, 1280],
}
SIZES = {
    "hero": "(max-aspect-ratio: 1/1) 60vh, 100vw",
    "split": "(min-width: 1024px) 65vw, 100vw",
    "kort2": "(min-width: 1024px) 560px, 92vw",
    "kort4": "(min-width: 1024px) 270px, 92vw",
}
STANDARD = {"hero": 1600, "split": 1280, "kort2": 960, "kort4": 640}  # src for nettlesere uten srcset
LOGO_PX = 216  # vises 48-72 px, tre ganger for skarpe skjermer
SRGB = ImageCms.createProfile("sRGB")
SRGB_BYTES = ImageCms.ImageCmsProfile(SRGB).tobytes()


def til_srgb(im):
    """Riktige farger uansett kildeprofil (Display P3, CMYK, skjermprofiler)."""
    icc = im.info.get("icc_profile")
    alfa = im.getchannel("A") if im.mode in ("RGBA", "LA") else None
    if im.mode == "P":
        im = im.convert("RGBA"); alfa = im.getchannel("A")
    grunn = im.convert("RGB") if im.mode in ("RGBA", "LA", "L") else im
    if icc:
        try:
            grunn = ImageCms.profileToProfile(grunn, ImageCms.ImageCmsProfile(io.BytesIO(icc)), SRGB, outputMode="RGB")
        except Exception as e:
            print(f"  (fargeprofil ikke brukt: {e})"); grunn = grunn.convert("RGB")
    else:
        grunn = grunn.convert("RGB")
    return grunn, alfa


def rolle_for(html, pos, fil):
    for merke, rolle in re.findall(r'class="(site-logo|page-hero|card-image|feature-split-image)()', html[max(0, pos - 700):pos])[::-1]:
        if merke == "site-logo": return "logo"
        if merke == "page-hero": return "hero"
        if merke == "feature-split-image": return "split"
        if merke == "card-image":
            kol = re.findall(r"card-grid cols-(\d)", html[:pos])
            return "kort4" if kol and kol[-1] == "4" else "kort2"
    return "kort2"


def lag(navn, bredder):
    """Lager filene som mangler. Returnerer [(bredde, hoyde, sti)] sortert."""
    kilde = os.path.join(KILDE, navn)
    stamme = os.path.splitext(navn)[0]
    im = ImageOps.exif_transpose(Image.open(kilde))
    rgb, alfa = til_srgb(im)
    w0, h0 = rgb.size
    onsket = sorted({b for b in bredder if b <= w0})
    if not onsket or w0 > onsket[-1] * 1.15 and w0 < max(bredder):
        onsket.append(w0)
    ut = []
    for b in sorted(set(onsket)):
        h = round(h0 * b / w0)
        sti = f"{MAL}/{stamme}-{b}.jpg"
        if not os.path.exists(sti):
            liten = rgb.resize((b, h), Image.LANCZOS, reducing_gap=3.0) if b != w0 else rgb
            liten.save(sti, "JPEG", quality=72 if b >= 1600 else 76, optimize=True, progressive=True, subsampling="4:2:0", icc_profile=SRGB_BYTES)
        ut.append((b, h, sti))
    return ut


def lag_logo(navn):
    kilde = os.path.join(KILDE, navn)
    sti = f"{MAL}/{os.path.splitext(navn)[0]}-{LOGO_PX}.png"
    im = Image.open(kilde)
    rgb, alfa = til_srgb(im)
    if alfa is not None: rgb.putalpha(alfa)
    h = round(rgb.size[1] * LOGO_PX / rgb.size[0])
    if not os.path.exists(sti):
        rgb.resize((LOGO_PX, h), Image.LANCZOS, reducing_gap=3.0).save(sti, "PNG", optimize=True)
    return LOGO_PX, h, sti


def main():
    os.makedirs(MAL, exist_ok=True)
    filer = sorted(glob.glob("*.html"))
    # 1) finn alle roller per bilde, så hvert bilde får alle breddene det trenger
    behov = {}
    for f in filer:
        html = open(f, encoding="utf-8").read()
        for m in re.finditer(r"<img\b[^>]*?>", html, re.S):
            s = re.search(r'src="assets/external/([^"?]+)(\?[^"]*)?"', m.group(0))
            if not s: continue
            rolle = rolle_for(html, m.start(), f)
            if rolle != "logo": behov.setdefault(s.group(1), set()).update(BREDDER[rolle])
    laget = {navn: lag(navn, b) for navn, b in sorted(behov.items())}
    # 2) skriv om taggene
    for f in filer:
        html = open(f, encoding="utf-8").read()
        def bytt(m):
            tag = m.group(0)
            s = re.search(r'src="assets/external/([^"?]+)(\?[^"]*)?"', tag)
            if not s: return tag
            navn, rolle = s.group(1), rolle_for(html, m.start(), f)
            if rolle == "logo":
                w, h, sti = lag_logo(navn)
                ny = f'src="{sti}" width="{w}" height="{h}"'
            else:
                kand = [k for k in laget[navn] if k[0] <= max(BREDDER[rolle])] or laget[navn][:1]
                std = min(kand, key=lambda k: abs(k[0] - STANDARD[rolle]))
                srcset = ", ".join(f"{sti} {w}w" for w, h, sti in kand)
                ny = f'src="{std[2]}" srcset="{srcset}" sizes="{SIZES[rolle]}" width="{std[0]}" height="{std[1]}"'
                ny += ' fetchpriority="high"' if rolle == "hero" else ' loading="lazy"'
            return tag.replace(s.group(0), ny)
        nytt = re.sub(r"<img\b[^>]*?>", bytt, html, flags=re.S)
        if nytt != html:
            open(f, "w", encoding="utf-8").write(nytt); print("oppdatert", f)
    tot = sum(os.path.getsize(p) for p in glob.glob(f"{MAL}/*"))
    print(f"{len(glob.glob(MAL + '/*'))} filer i {MAL}, {tot / 1048576:.1f} MB")


if __name__ == "__main__":
    if not os.path.isdir(KILDE): sys.exit("Kjør fra rota av repoet.")
    main()
