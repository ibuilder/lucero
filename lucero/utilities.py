"""Site networks: water and fire, sewer, storm, rain harvest, power and data. The plans, the model and the cost takeoff all read the same lists."""
import math, collections, numpy as np
from .program import *
from .site import resample
DEPTH = dict(uwater=.95, upower=.50, udata=.74, urain=1.5)              # center below ground, m
NAME = dict(uwater="Site water main", usewer="Site sewer", ustorm="Storm drain", urain="Rain harvest line", upower="Site power duct bank", udata="Site data conduit")
COL = dict(uwater="2f6fd6", usewer="8a5a2b", ustorm="18a0a8", urain="7fb8f0", upower="e03a2a", udata="f39a1e")
DISC = dict(uwater="domestic cold water", usewer="sanitary", ustorm="storm", urain="storm", upower="electrical", udata="communication")
BASINS = [(50, 14, 32, 9, 2.6), (268, 14, 32, 9, 1.8)]                    # cx, cy, half length, half width, depth
FIELDS = [(123, 13, 54, 12), (214, 12.5, 40, 10)]; PLANT = (113, 36); FIRE_TANK = (290, 81, 3.2, 3.8); UTIL_POLE = (176, 3)
arc = lambda r, a, c, n=24: [ring(t, r) for t in np.linspace(a, c, n)]
LANES = [("West fire lane", [(46, 51), (39, 58), (38, 68), (40, 95), (62, 108), (68, 122), (66, 145)], 6.1, 1), ("North fire lane, west", arc(99, 178, 88), 6.1, 1), ("North fire lane, east", arc(99, 88, 2), 6.1, 2), ("East fire lane", [(264, 145), (276, 134), (292, 122)], 6.1, 2)]
def off(P, d):
    P = np.array(P, float); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; return [tuple(p) for p in P + np.c_[-t[:, 1], t[:, 0]]*d]
def network(g):
    """Returns {system: {'runs': [(id a, id b, phase, size m, flow gpm)], 'pts': {id: (x, y, z, kind)}}}."""
    Z = lambda x, y: float(g.at(x, y)); out = {}
    def tidy(P): return [(round(float(x), 2), round(float(y), 2)) for x, y in P]
    stub = {}
    for n, b, x, y, t, ph in PLACE:                                       # where each building is served from: its service end
        q = B[b]; u, v = {"B": (q["W"]*.3, -q["D"]/2-3.8), "E": (-q["W"]/2-3.4, 0), "C": (q["W"]/2+3.4, 0), "D": (-q["W"]/2-3.4, 0), "F": (q["W"]/2+4.8, -1), "H": (-q["W"]/2-3.4, 2), "I": (0, -q["D"]/2-3.4)}.get(b, (q["W"]*.3, -q["D"]/2-5.4)); c, s = math.cos(math.radians(t)), math.sin(math.radians(t)); side = b in "DHEC"; m = {"D": -1, "H": -1, "E": -1, "C": 1}.get(b, 1); e = (-s*m, c*m) if side else (c, s); stub[n] = (x+u*c-v*s, y+u*s+v*c, ph, *e)
    def mainline(P, ph, step=16): return [(p, ph) for p in tidy(resample(P, step))]
    A = 99
    west = lambda r: [ring(178, r)]; legs = {}
    def build(tag, routes, size, flow, taps, tapsize, tapflow, zf, eq=()):
        pts, runs, key = {}, [], {}
        def node(p, kind="joint"):
            k = (round(p[0], 1), round(p[1], 1))
            for kk in key:
                if math.dist(kk, k) < .35: k = kk; break
            else: key[k] = f"N{len(key)+1}"; pts[key[k]] = [p[0], p[1], zf(p[0], p[1]), kind]
            if kind != "joint": pts[key[k]][3] = kind
            return key[k]
        for R, ph in routes:
            ids = [node(p) for p in R]; runs += [[a, b_, ph, size, flow] for a, b_ in zip(ids, ids[1:]) if a != b_]
        def tap(p, ph, sz, fl, kind):
            best = min(((math.dist(p, q), i, q) for i, r in enumerate(runs) if r[3] == size and r[2] <= ph for q in [foot(p, pts[r[0]], pts[r[1]])]), key=lambda v: v[0]); _, i, q = best; a, b_, ph0, s0, f0 = runs[i]
            if math.dist(q, pts[a][:2]) < .9: j = a
            elif math.dist(q, pts[b_][:2]) < .9: j = b_
            else: j = node(q); runs[i] = [a, j, ph0, s0, f0]; runs.append([j, b_, ph0, s0, f0])
            e = node(p, kind); runs.append([j, e, ph, sz, fl])
        for p, ph, kind, sz, fl in taps: tap(p, ph, sz, fl, kind)
        out[tag] = dict(runs=[tuple(r) for r in runs], pts={k: tuple(v) for k, v in pts.items()})
    def foot(p, a, b_): a, b_, p = np.array(a[:2]), np.array(b_[:2]), np.array(p[:2]); d = b_-a; t = float(np.clip((p-a)@d/max(d@d, 1e-9), 0, 1)); return tuple(a+d*t)
    def loop(d):
        """The ring that every pressure or cable system follows, slid sideways by d so services keep their distance."""
        n, w, e_, s_ = 99+d, 76-d, 246+d, 51+d*.8; top = lambda a, c, m: [ring(t, n) for t in np.linspace(a, c, m)]
        wx, ex = ring(178, n), ring(2, n); return dict(front=[(w, s_), (102, s_), (140, s_), (190, s_), (e_, s_)], westleg=[(w, s_), (w, 100), wx], arcw=top(178, 90, 9), arce=top(90, 2, 9), eastleg=[ex, (e_+3, 126), (e_, 104), (e_, s_)], barn=[(e_, s_), (285, s_), (287, 58)])
    def seg(L, P): return [(tidy(L["front"]), 1), (tidy(L["westleg"]), 1), (tidy(L["arcw"]), 1), (tidy(L["arce"]), 2), (tidy(L["eastleg"]), 2), (tidy(L["barn"]), 1)]
    H = [(p, 1 if p[0] < 190 or p[1] < 60 else 2, "hydrant", .15, 400) for p in [(72.5, 88), (242, 47), (134, 47), ring(150, 95), ring(105, 95), ring(70, 95), ring(24, 95), (242, 100)]]
    svc = lambda dx, sz, fl: [((stub[n][0]+dx*stub[n][3], stub[n][1]+dx*stub[n][4]), ph, "service", sz, fl) for n, b, x, y, t, ph in PLACE]
    build("uwater", seg(loop(1.7), 0)+[([(287+1.5, 58), (287+1.5, 62)], 1)] if False else seg(loop(1.7), 0), .15, 400, svc(.0, .1, 150)+H+[((183, 3), 1, "meter", .1, 60)], .1, 150, lambda x, y: Z(x, y)-DEPTH["uwater"])
    build("upower", seg(loop(3.6), 0), .10, 200, svc(1.0, .08, 80)+[(UTIL_POLE, 1, "pole", .1, 200)]+[(p, ph, "transformer", .1, 100) for p, ph in (((92, 56), 1), (ring(120, 105.5), 1), (ring(40, 105.5), 2))], .08, 80, lambda x, y: Z(x, y)-DEPTH["upower"])
    build("udata", seg(loop(4.3), 0), .05, 1, svc(1.7, .05, 1)+[((UTIL_POLE[0]+1, 3), 1, "pole", .05, 1)], .05, 1, lambda x, y: Z(x, y)-DEPTH["udata"])
    build("urain", seg(loop(-4.6), 0), .2, 300, svc(-3.4, .15, 90), .15, 90, lambda x, y: Z(x, y)-DEPTH["urain"])
    # ---- sewer: a tree that only runs downhill to the treatment plant
    L = loop(-1.7); T = {}; order = []; P = {}
    def mh(k, p): P[k] = (round(p[0], 2), round(p[1], 2))
    def line(ids, ph):
        for a, b_ in zip(ids, ids[1:]): T[a] = (b_, ph)
    mh("Plant", PLANT); mh("F2", (113, 49.2)); T["F2"] = ("Plant", 1)
    for i, x in enumerate((150, 190, 243)): mh(f"E{i+1}", (x, 49.2))
    line(["E3", "E2", "E1", "F2"], 1); mh("W1", (78, 49.2)); line(["W1", "F2"], 1); mh("E4", (284, 49.2)); line(["E4", "E3"], 1)
    for i, a in enumerate(np.linspace(176.5, 92, 7)): mh(f"NW{i+1}", ring(a, 96.6))
    mh("W2", (78, 74)); mh("W3", (77, 100)); mh("W4", (70, 124)); line([f"NW{i}" for i in range(7, 0, -1)]+["W4", "W3", "W2", "W1"], 1)
    for i, a in enumerate(np.linspace(86, 2, 7)): mh(f"NE{i+1}", ring(a, 96.6))
    mh("X1", (249, 126)); mh("X2", (243.5, 104)); mh("X3", (243, 76)); line([f"NE{i}" for i in range(1, 8)]+["X1", "X2", "X3", "E3"], 2)
    mains = list(T.items()); SB = []
    for n, b, x, y, t, ph in PLACE:
        sx, sy, _, ex, ey = stub[n]; s_ = (sx-1.8*ex, sy-1.8*ey); r = min(((math.dist(s_, q), a, q) for a, (b_, _) in list(T.items()) if not a.startswith("S ") and T[a][1] <= ph for q in [foot(s_, P[a], P[b_])]), key=lambda v: v[0]); _, a, q = r; b_, pm = T[a]
        near = min((a, b_), key=lambda k: math.dist(P[k], q)); j = near
        if math.dist(P[near], q) > 4 and near != "Plant": j = f"J{len(P)}"; mh(j, q); T[j] = (b_, pm); T[a] = (j, pm)
        mh("S "+n, s_); T["S "+n] = (j, ph)
    inv = {}; kids = collections.defaultdict(list); [kids[b_].append(a) for a, (b_, _) in T.items()]
    def solve(k):
        gz = Z(*P[k])-(2.25 if not k.startswith("S ") else 1.85); v = [gz]
        for c in kids[k]: v.append(solve(c)-max(math.dist(P[c], P[k])*(.02 if c.startswith('S ') else .007), .02))
        inv[k] = min(v); return inv[k]
    solve("Plant"); pts = {k: (*P[k], inv[k], "plant" if k == "Plant" else "cleanout" if k.startswith("S ") else "manhole") for k in P}
    out["usewer"] = dict(runs=[(a, b_, ph, .1 if a.startswith("S ") else .2, 30 if a.startswith("S ") else 90) for a, (b_, ph) in T.items()], pts=pts, depth={k: Z(*P[k])-inv[k] for k in P}, tree=T)
    # ---- storm: road and court inlets to the two basins
    S = [("ST1", (60, 38)), ("ST2", (57, 27)), ("STB1", (54, 19)), ("ST3", (112, 24)), ("ST4", (84, 21)), ("STB2", (74, 15)), ("ST5", (134, 27)), ("ST6", (199, 27)), ("ST7", (232, 27)), ("STB3", (245, 16)), ("ST8", (290, 47)), ("ST9", (282, 33)), ("STB4", (276, 19)), ("ST10", (300, 70)), ("ST11", (298, 57)), ("ST12", (188, 20))]
    sp = dict(S); ln = [("ST1", "ST2"), ("ST2", "STB1"), ("ST5", "ST3"), ("ST3", "ST4"), ("ST4", "STB2"), ("ST12", "ST6"), ("ST6", "ST7"), ("ST7", "STB3"), ("ST10", "ST11"), ("ST11", "ST8"), ("ST8", "ST9"), ("ST9", "STB4")]
    iv = {}; dn = {a: b_ for a, b_ in ln}; up_ = collections.defaultdict(list); [up_[b_].append(a) for a, b_ in ln]
    def sv(k):
        iv[k] = min([Z(*sp[k])-(1.6 if not k.startswith("STB") else .45)]+[sv(c)-math.dist(sp[c], sp[k])*.005 for c in up_[k]]); return iv[k]
    [sv(k) for k in sp if k.startswith("STB")]
    out["ustorm"] = dict(runs=[(a, b_, 1, .45, 1500) for a, b_ in ln], pts={k: (*sp[k], iv[k], "outfall" if k.startswith("STB") else "inlet") for k in sp}, depth={k: Z(*sp[k])-iv[k] for k in sp})
    return out
def lights(roads):
    L = []
    for n, P, w, ph in roads:
        if n in ("Parking court", "Barn apron"): continue
        Q = resample(P, 26)[1:-1]; O = off(resample(P, 26), w/2+1.0)[1:-1]; L += [(x, y, ph) for x, y in O]
    return [q for i, q in enumerate(L) if all(math.dist(q[:2], o[:2]) > 9 for o in L[:i])]
def lengths(net):
    out = collections.defaultdict(float)
    for t, N in net.items():
        for a, b, ph, sz, fl in N["runs"]: out[(t, sz, ph)] += math.dist(N["pts"][a][:3], N["pts"][b][:3])
    return out
def basin_volume(): return sum(math.pi*a*b*d/1.7 for *_, a, b, d in BASINS)   # a dished basin holds about 59% of its box
def model(k, g, net, roads, small=False):
    """Writes the networks into the IFC and joins every port."""
    from .geo import api; from aec_data import edit_mep as em, mep
    CLS = dict(upower=("IfcCableCarrierSegment", "IfcCableCarrierFitting"), udata=("IfcCableCarrierSegment", "IfcCableCarrierFitting"))
    Z = lambda x, y: float(g.at(x, y))
    for tag, N in net.items():
        seg, fit = CLS.get(tag, ("IfcPipeSegment", "IfcPipeFitting")); deg = collections.Counter(); ph0 = {}; big = {}
        for a, b, ph, sz, fl in N["runs"]:
            for q in (a, b): deg[q] += 1; ph0[q] = min(ph, ph0.get(q, 9)); big[q] = max(sz, big.get(q, 0))
        E = {}
        for i, (x, y, z, kind) in N["pts"].items():
            k.phase = ph0[i]; r = big[i]*.72; gz = Z(x, y); D = {}
            if kind in ("manhole", "inlet"): cls, pre, nm = "IfcDistributionChamberElement", "MANHOLE" if kind == "manhole" else "INSPECTIONCHAMBER", "Sewer manhole" if kind == "manhole" else "Storm inlet"; s = [k.ext(k.circ(.6), (x, y, z-.2), (0, 0, 1), gz+.16-z+.2)]
            elif kind == "hydrant": cls, pre, nm = "IfcFireSuppressionTerminal", "FIREHYDRANT", "Fire hydrant"; s = [k.tube((x, y, z), (x, y, gz+.75), .09), k.ext(k.circ(.14), (x, y, gz+.75), (0, 0, 1), .16)]
            elif kind == "pole": cls, pre, nm = "IfcElectricFlowStorageDevice" if False else "IfcDistributionChamberElement", "INSPECTIONCHAMBER", "Utility pole and riser"; s = [k.tube((x, y, z), (x, y, gz+(9.5 if tag == "upower" else 7)), .15 if tag == "upower" else .04)]
            elif kind == "transformer": cls, pre, nm = "IfcTransformer", "VOLTAGE", "Pad transformer"; s = [k.box(x-.6, y-.5, gz-.05, x+.6, y+.5, gz+1.2), k.tube((x, y, z), (x, y, gz), .06)]
            elif kind == "plant": cls, pre, nm = "IfcUnitaryEquipment" if False else "IfcTank", "BASIN", "Sewage treatment plant"; s = [k.box(x-5, y-1.6, z-1.0, x+5, y+1.6, gz+.35), k.box(x+5.4, y-1.2, gz-.1, x+7.8, y+1.2, gz+2.3)]
            elif kind == "outfall": cls, pre, nm = "IfcPipeFitting", "EXIT", "Basin outfall"; s = [k.box(x-.8, y-.8, z-.4, x+.8, y+.8, z+.5)]
            elif kind == "cleanout": cls, pre, nm = "IfcPipeFitting", "ENTRY", "Sewer cleanout at building"; s = [k.tube((x, y, z), (x, y, gz+.05), .06)]
            elif kind in ("service", "meter"): cls, pre, nm = {"upower": ("IfcElectricDistributionBoard", "CONSUMERUNIT", "Building power entry"), "udata": ("IfcCommunicationsAppliance", "NETWORKHUB", "Building data entry"), "urain": ("IfcPipeFitting", "ENTRY", "Roof drain connection")}.get(tag, ("IfcValve", "ISOLATING", "Service valve" if kind == "service" else "Water meter")); s = [k.box(x-.17, y-.17, z-.12, x+.17, y+.17, gz+.06)]
            else: cls, pre, nm = fit, None, NAME[tag]+" joint"; s = [k.box(x-r, y-r, z-r, x+r, y+r, z+r)]
            el = k.add(cls, nm, s, "ustruct" if kind in ("hydrant", "transformer", "plant", "pole") else tag, COL[tag] if kind not in ("hydrant", "transformer", "plant") else {"hydrant": "d8262c", "transformer": "5d7f63", "plant": "7f8f86"}[kind], System=NAME[tag], Node=i)
            try: el.PredefinedType = pre or ("TEE" if fit.startswith("IfcCable") else "JUNCTION")
            except Exception: pass
            for _ in range(deg[i]): api("system.add_port", k.m, element=el)
            em._assign_to_system(k.m, el, NAME[tag], DISC[tag]); E[i] = el
        for a, b, ph, sz, fl in N["runs"]:
            p, q = N["pts"][a][:3], N["pts"][b][:3]
            if math.dist(p, q) < .05: continue
            k.phase = ph; el = k.add(seg, f"{NAME[tag]} {round(sz*1000)} mm", k.tube(p, q, sz/2), tag, COL[tag], System=NAME[tag])
            for _ in range(2): api("system.add_port", k.m, element=el)
            em._assign_to_system(k.m, el, NAME[tag], DISC[tag]); em._set_mep_sizing(k.m, el, sz, "round", math.dist(p, q), fl, "A" if tag in CLS else "GPM"); em.connect_mep(k.m, E[a].GlobalId, el.GlobalId); em.connect_mep(k.m, el.GlobalId, E[b].GlobalId)
    if small: return
    for i, (x, y, w, d) in enumerate(FIELDS):
        k.phase = 1; L = []
        for j in range(int(d//1.8)+1): v = y-d/2+.6+j*1.8; L.append(k.tube((x-w/2, v, Z(x-w/2, v)-.35), (x+w/2, v, Z(x+w/2, v)-.35), .03))
        k.add("IfcPipeSegment", f"Drip dispersal field {i+1}", L, "usewer", COL["usewer"], System="Treated water dispersal")
    for x, y, ph in lights(roads): k.phase = ph; z = Z(x, y); k.add("IfcLightFixture", "Road light, shielded amber", [k.tube((x, y, z-.6), (x, y, z+4), .05), k.box(x-.25, y-.09, z+3.95, x+.25, y+.09, z+4.05)], "ulight", "5f6b69", System="Road lighting")
    x, y, r, hh = FIRE_TANK; k.phase = 1; k.add("IfcTank", "Fire water tank", k.ext(k.circ(r), (x, y, Z(x, y)-.05), (0, 0, 1), hh), "tank", "c4473a", Volume_m3=round(math.pi*r*r*hh*.95)); k.add("IfcTransformer", "Main transformer, 500 kVA", k.box(285, 54.2, Z(286, 55)-.05, 287.2, 56.2, Z(286, 55)+1.8), "utx", "5d7f63", "VOLTAGE")
def satellite_net(g):
    Z = lambda x, y: float(g.at(x, y)); out = {}; mk = lambda tag, P, sz, fl, dz, kinds: out.__setitem__(tag, dict(runs=[(f"N{i}", f"N{i+1}", 1, sz, fl) for i in range(len(P)-1)], pts={f"N{i}": (x, y, dz(i, x, y), kd) for i, ((x, y), kd) in enumerate(zip(P, kinds))}))
    mk("uwater", [(24.2, 1), (24.2, 27), (23, 29.6)], .1, 150, lambda i, x, y: Z(x, y)-.95, ["meter", "joint", "service"]); mk("usewer", [(20.6, 29.6), (20.6, 26), (20.6, 1)], .15, 30, lambda i, x, y: Z(20.6, 1)-1.6+max(0, y-1)*.01, ["cleanout", "manhole", "manhole"])
    mk("upower", [(33, 1), (33, 27), (30, 29.4)], .1, 100, lambda i, x, y: Z(x, y)-.5, ["pole", "joint", "service"]); mk("udata", [(34, 1), (34, 27.6), (31.4, 29.6)], .05, 1, lambda i, x, y: Z(x, y)-.74, ["pole", "joint", "service"]); mk("urain", [(14, 33), (8.8, 35), (8.8, 38)], .15, 90, lambda i, x, y: Z(x, y)-.8, ["service", "joint", "service"]); mk("ustorm", [(44, 11), (44, 5), (44, 1)], .3, 600, lambda i, x, y: Z(x, y)-.9-(11-y)*.01, ["inlet", "inlet", "outfall"]); return out
