"""Foundation plans, roof framing plans, details and first-pass checks for the phase 1 buildings. Runs inside draw.py."""
import math, collections, numpy as np
from shapely.geometry import box as BOX
from shapely.ops import unary_union
from lucero.program import B
from lucero.building import framing, edges, ROOF_KPA, T_INT
P1 = ["A", "B", "C", "D", "I"]; SOIL = 96.; REBAR = dict(foot=60, slab=40, roof=110, beam=160)            # kPa presumptive; kg per m3 allowances
def over(b):
    kk = b.get("kennels", ()); return max(b["porch"][1] if b["porch"] else 1., 3.2 if any(q[1] == "S" for q in kk) else 0), 3.2 if any(q[1] == "N" for q in kk) else 1.
def panels(key):
    """Roof slab panels between bearing walls and beams: x0, y0, x1, y1, short clear span, one way?, thickness needed mm."""
    b = B[key]; out = []
    for n, x0, y0, x1, y1, t in b["rooms"]:
        X = [x0]+sorted(f[0] for f in framing(key) if x0 < f[0] < x1 and f[1] < y1-.01 and f[2] > y0+.01)+[x1]
        for a, c in zip(X, X[1:]):
            s, l = sorted((c-a-.17, y1-y0-.17)); one = l/s > 2; out.append((a, y0, c, y1, s, one, 1000*(s/24 if one else l*1.1/(36+9*l/s))))
    return out
def parts(m):
    P = collections.defaultdict(list)
    for g, c, me in m.bake:
        lo, hi = me.bounds; P[m.nm[g]].append((lo[0], lo[1], hi[0], hi[1], lo[2], hi[2], abs(me.volume)))
    return P
def bearing(key):
    b = B[key]; dS, dN = over(b); D = b["D"]; fr = framing(key); wall = lambda t, h: t*h*(20 if t > .16 else 18); out = []
    eS, eN = (dS/2 if dS > 1.5 else dS), (dN/2 if dN > 1.5 else dN); lo = max(r[4]-r[2] for r in b["rooms"] if r[2] == 0); hi = max(r[4]-r[2] for r in b["rooms"] if abs(r[4]-D) < .01)
    if key == "D": lo = hi = 1.8                                          # the slab spans between beams, so the side walls carry only a strip of it
    w = max(lo/2+eS, hi/2+eN)*ROOF_KPA + wall(.2, b["H"]+.6) + .6*.3*24; out.append(("Outside wall, 0.60 m strip", w/.6))
    cor = next((r for r in b["rooms"] if r[5] == "corridor"), None); s = (max(lo, hi)/2+(cor[4]-cor[2])/2) if cor else 4.6/2+1.8
    out.append(("Inside wall, 0.50 m strip", (s*ROOF_KPA+wall(.15, b["H"]+.5)+.5*.3*24)/.5))
    if fr: out.append((f"Roof beam pad, {fr[0][6]:.1f} m square", max(f[5]/f[6]**2 for f in fr)+.3*24))
    if max(dS, dN) > 1.5: bay = b["W"]/(max(2, round(b["W"]/4.5)+1)-1); d = max(dS, dN); out.append(("Porch pad, 1.0 m square", bay*(d/2+.25)*ROOF_KPA+.3*24+3.5*.26**2*24+.26*.34*24*bay))
    return out
def quantities(m, key):
    P = parts(m); b = B[key]; foot = unary_union([BOX(*q[:4]) for n in ("Strip footing", "Interior wall footing", "Pad footing", "Beam pad footing") for q in P[n]]).area*.3; v = lambda *n: sum(q[6] for k in n for q in P[k])
    out = dict(foot=foot, slab=v("Ground slab", "Porch slab"), roof=v("Concrete roof"), beam=v("Roof beam", "Porch beam", "Porch column", "Column stub")); out["stem"] = v("Stem wall"); out["steel"] = sum(out[k]*REBAR[k] for k in REBAR)/1000; return out
def sheets(Sheet, model, TITLE, INK, RED, f0, S):
    GR = "#5d7076"; BRN = "#8a5a2b"; BM = "#2f6fd6"; K = 8.; made = []
    def base(no, key, ttl):
        b = B[key]; dS, dN = over(b); s = Sheet(no, f"{TITLE[key]}: {ttl}".replace("Veterinary hospital and spay-neuter clinic", "Veterinary hospital"), 125); cx = 48; cy = 46+(b["D"]+dN)*K
        W, D = b["W"], b["D"]; xs = sorted({round(v, 2) for e in edges(b) if e[0] == e[2] for v in (e[0],)} | {f[0] for f in framing(key)}); ys = sorted({round(e[1], 2) for e in edges(b) if e[1] == e[3]} | ({0, D}))
        T = cy-(D+dN)*K
        for i, x in enumerate(xs): X = cx+x*K; s.line(X, T-9, X, cy+dS*K+3, .08, "#8fa0a4", "4 1 1 1"); s.circ(X, T-12, 2.7, "#fff", INK, .25); s.t(X, T-11.1, i+1, 2.5, 700, "middle")
        for a, c in zip(xs, xs[1:]): s.dim(cx+a*K, cx+c*K, T-4.5, c-a, True)
        s.dim(cx, cx+W*K, T-18.5, W)
        for i, y in enumerate(ys): Y = cy-y*K; s.line(cx-1*K-14, Y, cx+(W+1)*K+3, Y, .08, "#8fa0a4", "4 1 1 1"); s.circ(cx-1*K-17, Y, 2.7, "#fff", INK, .25); s.t(cx-1*K-17, Y+.9, "ABCDEFGH"[i], 2.5, 700, "middle")
        for a, c in zip(ys, ys[1:]): s.vdim(cy-c*K, cy-a*K, cx-1*K-5, c-a, True)
        s.north(414, 24); s.bar(306, 246, K, 2); return s, b, cx, cy, dS, dN
    R = lambda s, cx, cy, q, fill, st, sw: s.rect(cx+q[0]*K, cy-q[3]*K, (q[2]-q[0])*K, (q[3]-q[1])*K, fill, st, sw)
    def legend(s, y, rows):
        for i, (f, st, sw, dash, l) in enumerate(rows):
            s.rect(306, y+i*5.4-2.6, 8, 3.2, f, st, sw); s.b[-1] = s.b[-1].replace("/>", f' stroke-dasharray="{dash}"/>') if dash else s.b[-1]; s.t(317, y+i*5.4, l, 2.6)
        return y+len(rows)*5.4
    for i, key in enumerate(P1):
        m = model(key); P = parts(m); fr = framing(key)
        s, b, cx, cy, dS, dN = base(f"S-{111+i}", key, "foundation plan")
        for n in ("Ground slab", "Porch slab"): [R(s, cx, cy, q, "#f4f2ec", "#a9b8bb", .15) for q in P[n]]
        U = unary_union([BOX(*q[:4]) for n in ("Strip footing", "Interior wall footing", "Pad footing", "Beam pad footing") for q in P[n]])
        for g in getattr(U, "geoms", [U]): s.path([[(cx+x*K, cy-y*K) for x, y in r.coords] for r in (g.exterior, *g.interiors)], "#e2d3b8", .22, BRN, dash="1.6 .8")
        for q in P["Waste and drains 100 mm"]:
            if q[5] < 0: R(s, cx, cy, q, "#c9a46a", "none", 0)
        for q in P["Stem wall"]: R(s, cx, cy, q, "#8f999c", "none", 0)
        for n in ("Porch column", "Grouted pier in wall"): [R(s, cx, cy, q, INK, INK, .1) for q in P[n]]
        for j, f in enumerate(fr):
            for y, sg in ((f[1], 1), (f[2], -1)): s.t(cx+(f[0]+f[6]/2)*K+.8, cy-y*K+(-1.2 if sg > 0 else 3.2), "F3", 2.3, 700, c=RED)
        for q in P["Pad footing"]: s.t(cx+q[2]*K+.6, cy-q[1]*K+2.4, "F4", 2.3, 700, c=RED)
        s.t(cx+b["W"]*.94*K, cy+.3*K+2.8, "F1", 2.4, 700, "middle", RED); e = next(e for e in edges(b) if not e[4]); s.t(cx+(e[0]+e[2])/2*K+(1.5 if e[0] == e[2] else 0), cy-(e[1]+e[3])/2*K-2.6, "F2", 2.4, 700, "middle", RED)
        col = sorted((q[0]+q[2])/2 for q in P["Porch column"] if q[3] < 0) or sorted((q[0]+q[2])/2 for q in P["Porch column"])
        if col: [s.dim(cx+a*K, cx+c*K, cy+dS*K+7.5, c-a, True) for a, c in zip(col, col[1:])]
        rows = [("F1", "0.60 wide x 0.30 deep", "3 No. 5 along"), ("F2", "0.50 wide x 0.30 deep", "2 No. 5 along")]
        if fr: rows.append(("F3", f"{fr[0][6]:.1f} square x 0.30 deep", "No. 5 at 200 both ways"))
        if P["Pad footing"]: rows.append(("F4", "1.0 square x 0.30 deep", "No. 4 at 200 both ways"))
        y = s.table(306, 44, ["Mark", "Size, m", "Starting steel"], rows, [14, 44, 50], 2.5, 5)
        y = legend(s, y+7, [("#e2d3b8", BRN, .22, "1.6 .8", "Footing, bottom 0.75 m below floor"), ("#8f999c", "none", 0, "", "Block stem wall, all cells grouted"), (INK, INK, .1, "", "Porch column or grouted wall pier"), ("#f4f2ec", "#a9b8bb", .15, "", "150 mm slab on compacted fill"), ("#c9a46a", "none", 0, "", "Drain under the slab")])
        y = s.table(306, y+7, ["Pressure on the soil", "kPa", ""], [(l, f"{v:.0f}", "ok" if v <= SOIL else "over") for l, v in bearing(key)], [66, 18, 20], 2.5, 5, (1,))
        s.text(306, y+7, ["Checked against 96 kPa (2,000 psf), a code default", "for soil that has not been tested.", "Drains cross stem walls in sleeves.", "Starting steel is for pricing. The engineer sets", "sizes after the soil report, for wind and earthquake."], 2.5, 4.4); made.append(s)
    for i, key in enumerate(P1):
        m = model(key); P = parts(m); fr = framing(key)
        s, b, cx, cy, dS, dN = base(f"S-{121+i}", key, "roof framing plan"); W, D = b["W"], b["D"]
        R(s, cx, cy, (-1, -dS, W+1, D+dN), "#f8f6f0", INK, .35)
        for a, y0, c, y1, sp, one, need in panels(key): R(s, cx, cy, (a, y0, c, y1), "#eef4f6" if not one else "#f6efe2", "none", 0)
        for x0, y0, x1, y1, ex in edges(b): t = (.2 if ex else T_INT)/2; R(s, cx, cy, (min(x0, x1)-t, min(y0, y1)-t, max(x0, x1)+t, max(y0, y1)+t), "#aab4b7", "none", 0)
        for n in ("Porch beam", "Roof beam"): [R(s, cx, cy, q, "#bcd2f2", BM, .3) for q in P[n]]
        for n in ("Porch column", "Grouted pier in wall"): [R(s, cx, cy, q, INK, INK, .1) for q in P[n]]
        for a, y0, c, y1, sp, one, need in panels(key):
            x, y, w, h = cx+(a+c)/2*K, cy-(y0+y1)/2*K, (c-a)*K, (y1-y0)*K
            def arr(horiz, L):
                s.b.append(f'<g transform="translate({x:.1f},{y:.1f}) rotate({0 if horiz else 90})"><path d="M{-L/2:.1f},0L{L/2:.1f},0M{-L/2+1.6:.1f},-.9L{-L/2:.1f},0L{-L/2+1.6:.1f},.9M{L/2-1.6:.1f},-.9L{L/2:.1f},0L{L/2-1.6:.1f},.9" stroke="{GR}" stroke-width=".22" fill="none"/></g>')
            if min(w, h) < 13 and one:
                if min(w, h) > 10: arr(w < h, min(w, h)*.7)
                continue
            q = .55
            if one: arr(w < h, min(w, h)*q)
            else: arr(True, w*q); arr(False, h*q)
            s.t(x-1.5, y+3.4, f"{sp:.1f} m", 2.1, 700, "end")
        for q in P.get("Roof exhaust fan", []): R(s, cx, cy, q, "#fff", "#8a6fd0", .35); a = cx+q[0]*K; c = cy-q[3]*K; s.line(a, c, a+(q[2]-q[0])*K, c+(q[3]-q[1])*K, .15, "#8a6fd0")
        h = lambda y: b["H"]+b["s"]*(min(y, D-y) if b["roof"] == "gable" else y); xa = cx+(W+.5)*K
        for y in ([-dS, D+dN] if b["roof"] != "gable" else [-dS, D/2, D+dN]): s.t(cx+(W+1)*K+(1.5 if y == D/2 else 0), cy-y*K+(1 if y == D/2 else -1.1 if y > D else 3.2), f"+{h(y)+.2:.2f}", 2.4, 700, "start" if y == D/2 else "end", RED)
        def slope(y0, y1): s.line(xa, cy-y0*K, xa, cy-y1*K, .4, RED); d = 1 if y1 < y0 else -1; s.path([[(xa-1.2, cy-y1*K-2.4*d), (xa, cy-y1*K), (xa+1.2, cy-y1*K-2.4*d)]], "none", .4, RED, close=False)
        (slope(D*.6, D*.25), slope(D*.75, D*1.05)) if b["roof"] == "gable" else slope(D*.7, D*.25)
        for f in fr: s.t(cx+(f[0]+.2)*K+.8, cy-(f[1]+(f[2]-f[1])*.8)*K, "B1", 2.4, 700, c=BM)
        if P["Porch beam"]: [s.t(cx+(W*.12)*K, cy-(q[1] if q[1] < 0 else q[3])*K+(4 if q[1] < 0 else -1.6), "B2", 2.4, 700, c=BM) for q in P["Porch beam"]]
        rows = []
        if fr: f = fr[0]; rows.append(("B1", f"300 x {round((f[3]+.2)*1000)} with slab", f"{f[2]-f[1]:.1f} m", "4 No. 8 bottom, No. 4 ties" if f[2]-f[1] > 7 else "3 No. 7 bottom, No. 4 ties"))
        if P["Porch beam"]: bay = W/(max(2, round(W/4.5)+1)-1); rows.append(("B2", "260 x 340 under slab", f"{bay:.1f} m", "3 No. 6 top and bottom"))
        y = 38
        if rows: y = s.table(306, 44, ["Beam", "Size, mm", "Span", "Starting steel"], rows, [11, 36, 16, 50], 2.4, 5)
        pp = panels(key); two = max((p for p in pp if not p[5]), key=lambda p: p[6], default=None); one = max((p for p in pp if p[5]), key=lambda p: p[6], default=None); ck = []
        if two: ck.append(("Largest two-way bay", f"{two[2]-two[0]:.1f} x {two[3]-two[1]:.1f} m", f"{two[6]:.0f}"))
        if one: ck.append(("Longest one-way bay", f"{one[4]:.1f} m clear", f"{one[6]:.0f}"))
        for f in fr[:1]: ck.append(("Roof beam depth", f"{f[2]-f[1]:.1f} m", f"{(f[2]-f[1])/16*1000:.0f}"))
        y = s.table(306, y+6, ["Span check", "Size", "Needs mm"], ck, [44, 36, 26], 2.5, 5, (2,)); s.t(306, y+2, "Slab is 200 mm." + (f" Beam is {round((fr[0][3]+.2)*1000)} mm with the slab." if fr else ""), 2.5, 700)
        y = legend(s, y+12, [("#eef4f6", "#c5d3d8", .15, "", "Slab spans both ways"), ("#f6efe2", "#d8cdb4", .15, "", "Slab spans one way"), ("#aab4b7", "none", 0, "", "Bearing wall below"), ("#bcd2f2", BM, .3, "", "Concrete beam"), ("#fff", "#8a6fd0", .35, "", "Fan opening through the slab")])
        s.text(306, y+5, [f"Load used: slab 4.8, solar and membrane 0.3,", f"roof live 1.0, total {ROOF_KPA:.1f} kPa ({ROOF_KPA*20.885:.0f} psf).", "Slab: No. 5 at 300 mm each way, top and bottom,", "with extra top bars over walls and beams.", "Red figures are top of concrete above the floor, m.", "Trim fan openings with 2 No. 5 each side.", "", "Depth rules are the code's quick limits for stiffness.", "Strength, uplift and earthquake are not designed."], 2.5, 4.4); made.append(s)
    # ---- details
    s = Sheet("S-501", "Structural details", 25); k = 40
    def ground(x, y, w): s.line(x, y, x+w, y, .4, "#7a5f36"); [s.line(x+i, y, x+i-1.6, y+2, .12, "#7a5f36") for i in range(2, int(w), 5)]
    CON, BLK = "#d5d1c8", "#b7bec0"
    def bars(P_, r=.55): [s.circ(x, y, r, RED, RED, .1) for x, y in P_]
    x, y = 62, 62                                                         # y is the floor line
    s.rect(x-.3*k, y+.45*k, .6*k, .3*k, CON); s.rect(x-.1*k, y+.15*k, .2*k, .3*k, BLK); s.rect(x-.1*k, y, 1.35*k, .15*k, CON); s.rect(x-.1*k, y-.8*k, .2*k, .8*k, BLK); ground(x-1.0*k, y+.15*k, .9*k); bars([(x+v*k, y+.68*k) for v in (-.22, 0, .22)]); s.line(x, y-.8*k, x, y+.68*k, .4, RED); s.line(x, y+.68*k, x+.18*k, y+.68*k, .4, RED); s.line(x-.05*k, y+.05*k, x+1.2*k, y+.05*k, .3, RED); s.dim(x-.3*k, x+.3*k, y+.75*k+5, .6, True); s.vdim(y, y+.75*k, x-.62*k, .75, True); s.cap(x+8, y+.75*k+14, "F1, outside wall", "Every cell grouted, No. 5 at 400")
    x, y = 170, 62
    s.rect(x-.25*k, y+.45*k, .5*k, .3*k, CON); s.rect(x-.075*k, y+.15*k, .15*k, .3*k, BLK); s.rect(x-1.0*k, y, 2.0*k, .15*k, CON); s.rect(x-.075*k, y-.8*k, .15*k, .8*k, BLK); bars([(x+v*k, y+.68*k) for v in (-.17, .17)]); s.line(x, y-.8*k, x, y+.68*k, .4, RED); s.line(x-.95*k, y+.05*k, x+.95*k, y+.05*k, .3, RED); s.dim(x-.25*k, x+.25*k, y+.75*k+5, .5, True); s.cap(x, y+.75*k+14, "F2, inside bearing wall", "Carries the roof, so it needs its own footing")
    s.circ(x+.6*k, y+.30*k, .05*k, "#fff", BRN, .5); s.note(x+.6*k, y+.30*k, x+1.05*k, y+.55*k, "100 mm drain")
    x, y = 282, 62
    s.rect(x-.5*k, y+.45*k, 1.0*k, .3*k, CON); s.rect(x-.13*k, y-.8*k, .26*k, 1.25*k, CON); s.rect(x-1.0*k, y, .87*k, .15*k, CON); s.rect(x+.13*k, y, .87*k, .15*k, CON); bars([(x+v*k, y+.68*k) for v in (-.4, -.2, 0, .2, .4)]); [s.line(x+v*k, y-.8*k, x+v*k, y+.66*k, .4, RED) for v in (-.08, .08)]; [s.line(x-.09*k, y-.75*k+j*.15*k, x+.09*k, y-.75*k+j*.15*k, .2, RED) for j in range(8)]; s.dim(x-.5*k, x+.5*k, y+.75*k+5, 1.0, True); s.cap(x, y+.75*k+14, "F4, porch column", "260 mm square, 4 No. 6, No. 3 ties at 150")
    x, y = 60, 158                                                        # casa ridge beam at the wall
    s.rect(x-.1*k, y, .2*k, 1.0*k, BLK); s.path([[(x-1.0*k, y-.45*k+.12*k), (x+2.2*k, y-.45*k-.264*k), (x+2.2*k, y-.65*k-.264*k), (x-1.0*k, y-.65*k+.12*k)]], CON, .25); s.path([[(x+.1*k-.2*k, y-.45*k), (x+2.2*k, y-.45*k-.264*k), (x+2.2*k, y-.264*k), (x-.1*k, y)]], "#bcd2f2", .3, BM)
    s.line(x, y+.95*k, x, y-.58*k, .4, RED); s.line(x, y-.58*k, x+.6*k, y-.65*k, .4, RED); s.path([[(x-.05*k, y-.06*k), (x+2.15*k, y-.06*k-.258*k)]], "none", .5, RED, close=False); [s.line(x+j*.2*k, y-.04*k-j*.024*k, x+j*.2*k, y-.55*k-j*.024*k, .2, RED) for j in range(1, 11)]
    s.cap(x+.5*k, y+1.0*k+8, "B1 on a wall pier, casa", "Grouted pier 500 mm long, 6 No. 6, on pad F3")
    x, y = 222, 128                                                       # beam cross section
    s.rect(x-1.1*k, y, 2.2*k, .2*k, CON); s.rect(x-.15*k, y+.2*k, .3*k, .45*k, CON); s.rect(x-.11*k, y+.04*k, .22*k, .57*k, "none", RED, .35); bars([(x+v*k, y+.58*k) for v in (-.09, -.03, .03, .09)], .8); bars([(x+v*k, y+.07*k) for v in (-.09, .09)], .7); [bars([(x+v*k, y+.15*k), (x+v*k, y+.05*k)], .45) for v in (-.9, -.6, -.3, .3, .6, .9)]; s.dim(x-.15*k, x+.15*k, y+.65*k+6, .3, True); s.vdim(y, y+.65*k, x-.4*k, .65, True); s.cap(x, y+.65*k+15, "B1 section, casa", "Poured with the slab")
    s.rect(x-1.1*k, y+1.45*k, 2.2*k, .2*k, CON); s.rect(x-.13*k, y+1.65*k, .26*k, .34*k, CON); s.rect(x-.09*k, y+1.49*k, .18*k, .46*k, "none", RED, .35); bars([(x+v*k, y+yy*k) for v in (-.07, 0, .07) for yy in (1.92, 1.52)], .65); s.cap(x+.62*k, y+1.45*k+18, "B2 section, porch")
    s.t(306, 130, "How the roof is held down", 2.9, 700); s.text(306, 139, ["Wind can lift the roof edges with more force than", "the roof weighs. The path back to the ground is:", "slab bars, wall bars, footing. Every wall bar hooks", "into the slab and laps with a footing dowel.", "", "The casa beams bend at the ridge, so they push out", "on the side walls. The engineer must check whether", "steel ties are needed across the hall.", "", "All steel here is a starting point for pricing.", "The engineer of record must design and stamp it", "for the wind, earthquake and soil at the real site."], 2.7, 4.8); made.append(s)
    # ---- quantities and checks
    s = Sheet("S-601", "Structural quantities, phase 1"); Q = {k_: quantities(model(k_), k_) for k_ in P1}; N_ = dict(A=1, B=1, C=1, D=2, I=1); cy_ = 1.30795
    rows = [(TITLE[k_].replace(" and spay-neuter clinic", "").replace(" (five built)", ""), N_[k_], *[f0(q[c]*N_[k_]*cy_) for c in ("foot", "slab", "roof", "beam")], f0(sum(q[c] for c in REBAR)*N_[k_]*cy_), f"{q['steel']*N_[k_]*1.10231:.0f}") for k_, q in Q.items()]
    tot = lambda c: sum(q[c]*N_[k_] for k_, q in Q.items()); rows.append(("Total, phase 1", 6, *[f0(tot(c)*cy_) for c in ("foot", "slab", "roof", "beam")], f0(sum(tot(c) for c in REBAR)*cy_), f"{tot('steel')*1.10231:.0f}"))
    y = s.table(24, 34, ["Concrete, cubic yards", "Built", "Footings", "Floor slabs", "Roof slab", "Beams, columns", "All concrete", "Steel, tons"], rows, [92, 20, 34, 36, 34, 46, 38, 34], 3.1, 6.6, (1, 2, 3, 4, 5, 6, 7))
    s.text(24, y+6, ["Concrete is measured from the 3D models, with no waste added. Block walls and their grout are not included.", f"Steel is an allowance per cubic yard: footings {REBAR['foot']*1.68555:.0f} lb, floors {REBAR['slab']*1.68555:.0f} lb, roofs {REBAR['roof']*1.68555:.0f} lb, beams and columns {REBAR['beam']*1.68555:.0f} lb.", "Only the two phase 1 casas are counted here."], 2.8, 5)
    y += 34; rows = []
    for k_ in P1:
        pp = panels(k_); w = max(pp, key=lambda p: p[6]); bb = max(bearing(k_), key=lambda q: q[1]); fr = framing(k_)
        rows.append((TITLE[k_].replace(" and spay-neuter clinic", "").replace(" (five built)", ""), f"{w[6]:.0f} of 200 mm", f"{(fr[0][2]-fr[0][1])/16*1000:.0f} of {round((fr[0][3]+.2)*1000)} mm" if fr else "None needed", f"{bb[1]:.0f} of 96 kPa", bb[0]))
    y = s.table(24, y, ["First-pass checks", "Slab depth needed", "Beam depth needed", "Highest soil pressure", "Where"], rows, [92, 52, 52, 56, 80], 3.1, 6.6)
    s.text(24, y+6, ["The slab and beam checks use the code's quick depth limits. They do not prove strength.", "The 5 m wards in intake are right at the slab limit, so the engineer may thicken that roof.", "Not checked: earthquake, wind on walls, uplift at corners, shear, cracking, settlement, landslide, or beams over wide doors.", "", "What changed when these plans were drawn", "Inside walls had no footings. All ten building types now have them.", "The casa hall and the welcome lobby had roof spans too long for the slab. Both now have beams.", "The training hall had three shallow beams. It now has four deeper ones."], 2.8, 5); made.append(s)
    return made, Q, N_
