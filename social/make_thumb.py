#!/usr/bin/env python3
"""QuickKit AI YouTube thumbnail generator (1280x720) — Pillow-based. v2 clean layout."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
BG = "#0d1117"
YELLOW = "#f59e0b"
CYAN = "#00e5ff"
DARK_PANEL = "#161b22"
BORDER = "#30363d"
WHITE = "#e6edf3"

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

# --- subtle tech grid background ---
for x in range(0, W, 80):
    d.line([(x, 0), (x, H)], fill="#131a22", width=1)
for y in range(0, H, 80):
    d.line([(0, y), (W, y)], fill="#131a22", width=1)
d.rectangle([0, 0, W, 8], fill=YELLOW)

# ============ LEFT: TEXT BLOCK (stays left of x=900, icon starts x>915) ============
TX = 64
f1 = ImageFont.truetype(FONT_BOLD, 78)
f2 = ImageFont.truetype(FONT_BOLD, 78)
d.text((TX, 52), "AI AGENTS RUN", font=f1, fill=YELLOW)
d.text((TX, 148), "YOUR BUSINESS 24/7", font=f2, fill=YELLOW)

fsub = ImageFont.truetype(FONT_BOLD, 40)
d.text((TX, 262), "Lead Gen \u2022 CRM \u2022 Follow-Up", font=fsub, fill=CYAN)

d.rectangle([TX, 332, TX + 220, 338], fill="#f59e0b")

fpt = ImageFont.truetype(FONT_REG, 30)
pts = ["\u2713 AI agents qualify & reply to every lead",
       "\u2713 CRM + follow-up run on autopilot",
       "\u2713 Your business works while you sleep"]
y = 372
for p in pts:
    d.text((TX + 6, y), p, font=fpt, fill=WHITE)
    y += 48

# ============ RIGHT: ROBOT / DASHBOARD ICON (x 915-1115, no text overlap) ============
CX, CY = 1015, 430

# --- dashboard panel with 3 bars ---
d.rounded_rectangle([CX - 150, CY - 120, CX + 150, CY + 190], radius=18, fill=DARK_PANEL, outline=CYAN, width=4)
bars = [("Lead Gen", 0.55), ("CRM", 0.78), ("Follow-Up", 0.42)]
bx, by = CX - 118, CY - 90
for label, frac in bars:
    d.rectangle([bx, by, bx + 16, by + 120], fill="#21262d", outline=BORDER, width=2)
    hgt = int(120 * frac)
    d.rectangle([bx, by + 120 - hgt, bx + 16, by + 120], fill=CYAN if frac >= 0.6 else YELLOW)
    bx += 52

# --- robot head ---
rh_x0, rh_y0, rh_x1, rh_y1 = CX - 95, CY - 250, CX + 95, CY - 60
d.rounded_rectangle([rh_x0, rh_y0, rh_x1, rh_y1], radius=28, fill=DARK_PANEL, outline=YELLOW, width=5)
d.line([(CX, rh_y0 - 34), (CX, rh_y0 - 6)], fill=YELLOW, width=6)
d.ellipse([CX - 14, rh_y0 - 60, CX + 14, rh_y0 - 32], fill=YELLOW)
for ex in (CX - 45, CX + 45):
    d.ellipse([ex - 18, CY - 215, ex + 18, CY - 179], fill=CYAN)
    d.ellipse([ex - 8, CY - 205, ex + 8, CY - 189], fill=WHITE)
d.arc([CX - 35, CY - 195, CX + 35, CY - 130], start=20, end=160, fill=CYAN, width=5)
d.rounded_rectangle([rh_x0 - 26, CY - 205, rh_x0 - 6, CY - 175], radius=6, fill=YELLOW)
d.rounded_rectangle([rh_x1 + 6, CY - 205, rh_x1 + 26, CY - 175], radius=6, fill=YELLOW)

# ============ BOTTOM-LEFT: BADGE ============
badge_text = "FREE \u2192 quickkitai.com"
fb = ImageFont.truetype(FONT_BOLD, 40)
bb = d.textbbox((0, 0), badge_text, font=fb)
bw, bh = bb[2] - bb[0] + 56, bb[3] - bb[1] + 34
b_x, b_y = TX, H - 120
d.rounded_rectangle([b_x, b_y, b_x + bw, b_y + bh], radius=bh // 2, fill="#1c2333", outline=YELLOW, width=4)
d.text((b_x + 28, b_y + 14), badge_text, font=fb, fill=YELLOW)

img.save("/opt/data/quickkitai_mvp/social/thumb_final.png", "PNG")
print("saved OK")
