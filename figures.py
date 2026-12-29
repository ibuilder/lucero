"""One place for every derived number. The drawings, the pro forma, the web page and the plan all read from here."""
import math, json
from lucero.program import *
SF = 10.7639; BUILD = json.load(open("docs/build.json"))
A_CAMPUS = sum(area(b) for _, b, *_ in PLACE); A_COV = sum(covered(b) for _, b, *_ in PLACE)
SUITES = {p: sum(suites(b) for _, b, _, _, _, ph in PLACE if ph == p) for p in (1, 2, 3)}; DOGS = {p: sum(dogs(b) for _, b, _, _, _, ph in PLACE if ph == p) for p in (1, 2, 3)}
AREA_P = {p: sum(area(b) for _, b, _, _, _, ph in PLACE if ph == p) for p in (1, 2, 3)}
CAP = sum(DOGS.values()); SAT_CAP = suites("S")*4
ROOF = sum((B[b]["W"]+2)*(B[b]["D"]+4) for _, b, *_ in PLACE); ACRES = SITE[0]*SITE[1]/4046.86; CUERDAS = SITE[0]*SITE[1]/3930.4
RAIN = 1.8; HARVEST = ROOF*RAIN*.75                                     # m of rain a year (assumption), 75% caught
USE = 128*.06 + 40*.10 + 12*.20; NEED = USE*365                         # m3 a day: 60 L a dog, 100 L a worker or visitor, 200 L a resident
TANK = 4*math.pi*2.2**2*3.6*.95
KWP = (BUILD["campus"]["roof_panels"]+BUILD["campus"]["canopy_panels"])*.45; KWH = KWP*1450; LOAD = A_CAMPUS*105; BATT = 600
# ---- infrastructure, from the same networks the model is built from
import numpy as np
from lucero import utilities as U, campus as CP, site as ST
from shapely.geometry import LineString
GR = ST.Ground(SITE, CP.pads(), basins=U.BASINS); NET = U.network(GR); LEN = U.lengths(NET); ROADS, WALKS = CP.road_lines(); LIGHTS = U.lights(ROADS)
def ln(tag, ph=None, sz=None): return sum(v for (t, z, p), v in LEN.items() if t == tag and (ph is None or p == ph) and (sz is None or z == sz))
def count(tag, kind, ph=None):
    N_ = NET[tag]; P = {}
    for a, b, p, *_ in N_["runs"]:
        for q in (a, b): P[q] = min(p, P.get(q, 9))
    return sum(1 for k, v in N_["pts"].items() if v[3] == kind and (ph is None or P[k] == ph))
def road_m2(ph=None, lane=None): return sum(LineString(L).length*w for n, L, w, p in ROADS if (ph is None or p == ph) and (lane is None or ("fire lane" in n) == lane))
def walk_m2(ph=None): return sum(LineString(L).length*w for n, L, w, p in WALKS if ph is None or p == ph)
_X, _Y = np.meshgrid(np.arange(0, 320, 1.), np.arange(0, 300, 1.)); _D = GR.at(_X, _Y)-ST.natural(_X, _Y); CUT, FILL_ = float(-_D[_D < 0].sum()), float(_D[_D > 0].sum())
HARD = ROOF+road_m2()+walk_m2(); STORM100 = HARD*.10*.9; BASIN = U.basin_volume(); FIRE_M3 = math.pi*U.FIRE_TANK[2]**2*U.FIRE_TANK[3]*.95; FIRE_MIN = FIRE_M3*264.172/1000
SEW = USE*.9; SEW_DESIGN = 25.; FIELD_M2 = sum(w*d for *_, w, d in U.FIELDS); FIELD_RATE = SEW_DESIGN*1000/FIELD_M2
def wind(v, kd=.85, kz=.85): return .00256*kz*kd*v*v                    # psf
if __name__ == "__main__":
    for k in "A_CAMPUS A_COV SUITES DOGS AREA_P CAP SAT_CAP ROOF ACRES CUERDAS HARVEST USE NEED TANK KWP KWH LOAD".split(): v = globals()[k]; print(k, {a: round(b) for a, b in v.items()} if isinstance(v, dict) else round(v, 1))
    print("sf", round(A_CAMPUS*SF), "tank days", TANK/USE, "wind q180", wind(180), "uplift", wind(180)*(1.8+.18), "slab psf", .2/.3048*150)
