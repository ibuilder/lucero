"""Round solids, extrusions and element helpers. Carried over from ibuilder/ondine so both projects build the same way."""
import math, uuid
import numpy as np, manifold3d, ifcopenshell, ifcopenshell.api, ifcopenshell.guid
from aec_data import ifc_scaffold
from aec_data.edit_core import _body_context
api = ifcopenshell.api.run
# ---------- geometry ----------
def nrm(v): v = np.array(v, float); return v / np.linalg.norm(v)
def basis(z, x=None):
    z = nrm(z)
    if x is None: x = (1, 0, 0) if abs(z[0]) < .9 else (0, 1, 0)
    x = np.array(x, float); x = nrm(x - z * (x @ z)); return x, np.cross(z, x), z
def segs(r): return 10 if r < .35 else 20 if r < 1.3 else 36 if r < 3.5 else 48
def man(mesh): return manifold3d.Manifold(manifold3d.Mesh(np.asarray(mesh[1], np.float32), np.asarray(mesh[2], np.uint32)))
def unman(M): q = M.to_mesh(); return ("mesh", np.asarray(q.vert_properties, float)[:, :3], np.asarray(q.tri_verts, int))
def lathe(rh, o, d, ang=360., start=None):
    """Closed (r,h) polygon swept about axis d through o, counter-clockwise from `start`."""
    d = nrm(d); u = np.array(start if start is not None else ((0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)), float); u = nrm(u - d * (u @ d)); v = np.cross(d, u)
    P = [(max(float(r), 0), float(h)) for r, h in rh]; area = sum(P[i-1][0]*P[i][1] - P[i][0]*P[i-1][1] for i in range(len(P)))
    if area < 0: P = P[::-1]
    CS = manifold3d.CrossSection([np.array(P, float)]); M = manifold3d.Manifold.revolve(CS, segs(max(p[0] for p in P)), ang)   # about local z, x = radius
    _, V, F = unman(M); W = np.outer(V[:, 0], u) + np.outer(V[:, 1], v) + np.outer(V[:, 2], d) + np.array(o, float); return ("mesh", W, F)
def ext_mesh(e):
    _, prof, o, d, L, x = e; X, Y, Z = basis(d, x)
    if prof[0] == "circ":
        n = segs(prof[1]); ring = lambda r: np.array([(r*math.cos(2*math.pi*i/n), r*math.sin(2*math.pi*i/n)) for i in range(n)]); C = manifold3d.CrossSection([ring(prof[1])])
        if prof[2]: C = C - manifold3d.CrossSection([ring(prof[1] - prof[2])])
    else:
        P = np.array(prof[1], float); ar = np.sum(P[:, 0]*np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1)*P[:, 1]); C = manifold3d.CrossSection([P if ar > 0 else P[::-1]])
    _, V, F = unman(manifold3d.Manifold.extrude(C, float(L))); return ("mesh", V @ np.array([X, Y, Z]) + np.array(o, float), F)
as_mesh = lambda q: q if q[0] == "mesh" else ext_mesh(q)

FACADE = dict(coral="f08a6b", turquoise="4fb7b3", mustard="eeb84a", pink="f0a3b5", lime="b7cc5c", blue="6fa8dc", sand="e3cfa6", satellite="f2a65a")
CASA = ["4fb7b3", "f08a6b", "eeb84a", "b48bd0", "8cc56b"]; COTT = ["f0a3b5", "8fd0c0", "f6cf6b", "9db8ea", "f3a57f", "c3dc84"]
COLOR = dict(inner="f6f1e7", slab="cfcac0", roof="e9e6df", footing="a9a49a", column="fbf8f1", door="7a4f2f", window="9fd3e6", panel="d8dcd9", gate="59666a", run="d9c9a8", cot="3f7fb5", bowl="b8bfc2", furn="c79b6b", steel="c4ccd0",
    air="58b9d8", exhaust="8a6fd0", cw="2f6fd6", hw="d8463c", waste="7a5f36", sprinkler="d8262c", power="3f9130", alarm="e07a00", light="ffe9a0", equip="8fa0a5",
    terrain="8fae62", road="8d8a84", path="dcc79c", play="a5c66b", pond="4aa9c9", fence="8b9694", fpost="5f6b69", solar="1f3558", canopy="d9dfe2", tank="3d8f7a", trunk="8a6a45", palm="4f8f45", leaf="5c9a4b", flower="e35d8f", stone="b9b2a5", trailer="fbf8f1", wheel="2f3436", awning="f08a6b", outside="cfcac0", sign="d65a3a", sand="ecdcb2", sea="3f9fc0")
DOGS = ["b98a5b", "3a322c", "efe6d6", "8c5a34", "d9b382", "6e6a66"]
MATERIAL = dict(ext="Reinforced concrete block, plastered and painted", inner="Reinforced concrete block, epoxy painted", slab="Reinforced concrete, sealed", roof="Reinforced concrete, white elastomeric membrane", footing="Reinforced concrete", column="Reinforced concrete",
    door="Fiberglass, impact rated", window="Aluminum and laminated glass, impact rated", panel="Solid phenolic panel", gate="Stainless steel 316", run="Epoxy-sealed concrete", fence="Marine-grade chain link", fpost="Galvanized steel", solar="Photovoltaic module", canopy="Galvanized steel", tank="Polyethylene",
    air="Aluminum", exhaust="Aluminum", cw="CPVC", hw="CPVC", waste="PVC", sprinkler="CPVC, fire rated", power="Galvanized steel tray", alarm="Conduit", light="Aluminum", equip="Stainless steel 316")
_c = {}
def dress(m, el, rep, tag, color=None):
    c = _c.setdefault(id(m), {}); h = color or COLOR.get(tag, "aaaaaa")
    if h not in c:
        rgb = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]; st = api("style.add_style", m, name="Lucero " + h)
        api("style.add_surface_style", m, style=st, ifc_class="IfcSurfaceStyleShading", attributes={"SurfaceColour": dict(Name=None, Red=rgb[0], Green=rgb[1], Blue=rgb[2]), "Transparency": .45 if tag == "window" else 0.}); c[h] = st
    if rep is not None: api("style.assign_representation_styles", m, shape_representation=rep, styles=[c[h]])
def material(m, el, tag):
    n = MATERIAL.get(tag)
    if not n: return
    c = _c.setdefault(id(m), {}); k = "mat:" + n
    if k not in c: c[k] = api("material.add_material", m, name=n)
    api("material.assign_material", m, products=[el], material=c[k])
class Kit:
    """Adds solids to one storey, in that building's own coordinates."""
    def __init__(s, m, storey, phase): s.m, s.storey, s.phase, s.body, s.made = m, storey, phase, _body_context(m), []
    def pt(s, *c): return s.m.create_entity("IfcCartesianPoint", tuple(round(float(x), 5) for x in c))
    def dr(s, *c): return s.m.create_entity("IfcDirection", tuple(float(x) for x in c))
    def prof(s, pts): return ("poly", [tuple(p) for p in pts])
    def circ(s, r, t=None): return ("circ", r, t)
    def ext(s, prof, o, d, L, x=None): return ("ext", prof, np.array(o, float), nrm(d), float(L), x)
    def box(s, x0, y0, z0, x1, y1, z1): return s.ext(s.prof([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]), (0, 0, z0), (0, 0, 1), z1 - z0, (1, 0, 0))
    def tube(s, a, b, r, t=None): a, b = np.array(a, float), np.array(b, float); return s.ext(s.circ(r, t), a, b - a, np.linalg.norm(b - a))
    def emit(s, q):
        if q[0] == "mesh":
            pl = s.m.create_entity("IfcCartesianPointList3D", (np.round(q[1], 3) + 0.).tolist())
            return s.m.create_entity("IfcTriangulatedFaceSet", Coordinates=pl, Closed=len(q) < 4, CoordIndex=(np.asarray(q[2]) + 1).tolist())
        _, prof, o, d, L, x = q; X, Y, Z = basis(d, x)
        pos = s.m.create_entity("IfcAxis2Placement2D", s.pt(0, 0), s.dr(1, 0))
        if prof[0] == "circ": P = s.m.create_entity("IfcCircleHollowProfileDef", "AREA", None, pos, prof[1], prof[2]) if prof[2] else s.m.create_entity("IfcCircleProfileDef", "AREA", None, pos, prof[1])
        else: v = [s.pt(*p) for p in prof[1]]; P = s.m.create_entity("IfcArbitraryClosedProfileDef", "AREA", None, s.m.create_entity("IfcPolyline", v + [v[0]]))
        return s.m.create_entity("IfcExtrudedAreaSolid", P, s.m.create_entity("IfcAxis2Placement3D", s.pt(*o), s.dr(*Z), s.dr(*X)), s.dr(0, 0, 1), L)
    def add(s, cls, name, solids, tag, color=None, predef=None, desc=None, **props):
        solids = solids if isinstance(solids, list) else [solids]; el = api("root.create_entity", s.m, ifc_class=cls, name=name)
        if predef: el.PredefinedType = predef
        if desc: el.Description = desc
        api("geometry.edit_object_placement", s.m, product=el, matrix=np.eye(4))
        tess = any(q[0] == "mesh" for q in solids)
        if tess: solids = [as_mesh(q) for q in solids]
        rep = s.m.create_entity("IfcShapeRepresentation", s.body, "Body", "Tessellation" if tess else "SweptSolid", [s.emit(q) for q in solids])
        api("geometry.assign_representation", s.m, product=el, representation=rep)
        if cls == "IfcSpace": api("aggregate.assign_object", s.m, products=[el], relating_object=s.storey)
        else: api("spatial.assign_container", s.m, products=[el], relating_structure=s.storey); dress(s.m, el, rep, tag, color); material(s.m, el, tag)
        s.mark(el, tag, **props); return el
    def mark(s, el, tag, **props):
        ps = api("pset.add_pset", s.m, product=el, name="Massing_Lucero"); api("pset.edit_pset", s.m, pset=ps, properties={"Group": tag, "Phase": s.phase, **props}); s.made.append(el)
    def own(s, guid, name, tag, color=None, **props):
        """Name, colour and tag something a Massing recipe made."""
        el = s.m.by_guid(guid); el.Name = name
        dress(s.m, el, next(r for r in el.Representation.Representations if r.RepresentationIdentifier == "Body"), tag, color); material(s.m, el, tag); s.mark(el, tag, **props); return el
    def lift(s, el, dz): c = el.ObjectPlacement.RelativePlacement.Location; c.Coordinates = (c.Coordinates[0], c.Coordinates[1], c.Coordinates[2] + dz)
def ball(c, r, n=10, sz=1.0):
    M = manifold3d.Manifold.sphere(1.0, n).scale((r, r, r*sz) if np.isscalar(r) else r).translate(tuple(map(float, c))); return M
def dog(at, turn=0., size=1., lying=False):
    """A sato: body, chest, head, muzzle, ears, tail and legs in one closed solid. About 0.55 m at the shoulder."""
    S = manifold3d.Manifold; z = .16 if lying else .42; p = [ball((0, 0, z), (.34, .13, .14)), ball((.2, 0, z+.02), (.18, .14, .17)), ball((.43, 0, z+.24), (.13, .1, .11)), ball((.56, 0, z+.2), (.1, .055, .055), 8)]
    p += [S.cylinder(.26, .07, .06, 6).rotate((0, 38, 0)).translate((.27, 0, z+.04))]
    p += [ball((.38, y, z+.34), (.035, .025, .075), 6) for y in (-.07, .07)] + [S.cylinder(.3, .028, .016, 6).rotate((0, -50, 0)).translate((-.3, 0, z+.05))]
    p += [S.cylinder(.14 if lying else .4, .035, .03, 6).translate((x, y, 0)) for x in (-.22, .24) for y in (-.08, .08)]
    M = S.batch_boolean(p, manifold3d.OpType.Add).scale((size,)*3).rotate((0, 0, turn)).translate(tuple(map(float, at))); return unman(M)
def new_project(name):
    m, body, site, b = ifc_scaffold.new_project(name); _c.pop(id(m), None); api("root.remove_product", m, product=b)
    deg = api("unit.add_conversion_based_unit", m, name="degree"); u = m.by_type("IfcUnitAssignment")[0]; u.Units = list(u.Units) + [deg]
    api("geometry.edit_object_placement", m, product=site, matrix=np.eye(4)); return m, site
def settle(m, path, title):
    n = {}
    for e in sorted(m.by_type("IfcRoot"), key=lambda e: e.id()):
        own = ""; r = e
        for _ in range(6):
            up = [x.RelatingStructure for x in getattr(r, "ContainedInStructure", ()) or ()] + [x.RelatingObject for x in getattr(r, "Decomposes", ()) or ()]
            if not up or r.is_a("IfcBuilding"): break
            r = up[0]; own = r.Name or ""
        k = f"{own}|{e.is_a()}|{getattr(e, 'Name', None) or ''}"; n[k] = n.get(k, 0) + 1
        e.GlobalId = ifcopenshell.guid.compress(uuid.uuid5(uuid.UUID("a94c1f0e-52b7-4a36-8d11-6b1d5a7e2027"), f"{k}|{n[k]}").hex)
    for p in m.by_type("IfcParameterizedProfileDef"):
        if p.Position is None: p.Position = m.create_entity("IfcAxis2Placement2D", m.create_entity("IfcCartesianPoint", (0., 0.)), m.create_entity("IfcDirection", (1., 0.)))
    h = m.header if hasattr(m, "header") else m.wrapped_data.header
    h.file_name.name = str(path).split("/")[-1]; h.file_name.time_stamp = "2026-12-29T00:00:00"; h.file_description.description = ("ViewDefinition [ReferenceView_V1.2]", title); m.write(str(path))
