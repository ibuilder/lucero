"""Issue the plan set on 11 x 17 sheets. Every cut comes from Massing's section engine on the IFC files; every total from figures.py."""
import base64, html, json, math, pathlib, sys, importlib.util, collections
import cairosvg, ifcopenshell, ifcopenshell.util.element as ue, ifcopenshell.util.placement as up, numpy as np
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union
from aec_data import drawings
from lucero.program import *; from lucero import site as st, campus as cp, building as bd
spec = importlib.util.spec_from_file_location("figs", "figures.py"); N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)
OUT = pathlib.Path("docs/drawings"); OUT.mkdir(parents=True, exist_ok=True); W, H = 431.8, 279.4; esc = html.escape; INK = "#14282d"; RED = "#d23c4e"
FILES = dict(A="welcome-center", B="hospital", C="intake-quarantine", D="casa", E="puppy-house", F="forever-cottage", G="training-hall-refuge", H="staff-house", I="service-barn", S="satellite-shelter")
FILL = dict(ext="#33464b", inner="#6d7d80", slab="#d5d1c8", roof="#5b6b6f", footing="#a49f94", column="#33464b", door="#c08a5a", window="#a8dcee", panel="#8fa0a4", gate="#8fa0a4", run="#e4dcc8", cot="#9cc4e4", bowl="#b8c4c8", furn="#ead3b4", steel="#d5dde0", solar="#2c4a7c", equip="#bcc9cc", light="#ffe58a",
    air="#2b9fc0", exhaust="#8a6fd0", cw="#2f6fd6", hw="#d8463c", waste="#7a5f36", sprinkler="#d8262c", power="#3f9130", alarm="#e07a00")
SKIP = {"dog", "space", "terrain", "x"}
def ft(m): i = round(m/.0254); return f"{i//12}'-{i%12}\""
class M:
    def __init__(s, k):
        s.k = k; s.f = ifcopenshell.open(f"docs/ifc/buildings/{FILES[k]}.ifc"); s.b = B[k]; s.g, s.nm, s.sy = {}, {}, {}; bk = drawings.bake(s.f)
        for g, c, _ in bk: e = s.f.by_guid(g); p = ue.get_psets(e).get("Massing_Lucero", {}); s.g[g] = p.get("Group", "x"); s.nm[g] = e.Name or ""; s.sy[g] = p.get("System", "")
        s.bake = [q for q in bk if s.g[q[0]] not in SKIP]
class Sheet:
    def __init__(s, no, title, scale=None): s.no, s.title, s.scale, s.b = no, title, scale, []
    def t(s, x, y, txt, size=2.8, w=400, a="start", c=INK, rot=0): s.b.append(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-weight="{w}" text-anchor="{a}" fill="{c}"' + (f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else "") + f'>{esc(str(txt))}</text>')
    def line(s, x1, y1, x2, y2, w=.18, c=INK, dash=""): s.b.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{c}" stroke-width="{w}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
    def rect(s, x, y, w, h, fill="none", stroke=INK, sw=.25): s.b.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def path(s, rings, fill, sw=.13, stroke=INK, op=1, dash="", close=True): s.b.append(f'<path fill-rule="evenodd" d="{"".join("M" + "L".join(f"{x:.2f},{y:.2f}" for x, y in r) + ("Z" if close else "") for r in rings)}" fill="{fill}" fill-opacity="{op}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
    def circ(s, x, y, r, fill="none", stroke=INK, sw=.2): s.b.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
    def cap(s, x, y, txt, sub=""): s.t(x, y, txt, 3.6, 700, "middle"); sub and s.t(x, y+4, sub, 2.5, 400, "middle")
    def dim(s, x1, x2, y, m, tiny=False): s.line(x1, y, x2, y, .13); [s.line(x-.8, y+.8, x+.8, y-.8, .3) for x in (x1, x2)]; s.t((x1+x2)/2, y-1, f"{m:.2f}" if tiny else f"{m:.2f} m  ({ft(m)})", 2.1 if tiny else 2.6, 400, "middle")
    def vdim(s, y1, y2, x, m, tiny=False): s.line(x, y1, x, y2, .13); [s.line(x-.8, y+.8, x+.8, y-.8, .3) for y in (y1, y2)]; s.t(x-1, (y1+y2)/2, f"{m:.2f}" if tiny else f"{m:.2f} m  ({ft(m)})", 2.1 if tiny else 2.6, 400, "middle", rot=-90)
    def note(s, x, y, tx, ty, txt, c=INK): s.line(x, y, tx, ty, .13, c); s.circ(x, y, .5, c, c); s.t(tx + (1 if tx >= x else -1), ty+1, txt, 2.6, 400, "start" if tx >= x else "end", c)
    def table(s, x, y, cols, rows, widths, size=2.8, lh=5.2, right=()):
        X = np.cumsum([0]+widths)
        P = lambda i: (x+X[i+1]-3, "end") if i in right else (x+X[i], "start")
        for i, c in enumerate(cols): s.t(P(i)[0], y, c, size, 700, P(i)[1])
        s.line(x, y+1.6, x+X[-1], y+1.6, .3)
        for j, r in enumerate(rows):
            for i, c in enumerate(r): s.t(P(i)[0], y+lh*(j+1), c, size, 700 if str(r[0]).startswith("Total") else 400, P(i)[1])
            s.line(x, y+lh*(j+1)+1.6, x+X[-1], y+lh*(j+1)+1.6, .07, "#a9b8bb")
        return y+lh*(len(rows)+1)
    def text(s, x, y, L, size=2.9, lh=5.2): [s.t(x, y+i*lh, l, size) for i, l in enumerate(L)]; return y+len(L)*lh
    def bar(s, x, y, k, step):
        for i in range(4): s.rect(x+i*step*k, y, step*k, 1.5, INK if i % 2 else "#fff"); s.t(x+i*step*k, y-1, i*step, 2.3, 400, "middle")
        s.t(x+4*step*k, y-1, f"{4*step} m", 2.3, 400, "middle")
    def north(s, x, y, r=0): s.b.append(f'<g transform="translate({x},{y}) rotate({r})"><path d="M0,-7L3,4L0,2L-3,4Z" fill="{INK}"/><text y="-8.5" font-size="3.4" font-weight="700" text-anchor="middle" fill="{INK}">N</text></g>')
    def view(s, m, kind, at, cx, cy, k, want, order=(), light=False):
        by = {}
        for g, c, p in drawings.cut_baked_guided(m.bake, kind, at):
            if want(m.g[g], m.nm[g]): by.setdefault(g, []).append(p)
        for g in sorted(by, key=lambda g: (order.index(m.g[g]) if m.g[g] in order else -1)): s.path([[(cx+x*k, cy-y*k) for x, y in q] for q in by[g]], FILL.get(m.g[g], "#c7d0d2") if not light else "#c9d1d3", .1, stroke=INK if not light else "#9aa8ab")
    def face(s, m, d, upv, cx, cy, k, want, col=None):
        """Hidden-line outside view looking along d."""
        d, upv = np.array(d, float), np.array(upv, float); r = np.cross(d, upv); it = []
        for g, c, me in m.bake:
            if not want(m.g[g], m.nm[g]): continue
            V = me.vertices; q = np.c_[V@r, V@upv]; F = q[me.faces]; a, b = F[:, 1]-F[:, 0], F[:, 2]-F[:, 0]; F = F[np.abs(a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]) > 1e-5]
            if len(F): it.append(((V@d).min() + (0 if m.g[g] != "roof" else -.01), m.g[g], unary_union([Polygon(f).buffer(1e-3) for f in F])))
        wall = "#" + (col or bd.FACADE.get(m.b["color"], "4fb7b3"))
        E = {"ext": wall, "roof": "#efece4", "column": "#f8f4ea", "run": "#d9c9a8", "slab": "#cfcac0", "door": "#8d5f3a", "window": "#a8dcee", "solar": "#2c4a7c", "gate": "#59666a", "panel": "#dfe3e1"}
        for _, g, U in sorted(it, key=lambda q: -q[0]):
            for p in getattr(U, "geoms", [U]):
                R = [[(cx+x*k, cy-y*k) for x, y in ring.coords] for ring in (p.exterior, *p.interiors) if Polygon(ring).area > .002]
                if R: s.path(R, E.get(g, "#d5dadb"), .12)
    def svg(s):
        f = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {W} {H}" width="{W}mm" height="{H}mm" font-family="DejaVu Sans, Arial, sans-serif"><rect width="{W}" height="{H}" fill="#fff"/><rect x="8" y="8" width="{W-16}" height="{H-16}" fill="none" stroke="{INK}" stroke-width=".5"/>']
        o, s.b = s.b, []; y = H-25; s.line(8, y, W-8, y, .5); [s.line(x, y, x, H-8, .25) for x in (140, 300, 346, 384)]
        s.t(12, y+7, "Lucero dog sanctuary", 4.4, 700); s.t(12, y+13, "Concept design, Yabucoa area, Puerto Rico. Not for construction.", 2.6)
        for x, l, v in ((144, "Drawing", s.title), (304, "Scale at 11 x 17", f"1:{s.scale}" if s.scale else "As noted"), (350, "Date", "Dec 29, 2026"), (388, "Sheet", s.no)): s.t(x, y+5, l, 2.2, c="#5d7076"); s.t(x, y+12, v, 5 if l == "Sheet" else 3.4 if len(v) > 40 else 3.9, 700)
        tb, s.b = s.b, o; return "".join(f+tb+o+["</svg>"])
S = []; MD = {}
def model(k): MD.setdefault(k, M(k)); return MD[k]
ORDER = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "S"]; TITLE = {k: B[k]["name"] for k in ORDER}; TITLE["D"] = "Casa, dog pavilion (five built)"; TITLE["F"] = "Forever cottage (six built)"; TITLE["S"] = "Satellite shelter prototype"
SVC = set(bd.MEP) | {"light"}; f0 = lambda v: f"{v:,.0f}"
# ---------------------------------------------------------------- floor plans
def swing(s, m, cx, cy, k):
    b = m.b; mid = b["D"]/2; cor = next((r for r in b["rooms"] if r[5] == "corridor"), None); mid = (cor[2]+cor[4])/2 if cor else mid
    for e in m.f.by_type("IfcDoor"):
        if "Dog door" in (e.Name or ""): continue
        P = up.get_local_placement(e.ObjectPlacement); w = e.OverallWidth; x, y = P[0, 3]+P[0, 0]*w/2, P[1, 3]+P[1, 0]*w/2; al = abs(P[0, 0]) > .5; ext = "Exterior" in e.Name
        if al: n = (0, (-1 if y < b["D"]/2 else 1) if ext else (-1 if y < mid else 1)); u = (1, 0)
        else: n = ((-1 if x < b["W"]/2 else 1), 0); u = (0, 1)
        for sg in ((1, -1) if w > 1.3 else (1,)):
            L = w/2 if w > 1.3 else w; hx, hy = x - u[0]*sg*w/2, y - u[1]*sg*w/2; p1 = (hx+n[0]*L, hy+n[1]*L); p2 = (hx+u[0]*sg*L, hy+u[1]*sg*L); X = lambda p: f"{cx+p[0]*k:.2f},{cy-p[1]*k:.2f}"
            cr = n[0]*u[1]*sg - n[1]*u[0]*sg; s.b.append(f'<path d="M{X((hx, hy))}L{X(p1)}A{L*k:.2f},{L*k:.2f} 0 0 {1 if cr < 0 else 0} {X(p2)}" fill="none" stroke="{INK}" stroke-width=".16"/>')
def floor(s, m, cx, cy, k, labels=True, dims=True):
    b = m.b; w_, d_ = b["W"], b["D"]; kk = b.get("kennels", ())
    dS = max(b["porch"][1] if b["porch"] else 1, 3.2 if any(q[1] == "S" for q in kk) else 0); dN = 3.2 if any(q[1] == "N" for q in kk) else 1
    s.rect(cx-1*k, cy-(d_+dN)*k, (w_+2)*k, (d_+dN+dS)*k, "none", "#7c8c90", .2); s.b[-1] = s.b[-1].replace("/>", ' stroke-dasharray="3 1.5"/>')
    for y0, y1, on in ((-dS+.0, -.1, dS > 1.5), (d_+.1, d_+dN, dN > 1.5)):
        if on: s.rect(cx, cy-y1*k, w_*k, (y1-y0)*k, "#f3eee0", "#a9b8bb", .1)
    for g, c, me in m.bake:                                              # furniture and drains seen from above
        if m.g[g] in ("furn", "steel", "cot", "bowl") or (m.g[g] == "equip" and m.nm[g] in ("Toilet", "Hand basin", "Sink", "Hose station")):
            for q in me.split(only_watertight=False): lo, hi = q.bounds; s.rect(cx+lo[0]*k, cy-hi[1]*k, (hi[0]-lo[0])*k, (hi[1]-lo[1])*k, {"cot": "#d4e6f5", "furn": "#f3e4cf", "steel": "#e6ebed", "bowl": "#d9e2e5"}.get(m.g[g], "#fff"), "#7c8c90", .1)
    s.view(m, "plan", 1.2, cx, cy, k, lambda g, n: g in ("ext", "inner", "column", "door", "window", "panel", "gate"), ["window", "door"]); swing(s, m, cx, cy, k)
    if labels:
        for i, r in enumerate(b["rooms"]):
            x, y = cx+(r[1]+r[3])/2*k, cy-(r[2]+r[4])/2*k; rw, rh = (r[3]-r[1])*k, (r[4]-r[2])*k; a = (r[3]-r[1])*(r[4]-r[2]); nm = r[0]; words = [nm]
            if r[5] == "corridor": s.t(x, y+1, f"{m.k}{i+1:02d}  Corridor", 2.4, 400, "middle"); continue
            if len(nm)*1.55 > rw-2 and " " in nm: h_ = nm.split(); c_ = min(range(1, len(h_)), key=lambda j: abs(len(" ".join(h_[:j]))-len(" ".join(h_[j:])))); words = [" ".join(h_[:c_]), " ".join(h_[c_:])]
            sz = min(2.7, (rw-1.2)/max(map(len, words))/.62); y += 0
            q = next((q for q in b.get("kennels", ()) if q[0] == r[0]), None)
            if q and k != "D" and m.k != "D": y = cy - ((r[2]+2.5+r[4])/2 if q[1] == "S" else (r[2]+r[4]-2.5)/2)*k
            wb = max(map(len, words))*sz*.62+1.5; s.rect(x-wb/2, y-6, wb, 6.8+3.1*len(words), "#fff", "none"); s.b[-1] = s.b[-1].replace("/>", ' fill-opacity=".86"/>')
            s.t(x, y-3.4, f"{m.k}{i+1:02d}", 2.6, 700, "middle", RED); [s.t(x, y+j*3.1, w1, sz, 400, "middle") for j, w1 in enumerate(words)]; s.t(x, y+len(words)*3.1, f"{a:.0f} m²", 2.1, 400, "middle", "#5d7076")
    if dims:
        top = cy-(d_+dN)*k-5; bot = cy+dS*k+6; s.dim(cx, cx+w_*k, top-6, w_); s.vdim(cy-d_*k, cy, cx-1*k-12, d_)
        for rows_, y in (([r for r in b["rooms"] if abs(r[4]-d_) < .01], top), ([r for r in b["rooms"] if r[2] == 0], bot)):
            for r in sorted(rows_, key=lambda r: r[1]): s.dim(cx+r[1]*k, cx+r[3]*k, y, r[3]-r[1], True)
        ys = sorted({0, d_} | {r[2] for r in b["rooms"] if r[1] == 0 or r[5] == "corridor"} | {r[4] for r in b["rooms"] if r[1] == 0 or r[5] == "corridor"}); [s.vdim(cy-q*k, cy-p*k, cx-1*k-5, q-p, True) for p, q in zip(ys, ys[1:])]
        xs = cx+w_*k*.62; s.line(xs, cy-(d_+dN)*k-2, xs, cy-(d_+dN)*k+3, .5, RED); s.line(xs, cy+dS*k-3, xs, cy+dS*k+2, .5, RED); s.t(xs+1.5, cy+dS*k+2, "Section", 2.3, 700, c=RED)
def notes_for(k):
    b = B[k]; L = [f"Floor area {area(k)} m² ({f0(area(k)*N.SF)} sq ft); covered outside {covered(k):.0f} m²"]
    if dogs(k): L.append({"E": "Four nursery rooms, one mother and litter in each", "F": "Six long-stay dogs living as a household; fenced yard behind"}.get(k, f"{suites(k)} suites, each 1.8 x 2.1 m inside and 1.8 x 3.0 m outside"))
    L += {"A": ["Meet rooms let families sit with a dog away from the kennels"], "B": ["Clean flow runs exam, prep, surgery, recovery; the east door serves pickups"], "C": ["Sits west of the kennels, so trade winds carry air away from them", "Every ward exhausts through its own roof fan"], "D": ["Center aisle 5.0 m between gates; trench drain at the foot of every suite", "Hub end faces the commons"], "G": ["Clear hall 16 x 16 m under three concrete beams", "Refuge design needs an engineer's storm-shelter check"], "I": ["Generator, batteries, fire pump and water treatment in separate rooms"], "S": ["Fits a one-cuerda lot. Same plan in every town"]}.get(k, [])
    return L
for i, k in enumerate(ORDER):
    b, m = B[k], model(k); s_ = next(q for q in (75, 100, 125, 150) if (b["W"]+2)*1000/q < 330 and (b["D"]+8)*1000/q < 172); k_ = 1000/s_; dN = 3.2 if any(q[1] == "N" for q in b.get("kennels", ())) else 1
    s = Sheet(f"A-{101+i}", f"{TITLE[k]}: floor plan", s_); floor(s, m, (W-b["W"]*k_)/2+6, 34+(b["D"]+dN)*k_, k_); s.text(20, 230, notes_for(k)[:4], 2.8, 4.9); s.north(406, 32); s.bar(330, 240, k_, 2); S.append(s)
# ---------------------------------------------------------------- elevations and sections
OUTW = lambda g, n: g in ("ext", "roof", "column", "run", "slab", "door", "window", "solar", "gate", "panel")
for i, k in enumerate(ORDER):
    b, m = B[k], model(k); h = bd.height(b); rise = max(h(0), h(b["D"]/2), h(b["D"]), h(b["D"]+(3.2 if any(q[1] == "N" for q in b.get("kennels", ())) else 1)) if b["roof"] == "shed" else 0)+.55
    s_ = next(q for q in (60, 75, 100, 125, 150) if (b["W"]+3)*1000/q < 400 and (3*rise+.8)*1000/q+48 < 232); k_ = 1000/s_; s = Sheet(f"A-{201+i}", f"{TITLE[k]}: elevations and section", s_); hc = {"D": "f08a6b", "F": "8fd0c0"}.get(k)
    x0 = (W-b["W"]*k_)/2; y1 = 14+rise*k_; s.face(m, (0, 1, 0), (0, 0, 1), x0, y1, k_, OUTW, hc); s.line(x0-2*k_, y1, x0+(b["W"]+2)*k_, y1, .5); s.cap(W/2, y1+7, "South elevation")
    y2 = y1+12+rise*k_; xe = (W-b["D"]*k_)/2; s.face(m, (-1, 0, 0), (0, 0, 1), xe, y2, k_, OUTW, hc); s.line(xe-5*k_, y2, xe+(b["D"]+5)*k_, y2, .5); s.cap(W/2, y2+7, "East elevation")
    y3 = y2+12+rise*k_; s.view(m, "section-x", b["W"]*.62, xe, y3, k_, lambda g, n: g in ("ext", "inner", "roof", "slab", "footing", "column", "run", "door", "window", "panel", "furn", "steel", "cot")); s.line(xe-5*k_, y3, xe+(b["D"]+5)*k_, y3, .3, "#7a5f36"); s.cap(W/2, y3+.8*k_+5, "Section, looking west")
    X = xe+(b["D"]+3.9)*k_; s.vdim(y3-h(b["D"])*k_, y3, X, h(b["D"])); s.text(20, y3-14, ["Roof: 200 mm concrete", "Walls: reinforced block", "Footings: 0.75 m below floor"], 2.5, 4.4); s.bar(20, 247, k_, 2); S.append(s)
# ---------------------------------------------------------------- services, four small plans a sheet
for i, k in enumerate(ORDER):
    b, m = B[k], model(k); s_ = next(q for q in (100, 125, 150, 175, 200, 225, 250) if (b["W"]+3)*1000/q < 192 and (b["D"]+5)*1000/q < 98); k_ = 1000/s_; s = Sheet(f"E-{101+i}", f"{TITLE[k]}: services", s_)
    for j, (ti, gs) in enumerate((("Air: supply trunk, and a roof fan for each room", ("air", "exhaust")), ("Water and drains", ("cw", "hw", "waste")), ("Sprinklers and fire alarm", ("sprinkler", "alarm")), ("Power and lighting", ("power", "light")))):
        cx = 14+(j % 2)*205+(200-b["W"]*k_)/2; cy = 20+(j//2)*115+(b["D"]+2.2)*k_; s.view(m, "plan", 1.2, cx, cy, k_, lambda g, n: g in ("ext", "inner"), light=True)
        for g, c, me in sorted(m.bake, key=lambda q: q[2].bounds[1][2]):
            if m.g[g] in gs or (m.g[g] == "equip" and m.sy[g] in [bd.SYS[q][0] for q in gs if q in bd.SYS]) or ("cw" in gs and m.sy[g] == "Plumbing"):
                U = unary_union([Polygon(f).buffer(1e-3) for f in me.vertices[:, :2][me.faces]]); 
                for p in getattr(U, "geoms", [U]): s.path([[(cx+x*k_, cy-y*k_) for x, y in p.exterior.coords]], FILL.get(m.g[g], "#bbb"), .08, FILL.get(m.g[g], INK) if m.g[g] != "equip" and m.g[g] != "light" else INK)
        s.cap(114+(j % 2)*205, 20+(j//2)*115-3+0, ti)
    c = collections.Counter(m.g[q[0]] for q in m.bake); nm = collections.Counter(m.nm[q[0]] for q in m.bake); s.t(14, 249, f"{nm['Sprinkler head']} sprinkler heads, {nm['LED light']} lights, {nm['Smoke detector']} detectors, {nm['Supply diffuser']} diffusers, {nm['Roof exhaust fan']} roof fans. Every line is joined end to end in the model. Drain falls, supports and wiring sizes are not designed.", 2.6)
    if k in "FH": s.t(114, 24, "Cooling here is by split units, not shown", 2.4, 400, "middle")
    S.append(s)
# ---------------------------------------------------------------- site sheets
g = N.GR; U = N.U; NET = N.NET; R, WK = cp.road_lines(); PH = {1: "#f08a6b", 2: "#f0c24a", 3: "#7fc4b8"}
cm = ifcopenshell.open("docs/ifc/campus.ifc"); TR = []
for e in cm.by_type("IfcGeographicElement"):
    if e.Name in ("Palm crown", "Tree crown"): V = np.array(e.Representation.Representations[0].Items[0].Coordinates.CoordList); TR.append((*V[:, :2].mean(0), np.ptp(V[:, 0])/2, e.Name[0]))
def siteplan(s, k, ox, oy, phases=None, trees=True, roofs=True, label=True):
    P = lambda L: [(ox+x*k, oy-y*k) for x, y in L]; s.path([P([(0, 0), (320, 0), (320, 300), (0, 300)])], "#f1f5e6", .2)
    for n, L, w, ph in R: s.path([P(list(LineString(L).buffer(w/2, cap_style=2 if n == "Parking court" else 1).exterior.coords))], "#cfcdc6", .08, "#9a9890")
    for n, L, w, ph in WK: s.path([P(list(LineString(L).buffer(w/2).exterior.coords))], "#f0dfb4", .08, "#c8b583")
    s.path([P(st.ellipse(*HUB, 29, 29))], "#d5e6b0", .12); s.path([P([(HUB[0]+x, HUB[1]-9+y) for x, y in unary_union([Polygon(st.rect(0, 0, 13, 4.2))]+[Polygon(st.ellipse(a*6.6, c*2.2, 2.9, 2.9)) for a in (-1, 1) for c in (-1, 1)]).exterior.coords])], "#8fd0e4", .15)
    for i, (x, y, a, b_, t) in enumerate(TOES): s.path([P(st.ellipse(x, y, b_, a, t))], "#d5e6b0" if not phases else PH[(3, 2, 1, 3)[i]], .15, op=.6 if phases else 1)
    for a in (50, 66, 82, 98, 114, 130): s.path([P(st.rect(*ring(a, 129.5), 18, 15, a-90))], "#d5e6b0" if not phases else PH[3], .12, op=.6 if phases else 1)
    s.path([P(st.rect(44, 134, 36, 26))], "#d5e6b0" if not phases else PH[2], .15, op=.6 if phases else 1); [s.circ(ox+48*k, oy-246*k, r*k, "none", "#c98aa0", .3) for r in (5.5, 9, 12.2)]
    if trees:
        for x, y, r, q in TR: s.circ(ox+x*k, oy-y*k, round(r*k, 2), "#b9d596" if q == "T" else "#cfe0a0", "#7f9f5f", .06)
    for x in (149, 181):
        for y in (27, 42): s.path([P(st.rect(x, y, 28, 5.6))], "#3a5a8f", .1)
    for i in range(4): s.circ(ox+(291+4.9*(i % 2))*k, oy-(63.5+5*(i//2))*k, round(2.2*k, 2), "#3d8f7a")
    for n, b_, x, y, t, ph in PLACE:
        q = B[b_]; e = 3.2 if b_ == "D" else 1; col = PH[ph] if phases else "#fff"; s.path([P(st.rect(x, y, q["W"]+2, q["D"]+2*e, t))], "#e9e5da" if not phases else col, .12); s.path([P(st.rect(x, y, q["W"], q["D"], t))], col, .35)
    s.path([P([(4, 4), (316, 4), (316, 296), (4, 296)])], "none", .3, dash="4 1 1 1")
CODE = {}
for i, (n, *_) in enumerate(PLACE): CODE[n] = i+1
def tags(s, k, ox, oy):
    for n, b_, x, y, t, ph in PLACE: s.circ(ox+x*k, oy-y*k, 2.7, "#fff", INK, .3); s.t(ox+x*k, oy-y*k+1.1, CODE[n], 3, 700, "middle")
KS = .75; ox, oy = 20, 242
s = Sheet("C-101", "Campus site plan", 1333); siteplan(s, KS, ox, oy); tags(s, KS, ox, oy); s.north(268, 26); s.bar(24, 249.5, KS, 10)
s.table(284, 24, ["", "Building", "m²", "Dogs", "Phase"], [(CODE[n], n, area(b_), dogs(b_) or "", ph) for n, b_, x, y, t, ph in PLACE]+[("", "Total", f0(N.A_CAMPUS), N.CAP, "")], [9, 66, 18, 18, 18], 2.8, 5.4, (2, 3, 4))
s.text(284, 140, [f"Land modeled: 320 x 300 m, {N.CUERDAS:.0f} cuerdas ({N.ACRES:.0f} acres).", "The commons, four play yards and five casas", "make a paw print. The splash pool is a bone.", "Quarantine stands at the west end, downwind", "of the kennels in the easterly trade winds.", "The site is illustrative. No parcel has been", "chosen and no survey exists.", f"{len(TR)} trees shown. Boundary fence 2.1 m high."]); S.insert(0, s)
s = Sheet("C-102", "Grading and storm water", 1333); siteplan(s, KS, ox, oy, trees=False); import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
xx, yy = np.arange(0, 321, 2.), np.arange(0, 301, 2.); XX, YY = np.meshgrid(xx, yy); ZZ = g.at(XX, YY); lv = np.arange(math.floor(ZZ.min()), math.ceil(ZZ.max())+1, 1.); cs = plt.contour(XX, YY, ZZ, lv)
for l, segs in zip(cs.levels, cs.allsegs):
    for q in segs:
        if len(q) > 3: s.path([[(ox+x*KS, oy-y*KS) for x, y in q]], "none", .35 if l % 5 == 0 else .14, "#8a5a2b", close=False)
        if len(q) > 40 and l % 2 == 0: x, y = q[len(q)//8]; s.t(ox+x*KS, oy-y*KS, f"{l:.0f}", 2.3, 700, "middle", "#8a5a2b")
for n, b_, x, y, t, ph in PLACE: z = float(natural(x, y)) if False else round(float(st.natural(x, y)), 1)+.2; s.t(ox+x*KS, oy-y*KS+1, f"{z:.1f}", 2.6, 700, "middle", RED)
X = lambda p: (ox+p[0]*KS, oy-p[1]*KS)
for cx, cy, a, b_, d in U.BASINS: s.path([[X(p) for p in st.ellipse(cx, cy, a, b_)]], "#8fd0e4", .2, op=.7)
def net(s, tag, lw=.7, inch=True):
    c = "#"+U.COL[tag]; Q = NET[tag]
    for a, b_, ph, sz, fl in Q["runs"]: s.path([[X(Q["pts"][a]), X(Q["pts"][b_])]], "none", lw if sz >= .1 and tag != "udata" else lw*.55, c, close=False)
net(s, "ustorm", 1.0)
for i, v in NET["ustorm"]["pts"].items():
    if v[3] == "inlet": x, y = X(v); s.rect(x-1, y-1, 2, 2, "#fff", "#18a0a8", .4)
s.north(268, 26); s.bar(24, 249.5, KS, 10)
imp = N.HARD; qv = N.STORM100
sl = []
for n, L, w, ph in WK: Q = st.resample(L, 6); z = g.at(Q[:, 0], Q[:, 1]); d = np.hypot(*np.diff(Q, axis=0).T); sl.append((n, float((abs(np.diff(z))/d).max())))
steep = [n for n, v in sl if v > .05]
s.text(284, 26, ["Contours every 1 m, on an assumed hillside that", "rises about 3% from the entrance to the north.", "Red figures are finished floor levels in meters.", "", f"Roofs, roads and walks: {f0(imp)} m²", f"Water from a 100 mm storm on them: {f0(qv)} m³", f"Two basins hold {f0(N.BASIN)} m³ and soak it in.", f"{N.count('ustorm', 'inlet')} inlets, {f0(N.ln('ustorm'))} m of 450 mm storm drain.", f"Shaping the site: {f0(N.CUT)} m³ cut, {f0(N.FILL_)} m³ fill.", "", f"Walks steeper than 1:20 somewhere: {len(steep)} of {len(sl)}", *__import__("textwrap").wrap(", ".join(steep), 44), "Those need a gentler route or handrails.", "Real hillside parcels here can be far steeper.", "", "No building goes in the maritime-terrestrial zone,", "the coastal setback or a FEMA flood zone.", "Confirm all three on the real parcel first."]); S.insert(1, s)
def utilsheet(no, title):
    s = Sheet(no, title, 1333); siteplan(s, KS, ox, oy, trees=False); s.north(268, 26); s.bar(24, 249.5, KS, 10); return s
def boxed(s, x, y, txt, c): w = len(txt)*1.32+1.6; s.rect(x-w/2, y-1.7, w, 3.1, "#fff", c, .15); s.t(x, y+.65, txt, 2, 700, "middle", c)
def key(s, y, rows):
    for i, (c, w, l) in enumerate(rows): s.line(284, y+i*5.2-1, 294, y+i*5.2-1, w, c); s.t(297, y+i*5.2, l, 2.8)
    return y+len(rows)*5.2
def sizes(s, tag, spots):
    for (x, y), t_ in spots: boxed(s, *X((x, y)), t_, "#"+U.COL[tag])
s = utilsheet("C-103", "Water and fire protection plan"); net(s, "urain", .6); net(s, "uwater", .8); BL, RD = "#2f6fd6", "#d8262c"
for i, v in NET["uwater"]["pts"].items():
    x, y = X(v)
    if v[3] == "hydrant": s.path([[X(p) for p in st.ellipse(v[0], v[1], 45.7, 45.7)]], "none", .1, RD, dash="1.5 1.5"); s.circ(x, y, 1.6, RD, RD); s.t(x, y+.8, "H", 2.2, 700, "middle", "#fff")
    if v[3] == "service": s.rect(x-.8, y-.8, 1.6, 1.6, "#fff", BL, .3)
x, y = X(U.FIRE_TANK[:2]); s.circ(x, y, U.FIRE_TANK[2]*KS, "#f2c0ba", RD, .3)
sizes(s, "uwater", (((140, 52.4), "150"), ((247.7, 82), "150"), (ring(72, 100.7), "150"), (ring(118, 100.7), "150"), ((74.3, 74), "150")))
s.note(*X((183, 3)), 292, 236, "Meter and backflow preventer at the road", BL); s.note(*X(U.FIRE_TANK), 292, 214, "Fire water tank", RD); s.note(*X((296, 68.5)), 292, 206, "Four rainwater tanks"); s.note(*X((275, 69)), 292, 198, "Domestic and fire pumps, filters, UV")
y = key(s, 24, ((BL, .8, "Water and fire main, sizes in mm"), ("#7fb8f0", .6, "Roof rain to the tanks"), (RD, .2, "46 m (150 ft) circle at each hydrant")))
s.table(284, y+5, ["Quantities", "Ph 1", "Ph 2", "Ph 3"], [("Main, 150 mm, m", *[f0(N.ln("uwater", p, .15)) for p in (1, 2, 3)]), ("Building lines, 100 mm, m", *[f0(N.ln("uwater", p, .1)) for p in (1, 2, 3)]), ("Rain lines, m", *[f0(N.ln("urain", p)) for p in (1, 2, 3)]), ("Hydrants", *[N.count("uwater", "hydrant", p) for p in (1, 2, 3)]), ("Building valves", *[N.count("uwater", "service", p) for p in (1, 2, 3)])], [66, 18, 18, 18], right=(1, 2, 3))
s.table(284, y+44, ["Supply and storage", ""], [("Daily use, 128 dogs and staff", f"{N.USE:.0f} m³"), ("Rain caught from roofs a year", f"{f0(N.HARVEST)} m³"), ("Yearly use", f"{f0(N.NEED)} m³"), ("Rain storage, four tanks", f"{N.TANK:.0f} m³"), ("Days of supply when full", f"{N.TANK/N.USE:.0f}"), ("Fire tank", f"{N.FIRE_M3:.0f} m³"), ("Minutes at 1,000 gpm", f"{N.FIRE_MIN:.0f}")], [84, 34], right=(1,))
s.text(284, y+92, ["Water main 0.95 m deep, 3 m clear of the sewer", "side to side and always above it at crossings.", "Loop closes in phase 2; phase 1 is two dead ends.", "Rain is filtered and UV treated for washing.", "The road supply is the drinking water source.", "Pressure and flow at the road are not known.", "The fire flow is an assumption for the fire", "marshal and the fire engineer to set.", "", "All site lines stop at a valve or cleanout just", "outside each building. The last few meters", "inside are not joined to the building pipes yet."], 2.7, 4.7); S.insert(2, s)
s = Sheet("C-104", "Phasing plan", 1333); siteplan(s, KS, ox, oy, phases=True, trees=False); tags(s, KS, ox, oy); s.north(268, 26); s.bar(24, 249.5, KS, 10); y = 24
for p, t_ in ((1, "Phase 1, opens 2030"), (2, "Phase 2, opens 2032"), (3, "Phase 3, opens 2034")):
    s.rect(284, y-3.2, 5, 4.2, PH[p]); s.t(292, y, t_, 3.6, 700); L = [n for n, *r in PLACE if r[-1] == p]; txt = {1: ["Welcome center, hospital, intake, service barn,", "casas 1 and 2, roads, power and water, beach outpost"], 2: ["Training hall and refuge, puppy house, casa 3,", "agility yard, satellites in Ponce and Mayagüez"], 3: ["Casas 4 and 5, six cottages, staff house, trail and", "garden, satellites in Arecibo and Fajardo"]}[p]
    y = s.text(284, y+6, txt+[f"{f0(N.AREA_P[p])} m² on campus, housing for {N.DOGS[p]} dogs" + ("" if p == 1 else ", plus 32 in satellites")], 2.8, 5)+6
s.text(284, y+4, ["Each phase works on its own. The next starts only", "when its capital is pledged and the running costs", "of the last are covered."]); S.insert(3, s)
BR = "#8a5a2b"; Q = NET["usewer"]; s = utilsheet("C-105", "Sewer and treatment plan"); net(s, "usewer", .8); MHN = {}
for i, (kk, v) in enumerate((a, b_) for a, b_ in Q["pts"].items() if b_[3] == "manhole"): MHN[kk] = i+1; x, y = X(v); s.circ(x, y, 1.55, "#fff", BR, .3); s.t(x, y+.65, i+1, 1.75, 700, "middle", BR)
for kk, v in Q["pts"].items():
    if v[3] == "cleanout": x, y = X(v); s.circ(x, y, .6, BR, BR)
for a, (b_, ph) in Q["tree"].items():
    if a.startswith("S "): continue
    p, q = Q["pts"][a], Q["pts"][b_]; L_ = math.dist(p[:2], q[:2])
    if L_ > 17: x, y = X(((p[0]+q[0])/2, (p[1]+q[1])/2)); an = -math.degrees(math.atan2(q[1]-p[1], q[0]-p[0])); an = an-180 if an > 90 else an+180 if an < -90 else an; s.t(x-1.6*math.sin(math.radians(-an))*0, y-1.1, f"{(p[2]-q[2])/L_*100:.1f}%", 1.9, 400, "middle", BR, an)
px, py = U.PLANT; s.path([[X(p) for p in st.rect(px+1.4, py, 13, 3.4)]], "#7f8f86", .3)
for x, y, w, d in U.FIELDS: s.path([[X(p) for p in st.rect(x, y, w, d)]], "#d9c7a8", .25, op=.8); [s.path([[X((x-w/2, y-d/2+.6+j*1.8)), X((x+w/2, y-d/2+.6+j*1.8))]], "none", .12, BR, dash="1 .6", close=False) for j in range(int(d//1.8)+1)]
s.path([[X((px, py)), X((px, 13)), X((194, 13))]], "none", .35, BR, dash="2 1", close=False)
s.note(*X((px+3, py)), 292, 214, "Packaged treatment plant", BR); s.note(*X((U.FIELDS[1][0], 12)), 292, 236, "Drip fields for treated water", BR)
y = key(s, 24, ((BR, .8, "Gravity sewer, 200 mm main, 100 mm laterals"), (BR, .35, "Treated water to the drip fields, pumped")))
s.table(284, y+5, ["Quantities", "Ph 1", "Ph 2", "Ph 3"], [("Main, 200 mm, m", *[f0(N.ln("usewer", p, .2)) for p in (1, 2, 3)]), ("Laterals, 100 mm, m", *[f0(N.ln("usewer", p, .1)) for p in (1, 2, 3)]), ("Manholes", *[N.count("usewer", "manhole", p) for p in (1, 2, 3)])], [66, 18, 18, 18], right=(1, 2, 3))
sl_ = [(Q["pts"][a][2]-Q["pts"][b_][2])/math.dist(Q["pts"][a][:2], Q["pts"][b_][:2]) for a, (b_, _) in Q["tree"].items() if not a.startswith("S ")]
s.table(284, y+36, ["Design", ""], [("Average flow, all phases", f"{N.SEW:.0f} m³ a day"), ("Plant size", f"{N.SEW_DESIGN:.0f} m³ a day"), ("Drip fields", f"{f0(N.FIELD_M2)} m²"), ("Load on the soil", f"{N.FIELD_RATE:.0f} L/m² a day"), ("Flattest main", f"{min(sl_)*100:.1f}%"), ("Deepest manhole", f"{max(v for k_, v in Q['depth'].items() if k_ in MHN):.1f} m")], [76, 42], right=(1,))
s.text(284, y+78, ["Everything drains by gravity; no lift station.", "Kennel drains pass a hair and solids trap first.", "The hospital and quarantine drains need a", "disinfection step before they join the main.", "", "Assumes no public sewer at the road. If there is", "one, the plant and fields drop out.", "Field size rests on a soil test nobody has done.", "The plant and fields need Puerto Rico permits."], 2.7, 4.7); S.insert(4, s)
# sewer profile
s = Sheet("C-106", "Sewer profiles"); PF = [("West main: north arc to the treatment plant", "NW7"), ("East main: north arc to the treatment plant", "NE1")]
for n_, (ttl, a) in enumerate(PF):
    ch = [a]
    while ch[-1] in Q["tree"]: ch.append(Q["tree"][ch[-1]][0])
    D_ = np.r_[0, np.cumsum([math.dist(Q["pts"][p][:2], Q["pts"][q][:2]) for p, q in zip(ch, ch[1:])])]; kx = 370/max(D_[-1], 1); kx = min(kx, .95); ky = 6.2; zb0 = 22; x0, yb = 34, 24+ky*12.5+n_*113
    for z_ in range(22, 35, 2): s.line(x0, yb-(z_-zb0)*ky, x0+D_[-1]*kx, yb-(z_-zb0)*ky, .08, "#b8c4c8"); s.t(x0-2, yb-(z_-zb0)*ky+1, z_, 2.3, 400, "end")
    gl = []
    for p, q, d0, d1 in zip(ch, ch[1:], D_, D_[1:]):
        for t_ in np.linspace(0, 1, 9): xx_, yy_ = Q["pts"][p][0]*(1-t_)+Q["pts"][q][0]*t_, Q["pts"][p][1]*(1-t_)+Q["pts"][q][1]*t_; gl.append((x0+(d0*(1-t_)+d1*t_)*kx, yb-(float(g.at(xx_, yy_))-zb0)*ky))
        s.path([[(x0+d0*kx, yb-(Q["pts"][p][2]-zb0)*ky), (x0+d1*kx, yb-(Q["pts"][q][2]-zb0)*ky)]], "none", 1.1, BR, close=False)
        if d1-d0 > 14: s.t(x0+(d0+d1)/2*kx, yb-((Q["pts"][p][2]+Q["pts"][q][2])/2-zb0)*ky+4.4, f"{(Q['pts'][p][2]-Q['pts'][q][2])/(d1-d0)*100:.1f}%", 2, 400, "middle", BR)
    s.path([gl], "none", .45, "#5b8a3a", close=False); last = -9
    for p, d0 in zip(ch, D_):
        x = x0+d0*kx; z_ = Q["pts"][p][2]; s.line(x, yb-(z_-zb0)*ky, x, yb-(float(g.at(*Q["pts"][p][:2]))-zb0)*ky, .5)
        if x-last > 6.5: s.t(x, yb+4, "Plant" if p == "Plant" else f"{MHN[p]}", 2.4, 700, "middle"); s.t(x+.8, yb+13.5, f"{z_:.2f}", 2.1, 400, "middle", rot=-90); last = x
    s.t(x0-2, yb+4, "Manhole", 2, 400, "end"); s.t(x0-2, yb+12, "Invert, m", 2, 400, "end"); s.t(x0, yb-12.2*ky-1, ttl, 3.6, 700); s.t(x0+D_[-1]*kx, yb-12.2*ky-1, f"{D_[-1]:.0f} m long. Green is finished ground, brown is the pipe. Heights are stretched {ky/kx:.0f} times.", 2.5, 400, "end")
S.insert(5, s)
# power
s = utilsheet("C-107", "Power, data and site lighting plan"); PW, DA = "#e03a2a", "#f39a1e"; net(s, "upower", .8); net(s, "udata", .7); 
for x_, y_, ph in N.LIGHTS: x, y = X((x_, y_)); s.circ(x, y, 1.1, "#ffd75e", INK, .15)
for v in NET["upower"]["pts"].values():
    x, y = X(v)
    if v[3] == "transformer": s.rect(x-1.7, y-1.7, 3.4, 3.4, "#5d7f63", INK, .2); s.t(x, y+.8, "T", 2.3, 700, "middle", "#fff")
    if v[3] == "service": s.rect(x-.8, y-.8, 1.6, 1.6, "#fff", PW, .3)
x, y = X((286.1, 55.2)); s.rect(x-2.2, y-2.2, 4.4, 4.4, "#5d7f63", INK, .3); s.t(x, y+.9, "MT", 1.7, 700, "middle", "#fff")
s.note(*X(U.UTIL_POLE), 292, 236, "Utility pole, power and internet", PW); s.note(*X((286.1, 55.2)), 292, 214, "Main transformer, 500 kVA"); s.note(*X((275, 69)), 292, 206, "Batteries, generator, main switchboard"); s.note(*X((181, 42)), 292, 222, "Solar parking canopies")
y = key(s, 24, ((PW, .8, "Power duct bank"), (DA, .5, "Data conduit"))); s.circ(289, y-1, 1.1, "#ffd75e", INK, .15); s.t(297, y, "Road light, 4 m pole, shielded amber", 2.8)
s.table(284, y+8, ["Quantities", "Ph 1", "Ph 2", "Ph 3"], [("Main duct bank, m", *[f0(N.ln("upower", p, .1)) for p in (1, 2, 3)]), ("Building feeders, m", *[f0(N.ln("upower", p, .08)) for p in (1, 2, 3)]), ("Data conduit, m", *[f0(N.ln("udata", p)) for p in (1, 2, 3)]), ("Pad transformers", *[N.count("upower", "transformer", p)+(p == 1) for p in (1, 2, 3)]), ("Road lights", *[sum(l[2] == p for l in N.LIGHTS) for p in (1, 2, 3)])], [66, 18, 18, 18], right=(1, 2, 3))
s.table(284, y+48, ["Power", ""], [("Panels on roofs and canopies", f"{N.KWP:.0f} kWp"), ("Output a year at 1,450 kWh/kWp", f"{f0(N.KWH/1000)} MWh"), ("Estimated use a year", f"{f0(N.LOAD/1000)} MWh"), ("Batteries", f"{N.BATT} kWh")], [84, 34], right=(1,))
s.text(284, y+86, ["All power on site is underground, out of the wind.", "Solar, batteries and generator can run the campus", "with the grid down.", "Lights are low, shielded and amber for wildlife.", "Loads, cable sizes and backup are on E-001 to", "E-003. The utility's terms are not known.", "", "Hurricane warning: tow the beach outpost in, move", "casa dogs inside, take staff and cottage dogs to the", "refuge, fill the tanks and test the generator."], 2.7, 4.7); S.insert(6, s)
# roads and fire access
s = utilsheet("C-108", "Roads and fire access plan"); LN = "#7a8f55"
for n_, L_, w_, ph in R: s.path([[X(p) for p in LineString(L_).buffer(w_/2, cap_style=2 if n_ == "Parking court" else 1).exterior.coords]], "#b9c98f" if "fire lane" in n_ else "#a9a8a2", .15, "#66655f")
for v in NET["uwater"]["pts"].values():
    if v[3] == "hydrant": x, y = X(v); s.circ(x, y, 1.4, "#d8262c", "#d8262c")
gr = []
for n_, L_, w_, ph in R:
    if n_ == "Parking court": continue
    q = st.resample(L_, 10); z_ = g.at(q[:, 0], q[:, 1]); d_ = np.hypot(*np.diff(q, axis=0).T); gr.append((n_, f"{w_:.1f}", f0(LineString(L_).length), f"{(abs(np.diff(z_))/d_).max()*100:.0f}%", ph))
    for i in range(3, len(q)-1, 6): x, y = X((q[i]+q[i+1])/2); up_ = z_[i+1] > z_[i]; dx, dy = (q[i+1]-q[i])*(1 if not up_ else -1); an = math.degrees(math.atan2(-dy, dx)); s.b.append(f'<g transform="translate({x:.1f},{y:.1f}) rotate({an:.0f})"><path d="M-3,0L3,0M1.4,-1.1L3,0L1.4,1.1" stroke="{RED}" stroke-width=".35" fill="none"/></g>')
s.table(284, 24, ["Road", "Width m", "Length m", "Steepest", "Ph"], gr, [50, 20, 22, 20, 10], 2.6, 5, (1, 2, 3, 4))
s.table(284, 80, ["Surface", ""], [("Asphalt roads and court", f"{f0(N.road_m2(lane=False))} m²"), ("Reinforced grass fire lanes", f"{f0(N.road_m2(lane=True))} m²"), ("Concrete walks", f"{f0(N.walk_m2())} m²")], [84, 34], right=(1,))
s.key = None; s.circ(289, 107, 1.4, "#d8262c", "#d8262c"); s.t(297, 108, "Hydrant", 2.8); s.t(289, 114, "→", 3.6, 700, "middle", RED); s.t(297, 114, "Runs downhill this way", 2.8)
s.text(284, 124, ["Fire lanes are 6.1 m (20 ft) wide and reach every", "ring of buildings, so an engine never has to cross", "a play yard. Together with the service road they", "make a loop once phase 2 is built.", "", "In phase 1 the north lane ends at the top of the", "ring and needs a temporary turnaround there.", "", "The cottages are reached on foot from the lane.", "Truck turning paths, pavement design and the", "driveway permit from the road agency are not done."], 2.7, 4.9); s.scale = 1333; S.insert(7, s)
# details
s = Sheet("C-501", "Utility and road details", 25); k = 1000/25
def soil(x, y, w, h): s.rect(x, y, w, h, "#efe6d6", "none", 0); [s.line(x+i, y+h, x+i+3, y+h+2.4, .1, "#a08a66") for i in range(0, int(w), 6)]
def trench(x, y, w, d, pipe, c, ttl, L_, twin=False):
    s.rect(x-22, y, w*k+44, d*k+6, "#e6d9bf", "#a08a66", .15); s.rect(x, y, w*k, d*k, "#f3ead7", INK, .25); s.rect(x, y+d*k-(pipe+.30)*k, w*k, (pipe+.30)*k, "#d9d6cd", INK, .15); s.circ(x+w*k/2, y+d*k-(.10+pipe/2)*k, pipe*k/2, "#fff", c, .7)
    s.line(x-22, y, x+w*k+22, y, .5, "#5b8a3a"); s.line(x+2, y+.35*k, x+w*k-2, y+.35*k, .35, c, "2 1"); s.dim(x, x+w*k, y+d*k+11, w); s.vdim(y, y+d*k-(.10+pipe/2)*k, x-9, d-.10-pipe/2, True); s.cap(x+w*k/2, y+d*k+20, ttl); [s.t(x+w*k/2, y+d*k+25+i*4, l, 2.4, 400, "middle") for i, l in enumerate(L_)]
trench(42, 28, .6, 1.13, .15, "#2f6fd6", "Water main", ["150 mm PVC on sand bedding", "blue warning tape 0.35 m down"]); trench(114, 28, .75, 2.45, .20, BR, "Sewer main", ["200 mm PVC, shallowest depth shown", "trench box where deeper than 1.5 m"])
x, y = 196, 28; s.rect(x-22, y, .7*k+44, .8*k+6, "#e6d9bf", "#a08a66", .15); s.rect(x, y, .7*k, .8*k, "#f3ead7", INK, .25); s.rect(x+3, y+.38*k, .26*k, .26*k, "#c9c4b8", INK, .2); [s.circ(x+3+a*k, y+b_*k, .05*k, "#fff", "#e03a2a", .5) for a in (.07, .19) for b_ in (.45, .57)]; s.circ(x+.55*k, y+.69*k, .03*k, "#fff", "#f39a1e", .6); s.line(x-22, y, x+.7*k+22, y, .5, "#5b8a3a"); s.dim(x, x+.7*k, y+.8*k+11, .7); s.cap(x+.35*k, y+.8*k+20, "Power and data"); [s.t(x+.35*k, y+.8*k+25+i*4, l, 2.4, 400, "middle") for i, l in enumerate(("four 100 mm ducts in concrete", "data 0.24 m lower and to one side"))]
x, y = 272, 28; s.rect(x-16, y, 1.6*k+32-8, 2.45*k+4, "#e6d9bf", "#a08a66", .15); s.rect(x, y, 1.4*k, 2.45*k, "#c9c4b8", INK, .3); s.rect(x+.1*k, y+.2*k, 1.2*k, 2.05*k, "#fff", INK, .2); s.rect(x+.4*k, y-1, .6*k, .2*k+1, "#8a8f92", INK, .2); s.rect(x-16, y+1.98*k, 16+.1*k, .2*k, "#fff", BR, .5); s.rect(x+1.3*k, y+1.98*k, .1*k+12, .2*k, "#fff", BR, .5); [s.line(x+.12*k, y+j*.3*k, x+.24*k, y+j*.3*k, .5) for j in range(2, 7)]; s.line(x-16, y, x+1.6*k+8, y, .5, "#5b8a3a"); s.dim(x+.1*k, x+1.3*k, y+2.45*k+11, 1.2); s.cap(x+.7*k, y+2.45*k+20, "Precast manhole"); s.t(x+.7*k, y+2.45*k+25, "water-tight frame and cover", 2.4, 400, "middle")
s.text(352, 32, ["Clearances used in the model:", "", "Power 0.50 m to center", "Data 0.74 m", "Water 0.95 m", "Rain lines 1.50 m", "Storm drains 1.6 m or more", "Sewer 2.25 m or more", "", "Each system keeps its own depth,", "so any two can cross. The 3D check", "found no hits between them.", "", "Pipe grades, bedding, concrete and", "covers are for the engineer to set."], 2.6, 4.8)
kk = 25; X0, Y0 = 26, 200
def road(x, w, lay, ttl, crown=True):
    y = Y0; h = 0
    for t_, c, l in lay: s.path([[(x, y+h), (x+w*kk/2, y+h-(2.2 if crown else 0)), (x+w*kk, y+h), (x+w*kk, y+h+t_*60), (x+w*kk/2, y+h+t_*60-(2.2 if crown else 0)), (x, y+h+t_*60)]], c, .2); s.note(x+w*kk-6, y+h+t_*30, x+w*kk+8, y-8+lay.index((t_, c, l))*6, l); h += t_*60
    s.dim(x, x+w*kk, Y0-9, w); s.cap(x+w*kk/2, y+h+9, ttl, "Layers drawn deeper than scale")
road(X0, 6.0, [(.075, "#4c5154", "75 mm asphalt"), (.15, "#c9c4b8", "150 mm crushed stone base"), (.20, "#e0d6c0", "200 mm select fill")], "Service road"); road(X0+196, 6.1, [(.05, "#a9c77f", "Grass in plastic grid"), (.20, "#c9c4b8", "200 mm stone and soil"), (.20, "#e0d6c0", "200 mm drained base")], "Fire lane", False); S.insert(8, s)
# satellite lot
s = Sheet("C-201", "Satellite shelter: one-cuerda lot", 300); k = 1000/300; ox2, oy2 = 40, 250; P = lambda L: [(ox2+x*k, oy2-y*k) for x, y in L]; k = 3.1
s.scale = None; s.path([P([(0, 0), (56, 0), (56, 72), (0, 72)])], "#f1f5e6", .3); [s.path([P(q)], c, .12) for q, c in ((st.rect(28, 5.5, 6, 9), "#cfcdc6"), (st.rect(28, 17, 32, 15), "#cfcdc6"), (st.rect(19, 28, 2.4, 8), "#f0dfb4"), (st.rect(15, 59, 22, 15), "#d5e6b0"), (st.rect(41, 59, 22, 15), "#d5e6b0"), (st.rect(28, 14.5, 24, 5.6), "#3a5a8f"))]
[s.circ(ox2+6.5*k, oy2-y*k, 1.8*k, "#3d8f7a") for y in (40, 44.5)]; floor(s, model("S"), ox2+16*k, oy2-34.5*k, k, labels=False, dims=False); s.dim(ox2, ox2+56*k, oy2-72*k-3 if False else 20, 56); s.vdim(oy2-72*k, oy2, 32, 72)
for x, y, l in ((28, 14.5, "Solar canopy over parking"), (15, 59, "Play yard 1"), (41, 59, "Play yard 2"), (6.5, 40, "Rainwater tanks"), (28, 40, "Shelter, 16 suites"), (28, 4, "Street")): s.note(ox2+x*k, oy2-y*k, 236, oy2-{"Play yard 1": 64, "Rainwater tanks": 47}.get(l, y)*k, l)
s.table(300, 26, ["Town", "Serves", "Phase"], [(a, b_, c) for a, b_, c in SATELLITES], [28, 62, 14], right=(2,)); s.text(300, 62, ["The same building goes up in each town, so", "drawings, permits and lessons carry over.", "Dogs stay about three weeks, then are adopted", "locally or move to the campus or a flight.", "", "Caguas is left out on purpose: The Sato Project", "already runs its Sanctuary there.", "", "Water, sewer, power and internet connect at the", "street and stop at a valve or cleanout outside.", "Rain from the roof goes to the tanks.", "", "Lots are not chosen. Municipal land is the first", "choice, through an agreement with the town."]); s.north(410, 32); SN = U.satellite_net(st.Ground((56, 72), []))
for tag, Q_ in SN.items():
    for a, b_, *_ in Q_["runs"]: p, q = Q_["pts"][a], Q_["pts"][b_]; s.path([[(ox2+p[0]*k, oy2-p[1]*k), (ox2+q[0]*k, oy2-q[1]*k)]], "none", .6, "#"+U.COL[tag], close=False)
for i, (t_, c) in enumerate((("Water", "uwater"), ("Sewer", "usewer"), ("Storm", "ustorm"), ("Rain to tanks", "urain"), ("Power", "upower"), ("Data", "udata"))): s.line(300, 150+i*5.2, 310, 150+i*5.2, .7, "#"+U.COL[c]); s.t(313, 151+i*5.2, t_, 2.8)
S.append(s)
# beach outpost
om = ifcopenshell.open("docs/ifc/beach-outpost.ifc"); BK = [(ue.get_psets(om.by_guid(a)).get("Massing_Lucero", {}).get("Group"), om.by_guid(a).Name, m_) for a, c, m_ in drawings.bake(om)]
s = Sheet("B-101", "Beach outpost at Playa Lucía", 60); k = 1000/60; ox3, oy3 = 22-15.9*k, 130+26.6*k; COLS = {**FILL, "path": "#f0dfb4", "awning": "#f6cdbd", "canopy": "#c9d2d5", "trailer": "#e9e6df", "ext": "#4fb7b3", "wheel": "#2f3436", "sign": "#d65a3a"}
for zc in (2.55+.2,):
    rk = [q for q in BK if q[0] in ("path",) and q[1] in ("Roll-out deck", "Ramp")]
    for a, n, me in rk: lo, hi = me.bounds; s.rect(ox3+lo[0]*k, oy3-hi[1]*k, (hi[0]-lo[0])*k, (hi[1]-lo[1])*k, "#f3e7c6", "#a9b8bb", .15)
    lo, hi = next(q for q in BK if q[1] == "Trailer floor")[2].bounds; s.rect(ox3+lo[0]*k, oy3-hi[1]*k, (hi[0]-lo[0])*k, (hi[1]-lo[1])*k, "#fff")
    for a, n, me in BK:
        if n in ("Exam table", "Sink", "Trailer partition", "Tow bar", "Holding crates"): l2, h2 = me.bounds; s.rect(ox3+l2[0]*k, oy3-h2[1]*k, (h2[0]-l2[0])*k, (h2[1]-l2[1])*k, COLS.get(a, "#ddd"), INK, .15)
        if n == "Trailer wall" and me.bounds[0][2] < lo[2]+.4: l2, h2 = me.bounds; s.rect(ox3+l2[0]*k, oy3-h2[1]*k, max(.06, h2[0]-l2[0])*k, max(.06, h2[1]-l2[1])*k, "#33464b", INK, .1)
s.dim(ox3+25.5*k, ox3+32.8*k, oy3-33.1*k-6, 7.3); s.vdim(oy3-33.1*k, oy3-30.6*k, ox3+25.5*k-6, 2.5); s.cap(ox3+26*k, oy3-26.6*k+9, "Plan")
for x, y, tx, ty, l in ((28.1, 32.1, 322, 30, "Exam and treatment"), (26, 32.8, 322, 22, "Sink and store"), (31.3, 32.6, 322, 38, "Four holding crates"), (29.2, 28.5, 322, 100, "Roll-out deck under the awning"), (20, 28, 322, 108, "Ramp at about 1:12")): s.note(ox3+x*k, oy3-y*k, tx, ty, l)
D3 = np.array((0, 1, 0)); it = []
for a, n, me in BK:
    if n in ("Beach", "Sea", "Access road", "Palm trunk", "Palm crown", "Tow truck") or a in ("dog",): continue
    V = me.vertices; F = np.c_[V[:, 0], V[:, 2]][me.faces]; it.append(((V@D3).min(), a, unary_union([Polygon(f).buffer(1e-3) for f in F])))
zb = 222+2.0*k
for _, a, U in sorted(it, key=lambda q: -q[0]):
    for p in getattr(U, "geoms", [U]): s.path([[(ox3+x*k, zb-y*k) for x, y in p.exterior.coords]], COLS.get(a, "#d5dadb"), .12)
s.line(20, zb-2.05*k, 312, zb-2.05*k, .5, "#c8b583"); s.cap(ox3+26*k, zb-2.05*k+7, "View from the sea")
s.text(322, 128, ["Everything here has wheels or lifts out by hand.", "It is parked on the existing access road and", "leaves for the campus before any storm.", "", "Why nothing is built on the beach:", "Hurricane Maria washed the beach clean in 2017.", "The shore is public domain with setbacks.", "Sea turtles may nest here: ask DRNA, and plan for", "no night lighting and leashed dogs in season.", "", "The Sato Project patrols this beach. The outpost", "should run under an agreement with them, not", "beside them."]); s.bar(24, 249, k, 1); S.append(s)
# structure and enlarged details
s = Sheet("S-101", "Structure: loads and typical wall section", 20); k = 50; x0, y0 = 90, 200
s.rect(x0-15, y0+0.45*k, .6*k, .3*k, "#c9c4b8"); s.rect(x0-5+0, y0-2.0*k, .2*k, 2.45*k, "#dcd8cf"); [s.line(x0-5, y0-j*.2*k, x0-5+.2*k, y0-j*.2*k, .12) for j in range(-2, 11)]; s.rect(x0+5, y0, 2.0*k, .15*k, "#c9c4b8"); s.rect(x0-35, y0, 30, .15*k, "#e4dcc8")
s.b.append(f'<path d="M{x0-8},{y0-2.0*k}l16,-3l0,6l-16,3Z" fill="#fff" stroke="{INK}" stroke-width=".2"/>'); yt = y0-3.1*k; s.rect(x0-5, yt+.35*k-0, .2*k, .55*k, "#dcd8cf"); s.rect(x0-5, yt, .2*k, .35*k, "#b9b2a5"); s.path([[(x0-60, yt+4), (x0+110, yt-6), (x0+110, yt-16), (x0-60, yt-6)]], "#c9c4b8", .3)
for a in (.05, .15): s.line(x0-5+a*k, y0+.6*k, x0-5+a*k, yt-6, .35, RED)
for x, y, tx, ty, l in ((x0+60, yt-8, 214, 36, "Concrete roof, 200 mm, No. 5 bars at 300 mm each way, top and bottom"), (x0+90, yt-14, 214, 44, "White elastomeric membrane; solar rails cast in"), (x0, yt+8, 214, 60, "Tie beam 200 x 350 mm, four No. 5"), (x0-1, y0-70, 214, 100, "200 mm block, every cell with a bar grouted solid"), (x0+60, y0+4, 214, 170, "Slab 150 mm on vapor barrier and compacted fill"), (x0, y0+.6*k, 214, 224, "Strip footing 600 x 300 mm, 0.75 m below floor")): s.note(x, y, tx, ty, l)
s.cap(x0+10, 248, "Typical wall, 1:20"); s.table(300, 116, ["Design check, first pass", ""], [("Design gust assumed", "180 mph (290 km/h)"), ("Velocity pressure", f"{N.wind(180):.0f} psf"), ("Peak roof uplift, corners", f"{N.wind(180)*1.98:.0f} psf"), ("Weight of 200 mm roof", f"{.2/.3048*150:.0f} psf")], [66, 48], right=(1,)); 
s.text(300, 148, ["At the corners uplift is more than the roof weighs,", "so the roof must be tied down through the walls to", "the footings. That is what the grouted bars do.", "", "Bar sizes are placeholders for an engineer to set.", "The wind speed for the parcel comes from Puerto", "Rico's own microzone maps. Earthquake loads,", "soil and landslide risk are not checked."], 2.7, 4.8); S.append(s)
import power_sheets as PS; made, PR, PT, PZ = PS.sheets(Sheet, model, INK, RED, f0); S += made
import struct_sheets as SS; made, SQ, SN_ = SS.sheets(Sheet, model, TITLE, INK, RED, f0, S); S += made
s = Sheet("A-501", "Kennel suite: enlarged plan", 30); k = 1000/30; m = model("D"); x0, y0 = 60-4*k+20, 124
def crop(sh, x, y, w, h, fn): id_ = f"c{len(sh.b)}"; sh.b.append(f'<clipPath id="{id_}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath><g clip-path="url(#{id_})">'); fn(); sh.b.append("</g>")
def en(): floor(s, m, x0, y0+0, k, labels=False, dims=False)
crop(s, 70, y0-3.0*k, 5.6*k, 6.1*k, en); s.dim(x0+4*k, x0+5.8*k, 26, 1.8); s.vdim(y0-2.1*k, y0, 66, 2.1); s.vdim(y0, y0+2.65*k-22 if False else y0+2.3*k, 66, 3.0) if False else None
s.cap(170, 238, "Plan of three suites")
for x, y, l in ((4.7, .55, "Raised cot"), (4.9, 1.6, "Inside room, 3.8 m²"), (6.7, 2.3, "Trench drain and gate"), (6.7, 0, "Dog door, 600 x 900 mm"), (6.7, -1.4, "Outside run, 5.4 m²")): s.note(x0+x*k, y0-y*k, 304, y0-y*k, l)
s.text(304, 200, ["Two linked spaces let staff clean one side while", "the dog stays in the other, with no handling.", "Solid dividers stop fence fighting and splash.", "Floors fall to the trench drain; walls are epoxy.", "Each hall is aired ten times an hour."]); S.append(s)
# code, schedules and checks
s = Sheet("G-002", "Program, assumptions and permits")
y = s.table(20, 26, ["Program", "Phase 1", "Phase 2", "Phase 3", "Total"], [("Campus floor area, m²", *[f0(N.AREA_P[p]) for p in (1, 2, 3)], f0(N.A_CAMPUS)), ("Dogs housed on campus", *[N.DOGS[p] for p in (1, 2, 3)], N.CAP), ("Satellite suites", 0, 32, 32, 64), ("Dogs housed, all sites", N.DOGS[1], N.DOGS[2]+32, N.DOGS[3]+32, N.CAP+64)], [74, 24, 24, 24, 24], right=(1, 2, 3, 4))
s.table(20, y+10, ["Use", "Likely code group", "Sprinklers"], [("Kennels, hospital, offices", "B, business", "Yes, by choice"), ("Training hall", "A-3, assembly", "Yes"), ("Staff house", "R-2 or R-3, residential", "Yes"), ("Service barn, stores", "S-1, storage", "Yes"), ("Battery room", "Needs its own fire review", "Yes")], [62, 62, 40])
s.text(20, y+56, ["Code groups are a first reading of the International Building Code, the base of Puerto Rico's code.", "The architect of record settles them with OGPe, the permit office.", "Storm refuge: a certified storm shelter must meet ICC 500. This drawing set does not claim that."], 2.7, 5)
s.table(226, 26, ["Permit or approval", "From"], [("Location and construction permits, single use permit", "OGPe / municipality"), ("Environmental compliance and stormwater", "OGPe, DRNA, US EPA"), ("Flood zone and coastal zone finding", "Planning Board (JP), DRNA"), ("Farm zoning or consultation of location", "Planning Board"), ("Water, septic or sewer", "AAA, Health Department"), ("Solar interconnection", "LUMA"), ("Shelter and kennel license", "Health Dept., animal control office"), ("Controlled drugs in the clinic", "ASSMCA, US DEA"), ("X-ray registration", "Health Department")], [104, 74])
s.text(226, 96, ["This list is a starting point, to be confirmed by a local permit manager.", "", "Conventions", "Dimensions run to wall centers, in meters with feet and inches.", "Room numbers start with the building's letter.", "Models are IFC4, drawn through Massing, and open in Revit, Archicad or Solibri."], 2.8, 5.2); GEN = [s]
s = Sheet("G-003", "Door, window and equipment counts"); rows = []
for k in ORDER:
    f = model(k).f; dr = [e for e in f.by_type("IfcDoor")]; c = collections.Counter(e.Name for e in f.by_type("IfcElement")); mult = {"D": 5, "F": 6, "S": 4}.get(k, 1); rows.append((k, TITLE[k].split(" (")[0].split(",")[0], mult, len([e for e in dr if "Dog door" not in e.Name]), len([e for e in dr if "Dog door" in e.Name]), len(f.by_type("IfcWindow")), c["Sprinkler head"], c["LED light"], c["Supply diffuser"], c["Roof exhaust fan"], c["Sink"]+c["Hand basin"]+c["Toilet"]+c["Hose station"], sum(ue.get_psets(e)["Massing_Lucero"].get("Panels", 0) for e in f.by_type("IfcSolarDevice"))))
tot = ["", "Total built", sum(r[2] for r in rows)] + [sum(r[i]*r[2] for r in rows) for i in range(3, 12)]
s.table(20, 26, ["", "Building, count for one", "Built", "Doors", "Dog doors", "Windows", "Sprinklers", "Lights", "Diffusers", "Roof fans", "Fixtures", "Panels"], [tuple(f0(v) if isinstance(v, int) else v for v in r) for r in rows]+[tuple(f0(v) if isinstance(v, int) else v for v in tot)], [8, 104, 22, 26, 30, 28, 30, 26, 30, 30, 28, 26], 2.8, 6.4, tuple(range(2, 12)))
s.table(20, 130, ["Finish schedule", "Floor", "Walls", "Ceiling"], [("Kennels, wards, wash rooms", "Epoxy with coved base", "Epoxy on block to 2.4 m", "Painted concrete"), ("Surgery and sterile rooms", "Welded sheet vinyl", "Epoxy", "Washable tile"), ("Lobby, offices, classrooms", "Sealed concrete", "Paint", "Acoustic panels"), ("Cottages and staff house", "Porcelain tile", "Paint", "Painted concrete"), ("Barn and plant rooms", "Sealed concrete", "Paint", "Exposed concrete")], [84, 74, 74, 60], 2.8, 6.2); GEN.append(s)
s = Sheet("G-004", "Model checks"); from aec_data import mep, mep_sizing; sys.path.insert(0, "."); from tests_clash import clashes; rows = []
for k in ORDER:
    f = model(k).f; c = mep.connectivity(f); z = mep_sizing.sizing_check(f); p = mep_sizing.pressure_loss(f); q = mep.sprinkler_coverage(f, "ordinary"); cl = sum(clashes(f"docs/ifc/buildings/{FILES[k]}.ifc")[0].values()); rows.append((TITLE[k].split(" (")[0].split(",")[0], f0(len(f.by_type("IfcElement"))), f"{c['ports_open']} of {f0(c['ports_total'])}", z["failed"], p["failed"], f"{q['sprinkler_heads']} / {q['required_heads']}", cl))
s.table(20, 26, ["Building", "Parts", "Open connections", "Speed failures", "Friction failures", "Sprinklers fitted / needed", "Collisions"], rows, [112, 26, 46, 40, 44, 60, 30], 2.8, 6.2, (1, 2, 3, 4, 5, 6)); json.dump(rows, open("docs/checks.json", "w"))
s.text(20, 110, ["Connections, air and water speed, friction and sprinkler counts come from Massing's own checks. Collisions come from a separate check in this project,", "because Massing's clash tool compared parts at their local origin and reported false hits. Pipes through slabs and fans through roofs are counted as sleeves.", "", "What these checks do not cover: structure, soil, earthquake, drain falls, electrical load, code review, cost and constructability.", "They show the model is consistent. They do not show the design is approved or safe to build."], 2.8, 5.6); GEN.append(s)
S = GEN + S
order = {"G": 0, "C": 1, "B": 2, "A": 3, "S": 4, "E": 5}; S.sort(key=lambda s: (order[s.no[0]], s.no))
# cover
c = Sheet("G-001", "Cover and sheet index")
img = pathlib.Path("art/cover.jpg")
if img.exists(): c.b.append(f'<image x="8.2" y="8.2" width="{W-16.4}" height="150" preserveAspectRatio="xMidYMid slice" xlink:href="data:image/jpeg;base64,{base64.b64encode(img.read_bytes()).decode()}"/>')
c.t(20, 174, "Lucero dog sanctuary", 11, 700); c.text(20, 183, [f"A home campus for {N.CAP} dogs near Yabucoa, Puerto Rico, with four satellite shelters", "and a towable outpost for Playa Lucía, known as Dead Dog Beach.", "", f"{f0(N.A_CAMPUS)} m² ({f0(N.A_CAMPUS*N.SF)} sq ft) in 18 buildings on about {N.CUERDAS:.0f} cuerdas", "Working name. No parcel, partner or architect of record yet.", "Concept level: good enough to budget and raise money, not to build."], 3.1, 5.6)
ALL = [c]+S; n = len(ALL); per = math.ceil(n/3)
for i, q in enumerate(ALL): c.t(196+(i//per)*76, 168+(i % per)*(82/per), q.no, 1.9, 700); c.t(206+(i//per)*76, 168+(i % per)*(82/per), q.title if len(q.title) < 58 else q.title[:56]+"…", 1.9)
if __name__ == "__main__":
    from pypdf import PdfWriter; w = PdfWriter(); idx = []
    for q in ALL: p = OUT/f"{q.no}.pdf"; v = q.svg(); (pathlib.Path("/tmp/svg")).mkdir(exist_ok=True); open(f"/tmp/svg/{q.no}.svg", "w").write(v); cairosvg.svg2pdf(bytestring=v.encode(), write_to=str(p)); w.append(str(p)); idx.append(dict(no=q.no, title=q.title))
    w.write("docs/drawings/lucero-plan-set.pdf"); json.dump(idx, open("docs/drawings/index.json", "w"), indent=1); print(n, "sheets", pathlib.Path("docs/drawings/lucero-plan-set.pdf").stat().st_size//1024, "kB"); print("steep", steep)
