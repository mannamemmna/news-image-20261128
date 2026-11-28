#!/usr/bin/env python3
"""Front page of The World Dispatch, world edition, Saturday 28 November 2026.

Draws one 1024x1024 PNG that sums the day's world news:

  masthead -> date band -> hero story (with a drawn Gulf-of-Hormuz schematic
  and a claims legend) -> three front stories in the right rail -> an
  hour-by-hour wire of the last 24 hours -> four regional columns -> a markets
  strip -> an in-brief footer.

Deterministic by construction: no clock, no RNG, no network, no file reads.
Every mark is a Pillow primitive placed from the copy table below, so the same
copy always gives the same bytes.  The layout guard at the bottom of this file
runs inside the render and refuses to finish on an overflow, a band collision
or a line of text that escapes its column -- a page that is 1px too tall fails
here rather than shipping as a clipped image.
"""

from PIL import Image, ImageDraw, ImageFont
import math

W = 1024
H = 1024

# ---------------------------------------------------------------- palette ----
BG = (10, 13, 18)
PANEL = (19, 25, 33)
PANEL_D = (14, 19, 26)
WATER = (15, 29, 43)
LAND = (31, 40, 50)
INK = (244, 240, 231)
INK_DIM = (150, 162, 176)
INK_FAINT = (106, 118, 132)
RULE = (56, 67, 80)
RED = (226, 62, 42)
AMBER = (243, 178, 52)
CYAN = (92, 168, 208)
GREEN = (104, 186, 124)
SEA_INK = (196, 216, 232)

SERIF = "serif"
SERIF_B = "serif_b"
SANS = "sans"
SANS_B = "sans_b"
MONO = "mono"

_FONT_DIRS = [
    "/usr/share/fonts/truetype/dejavu",
    "/usr/share/fonts/dejavu",
    "/usr/share/fonts/TTF",
]
_FILES = {
    SERIF: "DejaVuSerif.ttf",
    SERIF_B: "DejaVuSerif-Bold.ttf",
    SANS: "DejaVuSans.ttf",
    SANS_B: "DejaVuSans-Bold.ttf",
    MONO: "DejaVuSansMono.ttf",
}
_cache = {}


def font(kind, size):
    """Resolve a font family once, from the first directory that has it."""
    key = (kind, size)
    if key in _cache:
        return _cache[key]
    path = _FILES.get(kind)
    for d in _FONT_DIRS:
        try:
            f = ImageFont.truetype(d + "/" + path, size)
            _cache[key] = f
            return f
        except OSError:
            continue
    f = ImageFont.load_default()
    _cache[key] = f
    return f


# --------------------------------------------------------------- layout QA ----
class QA:
    """Geometry guard.  Bands may not overlap or leave the page, and no line of
    text may escape the column it was handed."""

    def __init__(self):
        self.bands = []
        self.problems = []

    def band(self, tag, x0, y0, x1, y1):
        if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
            self.problems.append("band %s off the page: %s" % (tag, (x0, y0, x1, y1)))
        for t, bx0, by0, bx1, by1 in self.bands:
            if bx0 < x1 and x0 < bx1 and by0 < y1 and y0 < by1:
                self.problems.append("bands overlap: %s / %s" % (tag, t))
        self.bands.append((tag, x0, y0, x1, y1))

    def text(self, tag, bbox, box):
        x0, y0, x1, y1 = bbox
        cx0, cy0, cx1, cy1 = box
        if x1 > cx1 + 1 or y1 > cy1 + 1 or x0 < cx0 - 1 or y0 < cy0 - 1:
            self.problems.append("text %s escapes its column: %s not inside %s"
                                 % (tag, (round(x0), round(y0), round(x1), round(y1)),
                                    (round(cx0), round(cy0), round(cx1), round(cy1))))

    def contain(self, tag, box, parent):
        """Shapes are marks too: a drawn panel that runs past its band lands on
        the next band, which dark fills hide from any ink-density check."""
        x0, y0, x1, y1 = box
        px0, py0, px1, py1 = parent
        if x1 > px1 or y1 > py1 or x0 < px0 or y0 < py0:
            self.problems.append("drawn %s escapes its band: %s not inside %s"
                                 % (tag, (round(x0), round(y0), round(x1), round(y1)),
                                    (round(px0), round(py0), round(px1), round(py1))))

    def report(self):
        if self.problems:
            raise SystemExit("LAYOUT QA FAILED:\n  " + "\n  ".join(self.problems))


QA_PAGE = QA()


# ------------------------------------------------------------------ text ------
def wrap(draw, s, fnt, maxw):
    """Greedy word wrap; never returns a line wider than maxw."""
    lines = []
    for para in s.split("\n"):
        line = ""
        for word in para.split():
            cand = (line + " " + word).strip()
            if draw.textlength(cand, font=fnt) <= maxw:
                line = cand
            else:
                if line:
                    lines.append(line)
                line = word
        lines.append(line)
    return lines


def fit(d, s, kind, size, maxw, floor=9):
    """Shrink a single line until it fits its column; returns font and size.
    A line that still does not fit at the floor is a copy defect, so it is
    recorded rather than drawn over the neighbour."""
    while size > floor and d.textlength(s, font=font(kind, size)) > maxw:
        size -= 1
    if d.textlength(s, font=font(kind, size)) > maxw:
        QA_PAGE.problems.append("line does not fit even at %dpx: '%s'" % (floor, s))
    return font(kind, size), size


def say(d, xy, s, kind, size, fill, box, tag, anchor="la"):
    """One line of text, checked against the band it belongs to."""
    f = font(kind, size) if isinstance(size, int) else size
    d.text(xy, s, font=f, fill=fill, anchor=anchor)
    QA_PAGE.text(tag, d.textbbox(xy, s, font=f, anchor=anchor), box)


def para(d, xy, s, kind, size, fill, maxw, lh, box, tag, limit=99):
    """A wrapped paragraph.  Returns the height it took.  Dropping a line is a
    defect, not a layout trick: if the copy needs more lines than `limit`, the
    guard records it and the render refuses to finish."""
    f = font(kind, size) if isinstance(size, int) else size
    all_lines = wrap(d, s, f, maxw)
    lines = all_lines[:limit]
    if len(all_lines) > limit:
        QA_PAGE.problems.append("text %s truncated: '%s' lost %d line(s): %s"
                                % (tag, s[:40], len(all_lines) - limit,
                                   " ".join(all_lines[limit:])))
    y = xy[1]
    for i, line in enumerate(lines):
        d.text((xy[0], y), line, font=f, fill=fill)
        QA_PAGE.text("%s:%d" % (tag, i), d.textbbox((xy[0], y), line, font=f), box)
        y += lh
    return y - xy[1]


def hr(d, x0, y, x1, fill=RULE, w=1):
    d.line([(x0, y), (x1, y)], fill=fill, width=w)


def vr(d, x, y0, y1, fill=RULE):
    d.line([(x, y0), (x, y1)], fill=fill)


# -------------------------------------------------------------------- copy ----
MASTHEAD = "THE WORLD DISPATCH"
DATE_BIG = "SATURDAY 28 NOVEMBER 2026"
DATE_SIDE_A = "49 STORIES \u00b7 9 REGIONS \u00b7 6 CONTINENTS"
DATE_SIDE_B = ("DAY CHECK \u00b7 filed 24\u201328 November 2026 \u00b7 hero, wire and sidebars all "
               "filed Friday the 27th or Saturday the 28th")

HERO_KICKER = "HERO \u00b7 THE GULF STANDOFF"
HERO_HEAD = "US DISABLES A BLOCKADE RUNNER; IRAN VOWS TO BREAK IT"
HERO_DEK = ("Central Command says an aircraft disabled the Palau-flagged M/V Pacific Archer in "
            "the Gulf of Oman on Thursday: precision munitions at the stern, crew unhurt. "
            "Tehran's answer came Saturday, in its own state media \u2014 supreme-leader adviser "
            "Mokhber: \u201cneither will the Strait of Hormuz be reopened, nor will we allow the "
            "blockade to remain in place\u201d \u2014 with the IRGC navy chief calling the \u201czero "
            "hour\u201d to break it imminent.")
HERO_STAMP = "SOURCES: CENTCOM \u00b7 REUTERS \u00b7 AP \u00b7 TVNZ \u00b7 DAWN SAT 28 \u00b7 AJEL SAT 28 \u00b7 FRI 22:13Z"

CLAIMS = [
    ("US", CYAN, "blockade of Iranian ports reinstated 14 July"),
    ("IRAN", RED, "IRGC: action \u201cin air and at sea\u201d"),
    ("ITALY", AMBER, "Kuwait drone \u201cmade in Iran\u201d \u2014 Tajani"),
    ("KUWAIT", INK, "protest note cites Resolution 2817"),
    ("SAUDI", GREEN, "PIF tower hit again, 11 injured"),
    ("OIL", AMBER, "Brent $95.44; Hormuz mines claimed"),
]

RAIL = [
    ("SPAIN VOTES TOMORROW", RED,
     "Campaign shut Friday: S\u00e1nchez before 12,000 in Madrid, Feij\u00f3o in Seville, Abascal in a "
     "Valencia bullring. Polls have the PP first; whether PP and Vox reach 176 of 350 is "
     "the whole question.",
     "BBC \u00b7 AFP \u00b7 EFE \u00b7 POLITICO \u00b7 VOTING SUN 29 NOV"),
    ("KYIV SENDS A BLACK SEA TRUCE", AMBER,
     "\u201cWe are ready for a ceasefire,\u201d Sybiha says, to move grain again; India, "
     "T\u00fcrkiye and Egypt mediate. Moscow wants oil written into the terms.",
     "AFP \u00b7 RFE/RL \u00b7 AL JAZEERA \u00b7 FRI 23:05Z CET"),
    ("WELLINGTON AT 65 OF 130", CYAN,
     "The final count costs Luxon two seats. Qiulae Wong's seven Opportunity MPs "
     "now decide who governs New Zealand \u2014 or whether it votes again.",
     "AP \u00b7 RNZ \u00b7 AFP \u00b7 SAT 28 NOV FRONT PAGE"),
]

WIRE = [
    ("19:22Z", "Reuters: Air Force \u2018Cloud One\u2019 breached"),
    ("19:25Z", "Putin flags the Yasen-M submarine Perm"),
    ("20:11Z", "Wall Street ends higher, best week since '25"),
    ("20:25Z", "Canada's top court upholds Quebec symbols ban"),
    ("20:46Z", "Zelensky calls the Trump\u2013Putin tie \u201cstrange\u201d"),
    ("21:15Z", "Paraguay ex-minister arrested in bank row"),
    ("21:49Z", "M\u00e9lenchon demands \u201coverhaul\u201d of German ties"),
    ("22:09Z", "Kyiv submits its Black Sea ceasefire offer"),
    ("22:13Z", "CENTCOM: aircraft hit the blockade runner"),
    ("22:44Z", "Uganda to pull troops out of a DR Congo town"),
    ("23:00Z", "S&P revises France's outlook to negative"),
    ("23:01Z", "Ireland beat Australia to cap the sweep"),
    ("23:29Z", "Musetti double puts Italy into the Davis final"),
    ("00:01Z", "Lyon dropped from Australia's New Zealand squad"),
    ("01:00Z", "Asia desks open: BOJ hike bet, NZ deadlock"),
]

REGIONS = [
    ("AMERICAS", [
        ("East Coast storm cleanup",
         "AP \u00b7 SAT \u00b7 nearly 900,000 homes were dark after the Thanksgiving "
         "nor'easter; the Macy's parade moves to today"),
        ("Air Force cloud platform hit",
         "REUTERS \u00b7 FRI 19:22Z \u00b7 found during an upgrade; disruption across the "
         "platform, CIA intrusions alongside"),
        ("OpenAI sues Apple back",
         "FT \u00b7 N.D. Cal. \u00b7 Apple's suit said to lean on poached staff; OpenAI "
         "countersues over trade secrets; trial 19 Jul 2027"),
        ("Trump urged on Europe strikes",
         "AFP \u00b7 FRI \u00b7 Kushner relays Putin's nuclear message; Zelensky calls the "
         "tie 'strange' and waits on the truce"),
        ("Mexico and US act on cartels", ""),
    ]),
    ("EUROPE", [
        ("Spain votes tomorrow",
         "REUTERS \u00b7 SUN 29 \u00b7 PP near 31%, S\u00e1nchez 29%, Vox 18%; all but one "
         "poll puts PP plus Vox over 176 of 350 seats"),
        ("EU summit ends in acrimony",
         "AFP \u00b7 THU \u00b7 the \u20ac2tn pot for 2028\u201334; four walkouts over "
         "cuts; leaders back on 17 December"),
        ("Macron and Le Pen trade blows",
         "EURONEWS \u00b7 FRI \u00b7 'odd arrogance' against 'cheap political "
         "manoeuvre', over the same budget and the same vote"),
        ("UK migration at 77,000",
         "ONS \u00b7 THU \u00b7 the lowest since 1997 outside the pandemic, from 204,000 a "
         "year earlier; Burnham: Brexit only 'weakened' the border"),
    ]),
    ("MIDDLE EAST & AFRICA", [
        ("Kuwait summons Tehran",
         "AFP \u00b7 FRI \u00b7 two Italian Rheinmetall technicians killed, a Kuwaiti "
         "and a Pakistani hurt; Iran denies it"),
        ("Riyadh tower hit again",
         "REUTERS \u00b7 11 injured; the Mecca defence pact calls the raids 'heinous' "
         "as Riyadh strikes Sanaa and Taiz"),
        ("13 soldiers killed in Niger",
         "AFP \u00b7 SAT \u00b7 Daesh claims the attack; the health ministry in Bamako "
         "reports 21 wounded"),
        ("Israel coalition talks stall",
         "AL JAZEERA \u00b7 FRI \u00b7 Eisenkot accuses Netanyahu's party of delay; "
         "four killed in Gaza strikes, ten in Jenin"),
    ]),
    ("ASIA-PACIFIC", [
        ("Tokyo inflation at 2.9%",
         "REUTERS \u00b7 FRI \u00b7 headline 2.8%, core-core 2.5%; the strongest case "
         "yet for a December rate rise"),
        ("China profits +20.1%",
         "NBS \u00b7 FRI \u00b7 fastest in five months from 14.4%; AI electronics lift "
         "it, demand at home stays weak"),
        ("Nvidia chips found in China",
         "SBS \u00b7 SAT 10:16 KST \u00b7 a controlled part said installed at a data "
         "centre; pressure mounts on Huang"),
        ("Philippine gap at a record",
         "PSA \u00b7 SAT \u00b7 October imports up 50.4%; foreign-investment pledges "
         "+125% to \u20b1166bn for 2026"),
    ]),
]

MARKETS = [
    ("S&P 500", "7,297.49", "+1.6%", GREEN),
    ("DOW", "50,774.94", "+1.2%", GREEN),
    ("NASDAQ", "24,129.50", "+2.3%", GREEN),
    ("RUSSELL 2K", "2,742.70", "+1.4%", GREEN),
    ("BRENT", "$95.44", "-1.2%", RED),
    ("GOLD", "$3,633", "+1.6%", GREEN),
    ("BITCOIN", "$61,573", "", INK_DIM),
    ("US 10-YR", "4.928%", "", INK_DIM),
]
MARKETS_NOTE = ("Friday's holiday-shortened close, 1 p.m. ET \u00b7 AP, CNBC, Reuters \u00b7 the Nasdaq's "
                "+6.7% caps the best week in years \u00b7 OPEC+ meets Sunday on 2027 quotas \u00b7 "
                "VIX 23.81 \u00b7 dollar index 104.0")

BRIEF = ("VENEZUELA to repeal the law barring opponents from office \u00b7 ARGENTINA's Senate bars "
         "the central bank from funding deficits \u00b7 SERBIA names Sa\u00e1\u010di\u0107 for the 27 December "
         "vote \u00b7 LEBANON proposes a longer UNIFIL run \u00b7 MYANMAR will not comply with all ICJ "
         "measures \u00b7 EGYPT detains the Cairo tanker driver; 31 died \u00b7 AUSTRALIA sanctions two "
         "over an attack it blames on Iran \u00b7 THAI October exports +27.5% \u00b7 JAPAN fields an AI "
         "agent against pirate sites \u00b7 freeze-dried poutine flies to the ISS")

FOOT = ("SOURCES: Reuters \u00b7 AP \u00b7 AFP \u00b7 Al Jazeera \u00b7 France 24 \u00b7 Euronews \u00b7 RNZ \u00b7 TVNZ "
        "\u00b7 The Hill \u00b7 Dawn \u00b7 Arab News \u00b7 NDTV \u00b7 SBS \u00b7 El Pa\u00eds \u00b7 CNBC "
        "\u00b7 RFE/RL \u00b7 The New Arab")


# --------------------------------------------------------- hero schematic -----
def gulf_schematic(d, x0, y0, x1, y1, parent):
    """A labelled schematic of the Strait of Hormuz and the Gulf of Oman:
    the Iranian shore above, the Arabian shore below, claimed mines off Bandar
    Abbas, the blockade line across the mouth, the struck vessel in the channel
    and the redirected traffic turning back to port."""
    QA_PAGE.contain("gulf schematic", (x0, y0, x1, y1), parent)
    d.rectangle([x0, y0, x1, y1], fill=WATER, outline=RULE)
    w = float(x1 - x0)
    h = float(y1 - y0)
    box = (x0, y0, x1, y1)

    def pt(fx, fy):
        return (x0 + fx * w, y0 + fy * h)

    # northern shore: Iran, running west to east and down to the strait mouth
    d.polygon([pt(0, 0), pt(1, 0), pt(1, 0.40), pt(0.88, 0.44), pt(0.74, 0.34),
               pt(0.58, 0.30), pt(0.42, 0.26), pt(0.26, 0.22), pt(0.10, 0.20), pt(0, 0.18)],
              fill=LAND, outline=RULE)
    # southern shore: UAE and Oman
    d.polygon([pt(0, 1), pt(1, 1), pt(1, 0.76), pt(0.86, 0.72), pt(0.70, 0.80),
               pt(0.54, 0.82), pt(0.40, 0.76), pt(0.26, 0.68), pt(0.12, 0.64), pt(0, 0.62)],
              fill=LAND, outline=RULE)
    # the narrows: two headlands pinching the channel
    d.polygon([pt(0.24, 0.22), pt(0.33, 0.25), pt(0.32, 0.36), pt(0.23, 0.32)],
              fill=LAND, outline=RULE)
    d.polygon([pt(0.24, 0.68), pt(0.34, 0.66), pt(0.33, 0.56), pt(0.23, 0.58)],
              fill=LAND, outline=RULE)

    # claimed minefields: two rows of red circles off Bandar Abbas
    for i in range(9):
        cx, cy = pt(0.35 + 0.026 * i, 0.40 + 0.030 * ((i % 3) - 1))
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], outline=RED)
    for i in range(7):
        cx, cy = pt(0.37 + 0.030 * i, 0.52 + 0.024 * (i % 2))
        d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], outline=RED)

    # blockade line drawn across the mouth, dashed so it reads as a line of
    # control and not a coast
    mx = pt(0.60, 0)[0]
    ya, yb = pt(0, 0.36)[1], pt(0, 0.78)[1]
    yy = ya
    while yy < yb:
        d.line([(mx, yy), (mx, min(yy + 5, yb))], fill=CYAN, width=2)
        yy += 9

    # the struck vessel, its wake, and the impact burst at the stern
    sx, sy = pt(0.73, 0.50)
    d.polygon([(sx - 14, sy + 4), (sx + 9, sy + 4), (sx + 15, sy),
               (sx + 9, sy - 4), (sx - 14, sy - 4)], fill=INK)
    d.rectangle([sx - 5, sy - 9, sx + 2, sy - 4], fill=INK)
    for a in range(0, 360, 45):
        ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
        d.line([(sx + 17 + ux * 4, sy + uy * 4), (sx + 17 + ux * 10, sy + uy * 10)],
               fill=RED, width=2)

    # redirected traffic: an arrow back west to the port
    ax0, ay0 = pt(0.90, 0.64)
    ax1, ay1 = pt(0.50, 0.62)
    d.line([(ax0, ay0), (ax1, ay1)], fill=AMBER, width=2)
    d.polygon([(ax1, ay1), (ax1 + 8, ay1 - 4), (ax1 + 8, ay1 + 4)], fill=AMBER)

    def lab(fx, fy, s, fill, kind=SANS_B, size=10, anchor="la"):
        say(d, pt(fx, fy), s, kind, size, fill, box, "sch:" + s[:14], anchor)

    lab(0.03, 0.04, "IRAN", INK_DIM, size=11)
    lab(0.04, 0.86, "UNITED ARAB EMIRATES \u00b7 OMAN", INK_DIM, size=9)
    lab(0.05, 0.28, "BANDAR ABBAS", INK, size=11)
    hx, hy = pt(0.03, 0.315)
    d.ellipse([hx - 3, hy - 3, hx + 3, hy + 3], fill=RED)
    lab(0.10, 0.42, "STRAIT OF HORMUZ", CYAN, size=11)
    lab(0.62, 0.20, "GULF OF OMAN", SEA_INK, size=11)
    lab(0.615, 0.28, "BLOCKADE LINE", CYAN, size=9)
    lab(0.34, 0.60, "MINES CLAIMED", RED, size=9)
    lab(0.66, 0.56, "M/V PACIFIC ARCHER", INK, size=9)
    lab(0.50, 0.68, "TRAFFIC TURNING BACK", AMBER, size=9)
    lab(0.80, 0.06, "KUWAIT CITY", AMBER, size=9)
    kx, ky = pt(0.78, 0.10)
    d.ellipse([kx - 3, ky - 3, kx + 3, ky + 3], fill=AMBER)
    lab(0.86, 0.86, "RIYADH", GREEN, size=9)
    rx, ry = pt(0.84, 0.90)
    d.ellipse([rx - 3, ry - 3, rx + 3, ry + 3], fill=GREEN)
    say(d, (x0 + 3, y1 - 12), "SCHEMATIC \u00b7 NOT TO SCALE", MONO, 8, INK_FAINT,
        box, "sch:nts")


# --------------------------------------------------------------------- page ---
def render():
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    pad = 16
    y = 0

    # ---- 1. masthead -------------------------------------------------------
    h = 74
    QA_PAGE.band("masthead", 0, y, W, y + h)
    fm, msz = fit(d, MASTHEAD, SERIF_B, 42, 520)
    d.text((pad, y + 8), MASTHEAD, font=fm, fill=INK)
    QA_PAGE.text("mast", d.textbbox((pad, y + 8), MASTHEAD, font=fm), (0, y, W, y + h))
    vr(d, 546, y + 6, y + h - 6, RULE)
    say(d, (560, y + 10), "WORLD EDITION \u00b7 ALL TIMES UTC", MONO, 10, INK_DIM,
        (0, y, W, y + h), "mast.edition")
    say(d, (560, y + 26), "MORNING WIRE \u00b7 FILED TO 01:00 UTC \u00b7 NO PHOTOGRAPH,",
        MONO, 10, INK_DIM, (0, y, W, y + h), "mast.wire1")
    say(d, (560, y + 40), "NO STOCK ART \u00b7 EVERY GLYPH DRAWN BY A PROGRAM", MONO, 10,
        INK_DIM, (0, y, W, y + h), "mast.wire2")
    y += h

    # ---- 2. date band: the edition date is the largest line on the page -----
    h = 46
    QA_PAGE.band("dateband", 0, y, W, y + h)
    hr(d, pad, y + 2, W - pad, INK, 3)
    fd, dsz = fit(d, DATE_BIG, SERIF_B, 36, 640)
    d.text((pad, y + 8), DATE_BIG, font=fd, fill=INK)
    QA_PAGE.text("date", d.textbbox((pad, y + 8), DATE_BIG, font=fd), (0, y, W, y + h))
    say(d, (W - pad, y + 9), DATE_SIDE_A, SANS_B, 13, AMBER, (0, y, W, y + h),
        "date.count", anchor="ra")
    say(d, (W - pad, y + 27), "49 stories drawn into one page, Saturday the 28th",
        MONO, 9, INK_DIM, (0, y, W, y + h), "date.sub", anchor="ra")
    y += h

    # ---- 3. day-check ribbon -----------------------------------------------
    h = 26
    QA_PAGE.band("ribbon", 0, y, W, y + h)
    d.rectangle([pad, y + 2, W - pad, y + h - 3], fill=PANEL)
    d.rectangle([pad, y + 2, pad + 4, y + h - 3], fill=RED)
    say(d, (pad + 12, y + 7), DATE_SIDE_B, SANS_B, 11, INK, (0, y, W, y + h), "ribbon")
    y += h + 6

    # ---- 4. hero + right rail ----------------------------------------------
    h = 314
    hero_x1 = 660
    QA_PAGE.band("hero", 0, y, hero_x1, y + h)
    QA_PAGE.band("rail", hero_x1 + 6, y, W, y + h)
    d.rectangle([pad, y, hero_x1, y + h], fill=PANEL_D)
    hbox = (pad, y, hero_x1, y + h)
    inner = hero_x1 - pad - 24
    say(d, (pad + 12, y + 8), HERO_KICKER, MONO, 10, RED, hbox, "hero.kicker")
    say(d, (hero_x1 - 12, y + 8), "STORY 1 OF 49", MONO, 10, INK_FAINT, hbox,
        "hero.num", anchor="ra")
    cy = y + 24
    cy += para(d, (pad + 12, cy), HERO_HEAD, SERIF_B, 28, INK, inner, 32, hbox,
               "hero.head", limit=2) + 8
    cy += para(d, (pad + 12, cy), HERO_DEK, SANS, 12, INK_DIM, inner, 15, hbox,
               "hero.dek", limit=5) + 6
    say(d, (pad + 12, cy), HERO_STAMP, MONO, 9, INK_FAINT, hbox, "hero.stamp")
    cy += 15
    # schematic left, claims legend right; the drawing box is DERIVED from the
    # band rather than hard-coded, so it cannot run past the panel it lives in
    sch_x1 = pad + 12 + 356
    sch_y1 = (y + h) - 6
    gulf_schematic(d, pad + 12, cy, sch_x1, sch_y1, hbox)
    lx = sch_x1 + 10
    say(d, (lx, cy - 1), "WHO SAYS WHAT", SANS_B, 10, INK, hbox, "hero.legend")
    for i, (who, col, txt) in enumerate(CLAIMS):
        ry = cy + 13 + i * 17
        d.rectangle([lx, ry + 2, lx + 3, ry + 14], fill=col)
        say(d, (lx + 8, ry), who, SANS_B, 9, col, hbox, "claim." + who)
        say(d, (lx + 48, ry), txt, SANS, 9, INK_DIM, hbox, "claimt." + who)
    y += h + 6

    # right rail: three front stories
    rh = (h - 12) // 3
    for i, (head, col, body, stamp) in enumerate(RAIL):
        top = y - h - 6 + i * (rh + 6)
        rbox = (hero_x1 + 6, top, W - pad, top + rh)
        d.rectangle(rbox, fill=PANEL)
        d.rectangle([hero_x1 + 6, top, hero_x1 + 10, top + rh], fill=col)
        bx0 = hero_x1 + 20
        bx1 = W - pad - 8
        f2, s2 = fit(d, head, SERIF_B, 18, bx1 - bx0)
        d.text((bx0, top + 8), head, font=f2, fill=INK)
        QA_PAGE.text("rail%d.head" % i, d.textbbox((bx0, top + 8), head, font=f2), rbox)
        used = para(d, (bx0, top + s2 + 14), body, SANS, 11, INK_DIM, bx1 - bx0, 14,
                    rbox, "rail%d.body" % i, limit=4)
        say(d, (bx0, top + rh - 13), stamp, MONO, 8, INK_FAINT, rbox, "rail%d.stamp" % i)
        del used
    y += 4

    # ---- 5. the wire, hour by hour -----------------------------------------
    h = 104
    QA_PAGE.band("wire", 0, y, W, y + h)
    hr(d, pad, y, W - pad, RULE, 1)
    say(d, (pad, y + 5), "THE LAST 24 HOURS, HOUR BY HOUR", SANS_B, 14, RED,
        (0, y, W, y + h), "wire.head")
    say(d, (W - pad, y + 5), "Fri 27 Nov 19:20Z \u2192 Sat 28 Nov 01:00Z", MONO, 9,
        INK_FAINT, (0, y, W, y + h), "wire.span", anchor="ra")
    cw = (W - 2 * pad - 2 * 14) / 3.0
    for i, (t, s) in enumerate(WIRE):
        col = i // 5
        row = i % 5
        cx = pad + col * (cw + 14)
        cyy = y + 24 + row * 16
        if col:
            vr(d, cx - 7, y + 24, y + h - 4, RULE)
        d.text((cx, cyy), t, font=font(MONO, 10), fill=AMBER)
        d.text((cx + 46, cyy), s, font=font(SANS, 10), fill=INK)
        QA_PAGE.text("wire%d" % i,
                     d.textbbox((cx + 46, cyy), s, font=font(SANS, 10)),
                     (cx, y, cx + cw, y + h))
    y += h + 6

    # ---- 6. four regional columns ------------------------------------------
    h = 318
    QA_PAGE.band("regions", 0, y, W, y + h)
    hr(d, pad, y, W - pad, RULE, 1)
    n = len(REGIONS)
    gw = 12
    cw = (W - 2 * pad - (n - 1) * gw) / n
    for ci, (region, items) in enumerate(REGIONS):
        cx = pad + ci * (cw + gw)
        if ci:
            vr(d, cx - gw / 2.0, y + 4, y + h - 4, RULE)
        d.rectangle([cx, y + 6, cx + cw, y + 26], fill=PANEL)
        ff, fs = fit(d, region, SANS_B, 12, cw - 10)
        d.text((cx + 5, y + 9), region, font=ff, fill=INK)
        QA_PAGE.text("reg%d.name" % ci, d.textbbox((cx + 5, y + 9), region, font=ff),
                     (cx, y, cx + cw, y + h))
        iy = y + 32
        for hi, (head, meta) in enumerate(items):
            # region heads always take ONE line: shrink the face rather than wrap,
            # so a column of five items cannot push past the band
            hf, hs = fit(d, head, SANS_B, 13, cw - 10, floor=11)
            d.text((cx + 5, iy), head, font=hf, fill=INK)
            QA_PAGE.text("reg%d.%d" % (ci, hi),
                         d.textbbox((cx + 5, iy), head, font=hf),
                         (cx, y, cx + cw, y + h))
            iy += hs + 6
            if meta:
                iy += para(d, (cx + 5, iy), meta, SANS, 10, INK_DIM, cw - 10, 13,
                           (cx, y, cx + cw, y + h), "regm%d.%d" % (ci, hi), limit=3) + 8
                if iy < y + h - 8:
                    hr(d, cx + 5, iy - 5, cx + cw - 5, RULE, 1)
    y += h + 6

    # ---- 7. markets strip ---------------------------------------------------
    h = 48
    QA_PAGE.band("markets", 0, y, W, y + h)
    d.rectangle([pad, y, W - pad, y + h - 4], fill=PANEL)
    cw = (W - 2 * pad) / float(len(MARKETS))
    for i, (lbl, val, dlt, col) in enumerate(MARKETS):
        cx = pad + i * cw
        if i:
            vr(d, cx, y + 4, y + 28, RULE)
        say(d, (cx + 6, y + 4), lbl, MONO, 9, INK_FAINT, (0, y, W, y + h), "mkt." + lbl)
        dv = d.textlength(dlt, font=font(SANS_B, 10)) + 5 if dlt else 0
        fv, sv = fit(d, val, SANS_B, 15, cw - 12 - dv)
        d.text((cx + 6, y + 15), val, font=fv, fill=INK)
        QA_PAGE.text("mkvv%d" % i, d.textbbox((cx + 6, y + 15), val, font=fv),
                     (cx, y, cx + cw, y + h))
        if dlt:
            say(d, (cx + 6 + d.textlength(val, font=fv) + 5, y + 18), dlt, SANS_B, 10,
                col, (cx, y, cx + cw, y + h), "mktd%d" % i)
    para(d, (pad + 6, y + 32), MARKETS_NOTE, SANS, 9, INK_DIM, W - 2 * pad - 12, 11,
         (0, y, W, y + h), "mkt.note", limit=1)
    y += h

    # ---- 8. in brief + footer -----------------------------------------------
    h = H - y
    QA_PAGE.band("brief", 0, y, W, H)
    hr(d, pad, y + 2, W - pad, INK, 2)
    say(d, (pad, y + 8), "IN BRIEF", SANS_B, 11, RED, (0, y, W, H), "brief.head")
    used = para(d, (pad + 64, y + 8), BRIEF, SANS, 10, INK_DIM, W - 2 * pad - 70, 13,
                (0, y, W, H - 14), "brief.body", limit=3)
    QA_PAGE.text("brief.floor", (pad, y + 8 + used, W - pad, y + 8 + used + 1),
                 (0, y, W, H - 14))
    say(d, (pad, H - 12), FOOT, MONO, 8, INK_FAINT, (0, H - 20, W, H), "foot")

    QA_PAGE.report()
    return im


def main():
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "entry.png"
    img = render()
    img.save(out, "PNG", optimize=True)
    print("wrote %s  %dx%d" % (out, img.width, img.height))


if __name__ == "__main__":
    main()
