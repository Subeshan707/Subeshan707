"""Generate the animated SVGs + README for github.com/Subeshan707 (profile repo).
Usage: python gen.py <out_dir>
All art is hand-built SVG with CSS/SMIL animation and embedded, subset fonts
(GitHub serves README images through a proxy that blocks external fonts/scripts)."""
import base64, io, math, os, sys
from fontTools.ttLib import TTFont
from fontTools import subset

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
os.makedirs(os.path.join(OUT, "assets"), exist_ok=True)

INK, INK2, PAPER, MUTED = "#141a2e", "#1c2340", "#f5f6fa", "#9aa3b8"
SIG, SIG_L = "#5b5bd6", "#8b8cf0"
SITE = "https://subeshan.vercel.app"

FONTS = {"anton": "anton.woff2", "serif": "serif-italic.woff2", "inter": "inter.woff2"}
FAMILY = {"anton": "'Anton'", "serif": "'Instrument Serif'", "inter": "'Inter'"}
_tt = {k: TTFont(os.path.join(HERE, "fonts", v)) for k, v in FONTS.items()}


def width(font, text, size, track=0.0, weight_fudge=1.0):
    t = _tt[font]
    cmap, hmtx, upm = t.getBestCmap(), t["hmtx"], t["head"].unitsPerEm
    w = 0
    for ch in text:
        g = cmap.get(ord(ch))
        w += hmtx[g][0] if g else upm * 0.5
    return w * size / upm * weight_fudge + track * size * len(text)


def font_face(font, chars):
    """Subset a font to the characters an SVG uses and return an @font-face rule."""
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    f = TTFont(os.path.join(HERE, "fonts", FONTS[font]))
    s = subset.Subsetter(opts)
    s.populate(text="".join(sorted(set(chars))) + " ")
    s.subset(f)
    buf = io.BytesIO()
    f.flavor = "woff2"
    f.save(buf)
    b64 = base64.b64encode(buf.getvalue()).decode()
    style = "italic" if font == "serif" else "normal"
    return f"@font-face{{font-family:{FAMILY[font]};font-style:{style};font-weight:100 900;src:url(data:font/woff2;base64,{b64}) format('woff2');}}"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class Svg:
    """Collects text per font so each SVG embeds only the glyphs it needs."""

    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.used = {k: [] for k in FONTS}
        self.body, self.css, self.defs = [], [], []

    def t(self, font, text, x, y, size, fill=PAPER, extra="", track=0.0, weight=None, anchor=None, cls=None, opacity=None):
        self.used[font].append(text)
        a = [f'x="{x:.1f}"', f'y="{y:.1f}"', f'font-family="{FAMILY[font]}, sans-serif"', f'font-size="{size}"', f'fill="{fill}"']
        if font == "serif":
            a.append('font-style="italic"')
        if track:
            a.append(f'letter-spacing="{track * size:.2f}"')
        if weight:
            a.append(f'font-weight="{weight}"')
        if anchor:
            a.append(f'text-anchor="{anchor}"')
        if cls:
            a.append(f'class="{cls}"')
        if opacity is not None:
            a.append(f'opacity="{opacity}"')
        if extra:
            a.append(extra)
        return f'<text {" ".join(a)}>{esc(text)}</text>'

    def add(self, *parts):
        self.body.extend(parts)

    def render(self, rounded=True):
        faces = "".join(font_face(k, "".join(v)) for k, v in self.used.items() if v)
        bg = (
            f'<clipPath id="card"><rect width="{self.w}" height="{self.h}" rx="18"/></clipPath>'
            if rounded else ""
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img" aria-label="{esc(self.title)}">'
            f"<title>{esc(self.title)}</title>"
            f"<style>{faces}{''.join(self.css)}</style>"
            f"<defs>{bg}{''.join(self.defs)}</defs>"
            + (f'<g clip-path="url(#card)">' if rounded else "<g>")
            + "".join(self.body)
            + "</g></svg>"
        )


def save(name, svg):
    with open(os.path.join(OUT, "assets", name), "w", encoding="utf-8") as f:
        f.write(svg.render())


def blobs(s, spots, blur=70):
    """Soft, drifting colour fields."""
    s.defs.append(f'<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{blur}"/></filter>')
    s.css.append(
        "@keyframes drift0{0%,100%{transform:translate(0,0) scale(1)}50%{transform:translate(-60px,40px) scale(1.15)}}"
        "@keyframes drift1{0%,100%{transform:translate(0,0) scale(1)}50%{transform:translate(70px,-30px) scale(.9)}}"
        "@keyframes drift2{0%,100%{transform:translate(0,0)}50%{transform:translate(-40px,-50px)}}"
        ".blob{transform-box:fill-box;transform-origin:center}"
    )
    out = [f'<rect width="{s.w}" height="{s.h}" fill="{INK}"/>', '<g filter="url(#blur)">']
    for i, (x, y, r, c, o, dur) in enumerate(spots):
        out.append(f'<circle class="blob" cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{o}" style="animation:drift{i % 3} {dur}s ease-in-out infinite"/>')
    out.append("</g>")
    s.add(*out)


def grid(s, step=40, op=0.045):
    s.defs.append(
        f'<pattern id="grid" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
        f'<path d="M {step} 0 L 0 0 0 {step}" fill="none" stroke="{PAPER}" stroke-opacity="{op}" stroke-width="1"/>'
        f'<animateTransform attributeName="patternTransform" type="translate" from="0 0" to="{step} {step}" dur="6s" repeatCount="indefinite"/>'
        "</pattern>"
    )
    s.add(f'<rect width="{s.w}" height="{s.h}" fill="url(#grid)"/>')


def section_head(s, num, label, serif, y=54, right=None):
    s.add(s.t("inter", f"({num}) — {label}", 44, y, 12, fill=PAPER, track=0.2, weight=600, opacity=0.55))
    s.add(s.t("serif", serif, 44, y + 40, 34, fill=PAPER))
    if right:
        s.add(s.t("inter", right, s.w - 44, y, 12, fill=SIG_L, track=0.2, weight=600, anchor="end"))


def arrow(x, y, size, color, rot=0, sw=1.8):
    """Diagonal 'open' arrow drawn as a path (the fonts have no arrow glyphs)."""
    d = size
    return (
        f'<g transform="translate({x} {y}) rotate({rot})" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M 0 {d} L {d} 0 M {d * 0.3:.1f} 0 L {d} 0 L {d} {d * 0.7:.1f}"/></g>'
    )


def asterisk(cx, cy, r, color, sw=2.2):
    p = "".join(
        f'M {cx - r * math.cos(a):.1f} {cy - r * math.sin(a):.1f} L {cx + r * math.cos(a):.1f} {cy + r * math.sin(a):.1f} '
        for a in (math.pi * k / 4 for k in range(4))
    )
    return f'<path d="{p}" stroke="{color}" stroke-width="{sw}" stroke-linecap="round"/>'


# ---------------------------------------------------------------- hero
def hero():
    s = Svg(1000, 420, "Subeshan Cobalakirouchenin — Web & AI Developer")
    blobs(s, [(820, 60, 230, SIG, 0.55, 14), (140, 420, 200, SIG_L, 0.32, 17), (560, 330, 150, "#22d3ee", 0.14, 12)])
    grid(s)

    s.add(s.t("inter", "SUBESHAN707 / README.MD", 44, 56, 12, track=0.2, weight=600, opacity=0.55))
    # Availability with a pulsing ring
    label = "OPEN TO INTERNSHIPS · 2026"
    lw = width("inter", label, 12, track=0.2, weight_fudge=1.06)
    dx = 956 - lw - 16
    s.css.append("@keyframes ping{0%{r:4;opacity:.9}100%{r:13;opacity:0}}.ping{animation:ping 1.8s ease-out infinite}")
    s.add(
        f'<circle cx="{dx}" cy="52" r="4" fill="#34d399"/><circle class="ping" cx="{dx}" cy="52" r="4" fill="none" stroke="#34d399" stroke-width="1.5"/>',
        s.t("inter", label, 956, 56, 12, track=0.2, weight=600, anchor="end", opacity=0.75),
    )

    # Name: letters rise out of masks one by one, line 2 carries a moving shimmer
    lines = ["SUBESHAN", "COBALAKIROUCHENIN"]
    size = 92
    while width("anton", lines[1], size) > 660:
        size -= 1
    cap = size * 1760 / 2048
    base1, base2 = 92 + cap, 92 + cap + size * 1.0
    s.defs.append(
        f'<linearGradient id="shine" x1="0" y1="0" x2="1" y2="0" gradientUnits="objectBoundingBox">'
        f'<stop offset="0" stop-color="{SIG_L}"/><stop offset=".45" stop-color="{SIG_L}"/><stop offset=".5" stop-color="{PAPER}"/><stop offset=".55" stop-color="{SIG_L}"/><stop offset="1" stop-color="{SIG_L}"/>'
        f'<animate attributeName="x1" values="-1;1" dur="4.5s" repeatCount="indefinite"/><animate attributeName="x2" values="0;2" dur="4.5s" repeatCount="indefinite"/>'
        "</linearGradient>"
    )
    s.css.append(
        "@keyframes rise{from{transform:translateY(115%)}to{transform:translateY(0)}}"
        ".ch{transform-box:fill-box;animation:rise 1.1s cubic-bezier(.2,.9,.2,1) both}"
    )
    k = 0
    for li, (word, base) in enumerate(zip(lines, (base1, base2))):
        s.defs.append(f'<clipPath id="m{li}"><rect x="0" y="{base - cap - 8:.1f}" width="1000" height="{cap + 16:.1f}"/></clipPath>')
        x = 40.0
        g = [f'<g clip-path="url(#m{li})">']
        for ch in word:
            fill = PAPER if li == 0 else "url(#shine)"
            g.append(s.t("anton", ch, x, base, size, fill=fill, cls="ch", extra=f'style="animation-delay:{0.15 + k * 0.045:.2f}s"'))
            x += width("anton", ch, size)
            k += 1
        g.append("</g>")
        s.add(*g)

    # Tagline types itself out, caret follows
    tag = "Web & AI Developer — I turn ideas into working products."
    ty = base2 + 52
    tw = width("serif", tag, 30)
    s.defs.append(f'<clipPath id="type"><rect class="typer" x="44" y="{ty - 32}" width="{tw + 6:.0f}" height="44"/></clipPath>')
    s.css.append(
        f"@keyframes type{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}"
        f".typer{{transform-box:fill-box;transform-origin:left;animation:type 2.6s steps(56) 1.3s both}}"
        f"@keyframes caret{{from{{transform:translateX(0)}}to{{transform:translateX({tw + 6:.0f}px)}}}}"
        f"@keyframes blink{{50%{{opacity:0}}}}"
        f".caret{{animation:caret 2.6s steps(56) 1.3s both,blink .9s step-end infinite}}"
    )
    s.add(
        f'<g clip-path="url(#type)">{s.t("serif", tag, 44, ty, 30, fill=PAPER, opacity=0.9)}</g>',
        f'<rect class="caret" x="44" y="{ty - 27}" width="2.5" height="32" fill="{SIG_L}"/>',
    )

    # Rotating badge
    cx, cy, r = 862, 222, 74
    ring = "WEB • AI • QUANTUM • FULL-STACK • "
    s.defs.append(f'<path id="ring" d="M {cx - r} {cy} a {r} {r} 0 1 1 {2 * r} 0 a {r} {r} 0 1 1 {-2 * r} 0"/>')
    circ = 2 * math.pi * r
    rw = width("inter", ring, 12.5, weight_fudge=1.06)
    track = (circ - rw) / len(ring) / 12.5
    s.used["inter"].append(ring)
    s.css.append(
        "@keyframes spin{to{transform:rotate(360deg)}}@keyframes spinr{to{transform:rotate(-360deg)}}"
        "@keyframes pulse{0%,100%{transform:scale(1)}50%{transform:scale(1.25)}}"
        f".spin{{transform-origin:{cx}px {cy}px;animation:spin 16s linear infinite}}"
        f".star{{transform-origin:{cx}px {cy}px;animation:spinr 9s linear infinite}}"
        f".starp{{transform-origin:{cx}px {cy}px;animation:pulse 2.4s ease-in-out infinite}}"
    )
    s.add(
        f'<circle cx="{cx}" cy="{cy}" r="{r + 20}" fill="{INK}" fill-opacity=".35" stroke="{PAPER}" stroke-opacity=".12"/>',
        f'<g class="spin"><text font-family="\'Inter\', sans-serif" font-size="12.5" font-weight="600" fill="{PAPER}" fill-opacity=".8" letter-spacing="{track * 12.5:.2f}">'
        f'<textPath href="#ring">{esc(ring)}</textPath></text></g>',
        f'<g class="starp"><g class="star">{asterisk(cx, cy, 20, SIG_L, 3)}</g></g>',
    )

    # Ticker band
    items = ["B.TECH IT · FINAL YEAR", "1ST PLACE · LEO SUMMIT HACKATHON 2026", "9 SHIPPED PROJECTS", "HYBRID QUANTUM ML",
             "VOICE AI AGENTS", "FULL-STACK WEB", "4TH · AI IGNITE NATIONAL", "SUBESHAN.VERCEL.APP"]
    band_y = 368
    s.add(f'<rect x="0" y="{band_y}" width="1000" height="52" fill="{SIG}"/>')
    parts, x = [], 0.0
    for it in items:
        parts.append(s.t("inter", it, x, band_y + 31, 13, fill=PAPER, track=0.18, weight=600))
        x += width("inter", it, 13, track=0.18, weight_fudge=1.07) + 26
        parts.append(asterisk(x - 13, band_y + 26.5, 5.5, PAPER, 1.6))
        x += 14
    loop = x
    s.css.append(f"@keyframes tick{{to{{transform:translateX(-{loop:.1f}px)}}}}.tick{{animation:tick 34s linear infinite}}")
    s.add(f'<g class="tick">', *parts, f'<g transform="translate({loop:.1f} 0)">', *parts, "</g></g>")
    save("hero.svg", s)


# ---------------------------------------------------------------- about: a quantum circuit
def about():
    s = Svg(1000, 400, "About me, drawn as a quantum circuit")
    blobs(s, [(950, 360, 170, SIG, 0.35, 15), (60, 40, 120, SIG_L, 0.18, 18)], blur=60)
    section_head(s, "01", "ABOUT", "me, as a quantum circuit", right="5 QUBITS · MEASURED DAILY")

    wires = [
        ("build", "Building", "web apps, AI tools & quantum ML experiments"),
        ("collab", "Collab on", "open-source, web apps & AI-driven solutions"),
        ("learn", "Learning", "Flutter, SEO & advanced database systems"),
        ("ask", "Ask me about", "web dev, AI chatbots, databases & ideas"),
        ("fun", "Fun fact", "coffee + code = infinite creativity"),
    ]
    y0, gap, x0, x1, meas = 150, 46, 150, 430, 412
    s.defs.append('<filter id="glow" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    s.css.append(
        "@keyframes travel{0%{transform:translateX(0);opacity:0}8%{opacity:1}85%{opacity:1}100%{transform:translateX(DXpx);opacity:0}}".replace("DX", str(meas - 18 - x0))
        + ".photon{animation:travel 2.8s cubic-bezier(.45,.05,.55,.95) infinite}"
        "@keyframes needle{0%,100%{transform:rotate(-50deg)}50%{transform:rotate(50deg)}}"
        "@keyframes reveal{from{opacity:0;transform:translateX(-14px)}to{opacity:1;transform:translateX(0)}}"
        ".out{animation:reveal .8s cubic-bezier(.2,.9,.2,1) both}"
        "@keyframes bit{0%,49%{opacity:1}50%,100%{opacity:0}}@keyframes bit2{0%,49%{opacity:0}50%,100%{opacity:1}}"
        "@keyframes flash{0%,70%,100%{opacity:0}78%{opacity:.9}}"
    )
    for i, (ket, lead, rest) in enumerate(wires):
        y = y0 + i * gap
        # |ket> label: bar + word + drawn angle bracket
        kw = width("serif", ket, 24)
        s.add(
            f'<path d="M 46 {y - 15} L 46 {y + 7}" stroke="{SIG_L}" stroke-width="1.6"/>',
            s.t("serif", ket, 52, y + 3, 24, fill=PAPER),
            f'<path d="M {54 + kw:.1f} {y - 15} L {61 + kw:.1f} {y - 4} L {54 + kw:.1f} {y + 7}" fill="none" stroke="{SIG_L}" stroke-width="1.6" stroke-linejoin="round"/>',
            f'<path d="M {x0} {y - 4} L {meas - 17} {y - 4}" stroke="{PAPER}" stroke-opacity=".28" stroke-width="1.4"/>',
            # classical double wire after measurement
            f'<path d="M {meas + 17} {y - 6} L 470 {y - 6} M {meas + 17} {y - 2} L 470 {y - 2}" stroke="{SIG_L}" stroke-opacity=".6" stroke-width="1.1"/>',
        )
        # photon
        s.add(f'<circle class="photon" cx="{x0}" cy="{y - 4}" r="4.5" fill="{SIG_L}" filter="url(#glow)" style="animation-delay:{i * 0.42:.2f}s"/>')
        # measurement box with swinging needle
        s.add(
            f'<rect x="{meas - 17}" y="{y - 19}" width="34" height="30" rx="5" fill="{INK2}" stroke="{PAPER}" stroke-opacity=".35"/>',
            f'<path d="M {meas - 10} {y + 5} A 10 10 0 0 1 {meas + 10} {y + 5}" fill="none" stroke="{PAPER}" stroke-opacity=".7" stroke-width="1.4"/>',
            f'<path d="M {meas} {y + 5} L {meas} {y - 9}" stroke="{SIG_L}" stroke-width="1.8" stroke-linecap="round" '
            f'style="transform-origin:{meas}px {y + 5}px;animation:needle {2.2 + i * 0.3:.1f}s ease-in-out infinite"/>',
            f'<rect x="{meas - 17}" y="{y - 19}" width="34" height="30" rx="5" fill="{SIG_L}" style="animation:flash 2.8s linear infinite;animation-delay:{i * 0.42:.2f}s" opacity="0"/>',
        )
        # flickering classical bit
        s.add(
            s.t("inter", "1", 480, y + 1, 13, fill=SIG_L, weight=600, extra=f'style="animation:bit {1.4 + i * 0.37:.2f}s steps(1) infinite"'),
            s.t("inter", "0", 480, y + 1, 13, fill=SIG_L, weight=600, extra=f'style="animation:bit2 {1.4 + i * 0.37:.2f}s steps(1) infinite"'),
        )
        # output sentence
        lw_ = width("inter", lead + " ", 15.5, weight_fudge=1.08)
        s.add(
            f'<g class="out" style="animation-delay:{0.6 + i * 0.35:.2f}s">',
            s.t("inter", lead, 504, y + 1, 15.5, fill=SIG_L, weight=600),
            s.t("inter", rest, 504 + lw_, y + 1, 15.5, fill=PAPER, opacity=0.88),
            "</g>",
        )

    # gates
    def gate(x, y, label):
        return (
            f'<rect x="{x - 15}" y="{y - 19}" width="30" height="30" rx="5" fill="{SIG}"/>'
            + s.t("inter", label, x, y + 2, 15, fill=PAPER, weight=600, anchor="middle")
        )

    wy = [y0 + i * gap - 4 for i in range(5)]
    s.add(gate(195, wy[0] + 4, "H"), gate(195, wy[2] + 4, "H"), gate(195, wy[4] + 4, "H"), gate(355, wy[3] + 4, "Z"), gate(355, wy[0] + 4, "X"))
    for cx, a, b in ((250, 0, 1), (300, 2, 3), (250, 4, 3)):
        s.add(
            f'<path d="M {cx} {wy[a]} L {cx} {wy[b]}" stroke="{SIG_L}" stroke-width="1.6"/>',
            f'<circle cx="{cx}" cy="{wy[a]}" r="5" fill="{SIG_L}"/>',
            f'<circle cx="{cx}" cy="{wy[b]}" r="10" fill="{INK}" stroke="{SIG_L}" stroke-width="1.6"/>',
            f'<path d="M {cx - 10} {wy[b]} L {cx + 10} {wy[b]} M {cx} {wy[b] - 10} L {cx} {wy[b] + 10}" stroke="{SIG_L}" stroke-width="1.6"/>',
        )
    save("about.svg", s)


# ---------------------------------------------------------------- stack marquee
STACK_ROWS = [
    [("React", "#61dafb"), ("Next.js", "#f5f6fa"), ("Node.js", "#5fa04e"), ("Express", "#f5f6fa"), ("TypeScript", "#3178c6"),
     ("JavaScript", "#f7df1e"), ("Tailwind CSS", "#38bdf8"), ("HTML5", "#e34f26"), ("CSS3", "#1572b6"), ("Socket.IO", "#f5f6fa"),
     ("PHP", "#777bb4"), ("Java", "#ed8b00"), ("C", "#a8b9cc")],
    [("Python", "#ffd43b"), ("PyTorch", "#ee4c2c"), ("TensorFlow", "#ff6f00"), ("PennyLane", "#8b8cf0"), ("OpenCV", "#5c3ee8"),
     ("scikit-learn", "#f7931e"), ("YOLOv8", "#00ffff"), ("LangChain", "#1c9c74"), ("Pandas", "#e70488"), ("NumPy", "#4dabcf"),
     ("Matplotlib", "#11557c"), ("FastAPI", "#009688"), ("Flask", "#f5f6fa")],
    [("Flutter", "#02569b"), ("Dart", "#0175c2"), ("Firebase", "#ffca28"), ("MySQL", "#4479a1"), ("PostgreSQL", "#336791"),
     ("MongoDB", "#47a248"), ("AWS", "#ff9900"), ("AWS Bedrock", "#01a88d"), ("Vercel", "#f5f6fa"), ("Netlify", "#00c7b7"),
     ("Render", "#46e3b7"), ("Git", "#f05033"), ("Linux", "#fcc624"), ("n8n", "#ea4b71"), ("Vapi", "#8b8cf0"), ("Figma", "#f24e1e"),
     ("Canva", "#00c4cc"), ("Cisco", "#049fd9"), ("Apache Tomcat", "#f8dc75")],
]


def stack():
    s = Svg(1000, 330, "Tech stack")
    blobs(s, [(500, 330, 220, SIG, 0.3, 16)], blur=70)
    section_head(s, "02", "STACK", "tools I reach for", right=f"{sum(len(r) for r in STACK_ROWS)} TECHNOLOGIES")
    s.defs.append(
        '<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".08" stop-color="#fff"/>'
        '<stop offset=".92" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        '<mask id="edges"><rect width="1000" height="330" fill="url(#fade)"/></mask>'
    )
    s.add('<g mask="url(#edges)">')
    for ri, row in enumerate(STACK_ROWS):
        y = 132 + ri * 58
        parts, x = [], 0.0
        for name, color in row:
            tw = width("inter", name, 15, weight_fudge=1.05)
            w = tw + 50
            parts.append(
                f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="40" rx="20" fill="{PAPER}" fill-opacity=".04" stroke="{PAPER}" stroke-opacity=".16"/>'
                f'<circle cx="{x + 21:.1f}" cy="{y + 20}" r="5" fill="{color}"/>'
            )
            parts.append(s.t("inter", name, x + 34, y + 25.5, 15, fill=PAPER, weight=500, opacity=0.92))
            x += w + 12
        loop = x
        direction = ("0", f"-{loop:.1f}px") if ri % 2 == 0 else (f"-{loop:.1f}px", "0")
        s.css.append(f"@keyframes row{ri}{{from{{transform:translateX({direction[0]})}}to{{transform:translateX({direction[1]})}}}}")
        s.add(f'<g style="animation:row{ri} {28 + ri * 7}s linear infinite">', *parts, f'<g transform="translate({loop:.1f} 0)">', *parts, "</g></g>")
    s.add("</g>")
    save("stack.svg", s)


# ---------------------------------------------------------------- project cards
PROJECTS = [
    ("cybersentinel-ai", "CyberSentinel AI", "AI · MOBILE · 2026", "#7c5cff",
     "Privacy-first phishing & fraud detector. Scans email, SMS, notifications, clipboard and QR codes in real time and masks personal data twice.",
     ["Flutter", "Llama 3.3 70B", "n8n", "Railway"]),
    ("ai-voice-appointment-booking", "AI Voice Appointment Booking", "AI · WEB · 2025", "#10b981",
     "A hospital voice agent that books, reschedules and cancels appointments in natural conversation; n8n automates everything after the call.",
     ["React", "Node.js", "Vapi", "n8n", "MySQL"]),
    ("quantum-lung-cancer-detection", "Quantum Lung-Cancer Detection", "AI · WEB · 2025", "#22d3ee",
     "Hybrid quantum-classical network (PennyLane + ResNet-18) that detects lung cancer from CT scans, 12–22% above baseline models.",
     ["PyTorch", "PennyLane", "Flask", "MySQL"]),
    ("kindlejoy-ai", "KindleJoy AI", "AI · MOBILE · 2026", "#ec4899",
     "An AI companion for children with autism: learning, emotion regulation, picture-based communication (AAC), routines and caregiver updates.",
     ["Flutter", "Dart", "AI"]),
    ("orbit-chat", "Orbit Chat", "WEB · 2026", "#10b981",
     "A full-stack real-time chat app with OTP login, WebRTC calls, media sharing and a built-in AI assistant.",
     ["React", "Node.js", "Socket.IO", "WebRTC"]),
    ("safetyvision-ai", "SafetyVision AI", "AI · 2025", "#ef4444",
     "A YOLOv8 detector for space-station safety equipment at 77.64% mAP, with a desktop app and Falcon AI integration.",
     ["Python", "YOLOv8", "Computer Vision"]),
]


def wrap(font, text, size, maxw, fudge=1.0):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if width(font, trial, size, weight_fudge=fudge) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def card(i, slug, title, meta, accent, blurb, tags):
    W, H = 490, 300
    s = Svg(W, H, f"{title} — case study")
    blobs(s, [(W - 40, 30, 120, accent, 0.38, 11 + i), (40, H, 90, SIG, 0.25, 15)], blur=55)
    s.add(f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="18" fill="none" stroke="{PAPER}" stroke-opacity=".1"/>')
    # accent line drawing across the top, looping
    s.css.append(
        "@keyframes draw{0%{stroke-dashoffset:WW}60%,100%{stroke-dashoffset:0}}".replace("WW", str(W))
        + "@keyframes nudge{0%,100%{transform:translate(0,0)}50%{transform:translate(4px,-4px)}}"
        "@keyframes up{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:translateY(0)}}"
        ".up{animation:up .9s cubic-bezier(.2,.9,.2,1) both}"
    )
    s.add(f'<path d="M 0 2 L {W} 2" stroke="{accent}" stroke-width="4" stroke-dasharray="{W}" style="animation:draw 3.2s cubic-bezier(.7,0,.2,1) infinite alternate"/>')
    s.add(s.t("inter", f"{i + 1:02d}", 28, 44, 12, fill=accent, weight=600, track=0.15))
    s.add(s.t("inter", meta, W - 28, 44, 11, fill=PAPER, weight=600, track=0.18, anchor="end", opacity=0.55))
    size = 40
    tl = wrap("anton", title.upper(), size, W - 56)
    while len(tl) > 2:
        size -= 2
        tl = wrap("anton", title.upper(), size, W - 56)
    y = 66 + size * 0.86
    s.add('<g class="up" style="animation-delay:.1s">')
    for line in tl:
        s.add(s.t("anton", line, 28, y, size, fill=PAPER))
        y += size * 0.98
    s.add("</g>")
    y += 8
    s.add('<g class="up" style="animation-delay:.3s">')
    for line in wrap("inter", blurb, 14, W - 56, 1.02)[:4]:
        s.add(s.t("inter", line, 28, y, 14, fill=PAPER, opacity=0.72))
        y += 21
    s.add("</g>")
    # tags
    x, ty = 28.0, H - 50
    s.add('<g class="up" style="animation-delay:.5s">')
    for tg in tags:
        tw = width("inter", tg, 12, weight_fudge=1.05) + 22
        if x + tw > W - 150:
            break
        s.add(f'<rect x="{x:.1f}" y="{ty}" width="{tw:.1f}" height="26" rx="13" fill="{accent}" fill-opacity=".14" stroke="{accent}" stroke-opacity=".45"/>')
        s.add(s.t("inter", tg, x + 11, ty + 17.5, 12, fill=PAPER, weight=500))
        x += tw + 8
    s.add("</g>")
    s.add(s.t("inter", "CASE STUDY", W - 50, H - 32, 11, fill=accent, weight=600, track=0.18, anchor="end"))
    s.add(f'<g style="animation:nudge 1.6s ease-in-out infinite">{arrow(W - 42, H - 43, 12, accent)}</g>')
    save(f"project-{slug}.svg", s)


# ---------------------------------------------------------------- hackathons
WINS = [
    ("1ST", "LEO Summit Hackathon", "2026 · 24-hour national"),
    ("4TH", "AI Ignite Hackathon", "national level"),
    ("TOP 6", "AI Agents Hackathon", "agent design & dev"),
    ("PRE-FINAL", "Unisys UIP 16", "innovation program"),
    ("FINALIST", "Xyntra Hackathon", "full-stack solution"),
]


def wins():
    s = Svg(1000, 330, "Hackathon results")
    blobs(s, [(120, 330, 180, SIG, 0.35, 14), (900, 40, 130, "#f59e0b", 0.16, 17)], blur=65)
    section_head(s, "03", "HACKATHONS", "podiums & finals", right="5 COMPETITIONS")
    line_y, col = 236, (1000 - 88) / len(WINS)
    total = 1000 - 88
    s.css.append(
        "@keyframes line{from{stroke-dashoffset:TT}to{stroke-dashoffset:0}}".replace("TT", f"{total:.0f}")
        + "@keyframes pop{0%{transform:scale(0)}70%{transform:scale(1.35)}100%{transform:scale(1)}}"
        "@keyframes rise2{from{transform:translateY(105%)}to{transform:translateY(0)}}"
        "@keyframes fade{from{opacity:0}to{opacity:1}}"
        "@keyframes run{0%{transform:translateX(0);opacity:0}10%,90%{opacity:1}100%{transform:translateX(TTpx);opacity:0}}".replace("TT", f"{total:.0f}")
        + ".node{transform-box:fill-box;transform-origin:center;animation:pop .6s cubic-bezier(.2,.9,.2,1) both}"
        ".rank{transform-box:fill-box;animation:rise2 .9s cubic-bezier(.2,.9,.2,1) both}"
    )
    s.defs.append(
        '<linearGradient id="gold" x1="0" x2="1"><stop offset="0" stop-color="#fbbf24"/><stop offset=".45" stop-color="#fbbf24"/>'
        '<stop offset=".5" stop-color="#fff7d6"/><stop offset=".55" stop-color="#fbbf24"/><stop offset="1" stop-color="#fbbf24"/>'
        '<animate attributeName="x1" values="-1;1" dur="3.2s" repeatCount="indefinite"/><animate attributeName="x2" values="0;2" dur="3.2s" repeatCount="indefinite"/></linearGradient>'
        '<filter id="glow2" x="-200%" y="-200%" width="500%" height="500%"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    )
    s.add(
        f'<path d="M 44 {line_y} L {1000 - 44} {line_y}" stroke="{PAPER}" stroke-opacity=".25" stroke-width="1.5" stroke-dasharray="{total}" style="animation:line 1.6s cubic-bezier(.7,0,.2,1) both"/>',
        f'<circle cx="44" cy="{line_y}" r="5" fill="{SIG_L}" filter="url(#glow2)" style="animation:run 4.5s linear 1.8s infinite" opacity="0"/>',
    )
    for i, (rank, name, sub) in enumerate(WINS):
        x = 44 + i * col
        size = 60
        while width("anton", rank, size) > col - 22:
            size -= 2
        cap = size * 1760 / 2048
        s.defs.append(f'<clipPath id="r{i}"><rect x="{x - 4:.0f}" y="{line_y - 30 - cap - 6:.0f}" width="{col:.0f}" height="{cap + 12:.0f}"/></clipPath>')
        fill = "url(#gold)" if i == 0 else (PAPER if i < 3 else SIG_L)
        s.add(
            f'<g clip-path="url(#r{i})">' + s.t("anton", rank, x, line_y - 30, size, fill=fill, cls="rank", extra=f'style="animation-delay:{0.4 + i * 0.22:.2f}s"') + "</g>",
            f'<circle class="node" cx="{x + 5}" cy="{line_y}" r="6" fill="{SIG_L if i else "#fbbf24"}" stroke="{INK}" stroke-width="3" style="animation-delay:{0.3 + i * 0.22:.2f}s"/>',
            f'<g style="animation:fade .8s ease {0.7 + i * 0.22:.2f}s both">',
            s.t("inter", name, x, line_y + 34, 14, fill=PAPER, weight=600),
            s.t("inter", sub, x, line_y + 54, 12.5, fill=PAPER, opacity=0.55),
            "</g>",
        )
    save("hackathons.svg", s)


# ---------------------------------------------------------------- footer + divider
def footer():
    s = Svg(1000, 330, "Let's talk")
    blobs(s, [(500, 320, 260, SIG, 0.5, 13), (900, 0, 140, SIG_L, 0.25, 16)], blur=75)
    grid(s, 50, 0.04)
    section_head(s, "05", "CONTACT", "Have an idea, an internship or a hackathon team?")
    word = "LET'S TALK"
    size = 128
    while width("anton", word, size) + 9 * 12 > 912:
        size -= 2
    gap = (912 - width("anton", word, size)) / (len(word) - 1)
    s.css.append("@keyframes wave{0%,100%{transform:translateY(0)}50%{transform:translateY(-14px)}}.wv{animation:wave 2.4s ease-in-out infinite}")
    x, base = 44.0, 140 + size * 0.86
    for i, ch in enumerate(word):
        fill = SIG_L if ch == "'" else PAPER
        if ch != " ":
            s.add(s.t("anton", ch, x, base, size, fill=fill, cls="wv", extra=f'style="animation-delay:{i * 0.12:.2f}s"'))
        x += width("anton", ch, size) + gap
    s.add(s.t("inter", "SUBESHAN.VERCEL.APP", 44, base + 40, 12, fill=SIG_L, weight=600, track=0.2))
    save("footer.svg", s)


def divider():
    s = Svg(1000, 24, "")
    s.defs.append(
        f'<linearGradient id="pulse" x1="0" x2="1"><stop offset="0" stop-color="{SIG_L}" stop-opacity="0"/><stop offset=".5" stop-color="{SIG_L}"/>'
        f'<stop offset="1" stop-color="{SIG_L}" stop-opacity="0"/></linearGradient>'
    )
    s.css.append("@keyframes sweep{from{transform:translateX(-220px)}to{transform:translateX(1000px)}}.sw{animation:sweep 3.6s cubic-bezier(.6,0,.4,1) infinite}")
    s.add(
        f'<path d="M 0 12 L 1000 12" stroke="{SIG_L}" stroke-opacity=".22" stroke-width="1"/>',
        f'<rect class="sw" x="0" y="11" width="220" height="2" fill="url(#pulse)"/>',
        f'<rect x="494" y="6" width="12" height="12" transform="rotate(45 500 12)" fill="{INK}" stroke="{SIG_L}" stroke-width="1.4"/>',
    )
    svg = s.render(rounded=False)
    with open(os.path.join(OUT, "assets", "divider.svg"), "w", encoding="utf-8") as f:
        f.write(svg)


# ---------------------------------------------------------------- README
def readme():
    U = "Subeshan707"
    theme = f"bg_color=141a2e&title_color=8b8cf0&text_color=c9cde0&icon_color=8b8cf0&hide_border=true&border_radius=14"
    badge = lambda label, msg, logo, link: (
        f'<a href="{link}"><img src="https://img.shields.io/badge/{label}-{msg}-5b5bd6?style=for-the-badge&labelColor=141a2e&logo={logo}&logoColor=8b8cf0" alt="{label.replace("_", " ")}"/></a>'
    )
    badges = " ".join([
        badge("Portfolio", "subeshan.vercel.app", "vercel", SITE),
        badge("LinkedIn", "subeshan", "linkedin", "https://www.linkedin.com/in/subeshan/"),
        badge("Email", "say_hello", "gmail", "mailto:subeshan2005@gmail.com"),
        badge("LeetCode", "Subeshan", "leetcode", "https://leetcode.com/u/Subeshan/"),
        badge("SkillRack", "profile", "codechef", "http://www.skillrack.com/profile/465202/a89dec1a4c57cf5e7cb4a2c536f28400c6825416"),
    ])
    div = '<img src="assets/divider.svg" width="100%" alt=""/>'
    cards = []
    for i in range(0, len(PROJECTS), 2):
        row = "".join(
            f'<a href="{SITE}/work/{p[0]}"><img src="assets/project-{p[0]}.svg" width="49%" alt="{p[1]}: {p[4]}"/></a>' + (" " if j == 0 else "")
            for j, p in enumerate(PROJECTS[i:i + 2])
        )
        cards.append(f'<p align="center">{row}</p>')
    snake = f"https://raw.githubusercontent.com/{U}/{U}/output/snake.svg"
    md = f"""<!-- Generated: animated, hand-built SVGs in /assets (Mist & Indigo, same design language as {SITE}) -->

<a href="{SITE}"><img src="assets/hero.svg" width="100%" alt="Subeshan Cobalakirouchenin — Web &amp; AI Developer. Open to internships, 2026."/></a>

<p align="center">
{badges}
<img src="https://komarev.com/ghpvc/?username={U}&color=5b5bd6&style=for-the-badge&label=PROFILE+VIEWS&labelColor=141a2e" alt="Profile views"/>
</p>

<img src="assets/about.svg" width="100%" alt="About me as a quantum circuit. Building: web apps, AI-powered tools and quantum ML experiments. Collab on: open-source, web apps and AI-driven solutions. Learning: Flutter, SEO and advanced database systems. Ask me about: web dev, AI chatbots, databases and project ideas. Fun fact: coffee + code = infinite creativity."/>

{div}

<img src="assets/stack.svg" width="100%" alt="Tech stack: {', '.join(n for r in STACK_ROWS for n, _ in r)}."/>

{div}

<h3 align="center">Selected work &nbsp;·&nbsp; <a href="{SITE}/#work">all 9 projects with case studies ↗</a></h3>

{chr(10).join(cards)}

{div}

<img src="assets/hackathons.svg" width="100%" alt="Hackathons: 1st place LEO Summit Hackathon 2026, 4th place AI Ignite National Hackathon, Top 6 AI Agents Hackathon, pre-finalist Unisys UIP 16, finalist Xyntra Hackathon."/>

{div}

<h3 align="center">(04) — Live from GitHub</h3>

<p align="center">
  <img src="https://github-readme-stats.vercel.app/api?username={U}&show_icons=true&hide_rank=true&count_private=true&{theme}" height="170" alt="GitHub stats"/>
  <img src="https://github-readme-stats.vercel.app/api/top-langs/?username={U}&layout=compact&langs_count=8&{theme}" height="170" alt="Top languages"/>
</p>
<p align="center">
  <img src="https://streak-stats.demolab.com?user={U}&background=141a2e&ring=8b8cf0&fire=8b8cf0&currStreakNum=f5f6fa&sideNums=f5f6fa&currStreakLabel=8b8cf0&sideLabels=c9cde0&dates=9aa3b8&stroke=2b3252&hide_border=true&border_radius=14" alt="Contribution streak"/>
</p>
<p align="center">
  <img src="https://github-profile-summary-cards.vercel.app/api/cards/profile-details?username={U}&theme=tokyonight" width="100%" alt="Contribution summary"/>
</p>
<p align="center">
  <img src="{snake}" width="100%" alt="A snake eating my contribution graph"/>
</p>

<p align="center">
  <img src="https://quotes-github-readme.vercel.app/api?type=horizontal&theme=tokyonight&border=false" alt="Dev quote"/>
</p>

<a href="{SITE}/#contact"><img src="assets/footer.svg" width="100%" alt="Let's talk — subeshan.vercel.app"/></a>

<p align="center">
{badges}
</p>
"""
    with open(os.path.join(OUT, "README.md"), "w", encoding="utf-8") as f:
        f.write(md)


def workflow():
    os.makedirs(os.path.join(OUT, ".github", "workflows"), exist_ok=True)
    wf = """name: Snake

# Redraws the contribution-graph snake (assets live on the `output` branch)
on:
  schedule:
    - cron: "0 0 * * *"
  workflow_dispatch:
  push:
    branches: [main]

permissions:
  contents: write

jobs:
  snake:
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: Platane/snk/svg-only@v3
        with:
          github_user_name: ${{ github.repository_owner }}
          outputs: |
            dist/snake.svg?palette=github-dark&color_snake=#8b8cf0&color_dots=#1c2340,#2b2f6b,#3f3fa0,#5b5bd6,#8b8cf0&color_background=#141a2e

      - uses: crazy-max/ghaction-github-pages@v4
        with:
          target_branch: output
          build_dir: dist
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
"""
    with open(os.path.join(OUT, ".github", "workflows", "snake.yml"), "w", encoding="utf-8") as f:
        f.write(wf)


hero(); about(); stack()
for i, p in enumerate(PROJECTS):
    card(i, *p)
wins(); footer(); divider(); readme(); workflow()
print("ok", sorted(os.listdir(os.path.join(OUT, "assets"))))
