"""One-line diagram, load and feeder schedule, and storm backup for the campus. First-pass sizes only. Runs inside draw.py."""
import math, heapq, collections
import ifcopenshell.util.element as el_
import figures as N
from lucero.program import B, PLACE
# demand per square meter (lights, plugs, cooling and fans), fixed equipment kVA, share kept on in a storm
USE = dict(A=(6, 10, 45, 2, .10), B=(8, 18, 65, 32, .50), C=(6, 10, 55, 6, .50), D=(6, 6, 40, 3, .35), E=(6, 8, 50, 3, .40), F=(6, 12, 45, 3, .0), G=(7, 8, 60, 4, .85), H=(6, 12, 40, 8, .10), I=(6, 12, 15, 38, .60), S=(6, 10, 50, 6, .40))
EQ = dict(A="Kitchenette, shop", B="X-ray, sterilizers, surgery, lab", C="Laundry, wash tubs", D="Wash pump, controls", E="Heat lamps, wash", F="Cooking, water heating", G="AV, water heating", H="Kitchen, water heating", I="Laundry, pumps, workshop, sewage plant", S="Laundry, wash")
load = lambda k: sum(USE[k][:3])*B[k]["W"]*B[k]["D"]/1000 + USE[k][3]
AMP = [("4", 85, .31, .048), ("2", 115, .19, .045), ("1", 130, .15, .046), ("1/0", 150, .12, .044), ("2/0", 175, .10, .043), ("3/0", 200, .077, .042), ("4/0", 230, .062, .041), ("250", 255, .052, .041), ("350", 310, .038, .040), ("500", 380, .027, .039)]   # copper at 75 C; ohms per 1,000 ft
STD = [100, 125, 150, 200, 225, 250, 300, 350, 400, 500, 600, 800, 1000, 1200, 1600]
amps = lambda kva, v: kva*1000/(math.sqrt(3)*v)
def cable(kva, v, m, lim):
    I = amps(kva, v); need = I*1.25
    for sets in (1, 2, 3, 4):
        for n, a, r, x in AMP:
            if sets > 1 and n not in ("3/0", "4/0", "250", "350", "500"): continue
            vd = math.sqrt(3)*I/sets*(r*.85+x*.527)*(m*3.28084/1000)/v
            if a*sets >= need and vd <= lim: return sets, n, vd, I
    raise ValueError((kva, v, m))
size = lambda c: (f"{c[0]} sets of " if c[0] > 1 else "")+("No. "+c[1] if len(c[1]) < 3 or "/" in c[1] else c[1]+" kcmil")
def solve(panels):
    """panels: solar panels on one roof of each building type."""
    Q = N.NET["upower"]; G = collections.defaultdict(list)
    for a, b, *_ in Q["runs"]: d = math.dist(Q["pts"][a][:2], Q["pts"][b][:2]); G[a].append((b, d)); G[b].append((a, d))
    def far(s):
        D = {s: 0}; H = [(0, s)]
        while H:
            d, u = heapq.heappop(H)
            if d > D[u]: continue
            for w, l in G[u]:
                if d+l < D.get(w, 9e9): D[w] = d+l; heapq.heappush(H, (d+l, w))
        return D
    near = lambda p: min(Q["pts"], key=lambda k: math.dist(Q["pts"][k][:2], p)); tr = sorted((k for k, v in Q["pts"].items() if v[3] == "transformer"), key=lambda k: Q["pts"][k][0])
    T = {"T0": near((285, 52.6))}; T.update({f"T{i+1}": k for i, k in enumerate(tr)}); D = {t: far(k) for t, k in T.items()}; rows = []; sv = [(k, v) for k, v in Q["pts"].items() if v[3] == "service"]
    from lucero.program import B as _B
    for n, b, x, y, t, ph in PLACE:
        q = min(sv, key=lambda kv: math.dist(kv[1][:2], (x, y)))[0]; g = min(T, key=lambda t_: D[t_][q]); m = D[g][q]+8; kva = load(b); pv = panels.get(b, 0)*.45/1.2; c = cable(max(kva, pv), 208, m, .03); I = max(amps(kva, 208), amps(pv, 208)); pan = next(s for s in STD if s >= 1.25*I)
        rows.append(dict(name=n, b=b, ph=ph, tr=g, m=m, kva=kva, pv=pv, cab=c, panel=pan, storm=kva*USE[b][4]))
    TR = {}
    for t in T:
        R = [r for r in rows if r["tr"] == t]; d = sum(r["kva"] for r in R)*.85; p = sum(r["pv"] for r in R); k = next(s for s in (75, 112.5, 150, 225, 300, 500) if s >= 1.1*max(d, p)); m = 6 if t == "T0" else D["T0"][T[t]]+6; TR[t] = dict(dem=d, pv=p, kva=k, m=m, cab=cable(max(d, p), 480, m, .02), n=len(R))
    dem = sum(r["kva"] for r in rows)*.75; storm = sum(r["storm"] for r in rows)*.9; avg = storm*.5
    return rows, TR, dict(dem=dem, conn=sum(r["kva"] for r in rows), pv=N.KWP/1.2, storm=storm, avg=avg)
def sheets(Sheet, model, INK, RED, f0):
    pan = {k: sum(el_.get_psets(e)["Massing_Lucero"]["Panels"] for e in model(k).f.by_type("IfcSolarDevice")) for k in B}; rows, TR, Z = solve(pan); made = []; PW = "#e03a2a"; SO = "#d99a00"; GN = "#2f8f5b"; BT = "#2f6fd6"
    # ---- one-line
    s = Sheet("E-001", "Power one-line diagram")
    def box(x, y, w, h, L, c=INK, f="#fff"): s.rect(x-w/2, y, w, h, f, c, .4); [s.t(x, y+h/2+1+(i-(len(L)-1)/2)*4.1, l, 2.7 if i else 3, 700 if i == 0 else 400, "middle") for i, l in enumerate(L)]
    by = 118; X = {"T0": 58, "T1": 158, "T2": 258, "T3": 358}
    box(118, 22, 62, 16, ["Utility pole at the road", "voltage to be confirmed"], PW); s.line(118, 38, 118, 46, .7, PW); box(118, 46, 62, 14, ["Meter and main disconnect"], PW); s.line(118, 60, 118, 68, .7, PW); box(118, 68, 62, 16, ["Main transformer, 500 kVA", "to 480Y/277 V"], PW); s.line(118, 84, 118, 92, .7, PW); box(118, 92, 62, 14, ["Grid disconnect", "opens when the grid fails"], PW); s.line(118, 106, 118, by, .7, PW)
    box(214, 78, 56, 20, ["Solar canopies", f"{N.BUILD['campus']['canopy_panels']*.45:.0f} kW, inverters"], SO, "#fff8e0"); s.line(214, 98, 214, by, .7, SO); box(286, 78, 60, 20, ["Batteries", f"{N.BATT} kWh, 300 kW inverter"], BT, "#eaf1fc"); s.line(286, 98, 286, by, .7, BT); box(360, 78, 60, 20, ["Diesel generator", f"{Z['gen'] if 'gen' in Z else 200} kW"], GN, "#e9f5ee"); s.line(360, 98, 360, by, .7, GN)
    s.rect(28, by, 372, 4.5, INK, INK); s.t(30, by-7, "Main switchboard", 3, 700); s.t(30, by-2.5, "Service barn, 480 V, 1,200 A bus", 2.7)
    for t, x in X.items():
        q = TR[t]; s.line(x, by+4, x, 136, .7, PW); s.t(x+2, 131, f"{size(q['cab'])}, {q['m']:.0f} m", 2.5); box(x, 136, 66, 16, [f"{t}, {q['kva']:g} kVA", "480 to 208Y/120 V"], INK, "#e4efe7"); s.line(x, 152, x, 158, .7, PW); s.line(x-33, 158, x+33, 158, .9)
        for i, r in enumerate([r for r in rows if r["tr"] == t]): s.t(x-33, 163.5+i*5, r["name"], 2.6, 700); s.t(x+33, 163.5+i*5, f"{r['panel']} A panel" + (", solar" if r["pv"] else ""), 2.6, 400, "end")
    s.text(28, 210, ["Roof solar feeds back through each building's own panel, so cables and transformers are sized for the larger of the load or the solar.", "When the grid fails, the grid disconnect opens and the batteries hold voltage. Solar rejoins, and the generator starts when the batteries run low.", "The fire pump is assumed to be diesel, so it does not depend on any of this. Cable is copper. All sizes are first-pass, for pricing."], 2.8, 5); made.append(s)
    # ---- schedule
    s = Sheet("E-002", "Load and feeder schedule"); T_ = []
    for r in rows: T_.append((r["name"], r["tr"], f"{r['kva']:.0f}", f"{r['pv']:.0f}" if r["pv"] else "-", f"{r['m']:.0f}", size(r["cab"]), f"{r['cab'][2]*100:.1f}%", f"{r['panel']} A", EQ[r["b"]]))
    y = s.table(20, 26, ["Building", "Fed from", "Load kVA", "Solar kW", "Run m", "Copper cable", "Voltage drop", "Panel", "Equipment allowed for"], T_, [62, 24, 26, 26, 22, 40, 34, 26, 100], 2.7, 5.6, (2, 3, 4, 6, 7))
    s.table(20, y+8, ["Transformer", "Load kVA", "Solar kW", "Size kVA", "480 V run m", "480 V cable", "Voltage drop"], [(t, f"{q['dem']:.0f}", f"{q['pv']:.0f}", f"{q['kva']:g}", f"{q['m']:.0f}", size(q["cab"]), f"{q['cab'][2]*100:.1f}%") for t, q in TR.items()], [40, 26, 26, 26, 34, 44, 34], 2.7, 5.6, (1, 2, 3, 4, 6))
    s.text(270, y+8, ["How the loads were estimated", "", "Lights, plugs, cooling and fans per square meter by use,", "plus an equipment allowance for each building.", f"All buildings together: {Z['conn']:.0f} kVA. Not all at once: {Z['dem']:.0f} kVA.", f"All solar together: {Z['pv']:.0f} kW. The main transformer is 500 kVA.", "", "Limits used: 3% drop at 208 V, 2% at 480 V, and cable", "carrying 125% of the current. No equipment is chosen yet."], 2.7, 4.8); made.append(s)
    # ---- backup
    s = Sheet("E-003", "Storm backup power"); day = Z["avg"]*24; sun = N.KWH/365; k_ = .27
    S_ = [(r["name"], f"{r['kva']:.0f}", f"{USE[r['b']][4]*100:.0f}%", f"{r['storm']:.0f}") for r in rows if r["storm"] > .5]; agg = collections.OrderedDict()
    for n, a, p, w in S_: g = "Casas, five" if n.startswith("Casa") else n; q = agg.setdefault(g, [0, p, 0]); q[0] += float(a); q[2] += float(w)
    y = s.table(20, 26, ["Kept on in a storm", "Normal kVA", "Share kept", "Storm kVA"], [(n, f"{q[0]:.0f}", q[1], f"{q[2]:.0f}") for n, q in agg.items()]+[("Total, not all at once", "", "", f"{Z['storm']:.0f}")], [80, 34, 32, 32], 2.9, 6, (1, 2, 3))
    s.t(20, y+10, "How long it lasts with the grid down", 3.6, 700); fuel = 7500
    s.table(20, y+18, ["", ""], [("Average storm load", f"{Z['avg']:.0f} kW"), ("Energy a day", f"{f0(day)} kWh"), ("Batteries alone, 80% usable", f"{N.BATT*.8/Z['avg']:.0f} hours"), ("Solar on an average day", f"{f0(sun)} kWh"), ("Solar on a dark day, 20%", f"{f0(sun*.2)} kWh"), ("Generator fuel a day, no solar", f"{f0(day*k_)} L"), ("Fuel tank assumed", f"{f0(fuel)} L ({f0(fuel*.264172)} gal)"), ("Days on fuel alone", f"{fuel/(day*k_):.0f}"), ("Days with dark-day solar", "No limit" if sun*.2 >= day else f"{fuel/((day-sun*.2)*k_):.0f}")], [100, 78], 2.9, 6, (1,))
    s.t(230, 26, "Order of events", 3.6, 700); s.text(230, 34, ["Two days before: fill the fuel and water tanks, run the generator for an hour.", "Day before: charge the batteries full. Shut down cottages, shop and staff house.", "Grid fails: batteries carry the storm loads without a gap at critical panels.", "Batteries at 30%: the generator starts, carries the load and recharges them.", "After the storm: inspect the panels before reconnecting solar.", "", "On critical panels: surgery, vaccine fridges, quarantine fans, refuge lights and air,", "water pumps, sewage plant, fire alarm, phones and internet."], 2.9, 5.4)
    s.t(230, 92, "Generator size", 3.6, 700); s.text(230, 100, [f"Storm load at its highest is {Z['storm']:.0f} kVA. A 200 kW set carries it with", "room to recharge the batteries and start motors."], 2.9, 5.4)
    s.t(230, 122, "Still to do", 3.6, 700); s.text(230, 130, ["Outlet and switch layouts, and circuit-by-circuit panel schedules", "Short-circuit, breaker coordination and arc-flash studies", "Grounding and lightning protection", "Battery room fire separation and ventilation", "Motor starting, and the real pump and cooling equipment", "The utility's rules on how much solar may be sent back", "Design and stamp by an electrical engineer licensed in Puerto Rico"], 2.9, 5.4); made.append(s)
    return made, rows, TR, Z
