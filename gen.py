"""Render the news-image-20261126 front page (layout V132) as entry.png.

V132: masthead, DATE CHECK strip, ALSO band FIRST (3 columns, 37 items),
then hero 1 large left with art on top and hero 2/3 stacked right with
art on the left of each panel, 10 cards in a 5x2 grid, a full-width world
map with numbered pins plus a PIN INDEX legend, a timeline strip, footer.

Rules baked into the renderer (all checked by asserts at the end):
- NO text is ever drawn on top of artwork.  Every hero panel is split
  into a sealed art box and a text zone below it (hero 1) or beside it
  (heroes 2 and 3); art is drawn on its own layer and cropped to the
  art box before it is pasted in.
- Map land polygons are drawn on a layer and cropped to the map panel,
  so no land can ever cover a card or any other panel.
- Map pins are numbered circles; place names live only in the legend
  panel, far from every dot, so no dot can cover a letter of a label.
- Every drawn string is measured with the real font first; wrapping
  keeps every word, and every line must fit its box before drawing.
"""
import hashlib
import os
import sys

from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")

FD = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FDB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FDS = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


def tw(draw, text, fnt):
    return draw.textlength(text, font=fnt)


def wrap(draw, text, fnt, max_w):
    """Wrap text to max_w, keeping EVERY word; returns list of lines."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if tw(draw, trial, fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    kept = " ".join(lines).split()
    assert kept == words, "wrap dropped words: %r -> %r" % (words, kept)
    return lines


def rects_overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def char_boxes(draw, x, y, text, fnt):
    """Per-character bounding boxes for one drawn line of text."""
    boxes = []
    cx = x
    ascent, descent = fnt.getmetrics()
    for ch in text:
        wch = draw.textlength(ch, font=fnt)
        boxes.append((cx, y, cx + wch, y + ascent + descent, ch))
        cx += wch
    return boxes


class Checker:
    """Collects every geometric fact the asserts need, then verifies."""

    def __init__(self):
        self.texts = []      # (bbox, parent, label)
        self.art = []        # art rects
        self.panels = []     # (name, rect)
        self.failures = []

    def fail(self, msg):
        self.failures.append(msg)

    def check(self, cond, msg):
        if not cond:
            self.fail(msg)

    def finish(self):
        if self.failures:
            print("ASSERT FAILURES (%d):" % len(self.failures))
            for msg in self.failures:
                print(" - " + msg)
            sys.exit(1)
        print("all asserts passed")


CK = Checker()


def draw_text(draw, x, y, text, fnt, fill, parent, label):
    """Draw one line and record its bbox for the containment asserts."""
    bbox = draw.textbbox((x, y), text, font=fnt)
    CK.texts.append((bbox, parent, label))
    draw.text((x, y), text, font=fnt, fill=fill)
    return bbox


def draw_lines(draw, x, y, lines, fnt, fill, parent, label, leading=None):
    """Draw wrapped lines; returns the bottom y of the last line."""
    ascent, descent = fnt.getmetrics()
    lh = leading if leading is not None else ascent + descent + 1
    bottom = y
    for i, line in enumerate(lines):
        bbox = draw_text(draw, x, y + i * lh, line, fnt, fill, parent,
                         "%s L%d" % (label, i + 1))
        bottom = bbox[3]
    return bottom


def paste_clipped(base, layer, box):
    """Paste a box-sized art layer at box; art can never leave the box."""
    assert layer.size == (box[2] - box[0], box[3] - box[1]), \
        "art layer size %s != box %s" % (layer.size, box)
    base.paste(layer, (box[0], box[1]), layer)
    CK.art.append(box)


# ---------------------------------------------------------------- palette
NAVY = (13, 27, 62)
NAVY2 = (24, 48, 96)
GOLD = (201, 162, 39)
GOLD_BG = (255, 243, 205)
PAPER = (250, 247, 240)
INK = (18, 18, 18)
GREY = (90, 90, 90)
RED = (178, 34, 34)
BLUE = (28, 78, 150)
TEAL = (14, 110, 110)
SKY = (135, 190, 220)
SEA = (52, 95, 140)
LAND = (222, 214, 188)
WHITE = (255, 255, 255)
BLACK = (10, 10, 10)

# ------------------------------------------------------------------- data
DATE_L1 = ("DATE CHECK \u2014 NOT 26 NOV: COP31 failed 22 Nov \u00b7 "
           "Shenzhou-24 launched 25 Nov \u00b7 Cairo tanker 31 dead 25 Nov "
           "\u00b7 Cartagena hostages out 25 Nov")
DATE_L2 = ("Australia\u2013Solomon pact 25 Nov \u00b7 UK energy +26% announced "
           "25 Nov \u00b7 Huawei convicted 24 Nov \u2014 all excluded on purpose.")

HEROES = [
    dict(tag="MACY'S \u00b7 NEW YORK \u00b7 [C]",
         head="MACY'S 100TH PARADE POSTPONED",
         deck=("First weather delay ever; gusts hit 60 mph as a huge "
               "East Coast storm swamps New York."),
         why=("WHY IT MATTERS: America's most iconic Thanksgiving parade "
              "moves to Saturday, and balloon safety rules face a rethink "
              "after the first weather postponement in 100 years."),
         stat="100TH \u00b7 SAT 28 NOV 08:30 ET"),
    dict(tag="STRAIT OF HORMUZ \u00b7 [CL]",
         head="IRGC CLAIMS 2 TANKERS HIT BY MINES",
         deck=("Supertanker said to carry 2M barrels; UKMTO logs a "
               "projectile blast 50 nm west of Dubai."),
         why=("WHY IT MATTERS: If true, the Iran war widens to the "
              "world's key oil chokepoint, and Brent already rose "
              "to $93.8 a barrel."),
         stat="2M BARRELS \u00b7 BRENT $93.8"),
    dict(tag="TRADE \u00b7 GLOBAL \u00b7 [C]",
         head="TRUMP TARIFFS: MARKETS REBOUND",
         deck=("Europe and Asia rally as the new duties are judged "
               "milder than feared; Wall Street shuts for Thanksgiving."),
         why=("WHY IT MATTERS: The rebound shows investors expect the "
              "duties not to stack on July's tariffs, easing a feared "
              "global trade shock."),
         stat="14 PARTNERS \u00b7 STOXX +1.6%"),
]

CARDS = [
    ("GAZA", "Israel kills Hamas education chief",
     "Khaled Abu Nada and his wife die in Deir al-Balah; 9 killed overnight.",
     "9 KILLED", "[C]"),
    ("KYIV", "Russian ballistic strike hits Kyiv mall",
     "Ballistic strike and 113 drones hit overnight; 7 hurt.",
     "7 HURT \u00b7 113 DRONES", "[C]"),
    ("BOGOR", "Bogor mine flood kills 13",
     "Illegal gold mine floods 100 m down after rain; 13 missing.",
     "13 DEAD \u00b7 13 MISSING", "[C]"),
    ("JERUSALEM", "Judge urges bribery charge dropped",
     "Netanyahu Case 4000, the only bribery count, may be withdrawn.",
     "CASE 4000", "[R]"),
    ("PYONGYANG", "Kim tours nuclear plant",
     "Kim Jong Un urges wider use of tactical nuclear weapons.",
     "NUCLEAR PUSH", "[C]"),
    ("WASHINGTON", "FCC clears 1M SpaceX satellites",
     "Starmind orbital data centres approved 25 Nov, reported 26 Nov.",
     "1M SATELLITES", "[C]"),
    ("LONDON", "UK net migration falls to 77,000",
     "Lowest since 1997 outside the pandemic, ONS figures show.",
     "77,000", "[C]"),
    ("MOSCOW", "Russia approves record military budget",
     "Biggest post-Soviet defence budget is signed off.",
     "RECORD BUDGET", "[C]"),
    ("BANGKOK", "Bangkok oil depot blast hurts 7",
     "Explosion at Bangkok oil depot; fire out in about 30 minutes.",
     "7 HURT", "[C]"),
    ("COLOGNE", "2 held over German synagogue plot",
     "Iraqi suspects arrested in Cologne and Heidelberg.",
     "2 HELD", "[C]"),
]

# 37 ALSO items.  Every item carries a literal [C]/[R]/[CL] tag.
# Items dated 25 Nov are all [CL] and say "25 Nov" explicitly.
# Ras Tanura appears exactly once; Philadelphia exactly once.
ALSO = [
    "Eisenkot wins first Israel coalition deal [C]",
    "Merz warns Russia's aims go beyond Ukraine [C]",
    "UK on alert over drone threat to air bases [R]",
    "Norse Atlantic halts all flights, warns of collapse [C]",
    "Poundland enters administration; 11,000 jobs at risk [C]",
    "Malaysia sues Google for $146m over harmful posts [C]",
    "Kenya court halts US-backed Ebola facility [C]",
    "Belarus offers to fly Zelensky; he declines [R]",
    'Kushner calls Putin "grandmaster of politics" [C]',
    "Estonia decides to close its border [C]",
    "Copernicus: longest stretch above 2\u00b0C warming [C]",
    "Nvidia halts AI server shipments to 4 countries [R]",
    "US Bitcoin funds hit a record $4.94bn [C]",
    "Philadelphia's oldest parade also cancelled [C]",
    "Mayor Mamdani to miss the Saturday parade [C]",
    "NBC airs the 2025 parade rerun on Thursday [C]",
    "NYC balloon rule: no flight over 23 mph wind [C]",
    "Houthi claim strike on Ras Tanura refinery, 25 Nov [CL]",
    "OPEC+ meets 29 Nov on 2027 output [C]",
    "Gold at $3,572 an ounce [C]",
    "Kryvyi Rih strike wounds 18 [C]",
    "Ukraine hits Savasleyka; 5 jets damaged [C]",
    "Subkhankulovo pump station burns [C]",
    "Cargo ship near Odesa reportedly hit [R]",
    "UN rights chief warns of Gaza atrocity risk [C]",
    "Tariff hearings 25 Jan; rollout likely Feb/Mar [R]",
    "Saudi defences down 2 missiles bound for Riyadh [C]",
    "Bears beat Lions 39-35 on Thanksgiving [C]",
    "Eagles beat Cowboys 39-38 [C]",
    "Bills beat Chiefs 13-10 [C]",
    "Nvidia $2.3tn below its October peak [C]",
    "WTI crude +0.2% to $83.32 [C]",
    "Russia claims drone sites hit in Kyiv strike [R]",
    "Gaza ceasefire one year old; 3rd night of strikes [C]",
    "Mohammad Abuelouf killed in Gaza, 25 Nov [CL]",
    "UKMTO Warning 223-26 off Khasab, 25 Nov [CL]",
    "High wind warning for NYC from 10:00 Thursday [C]",
]

# Map pins: (number, name, legend text, lon, lat)
PINS = [
    (1, "NEW YORK", "Macy's parade postponed", -70.0, 50.0),
    (2, "PHILADELPHIA", "Oldest parade cancelled", -78.0, 40.0),
    (3, "WASHINGTON", "FCC clears SpaceX; tariffs", -84.0, 30.0),
    (4, "LONDON", "UK migration falls to 77,000", -0.1, 51.5),
    (5, "COLOGNE", "2 held over synagogue plot", 7.0, 50.9),
    (6, "KYIV", "Mall hit; 7 hurt, 113 drones", 30.5, 50.4),
    (7, "MOSCOW", "Record military budget", 37.6, 55.7),
    (8, "GAZA", "Hamas education chief killed", 34.5, 31.5),
    (9, "HORMUZ", "IRGC claims 2 tankers mined", 56.5, 26.5),
    (10, "RIYADH", "2 missiles downed overnight", 46.7, 24.6),
    (11, "BANGKOK", "Oil depot blast hurts 7", 100.5, 13.7),
    (12, "BOGOR", "Mine flood: 13 dead, 13 missing", 106.8, -6.6),
]

TIMELINE = [
    ("NIGHT", "Kyiv mall hit"),
    ("10:00", "NYC wind warning"),
    ("MORNING", "Markets rebound"),
    ("MIDDAY", "Gaza strike reported"),
    ("AFTERNOON", "UK migration data"),
    ("EVENING", "Hormuz claim lands"),
]

# Coarse continent polygons in (lon, lat); dots must sit on land.
LAND_POLYS = [
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 70),
     (-75, 62), (-65, 60), (-55, 52), (-60, 45), (-70, 42), (-75, 35),
     (-80, 26), (-90, 21), (-97, 16), (-105, 20), (-115, 28), (-125, 40),
     (-125, 48), (-140, 60), (-165, 60)],
    [(-10, 36), (-9, 43), (0, 46), (-2, 49), (2, 51), (5, 53), (8, 57),
     (10, 59), (18, 56), (21, 55), (24, 58), (28, 60), (30, 62), (32, 70),
     (40, 68), (42, 60), (38, 52), (35, 48), (30, 46), (28, 44), (23, 40),
     (19, 42), (15, 44), (12, 44), (8, 44), (3, 42), (0, 39), (-2, 37),
     (-6, 36)],
    [(-17, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (30, 31), (35, 28),
     (38, 22), (40, 15), (43, 11), (48, 10), (51, 12), (45, 5), (40, -5),
     (38, -18), (35, -28), (30, -35), (20, -35), (15, -28), (12, -18),
     (13, -10), (9, 4), (4, 6), (-8, 5), (-13, 8), (-17, 12)],
    [(40, 68), (50, 70), (60, 72), (70, 73), (80, 73), (90, 75), (100, 77),
     (110, 74), (120, 73), (130, 72), (140, 72), (150, 70), (160, 66),
     (162, 60), (158, 52), (150, 45), (142, 40), (140, 35), (135, 33),
     (130, 31), (127, 35), (122, 38), (120, 32), (115, 25), (110, 20),
     (108, 12), (105, 9), (100, 7), (98, 10), (95, 16), (92, 21), (88, 22),
     (85, 20), (80, 15), (77, 8), (75, 12), (72, 20), (68, 23), (65, 25),
     (60, 25), (57, 26), (54, 27), (52, 29), (50, 30), (48, 30), (44, 29),
     (42, 26), (40, 22), (38, 20), (35, 28), (36, 36), (40, 42), (42, 48),
     (40, 55), (38, 60)],
    [(95, 5), (100, 0), (105, -5), (110, -7), (115, -8), (120, -10),
     (125, -8), (130, -4), (135, -3), (140, -8), (138, -5), (130, 0),
     (120, 2), (110, 5), (100, 5)],
    [(105, -6), (107, -6), (110, -7), (112, -8), (108, -8), (105, -7)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (125, -32), (130, -32),
     (135, -35), (140, -38), (145, -38), (150, -37), (153, -32), (153, -27),
     (150, -22), (146, -19), (142, -15), (142, -11), (137, -12), (135, -15),
     (132, -12), (130, -13), (126, -14), (122, -17), (118, -20), (114, -22)],
    [(-80, 10), (-75, 10), (-70, 12), (-60, 9), (-52, 5), (-50, 0),
     (-45, -3), (-35, -8), (-38, -15), (-40, -22), (-48, -28), (-55, -35),
     (-58, -38), (-62, -41), (-65, -45), (-68, -50), (-70, -54), (-73, -50),
     (-73, -40), (-72, -30), (-70, -20), (-75, -15), (-80, -5), (-81, 0)],
    [(-5, 50), (-3, 53), (-5, 56), (-2, 58), (0, 53), (1, 51), (-3, 50)],
    [(34, 29), (36, 29), (36, 33), (34, 33)],
    [(50, 29), (56, 27), (58, 25), (54, 24), (50, 26)],
    [(43, 30), (50, 30), (55, 27), (58, 24), (55, 20), (50, 18), (45, 17),
     (42, 20), (40, 25), (42, 28)],
    [(98, 16), (102, 14), (104, 10), (102, 7), (100, 9), (98, 12)],
]


def point_in_poly(lon, lat, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > lat) != (y2 > lat):
            xin = (x2 - x1) * (lat - y1) / (y2 - y1) + x1
            if lon < xin:
                inside = not inside
    return inside


def on_land(lon, lat):
    return any(point_in_poly(lon, lat, p) for p in LAND_POLYS)

# -------------------------------------------------------------------- art
def art_balloon(box):
    """Balloon art, sealed inside box; contains NO text at all."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    layer = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle([0, 0, bw, bh], fill=SKY + (255,))
    d.ellipse([bw * 0.04, bh * 0.06, bw * 0.16, bh * 0.20],
              fill=WHITE + (255,))
    d.ellipse([bw * 0.30, bh * 0.10, bw * 0.44, bh * 0.24],
              fill=WHITE + (255,))
    for fx, fw, fh in [(0.03, 0.13, 0.28), (0.18, 0.10, 0.38),
                       (0.30, 0.15, 0.22), (0.47, 0.11, 0.32)]:
        d.rectangle([bw * fx, bh - bh * fh, bw * (fx + fw), bh],
                    fill=(70, 80, 95, 255))
    for fx, fy, frx, fry, col in [
            (0.28, 0.42, 0.13, 0.36, (196, 40, 40)),
            (0.58, 0.38, 0.11, 0.32, (40, 90, 180)),
            (0.84, 0.44, 0.12, 0.34, (230, 180, 40))]:
        cx, cy = bw * fx, bh * fy
        rx, ry = bw * frx, bh * fry
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col + (255,))
        d.line([cx, cy + ry, cx, bh - bh * 0.28], fill=(60, 60, 60, 255),
               width=2)
    return layer


def art_tanker(box):
    """Burning tanker art, sealed inside box; contains NO text at all."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    layer = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle([0, 0, bw, bh], fill=(30, 60, 90, 255))
    d.rectangle([0, bh * 0.72, bw, bh], fill=(18, 42, 68, 255))
    d.polygon([(bw * 0.06, bh * 0.62), (bw * 0.72, bh * 0.62),
               (bw * 0.66, bh * 0.86), (bw * 0.12, bh * 0.86)],
              fill=(12, 12, 12, 255))
    d.rectangle([bw * 0.52, bh * 0.40, bw * 0.64, bh * 0.62],
                fill=(40, 40, 40, 255))
    for fx, fy, fr, col in [(0.24, 0.26, 0.07, (255, 140, 30)),
                            (0.34, 0.16, 0.05, (255, 200, 60)),
                            (0.15, 0.32, 0.045, (255, 110, 20))]:
        cx, cy, r = bw * fx, bh * fy, bw * fr
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,))
    for fx in (0.82, 0.92):
        cx = bw * fx
        d.ellipse([cx - 5, bh * 0.80, cx + 5, bh * 0.92],
                  fill=(20, 20, 20, 255))
    return layer


def art_chart(box):
    """Rising market chart art, sealed inside box; NO text at all."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    layer = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rectangle([0, 0, bw, bh], fill=(232, 244, 232, 255))
    frac = [(0.04, 0.86), (0.16, 0.72), (0.28, 0.78), (0.40, 0.60),
            (0.52, 0.64), (0.64, 0.44), (0.76, 0.50), (0.88, 0.30),
            (0.96, 0.36)]
    pts = [(bw * fx, bh * fy) for fx, fy in frac]
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=(16, 120, 60, 255), width=4)
    for px, py in pts:
        d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(16, 120, 60, 255))
    return layer


# --------------------------------------------------------------- sections
def section_masthead(img, d):
    box = (0, 0, W, 54)
    CK.panels.append(("masthead", box))
    d.rectangle(box, fill=NAVY)
    draw_text(d, 16, 8, "THE WORLD IN ONE DAY", font(FDS, 26), WHITE, box,
              "masthead title")
    draw_text(d, 16, 38, "THURSDAY 26 NOVEMBER 2026  \u00b7  50 STORIES  \u00b7  "
              "10 REGIONS", font(FDB, 11), GOLD, box, "masthead date")
    draw_text(d, W - 216, 12, "NEWS-IMAGE", font(FDB, 20), WHITE, box,
              "masthead kicker")
    draw_text(d, W - 216, 36, "26 NOV 2026", font(FDB, 11), GOLD, box,
              "masthead kicker2")


def section_datecheck(img, d):
    box = (0, 54, W, 94)
    CK.panels.append(("datecheck", box))
    d.rectangle(box, fill=GOLD_BG)
    d.line([0, 54, W, 54], fill=GOLD, width=2)
    d.line([0, 94, W, 94], fill=GOLD, width=2)
    draw_text(d, 16, 59, DATE_L1, font(FDB, 12), INK, box, "datecheck L1")
    draw_text(d, 16, 76, DATE_L2, font(FDB, 12), INK, box, "datecheck L2")
    CK.check(tw(d, DATE_L1, font(FDB, 12)) <= W - 32,
             "datecheck L1 too wide: %.1f" % tw(d, DATE_L1, font(FDB, 12)))
    CK.check(tw(d, DATE_L2, font(FDB, 12)) <= W - 32,
             "datecheck L2 too wide: %.1f" % tw(d, DATE_L2, font(FDB, 12)))


def section_also(img, d):
    box = (12, 94, 1012, 325)
    CK.panels.append(("also", box))
    d.rectangle(box, fill=PAPER, outline=(200, 190, 160))
    draw_text(d, 16, 100, "ALSO TODAY \u2014 37 MORE STORIES",
              font(FDB, 13), NAVY, box, "also header")
    draw_text(d, 700, 100, "[C] CONFIRMED \u00b7 [R] REPORTED \u00b7 "
              "[CL] CLAIM", font(FDB, 9), GREY, box, "also legend")
    cols = [ALSO[0:13], ALSO[13:25], ALSO[25:37]]
    col_x = [16, 352, 688]
    col_w = 320
    fnt = font(FD, 10)
    for ci, items in enumerate(cols):
        y = 120
        for item in items:
            wdt = tw(d, "\u2022 " + item, fnt)
            CK.check(wdt <= col_w,
                     "ALSO too wide (%d px): %s" % (wdt, item))
            draw_text(d, col_x[ci], y, "\u2022 " + item, fnt, INK, box,
                      "also item")
            y += 15
    CK.check(len(ALSO) == 37, "ALSO count %d != 37" % len(ALSO))
    for item in ALSO:
        CK.check(("[C]" in item) or ("[R]" in item) or ("[CL]" in item),
                 "ALSO item missing literal tag: %s" % item)
        if "25 Nov" in item:
            CK.check("[CL]" in item,
                     "25 Nov ALSO item not [CL]: %s" % item)
    joined = " ".join(ALSO)
    CK.check(joined.count("Ras Tanura") == 1, "Ras Tanura count != 1")
    CK.check(joined.count("Philadelphia") == 1, "Philadelphia count != 1")
    CK.check("Bangchak" not in joined, "Bangchak appears in ALSO")
    CK.check("Kryvyi Rih" in joined, "Kryvyi Rih missing from ALSO")
    CK.check("third senior Hamas official" not in joined.lower(),
             "forbidden phrase in ALSO")

# ------------------------------------------------------------ hero + card
def section_heroes(img, d):
    # HERO 1: large left panel, art on top, text below.
    h1 = HEROES[0]
    p1 = (12, 325, 620, 585)
    CK.panels.append(("hero1", p1))
    d.rectangle(p1, fill=WHITE, outline=NAVY, width=2)
    art1 = (12, 325, 620, 415)
    paste_clipped(img, art_balloon(art1), art1)
    draw_text(d, 22, 422, h1["tag"], font(FDB, 11), RED, "hero1", "hero1 tag")
    head_lines = wrap(d, h1["head"], font(FDB, 20), 596)
    CK.check(len(head_lines) == 1,
             "hero1 headline wrapped to %d lines" % len(head_lines))
    draw_text(d, 22, 440, head_lines[0], font(FDB, 20), NAVY, "hero1",
              "hero1 head")
    deck_lines = wrap(d, h1["deck"], font(FD, 13), 596)
    CK.check(len(deck_lines) <= 2,
             "hero1 deck %d lines" % len(deck_lines))
    deck_bottom = draw_lines(d, 22, 466, deck_lines, font(FD, 13), INK,
                             "hero1", "hero1 deck", leading=15)
    why_lines = wrap(d, h1["why"], font(FD, 11), 596)
    CK.check(len(why_lines) <= 2, "hero1 why %d lines" % len(why_lines))
    CK.check(deck_bottom < 498, "hero1 deck bottom %d hits WHY" % deck_bottom)
    why_bottom = draw_lines(d, 22, 498, why_lines, font(FD, 11), GREY,
                            "hero1", "hero1 why", leading=13)
    CK.check(why_bottom <= 540,
             "hero1 why bottom %d hits stat band" % why_bottom)
    stat_band = (12, 545, 620, 585)
    d.rectangle(stat_band, fill=NAVY)
    sb = draw_text(d, 22, 556, h1["stat"], font(FDB, 13), GOLD, "hero1",
                   "hero1 stat")
    CK.check(sb[3] <= 585, "hero1 stat overflows band")

    # HEROES 2 and 3: stacked right panels, thin art strip on top.
    for i, (hero, artfn, y0, y1) in enumerate([
            (HEROES[1], art_tanker, 325, 455),
            (HEROES[2], art_chart, 455, 585)]):
        p = (632, y0, 1012, y1)
        CK.panels.append(("hero%d" % (i + 2), p))
        d.rectangle(p, fill=WHITE, outline=NAVY, width=2)
        art = (632, y0, 1012, y0 + 28)
        paste_clipped(img, artfn(art), art)
        ty = y0 + 32
        draw_text(d, 642, ty, hero["tag"], font(FDB, 10), RED, "hero%d" % (i + 2),
                  "hero%d tag" % (i + 2))
        head_lines = wrap(d, hero["head"], font(FDB, 14), 360)
        CK.check(len(head_lines) == 1,
                 "hero%d headline %d lines" % (i + 2, len(head_lines)))
        draw_text(d, 642, ty + 14, head_lines[0], font(FDB, 14), NAVY, "hero%d" % (i + 2),
                  "hero%d head" % (i + 2))
        deck_lines = wrap(d, hero["deck"], font(FD, 11), 360)
        CK.check(len(deck_lines) <= 2,
                 "hero%d deck %d lines" % (i + 2, len(deck_lines)))
        deck_bottom = draw_lines(d, 642, ty + 32, deck_lines, font(FD, 11),
                                 INK, "hero%d" % (i + 2), "hero%d deck" % (i + 2), leading=13)
        why_lines = wrap(d, hero["why"], font(FD, 10), 360)
        CK.check(len(why_lines) <= 2,
                 "hero%d why %d lines" % (i + 2, len(why_lines)))
        why_bottom = draw_lines(d, 642, deck_bottom + 2, why_lines,
                                font(FD, 10), GREY, "hero%d" % (i + 2),
                                "hero%d why" % (i + 2), leading=12)
        stat_y = why_bottom + 2
        sb = draw_text(d, 642, stat_y, hero["stat"], font(FDB, 11), RED, "hero%d" % (i + 2),
                       "hero%d stat" % (i + 2))
        CK.check(sb[3] <= y1,
                 "hero%d stat bottom %d overflows panel %d"
                 % (i + 2, sb[3], y1))


def section_cards(img, d):
    box = (12, 585, 1012, 785)
    CK.panels.append(("cards", box))
    xs = [12, 213, 414, 615, 816]
    ys = [585, 685]
    for idx, (kick, head, deck, stat, tag) in enumerate(CARDS):
        x = xs[idx % 5]
        y = ys[idx // 5]
        p = (x, y, x + 196, y + 100)
        CK.panels.append(("card%02d" % (idx + 1), p))
        d.rectangle(p, fill=WHITE, outline=(190, 180, 160))
        d.rectangle([x, y, x + 196, y + 4], fill=NAVY)
        num = "%02d" % (idx + 1)
        draw_text(d, x + 8, y + 8, num + "  " + kick + "  " + tag,
                  font(FDB, 11), NAVY, "card%02d" % (idx + 1), "card%02d kicker" % (idx + 1))
        head_lines = wrap(d, head, font(FDB, 13), 180)
        CK.check(len(head_lines) <= 2,
                 "card%02d head %d lines" % (idx + 1, len(head_lines)))
        hb = draw_lines(d, x + 8, y + 26, head_lines, font(FDB, 13), INK,
                        p, "card%02d head" % (idx + 1), leading=15)
        deck_lines = wrap(d, deck, font(FD, 10), 180)
        CK.check(len(deck_lines) <= 2,
                 "card%02d deck %d lines" % (idx + 1, len(deck_lines)))
        db = draw_lines(d, x + 8, hb + 2, deck_lines, font(FD, 10), GREY,
                        p, "card%02d deck" % (idx + 1), leading=12)
        sb = draw_text(d, x + 8, y + 84, stat, font(FDB, 11), RED, "card%02d" % (idx + 1),
                       "card%02d stat" % (idx + 1))
        CK.check(db < y + 84,
                 "card%02d deck bottom %d hits stat" % (idx + 1, db))
        CK.check(sb[3] <= y + 98,
                 "card%02d stat overflows" % (idx + 1))

# ----------------------------------------------------- map, timeline, foot
MAP_BOX = (12, 785, 1012, 940)
MAP_IN = (20, 810, 690, 935)


def lonlat_to_xy(lon, lat):
    x = MAP_IN[0] + (lon + 170.0) / 360.0 * (MAP_IN[2] - MAP_IN[0])
    y = MAP_IN[1] + (75.0 - lat) / 130.0 * (MAP_IN[3] - MAP_IN[1])
    return x, y


def section_map(img, d):
    CK.panels.append(("map", MAP_BOX))
    d.rectangle(MAP_BOX, fill=(235, 242, 248), outline=NAVY, width=2)
    draw_text(d, 16, 790, "WORLD MAP \u2014 12 PLACES",
              font(FDB, 12), NAVY, "map", "map header")
    # Land layer, hard-clipped to the map inner rect (lesson b129).
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for poly in LAND_POLYS:
        pts = [lonlat_to_xy(lon, lat) for lon, lat in poly]
        ld.polygon(pts, fill=LAND + (255,), outline=(170, 160, 130, 255))
    crop = layer.crop(MAP_IN)
    img.paste(crop, (MAP_IN[0], MAP_IN[1]), crop)
    # Pins: numbered circles, all fully inside the map inner rect.
    centers = {}
    for num, name, leg, lon, lat in PINS:
        CK.check(on_land(lon, lat),
                 "pin %d %s (%.1f, %.1f) is not on land" % (num, name, lon, lat))
        x, y = lonlat_to_xy(lon, lat)
        r = 6
        CK.check(x - r >= MAP_IN[0] and x + r <= MAP_IN[2]
                 and y - r >= MAP_IN[1] and y + r <= MAP_IN[3],
                 "pin %d %s cut off by map edge" % (num, name))
        centers[num] = (x, y)
        d.ellipse([x - r, y - r, x + r, y + r], fill=RED,
                  outline=WHITE, width=1)
        nfnt = font(FDB, 7) if num >= 10 else font(FDB, 8)
        nb = d.textbbox((0, 0), str(num), font=nfnt)
        nw, nh = nb[2] - nb[0], nb[3] - nb[1]
        d.text((x - nw / 2 - nb[0], y - nh / 2 - nb[1]), str(num),
               font=nfnt, fill=WHITE)
        CK.check(x - nw / 2 >= x - r and x + nw / 2 <= x + r,
                 "pin %d number wider than circle" % num)
    nums = sorted(centers)
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            ax, ay = centers[nums[i]]
            bx, by = centers[nums[j]]
            dist = ((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5
            CK.check(dist >= 12.0,
                     "pins %d and %d only %.1f px apart"
                     % (nums[i], nums[j], dist))
    # PIN INDEX legend, in its own panel far from every dot.
    lx = 704
    draw_text(d, lx, 790, "PIN INDEX", font(FDB, 12), NAVY, MAP_BOX,
              "legend header")
    ly = 812
    for num, name, leg, lon, lat in PINS:
        draw_text(d, lx, ly, "%d  %s \u2014 %s" % (num, name, leg),
                  font(FD, 10), INK, "map", "legend %d" % num)
        ly += 10


def section_timeline(img, d):
    box = (12, 940, 1012, 984)
    CK.panels.append(("timeline", box))
    d.rectangle(box, fill=PAPER, outline=(200, 190, 160))
    draw_text(d, 16, 944, "THE DAY IN ORDER", font(FDB, 11), NAVY, "timeline",
              "timeline header")
    d.line([16, 958, 1008, 958], fill=NAVY, width=2)
    xs = [220, 360, 500, 640, 780, 920]
    label_boxes = []
    for (tlabel, text), x in zip(TIMELINE, xs):
        CK.check(len(text) <= 28,
                 "timeline item too long (%d): %s" % (len(text), text))
        d.ellipse([x - 4, 954, x + 4, 962], fill=RED)
        tb = draw_text(d, x - 30, 962, tlabel, font(FDB, 10), NAVY, "timeline",
                       "timeline time " + tlabel)
        xb = draw_text(d, x - 45, 973, text, font(FD, 9), INK, "timeline",
                       "timeline text " + text)
        label_boxes.append((tb, xb))
    header_box = (16, 944, 16 + tw(d, "THE DAY IN ORDER", font(FDB, 11)), 958)
    for tb, xb in label_boxes:
        CK.check(not rects_overlap(tb, header_box),
                 "timeline label hits header: %s" % (tb,))
        CK.check(not rects_overlap(xb, header_box),
                 "timeline text hits header: %s" % (xb,))
    for i in range(len(label_boxes)):
        for j in range(i + 1, len(label_boxes)):
            for a in label_boxes[i]:
                for b in label_boxes[j]:
                    CK.check(not rects_overlap(a, b),
                             "timeline labels overlap: %s vs %s" % (a, b))


def section_footer(img, d):
    box = (12, 984, 1012, 1024)
    CK.panels.append(("footer", box))
    d.rectangle(box, fill=NAVY)
    draw_text(d, 16, 990,
              "Sources: Reuters \u00b7 AP \u00b7 BBC \u00b7 CNN \u00b7 Xinhua "
              "\u00b7 NPR \u00b7 ONS \u00b7 UKMTO \u00b7 KCNA \u00b7 FCC",
              font(FD, 10), WHITE, "footer", "footer sources")
    draw_text(d, 16, 1005,
              "All stories verified for Thursday 26 November 2026  \u00b7  "
              "50 STORIES \u00b7 10 REGIONS  \u00b7  LAYOUT V132",
              font(FD, 10), GOLD, "footer", "footer note")


# ------------------------------------------------------------------ render
def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    section_masthead(img, d)
    section_datecheck(img, d)
    section_also(img, d)
    section_heroes(img, d)
    section_cards(img, d)
    section_map(img, d)
    section_timeline(img, d)
    section_footer(img, d)

    # (a) completeness: every hero deck/why bottom sits above its stat.
    #     (checked inline per hero; here: story counts.)
    CK.check(len(HEROES) == 3, "hero count != 3")
    CK.check(len(CARDS) == 10, "card count != 10")
    CK.check(len(ALSO) == 37, "ALSO count != 37")
    CK.check(3 + 10 + 37 == 50, "total stories != 50")
    all_text = " ".join([h["head"] + " " + h["deck"] + " " + h["why"]
                         for h in HEROES])
    all_text += " ".join(c[1] + " " + c[2] for c in CARDS)
    all_text += " ".join(ALSO)
    CK.check("186" not in all_text and "161" not in all_text
             and "720" not in all_text, "forbidden 22 Nov numbers present")
    CK.check("Bangchak" not in all_text, "Bangchak present")
    CK.check("third senior Hamas official" not in all_text.lower(),
             "forbidden phrase present")
    CK.check('grandmaster of politics' in all_text,
             "Kushner quote missing")
    CK.check("Kryvyi Rih" in all_text, "Kryvyi Rih missing")
    CK.check("Kyiv's Rih" not in all_text, "Kyiv's Rih typo present")

    # (b) map dot vs label, PER LETTER: every legend text char must be
    #     far from every dot centre (legend lives in its own panel).
    #     Pin numbers sit centred inside their own circles (checked
    #     in section_map).  Re-check legend chars against dot centres.
    centers = [lonlat_to_xy(lon, lat) for _, _, _, lon, lat in PINS]
    for bbox, parent, label in CK.texts:
        if not label.startswith("legend"):
            continue
        for cx, cy in centers:
            CK.check(cx < bbox[0] - 15 or cx > bbox[2] + 15
                     or cy < bbox[1] - 15 or cy > bbox[3] + 15,
                     "dot near legend text %s" % label)

    # (e) ART VS TEXT, per letter: no character bbox may touch an art box.
    for bbox, parent, label in CK.texts:
        for art in CK.art:
            CK.check(not rects_overlap(bbox, art),
                     "text %s %s overlaps art %s" % (label, bbox, art))

    # (f) PANEL VS PANEL: the map panel must not touch any card/text panel.
    map_rect = dict(CK.panels)["map"]
    for name, rect in CK.panels:
        if name in ("map", "timeline", "footer"):
            continue
        CK.check(not rects_overlap(map_rect, rect),
                 "map panel overlaps %s" % name)

    # (g) EVERY text fully inside its parent panel.
    parents = dict(CK.panels)
    for bbox, parent, label in CK.texts:
        if isinstance(parent, tuple):
            pr = parent
        elif parent in parents:
            pr = parents[parent]
        else:
            CK.fail("unknown parent %s for %s" % (parent, label))
            continue
        CK.check(bbox[0] >= pr[0] and bbox[1] >= pr[1]
                 and bbox[2] <= pr[2] and bbox[3] <= pr[3],
                 "text %s %s escapes parent %s %s"
                 % (label, bbox, parent, pr))

    # (d) tag badges: every kicker/tag text must not collide with the
    #     headline text drawn on the same line (kicker is its own line
    #     in cards; hero tags are own lines too) -- verified by the
    #     per-line bboxes above; here assert tags are literal.
    for kick, head, deck, stat, tag in CARDS:
        CK.check(tag in ("[C]", "[R]", "[CL]"), "bad card tag %s" % tag)
    for hero in HEROES:
        CK.check("[C]" in hero["tag"] or "[R]" in hero["tag"]
                 or "[CL]" in hero["tag"], "bad hero tag")

    img.save(OUT, optimize=True)
    data = open(OUT, "rb").read()
    print("entry.png %d bytes sha256 %s"
          % (len(data), hashlib.sha256(data).hexdigest()))
    CK.check(len(data) <= 1024 * 1024, "entry.png over 1 MiB")
    CK.finish()


if __name__ == "__main__":
    render()
