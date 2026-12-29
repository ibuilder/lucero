import json, time
from lucero import campus as C; from lucero.geo import settle
import pathlib; O = pathlib.Path("docs/ifc"); O.mkdir(parents=True, exist_ok=True); out = {}
for n, f, t in (("campus", C.campus, "Lucero campus"), ("satellite", C.satellite, "Lucero satellite shelter"), ("beach-outpost", C.outpost, "Lucero beach outpost")):
    t0 = time.time(); m, K, x = f(); settle(m, O/f"{n}.ifc", t); npv = sum(getattr(k, "npv", 0) for k in K.values()); out[n] = dict(elements=len(m.by_type("IfcElement")), roof_panels=npv, canopy_panels=x.get("canopy_panels", 0), trees=x.get("trees", 0), dogs_shown=len([e for e in m.by_type("IfcBuildingElementProxy") if e.Name == "Dog"])); print(n, out[n], f"{time.time()-t0:.0f}s", (O/f"{n}.ifc").stat().st_size//1024, "kB")
json.dump(out, open("docs/build.json", "w"), indent=1)
