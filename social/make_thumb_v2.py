#!/usr/bin/env python3
"""QuickKit AI YouTube thumbnail v2 (1280x720) — improved: bigger bolder title,
green CTA badge, cyan glow depth, refined robot/dashboard icon, safe margins.
NOTE: ImageMagick not present on host (no root) -> Pillow renders the identical
spec (colors, layout, -annotate/-draw equivalents via draw.text/draw.rectangle)."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1280, 720
BG = "#0d1117"
YELLOW = "#f59e0b"
CYAN = "#00e5ff"
GREEN = "#22c55e"
DARK_PANEL = "#161b22"
BORDER = "#30363d"
WHITE = "#e6edf3"
GRID = "#131a22"

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def fit_font(path, size, text, max_w):
    """Shrink font size until text fits max_w (Pillow equivalent of IM -pointsize fit)."""
    size = int(size)
    while size > 10:
        f = ImageFont.truetype(path, size)
        w = f.getbbox(text)[2]
        if w <= max_w:
            return f
        size -= 2
    return ImageFont.truetype(path, size)


def shadow_text(d, xy, text, font, fill, shadow="#000000", off=4, alpha=170):
    """Draw text with soft drop shadow for readability (IM -annotate + shadow)."""
    d.text((xy[0] + off, xy[1] + off), text, font=font, fill=shadow)
    d.text((xy[0] + off - 1, xy[1] + off - 1), text, font=font, fill=shadow)
    d.text(xy, text, font=font, fill=fill)


# ---------------- base: bg + grid + glow ----------------
img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img, "RGBA")

for x in range(0, W, 80):
    d.line([(x, 0), (x, H)], fill=GRID, width=1)
for y in range(0, H, 80):
    d.line([(0, y), (W, y)], fill=GRID, width=1)

# radial glow behind robot (cyan) — layered soft circles
glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd = ImageDraw.Draw(glow)
gd.ellipse([830, 60, 1230, 620], fill=(0, 229, 255, 26))
glow = glow.filter(ImageFilter.GaussianBlur(60))
img = Image.alpha_composite(img.convert("RGBA"), glow)
d = ImageDraw.Draw(img, "RGBA")

# warm glow bottom-left behind badge
glow2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
gd2 = ImageDraw.Draw(glow2)
gd2.ellipse([-160, 480, 520, 860], fill=(245, 158, 11, 22))
glow2 = glow2.filter(ImageFilter.GaussianBlur(70))
img = Image.alpha_composite(img, glow2)
d = ImageDraw.Draw(img, "RGBA")

# brand strip top
d.rectangle([0, 0, W, 8], fill=YELLOW)

# ---------------- LEFT: TITLE BLOCK (kept left of x=860; icon starts x>895) ----------------
TX = 56
title_lines = ["AI AGENTS RUN", "YOUR BUSINESS 24/7"]
max_title_w = 800
f1 = fit_font(FONT_BOLD, 88, title_lines[0], max_title_w)
f2 = fit_font(FONT_BOLD, 88, title_lines[1], max_title_w)

# measure line heights so we can pair lines tightly
h1 = f1.getbbox("Ag")[3] + 2
shadow_text(d, (TX, 48), title_lines[0], f1, YELLOW)
shadow_text(d, (TX, 48 + h1 + 6), title_lines[1], f2, YELLOW)

# subtitle
fsub = fit_font(FONT_BOLD, 46, "Lead Gen \u2022 CRM \u2022 Follow-Up", max_title_w)
sub_y = 48 + h1 + 6 + f2.getbbox("Ag")[3] + 34
shadow_text(d, (TX, sub_y), "Lead Gen \u2022 CRM \u2022 Follow-Up", fsub, CYAN, off=3)

# cyan accent underline
d.rectangle([TX, sub_y + 64, TX + 300, sub_y + 70], fill=CYAN)

# bullets
fpt = ImageFont.truetype(FONT_REG, 29)
pts = [
    "\u2713  AI agents qualify & reply to every lead",
    "\u2713  CRM + follow-up run on autopilot",
    "\u2713  Your business works while you sleep",
]
y = sub_y + 96
for p in pts:
    shadow_text(d, (TX, y), p, fpt, WHITE, off=2, alpha=150)
    y += 46

# ---------------- RIGHT: ROBOT + DASHBOARD ICON (x 895-1220) ----------------
CX, CY = 1058, 415

# antenna
d.line([(CX, CY - 300), (CX, CY - 258)], fill=YELLOW, width=7)
d.ellipse([CX - 17, CY - 338, CX + 17, CY - 304], fill=YELLOW)

# robot head
d.rounded_rectangle([CX - 105, CY - 258, CX + 105, CY - 58], radius=30,
                    fill=DARK_PANEL, outline=YELLOW, width=6)
# eyes (glowing cyan)
for ex in (CX - 50, CX + 50):
    d.ellipse([ex - 20, CY - 222, ex + 20, CY - 182], fill=CYAN)
    d.ellipse([ex - 9, CY - 212, ex + 9, CY - 192], fill=WHITE)
# smile
d.arc([CX - 40, CY - 200, CX + 40, CY - 128], start=20, end=160, fill=CYAN, width=6)
# ears
d.rounded_rectangle([CX - 128, CY - 215, CX - 104, CY - 183], radius=8, fill=YELLOW)
d.rounded_rectangle([CX + 104, CY - 215, CX + 128, CY - 183], radius=8, fill=YELLOW)

# dashboard panel with 3 bars
d.rounded_rectangle([CX - 160, CY - 20, CX + 160, CY + 210], radius=20,
                    fill=DARK_PANEL, outline=CYAN, width=4)
bars = [("Lead Gen", 0.55), ("CRM", 0.8), ("Follow-Up", 0.45)]
bx, by = CX - 128, CY + 8
fw = 36
gap = 44
for label, frac in bars:
    d.rectangle([bx, by, bx + fw, by + 130], fill="#21262d", outline=BORDER, width=2)
    hgt = int(130 * frac)
    d.rectangle([bx, by + 130 - hgt, bx + fw, by + 130],
                fill=CYAN if frac >= 0.6 else YELLOW)
    fl = ImageFont.truetype(FONT_REG, 17)
    lw = fl.getbbox(label)[2]
    d.text((bx + (fw - lw) // 2, by + 140), label, font=fl, fill="#8b949e")
    bx += fw + gap

# ---------------- BOTTOM-LEFT: GREEN CTA BADGE ----------------
badge_text = "FREE \u2192 quickkitai.com"
fb = fit_font(FONT_BOLD, 42, badge_text, 600)
bb = fb.getbbox(badge_text)
bw, bh = bb[2] - bb[0] + 64, bb[3] - bb[1] + 36
b_x, b_y = TX, H - 108
d.rounded_rectangle([b_x, b_y, b_x + bw, b_y + bh], radius=bh // 2,
                    fill=GREEN, outline=YELLOW, width=3)
# centered text (gravity=center equivalent)
tw = fb.getbbox(badge_text)[2]
d.text((b_x + (bw - tw) // 2, b_y + 16), badge_text, font=fb, fill="#0d1117")

# bottom-right subtle "24/7" watermark tasteful
fwm = ImageFont.truetype(FONT_BOLD, 26)
d.text((W - 120, H - 52), "24/7", font=fwm, fill="#21262d")

img.convert("RGB").save("/opt/data/quickkitai_mvp/social/thumb_v2.png", "PNG",
                        optimize=True)
print("saved thumb_v2.png")