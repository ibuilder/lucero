"""Builds one building in its own coordinates: walls, openings and services through Massing's edit recipes, the rest as native solids."""
import math, numpy as np
import ifcopenshell.util.placement as up
from aec_data import edit_struct as es, edit_enclosure as ee, edit_mep as em, mep
from .geo import *
from .program import B, SUITE, COOLED, ACH, COTTAGE_DOGS
T_EXT, T_INT, T_ROOF = .20, .15, .20
MISSED = []                                                              # doors that did not fit, reported by the tests
def height(b):
    if b["roof"] == "gable": return lambda y: b["H"] + b["s"]*min(y, b["D"] - y)
    return lambda y: b["H"] + b["s"]*y
def edges(b):
    """Unique wall runs from the room rectangles: (x0,y0,x1,y1,exterior)."""
    R = b["rooms"]; V = sorted({round(v, 3) for r in R for v in (r[1], r[3])}); H = sorted({round(v, 3) for r in R for v in (r[2], r[4])} | ({b["D"]/2} if b["roof"] == "gable" else set()))
    inside = lambda x, y: next((i for i, r in enumerate(R) if r[1] < x < r[3] and r[2] < y < r[4]), None); out = []
    for y in H:                                                          # walls along x
        run = None
        for a, c in zip(V, V[1:]):
            p, q = inside((a+c)/2, y-.01), inside((a+c)/2, y+.01); k = None if p == q else (p is None or q is None)
            if run and run[4] == k and k is not None: run[2] = c
            else:
                if run and run[4] is not None: out.append(run)
                run = [a, y, c, y, k]
        if run[4] is not None: out.append(run)
    for x in V:                                                          # walls along y; stop at every cross wall and at the ridge
        run = None
        for a, c in zip(H, H[1:]):
            p, q = inside(x-.01, (a+c)/2), inside(x+.01, (a+c)/2); k = None if p == q else (p is None or q is None)
            if run and run[4] == k and k is not None and not (b["roof"] == "gable" and abs(a-b["D"]/2) < 1e-6): run[3] = c
            else:
                if run and run[4] is not None: out.append(run)
                run = [x, a, x, c, k]
        if run[4] is not None: out.append(run)
    return [r for r in out if r[4] is not None]
ROOF_KPA = .2*24 + .3 + 1.0                                               # slab, solar and membrane, roof live load
FRAMES = dict(A=[(x, 0, 6, .30) for x in (4, 8)], D=[(round(4+3.6*i, 2), 0, 9.2, .45) for i in range(1, 5)], G=[(x, 0, 16, .80) for x in (2.67, 5.7, 10.3, 13.33)])
def framing(key):
    """Roof beams: x, from y, to y, depth below the slab, spacing m, reaction kN, pad size m. Pads hold the soil to about 85 kPa before their own weight."""
    b = B[key]; out = []; X = [f[0] for f in FRAMES.get(key, ())]
    for x, a, c, d in FRAMES.get(key, ()):
        room = next(q for q in b["rooms"] if q[1] < x < q[3] and q[2] <= a+.01 and q[4] >= c-.01); L = sorted([room[1], room[3]]+X); i = L.index(x); trib = (L[i+1]-L[i-1])/2; eave = 1.0 if a == 0 else 0
        R = trib*ROOF_KPA*((c-a)/2+eave) + .3*d*24*(c-a)/2; out.append((x, a, c, d, trib, R, math.ceil(math.sqrt(R/85)*10)/10))
    return out
def grid(a0, a1, step): n = max(1, math.ceil((a1 - a0)/step - 1e-6)); return [a0 + (a1 - a0)*(i + .5)/n for i in range(n)]
DUCT = lambda q: max(.10, math.ceil(max((.109136*q**1.9/.07)**(1/5.02), math.sqrt(q/1300*4/math.pi)*12)*25.4/50)*.05)
def PIPE(q):
    for d in (.015, .02, .025, .032, .04, .05, .065, .08, .1, .15):
        i = d/.0254
        if .408*q/i**2 <= 6 and .2083*.5363*q**1.852/i**4.8655 <= 3.6: return d
    return .2
SYS = dict(air=("Supply air", "IfcDuctSegment", "IfcDuctFitting", "supply", 3.2, DUCT, "CFM"), exhaust=("Exhaust air", "IfcDuctSegment", "IfcDuctFitting", "exhaust", 2.95, DUCT, "CFM"),
    cw=("Cold water", "IfcPipeSegment", "IfcPipeFitting", "domestic cold water", 2.46, PIPE, "GPM"), hw=("Hot water", "IfcPipeSegment", "IfcPipeFitting", "domestic hot water", 2.38, PIPE, "GPM"),
    waste=("Waste and drains", "IfcPipeSegment", "IfcPipeFitting", "sanitary", -.30, lambda q: max(.1, PIPE(q)), "GPM"), sprinkler=("Sprinklers", "IfcPipeSegment", "IfcPipeFitting", "fire", 2.70, lambda q: max(.025, PIPE(q)), "GPM"),
    power=("Power and lighting", "IfcCableCarrierSegment", "IfcCableCarrierFitting", "electrical", 2.55, lambda q: .10, "A"), alarm=("Fire alarm", "IfcCableCarrierSegment", "IfcCableCarrierFitting", "electrical", 2.63, lambda q: .025, "A"))
MEP = tuple(SYS)
class Net:
    """A trunk along x with branches along y. Every joint is a fitting, so Massing can wire port to port."""
    def __init__(s, k, tag, ys, st): s.k, s.tag, s.ys, s.st = k, tag, round(ys, 3), st; s.name, s.seg, s.fit, s.disc, s.z, s.size, s.unit = SYS[tag]; s.T = []
    def to(s, x, ys, flow, end): s.T.append([round(x, 3), [round(y, 3) for y in ys], flow, end])
    def run(s, a, b, q):
        if math.dist(a, b) < .02: return
        d = s.size(q); g = em.add_mep_run(s.k.m, s.seg, a, b, "rect" if s.seg.startswith("IfcCable") and s.tag == "power" else "round", d, s.st, s.name, s.disc, flow=q, flow_unit=s.unit)
        el = s.k.own(g, f"{s.name} {round(d*1000)} mm", s.tag, System=s.name); s.k.lift(el, s.z); return el
    def joint(s, p, kind, q):
        el = s.k.own(em.add_mep_fitting(s.k.m, s.fit, p, min(s.size(q)*1.05, .5), kind, s.st, s.name, s.disc), f"{s.name} {'tee' if kind == 'JUNCTION' else 'elbow'}", s.tag, System=s.name)
        need = 3 if kind == "JUNCTION" else 2
        if need == 3 and s.fit.startswith("IfcCable"): el.PredefinedType = "TEE"
        for _ in range(need - len(mep._ports(el))): api("system.add_port", s.k.m, element=el)
        s.k.lift(el, s.z); r = el.Representation.Representations[0].Items[0]; r.Position.Location.Coordinates = (0., 0., -r.Depth/2) if r.Position else None; return el
    def drop(s, p, z, q):
        a, b = sorted((s.z, z)); d = s.size(q); return s.k.own(em.add_riser(s.k.m, p, a, b, d, s.seg, s.st, s.name, s.disc, flow=q, flow_unit=s.unit), f"{s.name} drop {round(d*1000)} mm", s.tag, System=s.name)
    def tie(s, a, b):
        if a is not None and b is not None: em.connect_mep(s.k.m, a.GlobalId, b.GlobalId)
        return b if b is not None else a
    def build(s, src, equip):
        used = [src[0]]
        for t in sorted(s.T, key=lambda t: t[0]):                         # keep tees apart
            gap = .34 if s.tag in ("air", "exhaust") else .22; x = t[0]
            for d in [0] + [q*gap*i for i in range(1, 30) for q in (1, -1)]:
                if all(abs(x + d - u) >= gap - 1e-6 for u in used): x += d; break
            t[0] = round(x, 3); used.append(t[0])
        tot = min(sum(t[2]*len(t[1]) for t in s.T), s.cap) if hasattr(s, "cap") else sum(t[2]*len(t[1]) for t in s.T); cap = (lambda q: min(q, s.cap)) if hasattr(s, "cap") else (lambda q: q)
        root = equip(src, s); L = sorted([t for t in s.T if t[0] < src[0]], key=lambda t: -t[0]); R = sorted([t for t in s.T if t[0] > src[0]], key=lambda t: t[0])
        root = s.tie(s.tie(root, s.run(src, (src[0], s.ys), tot)), s.joint((src[0], s.ys), "JUNCTION" if L and R else "BEND", tot))
        for side in (L, R):
            at = src[0]; node = root; left = sum(t[2]*len(t[1]) for t in side)
            for i, (x, ys, q, end) in enumerate(side):
                node = s.tie(s.tie(node, s.run((at, s.ys), (x, s.ys), cap(left))), s.joint((x, s.ys), "JUNCTION" if i < len(side)-1 else "BEND", cap(left))); at = x; left -= q*len(ys)
                y0 = s.ys; up = node; ys = sorted(ys, key=lambda y: abs(y - s.ys)); rest = q*len(ys)
                for j, y in enumerate(ys):
                    up = s.tie(up, s.run((x, y0), (x, y), cap(rest))); rest -= q; y0 = y
                    if j < len(ys)-1: up = s.tie(up, s.joint((x, y), "JUNCTION", cap(rest + q)))
                    end((x, y), s, up)
def build(m, key, name, storey, phase, color=None, furnish=True, mep=True):
    b = B[key]; k = Kit(m, storey, phase); st = storey.Name; W, D, h = b["W"], b["D"], height(b); col = color or FACADE.get(b["color"], "4fb7b3"); kk = b.get("kennels", ()); su = SUITE
    # slab, footings
    k.own(es.add_slab(m, [(-.1, -.1), (W+.1, -.1), (W+.1, D+.1), (-.1, D+.1)], .15, st), "Ground slab", "slab"); s0 = k.made[-1]; k.lift(s0, -.15)
    walls = []
    for x0, y0, x1, y1, ex in edges(b):
        e = .1 if ex and y0 == y1 else 0
        g = es.add_wall(m, (x0-e, y0), (x1+e, y1), h(y0), T_EXT if ex else T_INT, st)
        if y0 != y1: es.set_wall_slope(m, g, h(y0), h(y1))
        el = k.own(g, "Exterior wall" if ex else "Partition", "ext" if ex else "inner", col if ex else None, FireRating="1 h" if ex else "none")
        for r in el.IsDefinedBy:
            p = getattr(r, "RelatingPropertyDefinition", None)
            if p and p.Name == "Pset_WallCommon": api("pset.edit_pset", m, pset=p, properties={"LoadBearing": True, "IsExternal": bool(ex)})
        walls.append([g, x0, y0, x1, y1, ex, []])
        ax, ay, cx, cy = min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)
        if ex: k.add("IfcWall", "Stem wall", k.box(ax-.1, ay-.1, -.45, cx+.1, cy+.1, -.15), "footing")
        else: w = .25; k.add("IfcFooting", "Interior wall footing", k.box(ax-(w if x0 == x1 else 0), ay-(w if y0 == y1 else 0), -.75, cx+(w if x0 == x1 else 0), cy+(w if y0 == y1 else 0), -.45), "footing", predef="STRIP_FOOTING"); t_ = T_INT/2; k.add("IfcWall", "Stem wall", k.box(ax-t_, ay-t_, -.45, cx+t_, cy+t_, -.15), "footing")
        if ex: w = .3; k.add("IfcFooting", "Strip footing", k.box(min(x0, x1)-(w if y0 != y1 else w), min(y0, y1)-w, -.75, max(x0, x1)+w, max(y0, y1)+w, -.45), "footing", predef="STRIP_FOOTING")
    def host(x, y):
        c = [w for w in walls if min(w[1], w[3])-.01 <= x <= max(w[1], w[3])+.01 and min(w[2], w[4])-.01 <= y <= max(w[2], w[4])+.01]; return max(c, key=lambda w: abs(w[3]-w[1])+abs(w[4]-w[2])) if c else None
    def opening(x, y, w, hh, sill, kind, nm, tag, op=None):
        H = host(x, y)
        if H is None: MISSED.append((key, nm, x, y, 'no wall')); return
        u = abs(x-H[1])+abs(y-H[2]); L = abs(H[3]-H[1])+abs(H[4]-H[2])
        if u-w/2 < .12 or u+w/2 > L-.12 or any(abs(u-q) < (w+r)/2+.12 for q, r in H[6]):
            if kind == "door": MISSED.append((key, nm, x, y, w))
            return
        if y in (0,) or True: H[6].append((u, w))
        g = ee.add_opening(m, H[0], w, hh, sill, kind, st, (x, y), op); el = k.own(g, nm, tag)
        # IfcOpenShell draws a door or window from its corner; Massing places it at the middle of the hole. Slide it back.
        t = T_EXT if H[5] else T_INT; pl = el.ObjectPlacement; M_ = up.get_local_placement(pl); d = M_[:3, :3] @ np.array((-w/2, -t/2, 0)); pl.RelativePlacement.Location.Coordinates = tuple(float(q) for q in (up.get_axis2placement(pl.RelativePlacement) @ np.array((-w/2, -t/2, 0, 1)))[:3]); return el
    # doors: listed ones, then every room to the corridor
    cor = next((r for r in b["rooms"] if r[5] == "corridor"), None)
    for x, y, w in b["doors"]: opening(x, y, w, 2.4 if w > 2.3 else 2.1, 0, "door", "Exterior door" if x in (0, W) or y in (0, D) else "Interior door", "door", "DOUBLE_DOOR_SINGLE_SWING" if w > 1.3 else None)
    if cor:
        for r in b["rooms"]:
            if r is cor: continue
            y = cor[2] if abs(r[4]-cor[2]) < .01 else cor[4] if abs(r[2]-cor[4]) < .01 else None
            if y is None: continue
            rw = r[3]-r[1]; w = 1.8 if r[5] in ("public",) else 1.2 if r[5] in ("surgery", "ward", "kennel", "garage", "clinic") and rw > 3 else .9; opening(r[1] + min(rw/2, .95 if rw < 6 else 2.5), y, w, 2.1, 0, "door", f"Door to {r[0]}", "door", "DOUBLE_DOOR_SINGLE_SWING" if w > 1.3 else None)
    # dog doors to the outdoor runs
    kx = {}
    for room, side, n, x0 in kk:
        for i in range(n):
            x = x0 + su["w"]*(i+.5); kx.setdefault(side, []).append(x); g = opening(x, 0 if side == "S" else D, .6, .9, .05, "door", f"Dog door {side}{i+1}", "gate")
    # windows
    for r in b["rooms"]:
        if r[5] in ("plant", "store", "corridor") or r[0] == "X-ray": continue
        for y, sd in ((0, "S"), (D, "N")):
            if abs((r[2] if sd == "S" else r[4]) - y) > .01: continue
            if any(q[0] == r[0] and q[1] == sd for q in kk):
                for x in kx.get(sd, ())[::2]: 
                    if r[1] < x < r[3]: opening(x + su["w"]/2, y, 1.0, .6, 2.45, "window", "Clerestory louver", "window")
                continue
            hi = r[5] in ("wc", "surgery"); w = .8 if r[5] == "wc" else 1.5
            for x in grid(r[1], r[3], 3.0): opening(x, y, w, .6 if hi else 1.3, 1.8 if hi else .9, "window", "Impact window", "window")
        for x in (0, W):
            if abs((r[1] if x == 0 else r[3]) - x) < .01 and r[5] not in ("wc", "kennel", "surgery"):
                for y in grid(r[2], r[4], 3.4): opening(x, y, 1.4, 1.3, .9, "window", "Impact window", "window")
    # roof
    dS = max(b["porch"][1] if b["porch"] else 1.0, su["run"]+.2 if any(q[1] == "S" for q in kk) else 0); dN = max(1.0, su["run"]+.2 if any(q[1] == "N" for q in kk) else 0); ox = 1.0
    if b["roof"] == "gable": P = [(-dS, b["H"]-b["s"]*dS), (D/2, h(D/2)), (D+dN, b["H"]-b["s"]*dN)]
    else: P = [(-dS, b["H"]-b["s"]*dS), (D+dN, h(D+dN))]
    pr = P + [(y, z+T_ROOF) for y, z in P[::-1]]
    k.add("IfcRoof", "Concrete roof", k.ext(k.prof(pr), (-ox, 0, 0), (1, 0, 0), W+2*ox, (0, 1, 0)), "roof", desc="200 mm reinforced concrete, white membrane"); ztop = lambda y: (h(y) if 0 <= y <= D else P[0][1] + (y+dS)*b["s"] if y < 0 else (h(D+dN) if b["roof"] != "gable" else P[-1][1]) ) + T_ROOF
    under = lambda y: b["H"] + b["s"]*(min(y, D-y) if b["roof"] == "gable" else y)
    for y, dd, on in ((-dS+.25, dS, dS > 1.5), (D+dN-.25, dN, dN > 1.5)):
        if on:
            for i in range(n := max(2, round(W/4.5)+1)):
                x = W*i/(n-1); k.add("IfcColumn", "Porch column", k.box(x-.13, y-.13, 0, x+.13, y+.13, under(y)-.35), "column"); k.add("IfcFooting", "Pad footing", k.box(x-.5, y-.5, -.75, x+.5, y+.5, -.45), "footing", predef="PAD_FOOTING"); k.add("IfcMember", "Column stub", k.box(x-.13, y-.13, -.45, x+.13, y+.13, 0), "footing")
            k.add("IfcBeam", "Porch beam", k.box(-.2, y-.13, under(y)-.35, W+.2, y+.13, under(y)-.012), "column")
            a, c = sorted((y + (.25 if y > D else -.25), D+.1 if y > D else -.1)); k.add("IfcSlab", "Porch slab", k.box(-.1, a, -.15, W+.1, c, 0), "run")
    for x, a, c, d, trib, R_, pad in framing(key):
        P_ = [(a+.1, h(a+.1)), (c-.1, h(c-.1))] if b["roof"] != "gable" else [(a+.1, h(a+.1)), (D/2, h(D/2)), (c-.1, h(c-.1))]
        k.add("IfcBeam", "Roof beam", k.ext(k.prof([(y, z-d) for y, z in P_]+[(y, z-.01) for y, z in P_[::-1]]), (x-.15, 0, 0), (1, 0, 0), .3, (0, 1, 0)), "column")
        for y in (a, c): t_ = .1 if y in (0, D) else T_INT/2; k.add("IfcColumn", "Grouted pier in wall", k.box(x-.25, y-t_, 0, x+.25, y+t_, h(y)-d if b["roof"] != "gable" else h(.1)-d), "column"); k.add("IfcFooting", "Beam pad footing", k.box(x-pad/2, y-pad/2, -.75, x+pad/2, y+pad/2, -.45), "footing", predef="PAD_FOOTING")
    # solar on the roof
    npv = 0
    for y in np.arange(1.2, D-2.0, 2.4):
        for x in np.arange(.8, W-1.6, 1.2):
            if b["roof"] == "gable" and y < D/2 < y+2.1: continue
            if key in ("F",) and x > 6: continue
            npv += 1
    if npv:
        sol = []
        for y in np.arange(1.2, D-2.0, 2.4):
            if b["roof"] == "gable" and y < D/2 < y+2.1: continue
            z0, z1 = h(y)+T_ROOF+.12, h(y+2.0)+T_ROOF+.12; x1 = .8 + 1.2*len(np.arange(.8, W-1.6 if key != "F" else 6.01, 1.2)) - .1
            sol.append(k.ext(k.prof([(y, z0), (y+2.0, z1), (y+2.0, z1+.04), (y, z0+.04)]), (.8, 0, 0), (1, 0, 0), x1-.8, (0, 1, 0)))
        k.add("IfcSolarDevice", "Solar array", sol, "solar", predef="SOLARPANEL", Panels=npv, kWp=round(npv*.45, 1))
    # rooms
    for i, r in enumerate(b["rooms"]):
        w, d = r[3]-r[1]-.18, r[4]-r[2]-.18; el = k.add("IfcSpace", r[0], k.box(r[1]+.09, r[2]+.09, 0, r[3]-.09, r[4]-.09, 2.3), "space", RoomNumber=f"{key}{i+1:02d}", Kind=r[5]); el.LongName = f"{key}{i+1:02d}"
        q = api("pset.add_qto", m, product=el, name="Qto_SpaceBaseQuantities"); api("pset.edit_qto", m, qto=q, properties={"NetFloorArea": round(w*d, 1), "Height": 2.3})
    # kennel suites
    nd = 0; rng = np.random.default_rng(sum(map(ord, name))); inner_dogs = []
    for room, side, n, x0 in kk:
        sg = 1 if side == "S" else -1; y0 = 0 if side == "S" else D; Y = lambda a: y0 + sg*a
        bx = lambda xa, a, za, xb, c, zb: k.box(xa, min(Y(a), Y(c)), za, xb, max(Y(a), Y(c)), zb)
        k.add("IfcPlate", f"Suite dividers {side}", [bx(x0+su["w"]*i-.025, .1, .02, x0+su["w"]*i+.025, su["d"], su["wall"]) for i in range(n+1) if not (i in (0, n) and min(abs(x0+su["w"]*i-w_[1]) for w_ in walls if w_[1] == w_[3]) < .2)], "panel")
        k.add("IfcPlate", f"Run dividers {side}", [bx(x0+su["w"]*i-.02, -.1, .02, x0+su["w"]*i+.02, -su["run"]+.35, su["wall"]) for i in range(n+1)], "panel")
        for q, nm in ((su["d"], "Suite gates"), (-su["run"]+.35, "Run gates")):
            L = [bx(x0, q-.02, z, x0+su["w"]*n, q+.02, z+.04) for z in (.1, su["wall"]-.04)] + [bx(x0+j*.15-.008, q-.008, .14, x0+j*.15+.008, q+.008, su["wall"]-.04) for j in range(int(su["w"]*n/.15)+1)]
            k.add("IfcRailing", f"{nm} {side}", L, "gate")
        k.add("IfcFurniture", f"Dog cots {side}", [bx(x0+su["w"]*i+.15, .25, .1, x0+su["w"]*i+1.15, .85, .16) for i in range(n)], "cot")
        k.add("IfcWasteTerminal", f"Trench drain {side}", bx(x0, su["d"]+.12, -.02, x0+su["w"]*n, su["d"]+.3, .005), "bowl", predef="GULLYTRAP")
        if furnish:
            for i in range(n):
                if rng.random() < .8: out = rng.random() < .45; inner_dogs.append((x0+su["w"]*(i+.5), Y(-1.4 if out else 1.4), rng.uniform(0, 360), rng.uniform(.8, 1.1), rng.random() < .3))
    if key in ("E", "F"):
        for i in range(4 if key == "E" else 5):
            inner_dogs.append(((2+4*i, 2.2) if key == "E" else (1.2+1.1*i, 2.5+1.2*(i % 3))) + (rng.uniform(0, 360), .9 if key == "F" or i % 2 == 0 else .5, i % 2 == 0))
    if furnish:
        for i, (x, y, a, z, ly) in enumerate(inner_dogs): k.add("IfcBuildingElementProxy", "Dog", dog((x, y, .01), a, z, ly), "dog", DOGS[int(rng.integers(len(DOGS)))])
        for r in b["rooms"]:
            cx, cy = (r[1]+r[3])/2, (r[2]+r[4])/2; F = []
            if r[5] in ("clinic", "surgery"): F = [k.box(cx-.75, cy-.35, .8, cx+.75, cy+.35, .9), k.box(cx-.2, cy-.2, 0, cx+.2, cy+.2, .8)]
            elif r[5] in ("office", "meet"): F = [k.box(cx-.8, cy-.4, .7, cx+.8, cy+.4, .75), k.box(cx-.7, cy-.3, 0, cx-.6, cy+.3, .7), k.box(cx+.6, cy-.3, 0, cx+.7, cy+.3, .7)]
            elif r[5] == "public": F = [k.box(r[3]-3, cy+.6, 0, r[3]-.8, cy+1.2, 1.05)] + [k.box(r[1]+.6, r[2]+1+i*1.1, 0, r[1]+1.2, r[2]+1.8+i*1.1, .45) for i in range(3)]
            elif r[5] == "sleep": F = [k.box(r[1]+.3, r[2]+.6, .1, r[1]+1.3, r[2]+2.6, .55), k.box(r[3]-1.3, r[2]+.6, .1, r[3]-.3, r[2]+2.6, .55)]
            elif r[0] == "Living room": F = [k.box(.4, 5.2, .1, 2.6, 6.2, .45), k.box(.4, 6.2, .1, 2.6, 6.5, .85), k.box(4.2, .5, .1, 5.4, 1.3, .3)]
            elif r[5] == "store" and r[3]-r[1] > 2.9: F = [k.box(r[1]+.2, r[4]-.75, z, r[3]-.2, r[4]-.25, z+.05) for z in (.1, .7, 1.3, 1.9)]
            if F: k.add("IfcFurniture", r[0] + " furniture", F, "steel" if r[5] in ("clinic", "surgery", "store") else "furn")
    if mep: services(k, b, key, st, h)
    k.npv = npv; k.dogs = len(inner_dogs); return k
def services(k, b, key, st, h):
    m = k.m; W, D = b["W"], b["D"]; cor = next((r for r in b["rooms"] if r[5] == "corridor"), None); mid = b.get("spine") or (cor[2]+cor[4])/2; hw = (cor[4]-cor[2])/2 if cor else 1.0
    home = next((r for r in b["rooms"] if r[5] == "plant"), None) or next((r for r in b["rooms"][::-1] if r[5] in ("store", "service")), None) or b["rooms"][0]
    off = dict(air=-.30*hw, exhaust=.45*hw, cw=-.75*hw, hw=-.62*hw, waste=.32 if key == "F" else .1, sprinkler=0, power=.72*hw, alarm=.6*hw); N = {t: Net(k, t, mid + off[t], st) for t in MEP}
    N["sprinkler"].cap = 150.
    def term(cls, pre, name, tag, w=.3, z=.05, dz=0., disc=None):
        def f(p, n, up): el = k.own(em.add_mep_terminal(m, cls, p, w, w, z, pre, st, n.name, disc or n.disc), name, tag, System=n.name); k.lift(el, n.z + dz); n.tie(up, el)
        return f
    def clear(x, gap):                                                   # keep ducts and stacks off the roof beams
        for f in FRAMES.get(key, ()):
            if abs(x-f[0]) < gap: return f[0] + (gap if x >= f[0] else -gap)
        return x
    split = lambda ys, y0: ([y for y in ys if y < y0-.15], [y for y in ys if y > y0+.15])
    vent = key != "F" and key != "H"; per = {}
    for r in b["rooms"]:
        nm, x0, y0, x1, y1, kd = r; A = (x1-x0)*(y1-y0); V = A*(h((y0+y1)/2) - .1); q = V*ACH.get(kd, 4)/1.699; per[nm] = q
        for t, step, mk in (("sprinkler", 3.4, term("IfcFireSuppressionTerminal", "SPRINKLER", "Sprinkler head", "sprinkler", .08, .06)), ("power", 3.2, term("IfcLightFixture", "DIRECTIONSOURCE", "LED light", "light", .5, .06))):
            n = N[t]; ys = [y + (.35 if abs(y - n.ys) < .3 else 0) for y in grid(y0, y1, step)]
            if y1 - y0 <= 2.2: ys = [y0 + .35 if n.ys > (y0+y1)/2 - .3 else y1 - .35]
            for x in grid(x0, x1, step):
                for j, part in enumerate(split(ys, n.ys)):
                    if part: n.to(x + (.3 if j else 0) + (.11 if t == "power" else 0), part, 15. if t == "sprinkler" else .4, mk)
        if kd != "wc":
            for i, x in enumerate(grid(x0, x1, 9.0)): y = (y0+y1)/2; y = N["alarm"].ys + .35 if abs(y - mid) < .95 else y; N["alarm"].to(x + (.95 if key == "G" else .55), [y], .1, term("IfcSensor", "SMOKESENSOR", "Smoke detector", "alarm", .12, .05))
        if vent and kd not in ("store", "plant", "garage", "corridor"):
            g = grid(x0, x1, 5.0)
            if kd != "wc":
                for x in g: y = y0 + (y1-y0)*.38; y += -.6 if abs(y-N["air"].ys) < .4 else 0; N["air"].to(clear(x - .5, .40), [y], q/len(g), term("IfcAirTerminal", "DIFFUSER", "Supply diffuser", "air", .35, .08))
            for x in g:                                                   # every ward exhausts straight up through its own fan, so rooms never share air
                rowsy = [y for y in np.arange(1.2, D-2.0, 2.4) if not (b["roof"] == "gable" and y < D/2 < y+2.1)]; ok = [y for y in np.arange(.5, D-.4, .1) if y0+.4 < y < y1-.4 and all(not (v-.2 < y < v+2.2) for v in rowsy) and abs(y-N["air"].ys) > .55] or [(y0+y1)/2]
                y = round(min(ok, key=lambda v: abs(v-(y0+y1)/2)), 2); qq = q/len(g)*1.05; xx = clear(x + .75, .45); d = min(DUCT(qq), .45); n = N["exhaust"]; zt = h(y)+T_ROOF+.25
                gr = k.own(em.add_mep_terminal(m, "IfcAirTerminal", (xx, y), .35, .35, .08, "GRILLE", st, n.name, n.disc), "Exhaust grille", "exhaust", System=n.name); k.lift(gr, n.z)
                rs = k.own(em.add_riser(m, (xx, y), n.z, zt, d, n.seg, st, n.name, n.disc, flow=round(qq, 1), flow_unit="CFM"), f"Exhaust stack {round(d*1000)} mm", "exhaust", System=n.name); fn = k.own(em.add_mep_terminal(m, "IfcFan", (xx, y), .36, .36, .3, "TUBEAXIAL", st, n.name, n.disc), "Roof exhaust fan", "equip", System=n.name); k.lift(fn, zt); n.tie(n.tie(gr, rs), fn)
        # plumbing
        south = (y0+y1)/2 < mid; yw = y0 + .45 if south else y1 - .45; fx = []
        if kd == "wc": fx = [(x0+.6, "toilet"), (x1-.55, "basin")]
        elif kd in ("clinic", "surgery", "service", "ward") and nm != "X-ray": fx = [(x1-.6, "sink")]
        elif kd == "kennel": fx = [(x0+.5, "hose"), (x1-.5, "hose")]; yw = mid + (.9 if key == "D" else -.0) if key == "D" else (y1-.5 if south else y0+.5)
        elif kd in ("garage",): fx = [(x0+.6, "hose")]
        for x, f in fx:
            z = .42 if f == "toilet" else .85; cls, pre, w = {"toilet": ("IfcSanitaryTerminal", "TOILETPAN", .45), "basin": ("IfcSanitaryTerminal", "WASHHANDBASIN", .45), "sink": ("IfcSanitaryTerminal", "SINK", .55), "hose": ("IfcSanitaryTerminal", "SINK", .25)}[f]
            y = yw
            if abs(y - mid) < .95: y = mid - 1.05 if y < mid else mid + 1.05
            el = k.own(em.add_mep_terminal(m, cls, (x, y), w, w*.8, .15 if f != "toilet" else -.0 + .02, pre, st, "Cold water", "domestic cold water"), {"toilet": "Toilet", "basin": "Hand basin", "sink": "Sink", "hose": "Hose station"}[f], "equip", System="Plumbing"); k.lift(el, z)
            for _ in range((2 if f == "toilet" else 3) - len(mep._ports(el))): api("system.add_port", m, element=el)
            if f == "toilet": k.add("IfcBuildingElementPart", "Toilet base", k.box(x-.18, y-.25, 0, x+.18, y+.25, .42), "equip")
            def tap(t, dx, qq, z=z, el=el):
                def e(p, n, up): n.tie(n.tie(n.tie(up, n.joint(p, "BEND", qq)), n.drop(p, z, qq)), el)
                N[t].to(x + dx, [y], qq, e)
            tap("cw", .035, 3. if f == "toilet" else 4. if f == "hose" else 2.)
            if f != "toilet": tap("hw", -.035, 4. if f == "hose" else 2.)
            tap("waste", 0, 4.)
        if kd in ("kennel", "garage", "service"):
            for x in grid(x0, x1, 6.0):
                y = (y0+y1)/2 + (.8 if key == "D" and kd == "kennel" else 0)
                def e(p, n, up):
                    up = n.tie(n.tie(up, n.joint(p, "BEND", 6.)), n.drop(p, -.02, 6.)); el = k.own(em.add_mep_terminal(m, "IfcWasteTerminal", p, .2, .2, .02, "FLOORTRAP", st, n.name, n.disc), "Floor drain", "waste", System=n.name); k.lift(el, -.02); n.tie(up, el)
                N["waste"].to(x + .3, [y if abs(y-N["waste"].ys) > .3 else y+.7], 6., e)
    # plant for each system stands in the service room
    eq = dict(air=("IfcUnitaryEquipment", "AIRHANDLER", "Air handler with heat recovery", .8), exhaust=("IfcFan", "CENTRIFUGALBACKWARDINCLINEDCURVED", "Exhaust fan", .6), cw=("IfcValve", "ISOLATING", "Water entry valve", .12), hw=("IfcBoiler", "WATER", "Heat pump water heater", .5), waste=("IfcInterceptor", "GREASE", "Hair and solids interceptor", .5),
        sprinkler=("IfcValve", "CHECK", "Sprinkler riser valve", .15), power=("IfcElectricDistributionBoard", "DISTRIBUTIONBOARD", "Distribution board", .4), alarm=("IfcAlarm", "MANUALPULLBOX", "Fire alarm panel", .25))
    x0, x1 = home[1]+.45, home[3]-.45; ord_ = [t for t in MEP if N[t].T]
    ye = home[4]-.55 if (home[2]+home[4])/2 > mid else home[2]+.55
    for i, t in enumerate(ord_):
        n = N[t]; cls, pre, nm, w = eq[t]
        def equip(p, n, cls=cls, pre=pre, nm=nm, w=w, t=t):
            el = k.own(em.add_mep_terminal(m, cls, p, w, w, min(w, .5), pre, st, n.name, n.disc), nm, "equip", System=n.name); k.lift(el, n.z)
            it = el.Representation.Representations[0].Items[0]; it.Position.Location.Coordinates = (0., 0., -min(w, .5)/2); return el
        n.build((round(x0 + (x1-x0)*i/max(1, len(ord_)-1), 3), ye), equip)
    k.cfm = sum(per.values())
