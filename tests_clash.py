"""Own collision check on baked meshes: services against other services and against structure."""
import itertools, collections, numpy as np, manifold3d, ifcopenshell, ifcopenshell.geom as G, ifcopenshell.util.element as ue, sys
from lucero.building import MEP as M0
from lucero.utilities import NAME
MEP = tuple(M0) + tuple(NAME)
def SLEEVE(a, b):                                                         # a drain may cross a stem wall in a sleeve, never run along inside it
    return (a[4] ^ b[4]).volume() < .0027                                 # one 100 mm crossing at up to about 45 degrees
def clashes(path):
    m = ifcopenshell.open(path); s = G.settings(); s.set("use-world-coords", True); it = G.iterator(s, m, 4, include=[e for e in m.by_type("IfcElement") if not e.is_a("IfcFeatureElement") and e.Representation]); it.initialize(); P = []
    while True:
        q = it.get(); e = m.by_guid(q.guid); p = ue.get_psets(e).get("Massing_Lucero", {}); g = p.get("Group")
        if g in MEP or g in ("roof", "slab", "column", "footing", "light"):
            V = np.array(q.geometry.verts, np.float32).reshape(-1, 3); M = manifold3d.Mesh(V, np.array(q.geometry.faces, np.uint32).reshape(-1, 3)); M.merge(); P.append((g if g != "light" else "power", e.Name, V.min(0), V.max(0), manifold3d.Manifold(M), ue.get_container(e).Name))
        if not it.next(): break
    lo, hi = np.array([p[2] for p in P]), np.array([p[3] for p in P]); C = collections.Counter(); ex = {}
    for i, a in enumerate(P):
        if a[0] not in MEP: continue
        for j in np.where(np.all(lo < hi[i]-.004, 1) & np.all(hi > lo[i]+.004, 1))[0]:
            b = P[j]
            if b[0] == a[0] or (a[0], b[0]) in (("waste", "slab"), ("exhaust", "roof")) or (a[0] == "waste" and b[1] == "Stem wall" and SLEEVE(a, b)) or (b[0] in MEP and j < i): continue
            v = (a[4] ^ b[4]).volume()
            if v > 2e-5: k = (a[0], a[1], b[0], b[1]); C[k] += 1; ex[k] = np.round((np.maximum(a[2], b[2])+np.minimum(a[3], b[3]))/2, 2).tolist()
    return C, ex
if __name__ == "__main__":
    for f in sys.argv[1:]: C, ex = clashes(f); print(f, sum(C.values())); [print("   ", n, k, ex[k]) for k, n in C.most_common(14)]
