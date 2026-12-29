"""IFC -> one compact file for the 3D page. Parts that share a building, a kind and a colour become one mesh."""
import ifcopenshell, ifcopenshell.geom as G, ifcopenshell.util.element as ue, numpy as np, json, base64, sys, collections, trimesh
from lucero.building import MEP, SYS
from lucero.utilities import NAME
S = 200.; OFF = dict(campus=(160, 150, 30), satellite=(28, 36, 6), **{"beach-outpost": (30, 22, 2)})
def style(e):
    for r in e.Representation.Representations:
        for it in r.Items:
            for s in getattr(it, "StyledByItem", ()) or ():
                for a in s.Styles:
                    for q in (a.Styles if hasattr(a, "Styles") else ()):
                        c = q.SurfaceColour; return "%02x%02x%02x" % tuple(round(v*255) for v in (c.Red, c.Green, c.Blue))
    return "cccccc"
out = {}
for n, off in OFF.items():
    m = ifcopenshell.open(f"docs/ifc/{n}.ifc"); st = G.settings(); st.set("use-world-coords", True); st.set("mesher-linear-deflection", .05); st.set("mesher-angular-deflection", .9)
    els = [e for e in m.by_type("IfcElement") if not e.is_a("IfcOpeningElement") and not e.is_a("IfcFeatureElement") and e.Representation]; it = G.iterator(st, m, 4, include=els); it.initialize(); M = collections.defaultdict(list); info = {}
    while True:
        s = it.get(); e = m.by_guid(s.guid); p = ue.get_psets(e).get("Massing_Lucero", {}); g = p.get("Group", "x"); c = ue.get_container(e); b = c and next((r.RelatingObject.Name for r in c.Decomposes), "")
        if g != "footing": V = np.array(s.geometry.verts).reshape(-1, 3); T = np.array(s.geometry.faces).reshape(-1, 3)
        if g != "footing" and g in NAME: q = trimesh.Trimesh(V, T, process=True, merge_norm=True); V, T = q.vertices + q.vertex_normals*.16, q.faces   # drawn thicker on the page so it reads from afar
        if g != "footing": M[(b, g, style(e), p.get("Phase", 1))].append((V, T)); info[b] = p.get("Phase", 1) if b != "Grounds" else 1
        if not it.next(): break
    E, vb, ib = [], [], []; nv = ni = 0
    for (b, g, col, ph), L in sorted(M.items(), key=str):
        i = 0
        while i < len(L):
            V, F, k = [], [], 0
            while i < len(L) and (k + len(L[i][0]) < 65000 or k == 0): V.append(L[i][0]); F.append(L[i][1] + k); k += len(L[i][0]); i += 1
            V, F = np.concatenate(V), np.concatenate(F); q = np.round((V - off)*S).astype(np.int32); q, inv = np.unique(q, axis=0, return_inverse=True); F = inv.reshape(-1)[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
            assert abs(q).max() < 32767, (n, b, g, abs(q).max(0)); assert len(q) < 65535; vb.append(q.astype(np.int16).tobytes()); ib.append(F.astype(np.uint16).tobytes()); E.append([b, g, col, ph, len(L), nv, len(q), ni, F.size]); nv += len(q); ni += F.size
    out[n] = dict(E=E, V=base64.b64encode(b"".join(vb)).decode(), I=base64.b64encode(b"".join(ib)).decode()); print(n, len(E), "meshes", nv, "verts", ni//3, "triangles")
json.dump(dict(scale=S, mep={k: v[0] for k, v in SYS.items()}, ug=NAME, m=out), open("art/model.json", "w"), separators=(",", ":"))
import os; print(os.path.getsize("art/model.json")//1024, "kB")
