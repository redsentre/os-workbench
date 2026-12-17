"""Generate the two vector-style diagrams used in the report as high-resolution PNGs."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FONTS = ROOT.parent / "public" / "fonts"
OUT = ROOT / "assets"
OUT.mkdir(parents=True, exist_ok=True)

PAPER = "#F8F5EE"
SURFACE = "#FFFDF8"
INK = "#17232C"
INK2 = "#33424D"
MUTED = "#667378"
LINE = "#CFC8BA"
LINE_SOFT = "#E1DBD0"
TEAL = "#0E5D57"
TEAL_SOFT = "#E3EFEC"
TEAL_LINE = "#B9D4CE"
OCHRE = "#A8621D"
OCHRE_SOFT = "#F7EAD9"
OCHRE_LINE = "#E2CCAF"
BLUE = "#345D86"
BLUE_SOFT = "#E6EEF5"
BLUE_LINE = "#C3D4E3"


def font(name, size, weight="Regular"):
    files = {
        ("sans", "Regular"): "IBMPlexSans-400.ttf",
        ("sans", "Medium"): "IBMPlexSans-500.ttf",
        ("sans", "SemiBold"): "IBMPlexSans-600.ttf",
        ("sans", "Bold"): "IBMPlexSans-700.ttf",
        ("mono", "Regular"): "IBMPlexMono-400.ttf",
        ("mono", "Medium"): "IBMPlexMono-500.ttf",
        ("serif", "SemiBold"): "Newsreader-600.ttf",
        ("serif", "Medium"): "Newsreader-500.ttf",
    }
    return ImageFont.truetype(str(FONTS / files[(name, weight)]), size)


def text(draw, xy, s, f, fill=INK, anchor="la"):
    draw.text(xy, s, font=f, fill=fill, anchor=anchor)


def rbox(draw, box, fill=SURFACE, outline=LINE, radius=18, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def centered_block(draw, box, title, lines, title_font, body_font, title_color=INK, body_color=MUTED, pad=18):
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2
    cy = (y0 + y1) / 2
    line_h = body_font.size + 8
    total_h = title_font.size + (10 if lines else 0) + line_h * len(lines)
    top = cy - total_h / 2
    text(draw, (cx, top), title, title_font, title_color, anchor="ma")
    yy = top + title_font.size + 10
    for ln in lines:
        text(draw, (cx, yy), ln, body_font, body_color, anchor="ma")
        yy += line_h


def arrow(draw, start, end, color=INK2, width=4, head=13, dashed=False):
    x1, y1 = start
    x2, y2 = end
    if dashed:
        # simple dashed straight line
        import math
        dist = math.hypot(x2 - x1, y2 - y1)
        n = max(1, int(dist // 18))
        for i in range(n):
            if i % 2 == 0:
                t0 = i / n
                t1 = (i + 0.65) / n
                draw.line([(x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0), (x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1)], fill=color, width=int(round(width)))
    else:
        draw.line([start, end], fill=color, width=int(round(width)))
    import math
    ang = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - head * math.cos(ang - 0.45), y2 - head * math.sin(ang - 0.45))
    p2 = (x2 - head * math.cos(ang + 0.45), y2 - head * math.sin(ang + 0.45))
    draw.polygon([(x2, y2), p1, p2], fill=color)


def pill(draw, xy, s, f, fill=PAPER, outline=LINE, fg=MUTED, padx=16, pady=8):
    x, y = xy
    bbox = draw.textbbox((0, 0), s, font=f)
    w = bbox[2] - bbox[0] + padx * 2
    h = f.size + pady * 2
    rbox(draw, (x, y, x + w, y + h), fill=fill, outline=outline, radius=14, width=2)
    text(draw, (x + padx, y + pady - 2), s, f, fg, anchor="la")
    return w, h


# ----------------------------------------------------------------------------
# Figure 1: layered architecture
# ----------------------------------------------------------------------------
W, H = 2000, 1270
img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)

f_label = font("mono", 19, "Medium")
f_title = font("serif", 38, "SemiBold")
f_band_sub = font("mono", 19, "Regular")
f_box_title = font("sans", 25, "SemiBold")
f_box_body = font("sans", 20, "Regular")
f_mono = font("mono", 20, "Regular")
f_chip = font("mono", 21, "Medium")

# top band — browser
text(d, (50, 28), "BROWSER  ·  CLIENT SIDE", f_label, TEAL)
rbox(d, (50, 62, 1950, 372), fill=SURFACE, outline=LINE, radius=26)
text(d, (86, 84), "Browser interface", f_title, INK)
text(d, (86, 137), "HTML  ·  CSS  ·  vanilla JavaScript  ·  SVG visual models", f_band_sub, MUTED)
boxes = [
    ("Configure panel", ["Module inputs, presets", "and validation messages"], TEAL_SOFT, TEAL_LINE),
    ("Observation stage", ["SVG and DOM models that", "redraw the returned trace"], SURFACE, LINE),
    ("Playback controller", ["Play, pause, previous and", "next over recorded steps"], SURFACE, LINE),
    ("API client", ["fetch() sends one JSON", "request to the local server"], OCHRE_SOFT, OCHRE_LINE),
]
bx, bw, gap, by0, by1 = 86, 436, 25, 190, 340
for i, (title, lines, fill, outline) in enumerate(boxes):
    x0 = bx + i * (bw + gap)
    rbox(d, (x0, by0, x0 + bw, by1), fill=fill, outline=outline, radius=16)
    centered_block(d, (x0, by0, x0 + bw, by1), title, lines, f_box_title, f_box_body)

# arrows between browser and server
arrow(d, (1015, 374), (1015, 462), color=TEAL, width=5)
arrow(d, (905, 462), (905, 374), color=OCHRE, width=5)
text(d, (1035, 397), "HTTP POST /api/run/:module  ·  JSON request", f_mono, TEAL)
text(d, (875, 405), "JSON trace or error", f_mono, OCHRE, anchor="ra")

# middle band — server
text(d, (50, 476), "LOCAL SERVER  ·  NODE.JS", f_label, TEAL)
rbox(d, (50, 510, 1950, 786), fill=SURFACE, outline=LINE, radius=26)
text(d, (86, 532), "Application server  (server.js)", f_title, INK)
text(d, (86, 585), "Node.js built-in modules only: http  ·  fs  ·  path  ·  child_process", f_band_sub, MUTED)
sbox = [
    ("Static file server", ["Serves public/ and bundled", "fonts with correct MIME types"]),
    ("Validate and normalise", ["Bounds, lengths, names and", "matrix shapes before running"]),
    ("Module adapter", ["Turns JSON into the exact", "stdin line format for a module"]),
    ("Process runner", ["spawn() · 8 s timeout ·", "captures stdout, parses JSON"]),
]
sy0, sy1 = 636, 762
for i, (title, lines) in enumerate(sbox):
    x0 = 86 + i * (bw + gap)
    rbox(d, (x0, sy0, x0 + bw, sy1), fill=BLUE_SOFT if i == 3 else PAPER, outline=BLUE_LINE if i == 3 else LINE, radius=16)
    centered_block(d, (x0, sy0, x0 + bw, sy1), title, lines, f_box_title, f_box_body)

# arrows between server and C
arrow(d, (1015, 788), (1015, 872), color=TEAL, width=5)
arrow(d, (905, 872), (905, 788), color=OCHRE, width=5)
text(d, (1035, 809), "spawn(binary, args)  +  structured stdin", f_mono, TEAL)
text(d, (878, 818), "stdout JSON  +  exit status", f_mono, OCHRE, anchor="ra")

# bottom band — C engines
text(d, (50, 886), "C ENGINES  ·  POSIX / LINUX PROCESSES", f_label, TEAL)
rbox(d, (50, 920, 1950, 1244), fill=SURFACE, outline=LINE, radius=26)
text(d, (86, 940), "One main C engine + nine optional extensions", f_title, INK)
text(d, (86, 990), "The main engine (p3) uses POSIX threads and semaphores; the optional engines cover the wider BCS303 laboratory list.", f_band_sub, MUTED)
chips = [
    ("03", "Producer–consumer", TEAL_SOFT, TEAL_LINE, "MAIN"),
    ("01", "Process calls", SURFACE, LINE, "OPT"),
    ("02", "CPU scheduling", SURFACE, LINE, "OPT"),
    ("04", "IPC with FIFO", SURFACE, LINE, "OPT"),
    ("05", "Banker’s algorithm", SURFACE, LINE, "OPT"),
    ("06", "Memory placement", SURFACE, LINE, "OPT"),
    ("07", "Page replacement", SURFACE, LINE, "OPT"),
    ("08", "Directory structures", SURFACE, LINE, "OPT"),
    ("09", "Linked allocation", SURFACE, LINE, "OPT"),
    ("10", "SCAN disk scheduling", SURFACE, LINE, "OPT"),
]
cw, cg, ch = 350, 18, 58
f_chip_small = font("mono", 19, "Medium")
f_tag = font("mono", 16, "Medium")
for i, (num, name, fill, outline, tag) in enumerate(chips):
    col, row = i % 5, i // 5
    x0 = 86 + col * (cw + cg)
    y0 = 1030 + row * (ch + 12)
    rbox(d, (x0, y0, x0 + cw, y0 + ch), fill=fill, outline=outline, radius=13)
    text(d, (x0 + 16, y0 + 15), num, font("mono", 20, "Medium"), TEAL if tag == "MAIN" else MUTED)
    text(d, (x0 + 58, y0 + 16), name, f_chip_small, INK)
    text(d, (x0 + cw - 14, y0 + 18), tag, f_tag, TEAL if tag == "MAIN" else "#8A9497", anchor="ra")
text(d, (86, 1178), "Linux kernel services:  fork / exec / wait  ·  pipes and FIFO  ·  pthreads and POSIX semaphores  ·  file system calls", font("mono", 19, "Regular"), MUTED)
img.save(OUT / "fig-architecture.png", quality=95)
print("architecture", img.size)

# ----------------------------------------------------------------------------
# Figure 2: request lifecycle
# ----------------------------------------------------------------------------
W2, H2 = 2000, 590
img = Image.new("RGB", (W2, H2), PAPER)
d = ImageDraw.Draw(img)
text(d, (50, 26), "ONE RUN  ·  FROM INPUT TO ANIMATION", f_label, TEAL)
steps = [
    ("01", "Configure", ["User edits the module", "inputs and clicks Run"], TEAL_SOFT, TEAL_LINE),
    ("02", "Validate", ["Server checks bounds,", "types and relationships"], PAPER, LINE),
    ("03", "Spawn C engine", ["Adapter writes structured", "input to the child’s stdin"], BLUE_SOFT, BLUE_LINE),
    ("04", "Execute", ["C performs OS calls or", "runs the algorithm"], PAPER, LINE),
    ("05", "Return trace", ["One JSON document on", "stdout is parsed and checked"], OCHRE_SOFT, OCHRE_LINE),
    ("06", "Animate", ["Playback controller steps", "through the recorded trace"], TEAL_SOFT, TEAL_LINE),
]
sw, sg, sy0, sy1 = 290, 32, 130, 372
for i, (num, title, lines, fill, outline) in enumerate(steps):
    x0 = 50 + i * (sw + sg)
    rbox(d, (x0, sy0, x0 + sw, sy1), fill=fill, outline=outline, radius=18, width=2)
    # number badge
    rbox(d, (x0 + 18, sy0 + 18, x0 + 66, sy0 + 52), fill=INK if i in (2, 5) else SURFACE, outline=LINE, radius=9)
    text(d, (x0 + 42, sy0 + 35), num, font("mono", 19, "Medium"), "#FFFDF8" if i in (2, 5) else TEAL, anchor="mm")
    text(d, (x0 + 80, sy0 + 22), title, font("sans", 24, "SemiBold"), INK)
    for k, ln in enumerate(lines):
        text(d, (x0 + 18, sy0 + 96 + k * 30), ln, font("sans", 20, "Regular"), MUTED)
    if i < len(steps) - 1:
        arrow(d, (x0 + sw + 4, (sy0 + sy1) / 2), (x0 + sw + sg - 4, (sy0 + sy1) / 2), color=INK2, width=3.5, head=10)

# annotation strip
rbox(d, (50, 424, 1950, 548), fill=SURFACE, outline=LINE, radius=16)
text(d, (84, 444), "Playback model", font("sans", 23, "SemiBold"), INK)
text(d, (84, 478), "The browser stores the JSON trace and only redraws it as the user steps through time.", font("sans", 19, "Regular"), MUTED)
text(d, (1315, 442), "Replay and step controls re-use the same trace — the C program does not run again", font("sans", 21, "Medium"), TEAL, anchor="ma")
arrow(d, (1790, 506), (850, 506), color=TEAL, width=3.5, head=11, dashed=True)
img.save(OUT / "fig-lifecycle.png", quality=95)
print("lifecycle", img.size)
