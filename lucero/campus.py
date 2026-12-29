"""Three models: the campus, the satellite shelter and the beach outpost."""
import math, numpy as np
from shapely.geometry import Polygon, Point, LineString
from .geo import *; from .program import *; from .site import *; from . import building as bd, utilities as ut
def spawn(m, site, key, name, x, y, turn, z, phase, color=None, **kw):
    """Build in local coordinates, then hang the whole building from its own placement."""
    b = B[key]; bl = api("root.create_entity", m, ifc_class="IfcBuilding", name=name); bl.Description = b["name"]; api("aggregate.assign_object", m, products=[bl], relating_object=site)
    st = api("root.create_entity", m, ifc_class="IfcBuildingStorey", name=f"{name} ground floor"); st.Elevation = 0.; api("aggregate.assign_object", m, products=[st], relating_object=bl)
    old = {p.id() for p in m.by_type("IfcLocalPlacement")}; k = bd.build(m, key, name, st, phase, color, **kw); new = [p for p in m.by_type("IfcLocalPlacement") if p.id() not in old and p.PlacementRelTo is None]
    T = np.eye(4); c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); T[:2, :2] = ((c, -s), (s, c)); T[:3, 3] = (x - (b["W"]/2*c - b["D"]/2*s), y - (b["W"]/2*s + b["D"]/2*c), z)
    api("geometry.edit_object_placement", m, product=bl, matrix=T, should_transform_children=False); bl.ObjectPlacement.PlacementRelTo = None
    st.ObjectPlacement = m.create_entity("IfcLocalPlacement", bl.ObjectPlacement, m.create_entity("IfcAxis2Placement3D", m.create_entity("IfcCartesianPoint", (0., 0., 0.))))
    for p in new:
        if p.id() != bl.ObjectPlacement.id(): p.PlacementRelTo = st.ObjectPlacement
    st.Elevation = float(z); bl.ElevationOfRefHeight = float(z); k.T = T; return k
def outside(m, site, name, phase=1):
    bl = api("root.create_entity", m, ifc_class="IfcBuilding", name=name); api("aggregate.assign_object", m, products=[bl], relating_object=site); api("geometry.edit_object_placement", m, product=bl, matrix=np.eye(4))
    st = api("root.create_entity", m, ifc_class="IfcBuildingStorey", name=name + " level"); st.Elevation = 0.; api("aggregate.assign_object", m, products=[st], relating_object=bl); api("geometry.edit_object_placement", m, product=st, matrix=np.eye(4)); return Kit(m, st, phase)
def geo(site, lat, lon): site.RefLatitude = lat; site.RefLongitude = lon
def plant(k, g, bounds, keep, n_palm, n_tree, rng, clear=4.0):
    pts = []; tries = 0; kinds = ["palm"]*n_palm + ["tree"]*n_tree
    from shapely.prepared import prep
    from shapely.ops import unary_union
    Z = prep(unary_union([q.buffer(clear) for q in keep])); bx = bounds
    while kinds and tries < 20000:
        tries += 1; x, y = rng.uniform(bx[0], bx[2]), rng.uniform(bx[1], bx[3])
        if Z.contains(Point(x, y)) or any((x-a)**2+(y-b)**2 < (3.4 if q == "palm" else 5.5)**2 for a, b, q in pts): continue
        q = kinds.pop(); pts.append((x, y, q)); z = float(g.at(x, y)); t, c = (palm if q == "palm" else tree)(x, y, z, rng); k.add("IfcGeographicElement", "Palm trunk" if q == "palm" else "Tree trunk", t, "trunk", predef="USERDEFINED"); k.add("IfcGeographicElement", "Palm crown" if q == "palm" else "Tree crown", c, "palm" if q == "palm" else "leaf", ["4f8f45", "5c9a4b", "3f7f4a", "6fa850"][int(rng.integers(4))], predef="USERDEFINED")
    return len(pts)
def pads():
    P = []
    for n, b, x, y, t, ph in PLACE:
        q = B[b]; ex = 3.2 if q.get("runs") else 1; P.append([x, y, q["W"]/2+1, q["D"]/2+ex, t, round(float(natural(x, y)), 1)])
    P.append([165, 34, 34, 14, 0, round(float(natural(165, 34)), 1)]); P.append([293, 66, 5, 10, 0, P[6][5]]); return P
def road_lines():
    arc = lambda r, a, c, n=40: [ring(t, r) for t in np.linspace(a, c, n)]
    R = [("Entrance road", [(165, 2), (165, 18)], 7, 1), ("Parking court", [(133, 34), (197, 34)], 27, 1), ("Service road", [(196, 22), (232, 24), (262, 34), (292, 44), (303, 62), (303, 96), (292, 122)], 6, 1), ("Barn apron", [(256, 52), (300, 52)], 9, 1), ("Intake drive", [(134, 24), (96, 24), (66, 32), (46, 46), (46, 55)], 6, 1)] + ut.LANES
    P = [("Welcome walk", [(165, 47), (165, 62)], 5, 1), ("Front walk", [(68, 54.5), (118, 51), (165, 57), (212, 56), (255, 54)], 3, 1), ("Spine walk", [(152, 64), (147, 84), (155, 100), (165, 111)], 3, 1), ("Commons ring", arc(31, -90, 270, 60), 3, 1), ("Puppy walk", [(148, 88), (131, 87)], 2.4, 2), ("Staff walk", [(196, 142), (228, 128), (257, 108)], 2.4, 3), ("Outer trail", [(22, 100), (14, 160), (20, 240), (50, 284), (120, 291), (200, 291), (270, 284), (302, 240), (306, 170), (303, 125)], 2.6, 3), ("Trail link", [(99+0, 142-.0), (66, 160), (17, 170)][1:], 2.4, 3)]
    P += [(f"Casa walk {i+1}", [ring(a, 31), ring(a, 62)], 2.4, p) for i, (a, p) in enumerate(((90, 1), (132, 1), (48, 2), (174, 3), (6, 3)))] + [(f"Cottage walk {i+1}", [ring(a, 99), ring(a, 113)], 2, 3) for i, a in enumerate((50, 66, 82, 98, 114, 130))]
    P += [("Casa outer link", [ring(90, 86), ring(90, 99)], 2.4, 3)]
    return R, P
def campus(furnish=True, mep=True):
    m, site = new_project("Lucero dog sanctuary campus"); geo(site, (18, 3, 0), (-65, -52, 0)); P = pads(); g = Ground(SITE, P, basins=ut.BASINS); K = {}; casa = cott = 0
    for (n, b, x, y, t, ph), p in zip(PLACE, P):
        col = None
        if b == "D": col = CASA[casa]; casa += 1
        if b == "F": col = COTT[cott]; cott += 1
        K[n] = spawn(m, site, b, n, x, y, t, p[5]+.2, ph, col, furnish=furnish, mep=mep)
    k = outside(m, site, "Grounds"); rng = np.random.default_rng(27); keep = []
    def add(ph, *a, **kw): k.phase = ph; r = k.add(*a, **kw); return r
    add(1, "IfcGeographicElement", "Ground", g.mesh(), "terrain", predef="TERRAIN", desc="Illustrative ground, no survey")
    R, W = road_lines()
    for n, L, w, ph in R: add(ph, "IfcSlab", n, strip(g, L, w, .14), "road", "a9b59a" if "fire lane" in n else None); keep.append(LineString(L).buffer(w/2))
    for n, L, w, ph in W: add(ph, "IfcSlab", n, strip(g, L, w, .17, 1.5), "path"); keep.append(LineString(L).buffer(w/2))
    for n, b, x, y, t, ph in PLACE: q = B[b]; keep.append(Polygon(rect(x, y, q["W"]+4, q["D"]+9, t)))
    # commons, the pad of the paw
    add(1, "IfcGeographicElement", "Commons lawn", patch(g, ellipse(*HUB, 29, 29)), "play", predef="USERDEFINED"); keep.append(Point(HUB).buffer(31)); z = float(g.at(HUB[0], HUB[1]-9))
    from manifold3d import CrossSection as CS
    bone = CS.batch_boolean([CS.square((13, 4.2), True)] + [CS.circle(2.9, 28).translate((q*6.6, r*2.2)) for q in (-1, 1) for r in (-1, 1)], manifold3d.OpType.Add)
    zc = max(float(g.at(HUB[0]+a, HUB[1]-9+b)) for a in (-9, 0, 9) for b in (-5, 5))
    rim = manifold3d.Manifold.extrude(bone.offset(.5, manifold3d.JoinType.Round, 2, 24), 1.2) - manifold3d.Manifold.extrude(bone, 3).translate((0, 0, .75))
    add(1, "IfcSlab", "Splash pool curb", unman(rim.translate((HUB[0], HUB[1]-9, zc-.95))), "stone"); add(1, "IfcTank", "Splash pool", unman(manifold3d.Manifold.extrude(bone.offset(-.02, manifold3d.JoinType.Round, 2, 24), .22).translate((HUB[0], HUB[1]-9, zc-.2))), "pond", desc="300 mm deep, filtered rainwater", predef="BASIN")
    for i, (x, y, a, b, t) in enumerate(TOES):
        ph = (3, 2, 1, 3)[i]; E = ellipse(x, y, b, a, t); add(ph, "IfcGeographicElement", f"Play yard {i+1}", patch(g, E), "play", predef="USERDEFINED"); k.phase = ph; fence(k, g, ellipse(x, y, b, a, t, 26), f"Play yard {i+1} fence"); keep.append(Polygon(E))
        zt = float(g.at(x, y)); L = [k.tube((x+u, y+v, zt-.5), (x+u, y+v, zt+3.0+(u+v)*.12), .06) for u in (-3, 3) for v in (-3, 3)]; add(ph, "IfcColumn", "Shade sail posts", L, "canopy")
        S = [(x+u, y+v, zt+3.0+(u+v)*.12) for u, v in ((-3, -3), (3, -3), (3, 3), (-3, 3))]; add(ph, "IfcCovering", "Shade sail", ("mesh", np.array(S+[(p[0], p[1], p[2]+.02) for p in S]), np.array([(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)])), "awning", ["f0a3b5", "eeb84a", "f08a6b", "4fb7b3"][i])
    for i, a in enumerate((50, 66, 82, 98, 114, 130)):                   # cottage yards
        cx, cy = ring(a, 119+3.5+7.5); Y = rect(cx, cy, 18, 15, a-90); add(3, "IfcGeographicElement", f"Cottage {i+1} yard", patch(g, Y), "play", predef="USERDEFINED"); k.phase = 3; fence(k, g, Y, f"Cottage {i+1} yard fence"); keep.append(Polygon(Y))
    # agility yard, memorial garden, orchard
    Y = rect(44, 134, 36, 26); add(2, "IfcGeographicElement", "Agility yard", patch(g, Y), "play", predef="USERDEFINED"); k.phase = 2; fence(k, g, Y, "Agility yard fence"); keep.append(Polygon(Y))
    A = []
    for i in range(5): x = 32+i*3.2; zz = float(g.at(x, 128)); A += [k.tube((x, 126.8, zz), (x, 126.8, zz+1.1), .04), k.tube((x, 129.2, zz), (x, 129.2, zz+1.1), .04), k.tube((x, 126.8, zz+.45), (x, 129.2, zz+.45), .04)]
    zz = float(g.at(48, 139)); A += [k.ext(k.prof([(0, 0), (2.6, 1.5), (5.2, 0)]), (45.4, 140, zz), (0, -1, 0), 1.0, (1, 0, 0))]; add(2, "IfcFurniture", "Agility course", A, "awning")
    MG = (48, 246); add(3, "IfcSlab", "Memorial garden circle", strip(g, ellipse(*MG, 9, 9, 0, 40)+[(MG[0]+9, MG[1])], 2.4, .16), "path"); keep.append(Point(MG).buffer(14))
    fl = [ball((MG[0]+r*math.cos(t), MG[1]+r*math.sin(t), float(g.at(MG[0]+r*math.cos(t), MG[1]+r*math.sin(t)))+.25), .45, 6) for r in (5.5, 12.2) for t in np.linspace(0, 2*math.pi, 14 if r < 6 else 26, endpoint=False)]; add(3, "IfcGeographicElement", "Memorial flowers", unman(manifold3d.Manifold.batch_boolean(fl, manifold3d.OpType.Add)), "flower", predef="USERDEFINED"); zz = float(g.at(*MG)); add(3, "IfcBuildingElementProxy", "Memorial stone", unman(ball((*MG, zz+.5), 1.1, 9, .9)), "stone")
    net = ut.network(g); ut.model(k, g, net, R); [keep.append(Polygon(rect(x, y, w, d))) for x, y, w, d in ut.FIELDS]; [keep.append(Polygon(ellipse(cx, cy, a, b))) for cx, cy, a, b, d in ut.BASINS]; keep.append(Polygon(rect(115, 36, 17, 6))); keep.append(Point(ut.FIRE_TANK[:2]).buffer(4.5))
    keep += [LineString([N['pts'][a][:2], N['pts'][b][:2]]).buffer(.5) for N in net.values() for a, b, *_ in N['runs']]
    # parking canopies, tanks, sign, fence
    npv = 0; k.phase = 1
    for y in (27.0, 42.0):
        for x in (149, 181): npv += canopy(k, g, x, y, 28)
    zt = float(g.at(293, 66)); [tank(k, 291+4.9*(i % 2), 63.5+5*(i//2), zt+.1) for i in range(4)]
    B_ = [(4, 4), (161, 4)], [(169, 4), (316, 4), (316, 296), (4, 296), (4, 4)]; [fence(k, g, q, "Boundary fence", 2.1, False, 4.0) for q in B_]
    zs = float(g.at(156, 8)); k.add("IfcBuildingElementProxy", "Entrance sign", [k.box(152, 7.8, zs-.3, 158, 8.2, zs+1.6)], "sign"); keep.append(Point(156, 8).buffer(5)); keep.append(Polygon(rect(293, 66, 14, 16))); keep.append(Polygon(rect(165, 34, 72, 34)))
    if furnish:
        cars = [(140+i*3.0, 27 if i % 2 else 42, 90) for i in (0, 1, 3, 5, 6, 8, 11, 13)]
        for i, (x, y, t) in enumerate(cars): vehicle(k, x, y, float(g.at(x, y))+.15, t, color=["d65a3a", "e9e6df", "3f7fb5", "8c9296"][i % 4])
        vehicle(k, 49, 53, float(g.at(49, 53))+.2, 90, 5.6, 2.0, 2.3, "Rescue van", "f08a6b"); vehicle(k, 262, 53, float(g.at(262, 53))+.2, 0, 5.6, 2.0, 2.3, "Transport van", "fbf8f1")
        def pack(x, y, r, n, ph):
            k.phase = ph
            for _ in range(n): a, q = rng.uniform(0, 2*math.pi), r*math.sqrt(rng.random()); u, v = x+q*math.cos(a), y+q*math.sin(a); k.add("IfcBuildingElementProxy", "Dog", dog((u, v, float(g.at(u, v))+.09), rng.uniform(0, 360), rng.uniform(.7, 1.1), rng.random() < .25), "dog", DOGS[int(rng.integers(6))])
        [pack(t[0], t[1], 10, 7, (3, 2, 1, 3)[i]) for i, t in enumerate(TOES)]; [pack(*ring(a, 130), 5, 3, 3) for a in (50, 66, 82, 98, 114, 130)]; pack(165, 155, 9, 6, 1)
        for x, y, ph in ((163, 58, 1), (167, 55, 1), (150, 90, 1), (172, 112, 1), (180, 160, 1), (118, 52, 1), (140, 200, 1), (212, 57, 2), (95, 190, 1), (47, 131, 2)): k.phase = ph; k.add("IfcBuildingElementProxy", "Visitor", person(x, y, float(g.at(x, y))+.15), "person", ["3f7fb5", "d65a3a", "6f8f3f", "8a6fd0"][int(x) % 4])
    k.phase = 1; nt = plant(k, g, (8, 8, 312, 292), keep, 75, 190, rng, 3.2)
    return m, K, dict(ground=g, canopy_panels=npv, trees=nt, tanks=4, site=k, net=net)
def flat(x, y): return 6.0 + 0*np.asarray(x, float)
def satellite(furnish=True, mep=True):
    m, site = new_project("Lucero satellite shelter"); g = Ground((56, 72), [], lambda x, y: 6 + .012*y + 0*x); k = outside(m, site, "Lot"); K = spawn(m, site, "S", "Satellite shelter", 28, 40, 0, 6.65, 1, furnish=furnish, mep=mep); rng = np.random.default_rng(4)
    k.add("IfcGeographicElement", "Lot ground", g.mesh(2), "terrain", predef="TERRAIN"); keep = [Polygon(rect(28, 40, 28, 22))]
    for n, L, w, t in (("Driveway", [(28, 1), (28, 10)], 6, "road"), ("Parking", [(12, 17), (44, 17)], 15, "road"), ("Entrance walk", [(19, 24), (19, 31.5)], 2.4, "path")): k.add("IfcSlab", n, strip(g, L, w, .13), t); keep.append(LineString(L).buffer(w/2))
    for i, x in enumerate((15, 41)): Y = rect(x, 59, 22, 15); k.add("IfcGeographicElement", f"Play yard {i+1}", patch(g, Y), "play", predef="USERDEFINED"); fence(k, g, Y, f"Play yard {i+1} fence"); keep.append(Polygon(Y))
    fence(k, g, [(24.8, 2), (2, 2), (2, 70), (54, 70), (54, 2), (31.2, 2)], "Boundary fence", 2.1, False, 4.0); npv = canopy(k, g, 28, 14.5, 24); tank(k, 6.5, 40, float(g.at(6.5, 40)), 1.8, 3.2); tank(k, 6.5, 44.5, float(g.at(6.5, 44.5)), 1.8, 3.2); keep.append(Polygon(rect(6.5, 42, 6, 11)))
    if furnish:
        for x, t in ((20, "3f7fb5"), (26, "e9e6df"), (35, "d65a3a")): vehicle(k, x, 14, float(g.at(x, 14))+.15, 90, color=t)
        vehicle(k, 46, 27, float(g.at(46, 27))+.05, 90, 5.6, 2.0, 2.3, "Transport van", "f2a65a")
        for i in range(8): u, v = (15 if i % 2 else 41)+rng.uniform(-8, 8), 59+rng.uniform(-5, 5); k.add("IfcBuildingElementProxy", "Dog", dog((u, v, float(g.at(u, v))+.09), rng.uniform(0, 360)), "dog", DOGS[i % 6])
        k.add("IfcBuildingElementProxy", "Visitor", person(21, 29, float(g.at(21, 29))+.15), "person", "3f7fb5")
    ut.model(k, g, ut.satellite_net(g), [], True)
    plant(k, g, (4, 4, 52, 69), keep, 9, 7, rng, 1.6); return m, {"Satellite shelter": K}, dict(ground=g, canopy_panels=npv)
def outpost(furnish=True):
    """Nothing fixed to the beach: a road trailer, a roll-out deck and an awning that leave before a storm."""
    m, site = new_project("Lucero beach outpost"); geo(site, (18, 3, 0), (-65, -50, 0)); g = Ground((60, 44), [], lambda x, y: .4 + 1.9*np.clip((y-8)/16, 0, 1) + .04*np.sin(x/4.)); k = outside(m, site, "Beach outpost"); rng = np.random.default_rng(9); z = float(g.at(30, 32))
    k.add("IfcGeographicElement", "Beach", g.mesh(1.5), "sand", predef="TERRAIN"); k.add("IfcGeographicElement", "Sea", k.box(-6, -14, -.4, 66, 11, .62), "sea", predef="USERDEFINED"); k.add("IfcSlab", "Access road", strip(g, [(0, 40), (60, 40)], 5, .1), "road")
    x0, x1, y0, y1, f = 25.5, 32.8, 30.6, 33.1, z+.75; t = .06; h = 2.5
    k.add("IfcSlab", "Trailer floor", k.box(x0, y0, f-.15, x1, y1, f), "canopy")
    wl = [(x0, y1-t, x1, y1, 0, h), (x0, y0, x0+t, y1, 0, h), (x1-t, y0, x1, y1, 0, h), (x0, y0, x0+.9, y0+t, 0, h), (x0+.9, y0, x0+1.8, y0+t, 2.05, h), (x0+1.8, y0, x0+2.6, y0+t, 0, h), (x0+2.6, y0, x0+4.8, y0+t, 0, 1.0), (x0+2.6, y0, x0+4.8, y0+t, 2.05, h), (x0+4.8, y0, x1, y0+t, 0, h)]
    for a in wl: k.add("IfcWall", "Trailer wall", k.box(a[0], a[1], f+a[4], a[2], a[3], f+a[5]), "ext", "4fb7b3")
    k.add("IfcRoof", "Trailer roof", k.box(x0-.05, y0-.05, f+h, x1+.05, y1+.05, f+h+.1), "roof"); k.add("IfcSolarDevice", "Trailer solar", k.box(x0+.3, y0+.3, f+h+.16, x1-.3, y1-.3, f+h+.2), "solar", predef="SOLARPANEL", Panels=6, kWp=2.7)
    wh = [k.tube((x, y0+q, z+.38), (x, y0+q+.24, z+.38), .38) for x in (28.7, 29.7) for q in (.02, 2.22)]; k.add("IfcBuildingElementProxy", "Trailer wheels", wh, "wheel"); k.add("IfcMember", "Tow bar", k.box(x1, 31.7, f-.12, x1+1.3, 32.0, f), "canopy")
    k.add("IfcPartition" if False else "IfcPlate", "Trailer partition", k.box(x0+4.75, y0+t, f, x0+4.81, y1-t, f+2.3), "panel"); k.add("IfcFurniture", "Exam table", [k.box(x0+2.9, y0+1.2, f+.75, x0+4.2, y0+1.8, f+.85), k.box(x0+3.4, y0+1.35, f, x0+3.7, y0+1.65, f+.75)], "steel"); k.add("IfcSanitaryTerminal", "Sink", k.box(x0+.2, y1-.65, f, x0+1.1, y1-.12, f+.9), "equip", predef="SINK")
    k.add("IfcFurniture", "Holding crates", [q for i in range(2) for j in range(2) for q in (k.box(x0+4.95+i*1.12, y1-1.0, f+.1+j*1.05, x0+5.95+i*1.12, y1-.12, f+.14+j*1.05),)] + [k.box(x0+4.95+i*.187, y1-1.0, f+.1, x0+4.965+i*.187, y1-.985, f+2.1) for i in range(13)], "gate")
    d = f-.05; k.add("IfcSlab", "Roll-out deck", k.box(24.8, 26.6, d-.1, 33.5, 30.5, d), "path"); k.add("IfcMember", "Deck legs", [k.box(x, y, float(g.at(x, y))-.05, x+.08, y+.08, d-.1) for x in (25, 29, 33.2) for y in (26.8, 30.2)], "canopy"); k.add("IfcRamp", "Ramp", k.ext(k.prof([(0, 0), (8.6, 0), (8.6, -.05), (0, -.72)]), (15.9, 28.6, d), (0, -1, 0), 1.4, (1, 0, 0)), "path")
    k.add("IfcCovering", "Awning", k.ext(k.prof([(30.6, f+2.45), (26.6, f+2.15), (26.6, f+2.19), (30.6, f+2.49)]), (24.8, 0, 0), (1, 0, 0), 8.7, (0, 1, 0)), "awning"); k.add("IfcMember", "Awning poles", [k.tube((x, 26.75, d), (x, 26.75, f+2.15), .035) for x in (25, 33.3)], "canopy")
    k.add("IfcBuildingElementProxy", "Sign", [k.box(20, 34.8, z, 20.1, 34.9, z+2.2), k.box(22.4, 34.8, z, 22.5, 34.9, z+2.2), k.box(19.8, 34.78, z+1.0, 22.7, 34.92, z+2.2)], "sign")
    if furnish:
        vehicle(k, 38, 32, float(g.at(38, 32)), 180, 5.4, 2.0, 2.0, "Tow truck", "e9e6df"); k.add("IfcBuildingElementProxy", "Vet tech", person(28, 28.4, d), "person", "3f7fb5"); k.add("IfcBuildingElementProxy", "Volunteer", person(22, 24, float(g.at(22, 24))), "person", "d65a3a")
        for i, (x, y) in enumerate(((23, 23.6), (26, 21), (35, 19), (41, 22), (29.4, 28.2))): k.add("IfcBuildingElementProxy", "Dog", dog((x, y, d if i == 4 else float(g.at(x, y))), 70*i, .95), "dog", DOGS[i])
    plant(k, g, (2, 20, 58, 37), [Polygon(rect(30, 30, 30, 12))], 9, 0, rng, 1); return m, {"Beach outpost": k}, dict(ground=g)
