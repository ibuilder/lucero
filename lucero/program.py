"""The building programme: every room, door and kennel. Metres, local origin at the south-west corner of each footprint."""
def rows(W, D, s, c, south, north, west=(), east=()):
    """Double-loaded plan. s = depth of the south rooms, c = corridor width. west/east = full-depth rooms at the ends."""
    R = []; x = 0
    for n, w, k in west: R.append([n, x, 0, x + w, D, k]); x += w
    xe = W
    for n, w, k in reversed(east): R.append([n, xe - w, 0, xe, D, k]); xe -= w
    for L, y0, y1 in ((south, 0, s), (north, s + c, D)):
        a = x
        for n, w, k in L: R.append([n, a, y0, round(a + w, 3), y1, k]); a = round(a + w, 3)
        assert abs(a - xe) < 1e-6, (L, a, xe)
    if c: R.append(["Corridor", x, s, xe, s + c, "corridor"])
    return R
# kind -> (occupancy group for reference, air changes, cooled?)
B = {}
B["A"] = dict(name="Welcome and adoption center", W=24, D=14, H=3.7, s=.06, roof="shed", color="coral", porch=("S", 3.0), phase=1, front="S",
  rooms=rows(24, 14, 6, 2, [("Lobby and shop", 12, "public"), ("Meet room 1", 4, "meet"), ("Meet room 2", 4, "meet"), ("Meet room 3", 4, "meet")],
             [("Adoption office", 6, "office"), ("Volunteer room", 6, "office"), ("Restroom 1", 2.5, "wc"), ("Restroom 2", 2.5, "wc"), ("Store", 3, "store"), ("Manager", 4, "office")]),
  doors=[(6, 0, 1.8), (0, 7, 1.0), (24, 7, 1.0)])
B["B"] = dict(name="Veterinary hospital and spay-neuter clinic", W=30, D=16, H=3.7, s=.05, roof="shed", color="turquoise", porch=("S", 2.5), phase=1, front="S",
  rooms=rows(30, 16, 7, 2, [("Waiting", 7, "public"), ("Exam 1", 3.5, "clinic"), ("Exam 2", 3.5, "clinic"), ("Treatment and prep", 8, "clinic"), ("Recovery ward", 8, "ward")],
             [("Vet office", 4.5, "office"), ("Pharmacy and lab", 4.5, "clinic"), ("X-ray", 3.5, "clinic"), ("Surgery 1", 5, "surgery"), ("Sterile pack", 2.5, "clinic"), ("Surgery 2", 5, "surgery"), ("Staff restroom", 2, "wc"), ("Plant", 3, "plant")]),
  doors=[(3.5, 0, 1.8), (0, 8, 1.0), (30, 8, 1.8)])
B["C"] = dict(name="Intake and quarantine", W=24, D=12, H=3.7, s=.05, roof="shed", color="mustard", porch=("S", 2.0), phase=1, front="S",
  rooms=rows(24, 12, 5, 2, [("Vehicle intake", 6, "garage"), ("Exam and wash", 5, "clinic"), ("Clean supply", 3, "store"), ("Isolation ward", 10, "ward")],
             [("Office", 3.5, "office"), ("Gowning", 2.5, "store"), ("Quarantine ward", 18, "ward")]),
  doors=[(3, 0, 3.0), (0, 6, 1.0), (24, 6, 1.0)], kennels=[("Isolation ward", "S", 5, 14.5), ("Quarantine ward", "N", 9, 7.5)], runs=True)
B["D"] = dict(name="Casa (dog pavilion)", W=22, D=9.2, H=3.5, s=.12, roof="gable", color="casa", porch=None, phase=1, front="E",
  rooms=[["Food and wash", 0, 0, 4, 5.2, "service"], ["Store", 0, 5.2, 4, 9.2, "store"], ["Dog hall", 4, 0, 22, 9.2, "kennel"]],
  doors=[(4, 3.2, 1.2), (4, 7.4, 1.0), (22, 3.3, 1.8), (0, 2.6, 1.0)], kennels=[("Dog hall", "S", 10, 4), ("Dog hall", "N", 10, 4)], runs=True, spine=4.6)
B["E"] = dict(name="Puppy and mother house", W=16, D=11, H=3.5, s=.06, roof="shed", color="pink", porch=("S", 2.5), phase=2, front="S",
  rooms=rows(16, 11, 4.5, 2, [("Nursery 1", 4, "ward"), ("Nursery 2", 4, "ward"), ("Nursery 3", 4, "ward"), ("Nursery 4", 4, "ward")],
             [("Milk kitchen", 4, "service"), ("Puppy playroom", 8, "ward"), ("Wash and supply", 4, "service")]), doors=[(0, 5.5, 1.0), (16, 5.5, 1.0)])
B["F"] = dict(name="Forever cottage", W=9, D=7, H=3.0, s=.10, roof="shed", color="cottage", porch=("S", 2.5), phase=3, front="S",
  rooms=[["Living room", 0, 0, 6, 7, "ward"], ["Kitchen and wash", 6, 0, 9, 3.4, "service"], ["Quiet room", 6, 3.4, 9, 7, "ward"]], doors=[(3, 0, 1.8), (6, 1.7, .9), (6, 5.2, .9), (3, 7, .9)], spine=3.4, yard=(18, 16))
B["G"] = dict(name="Training hall and storm refuge", W=28, D=16, H=4.6, s=.05, roof="shed", color="lime", porch=("S", 3.0), phase=2, front="S",
  rooms=rows(28, 16, 7, 2, [("Kitchen", 6, "service"), ("Classroom", 6, "office")], [("Storm store", 4, "store"), ("Restroom 1", 2.5, "wc"), ("Restroom 2", 2.5, "wc"), ("Control room", 3, "office")], west=[("Training hall", 16, "assembly")]),
  doors=[(8, 0, 2.4), (8, 16, 1.8), (16, 8, 1.8), (28, 8, 1.0)])
B["H"] = dict(name="Staff and volunteer house", W=22, D=12, H=3.2, s=.06, roof="shed", color="blue", porch=("S", 2.5), phase=3, front="S",
  rooms=rows(22, 12, 5, 1.6, [("Living and kitchen", 10, "service"), ("Bedroom 1", 4, "sleep"), ("Bedroom 2", 4, "sleep"), ("Bedroom 3", 4, "sleep")],
             [("Bedroom 4", 4, "sleep"), ("Bedroom 5", 4, "sleep"), ("Bath 1", 3, "wc"), ("Bath 2", 3, "wc"), ("Laundry", 4, "service"), ("Bedroom 6", 4, "sleep")]), doors=[(5, 0, 1.8), (22, 5.8, 1.0)])
B["I"] = dict(name="Service barn and energy center", W=26, D=12, H=4.2, s=.05, roof="shed", color="sand", porch=None, phase=1, front="S",
  rooms=rows(26, 12, 6, 2, [("Feed store", 7, "store"), ("Laundry", 5, "service"), ("Workshop", 6, "garage"), ("Vehicle bay", 8, "garage")],
             [("Cold room", 4, "store"), ("Fire and water pumps", 5, "plant"), ("Battery room", 5, "plant"), ("Electrical room", 4, "plant"), ("Generator room", 5, "plant"), ("Staff restroom", 3, "wc")]),
  doors=[(3.5, 0, 2.4), (15, 0, 2.4), (22, 0, 3.0), (0, 7, 1.2), (26, 7, 1.2)])
B["S"] = dict(name="Satellite shelter", W=24, D=11, H=3.6, s=.06, roof="shed", color="satellite", porch=("S", 3.0), phase=2, front="S",
  rooms=rows(24, 11, 4.8, 1.8, [("Lobby and adoptions", 6, "public"), ("Meet room", 3.6, "meet"), ("Ward south", 14.4, "kennel")], [("Exam and surgery", 5, "surgery"), ("Restroom", 1.8, "wc"), ("Laundry and feed", 2.8, "service"), ("Ward north", 14.4, "kennel")]),
  doors=[(3, 0, 1.8), (24, 5.7, 1.0), (0, 5.7, 1.0)], kennels=[("Ward south", "S", 8, 9.6), ("Ward north", "N", 8, 9.6)], runs=True)
SUITE = dict(w=1.8, d=2.1, run=3.0, wall=1.8)
COTTAGE_DOGS, NURSERY = 6, 4
COOLED = {"public", "meet", "office", "clinic", "surgery", "ward", "sleep"}
ACH = dict(kennel=10, ward=10, surgery=15, clinic=6, public=4, meet=6, office=3, service=6, wc=10, store=2, garage=4, plant=4, assembly=5, sleep=3, corridor=2)

# ---------- campus: name, building, centre x, y, turn (deg), phase ----------
import math
SITE = (320, 300); HUB = (165, 142)
def ring(a, r): return HUB[0] + r*math.cos(math.radians(a)), HUB[1] + r*math.sin(math.radians(a))
PLACE = [("Welcome center", "A", 165, 72, 0, 1), ("Hospital", "B", 118, 66, 0, 1), ("Intake and quarantine", "C", 58, 66, 0, 1), ("Puppy house", "E", 122, 97, 0, 2),
         ("Training hall and refuge", "G", 212, 70, 0, 2), ("Staff house", "H", 268, 112, 0, 3), ("Service barn", "I", 270, 66, 0, 1)]
for i, a in enumerate((90, 132, 48, 174, 6)): x, y = ring(a, 74); PLACE.append((f"Casa {i+1}", "D", x, y, a - 180, (1, 1, 2, 3, 3)[i]))
for i, a in enumerate((50, 66, 82, 98, 114, 130)): x, y = ring(a, 119); PLACE.append((f"Cottage {i+1}", "F", x, y, a - 90 , 3))
TOES = [ring(a, 72) + (13, 17, a) for a in (27, 69, 111, 153)]           # play yards
SATELLITES = [("Ponce", "south coast", 2), ("Mayagüez", "west coast", 2), ("Arecibo", "north coast", 3), ("Fajardo", "east coast and the ferries", 3)]
# shell area helpers
def area(b): return round(B[b]["W"]*B[b]["D"])
def suites(b): return sum(k[2] for k in B[b].get("kennels", ()))
def dogs(b): return suites(b) + (COTTAGE_DOGS if b == "F" else NURSERY if b == "E" else 0)
def covered(b):
    q = B[b]; p = q["porch"]; a = p[1]*(q["W"] if p[0] in "SN" else q["D"]) if p else 0
    return a + sum(k[2]*SUITE["w"]*SUITE["run"] for k in q.get("kennels", ()) if q.get("runs"))
if __name__ == "__main__":
    t = 0; d = {1: 0, 2: 0, 3: 0}
    for n, b, x, y, r, ph in PLACE: t += area(b); d[ph] += dogs(b); print(f"{n:28s}{area(b):7.0f} m2 covered {covered(b):6.0f} dogs {dogs(b):3d} phase {ph}")
    print("campus", t, "m2", t*10.764, "sf", d, sum(d.values()), "satellite", area("S"), suites("S"))
