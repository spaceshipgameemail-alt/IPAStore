"""Render IPAStore artwork from original vector geometry; keep upstream notices intact."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json

N=1024
out=Path("branding")
out.mkdir(exist_ok=True)
font_candidates=[
"/System/Library/Fonts/Supplemental/Arial Bold.ttf",
"/System/Library/Fonts/Helvetica.ttc",
"/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
font_path=next((p for p in font_candidates if Path(p).exists()),None)
if not font_path: raise SystemExit("No supported font installed")
font=ImageFont.truetype(font_path,105)
bg=Image.new("RGB",(N,N))
pix=bg.load()
for y in range(N):
    for x in range(N):
        t=(x+y)/(2*(N-1))
        pix[x,y]=(int(11+89*t),int(153-117*t),int(244-35*t))
glyph=Image.new("RGBA",(N,N))
d=ImageDraw.Draw(glyph)
# Open package, blue and violet glass faces, with an explicit IPAStore wordmark.
d.rounded_rectangle((170,435,854,825),radius=70,fill=(34,70,212,250),outline=(183,235,255,255),width=12)
d.polygon([(170,435),(505,315),(854,435),(512,567)],fill=(24,39,151,255),outline=(159,218,255,255),width=12)
d.polygon([(170,435),(512,567),(512,825),(170,750)],fill=(35,127,222,255))
d.polygon([(512,567),(854,435),(854,750),(512,825)],fill=(94,58,214,255))
d.polygon([(170,435),(505,315),(420,470),(85,570)],fill=(159,217,255,255),outline=(224,248,255,255),width=10)
d.polygon([(505,315),(854,435),(939,570),(605,470)],fill=(156,161,255,255),outline=(230,228,255,255),width=10)
d.rounded_rectangle((440,110,584,345),radius=48,fill=(222,247,255,255),outline=(255,255,255,255),width=9)
d.polygon([(325,275),(699,275),(512,475)],fill=(222,247,255,255),outline=(255,255,255,255),width=9)
d.rounded_rectangle((185,602,839,754),radius=36,fill=(23,48,151,235),outline=(180,224,255,230),width=5)
d.text((512,675),"IPAStore",font=font,anchor="mm",fill=(255,255,255,255),stroke_width=1)
icon=Image.alpha_composite(bg.convert("RGBA"),glyph).convert("RGB")
icon.save(out/"IPAStore.png")
glyph.save(out/"IPAStoreBrand.png")
assets=Path("Feather/Resources/Assets.xcassets")
for p in (assets/"AppIcon.appiconset").glob("*.png"): icon.save(p)
g=assets/"Glyph.imageset"
glyph.save(g/"feather.png")
cfg=json.loads((g/"Contents.json").read_text())
cfg.pop("properties",None)
(g/"Contents.json").write_text(json.dumps(cfg,indent=2))
# Replace Icon Composer layers with the new artwork, not the old feather.
composer=Path("Feather/Resources/AppIcon.icon")
if (composer/"Assets").exists():
    glyph.save(composer/"Assets"/"feather.png")
    Image.new("RGBA",(N,N)).save(composer/"Assets"/"feather 5.png")
for p in Path("Feather/Resources/Icons").rglob("*.png"):
    with Image.open(p) as original: size=original.size
    icon.resize(size,Image.Resampling.LANCZOS).save(p)
# Only use the branded glyph as original color.
sign=Path("Feather/Views/Signing/SigningView.swift")
s=sign.read_text().replace('Image("Glyph")','Image("Glyph").renderingMode(.original)')
sign.write_text(s)
print("Generated IPAStore app icon, in-app glyph, and alternate icon assets.")
