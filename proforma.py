"""Builds the pro forma as a live workbook. Areas and capacities come from the model through program.py; everything else is an input on the Inputs sheet."""
import figures as N
from lucero.program import *
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName
GTX = 53; wb = Workbook(); HEAD = PatternFill("solid", fgColor="D9ECE8"); INP = Font(name="Arial", size=10, color="1F4FBF"); BOLD = Font(name="Arial", size=10, bold=True); BASE = Font(name="Arial", size=10); TOP = Border(top=Side(style="thin"))
USD, NUM, PCT = '$#,##0;($#,##0);"-"', '#,##0;(#,##0);"-"', '0.0%'
YRS = list(range(2027, 2037)); Y0 = 4; YC = [L(Y0+i) for i in range(10)]
def sheet(n, widths, first=False):
    w = wb.active if first else wb.create_sheet(); w.title = n
    for i, x in enumerate(widths): w.column_dimensions[L(i+1)].width = x
    w.sheet_view.showGridLines = False; return w
def put(w, a, v, fmt=None, font=BASE, fill=None, al=None):
    c = w[a]; c.value = v; c.font = font
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if al: c.alignment = Alignment(horizontal=al, wrap_text=True, vertical="top")
def title(w, t, s): put(w, "A1", t, font=Font(name="Arial", size=14, bold=True)); put(w, "A2", s, font=Font(name="Arial", size=10, italic=True, color="5D7076"))
def head(w, r, vals, al="right"):
    for i, v in enumerate(vals): put(w, f"{L(i+1)}{r}", v, font=BOLD, fill=HEAD); w[f"{L(i+1)}{r}"].alignment = Alignment(horizontal="left" if i == 0 else al, wrap_text=True, vertical="top")
S = sheet("Summary", [46, 16, 16, 16, 16, 60], True)
# ---------------- inputs
I = sheet("Inputs", [52, 15, 15, 15, 15, 70]); title(I, "Inputs", "Blue figures are typed assumptions. Change them and every sheet follows. 2026 dollars unless noted."); REF = {}; r = 4
def inp(key, label, v, fmt, note=""):
    global r; put(I, f"A{r}", label); put(I, f"B{r}", v, fmt, INP); put(I, f"F{r}", note, font=Font(name="Arial", size=10, color="5D7076"), al="left"); REF[key] = f"Inputs!$B${r}"; r += 1
def sec(t, cols=()):
    global r; r += 1; head(I, r, [t, *cols, *[""]*(4-len(cols)), "Basis"][:6]); I[f"F{r}"].alignment = Alignment(horizontal="left"); r += 1
sec("Building cost, per square foot", ("2026 cost",))
for k, l, v, n in (("c_A", "Welcome and adoption center", 400, "Estimate"), ("c_B", "Veterinary hospital", 600, "Estimate. A Waco, Texas clinic filed in 2025 works out near $775"), ("c_C", "Intake and quarantine", 450, "Estimate"), ("c_D", "Casa, dog pavilion", 400, "Estimate"), ("c_E", "Puppy house", 400, "Estimate"), ("c_F", "Forever cottage", 300, "Estimate"), ("c_G", "Training hall and refuge", 400, "Estimate, before any certified-shelter upgrade"), ("c_H", "Staff house", 300, "Estimate"), ("c_I", "Service barn", 250, "Estimate"), ("c_S", "Satellite shelter", 425, "Estimate"), ("c_cov", "Covered porches and runs", 90, "Estimate")): inp(k, l, v, USD, n)
sec("Site and systems", ("2026 cost",))
for k, l, v, n in (("land", "Campus land, whole parcel", 750000, "25 cuerdas at $30,000. Yabucoa asking prices run from under $10,000 to about $44,000 a cuerda, flat land highest"), ("site1", "Roads and utilities, phase 1", "='Site work'!G53", "Worked out on the Site work tab"), ("site2", "Roads and utilities, phase 2", "='Site work'!H53", "Worked out on the Site work tab"), ("site3", "Roads and utilities, phase 3", "='Site work'!I53", "Worked out on the Site work tab"), ("solar", "Solar, per watt", 2.75, "Estimate, installed"), ("batt", "Battery storage, per kWh", 550, "Estimate, installed"), ("gen", "Generator, house pumps, rain tanks, water treatment", 420000, "Estimate"), ("eqh", "Hospital equipment", 480000, "Two surgeries, X-ray, lab"), ("eqk", "Kennel equipment, per suite", 2800, "Gates, dividers, doors"), ("ffe", "Furniture, IT, vehicles, phase 1", 380000, "Two vans, tow truck"), ("satsite", "Satellite site, equipment and van, each", 330000, "Land assumed leased from the town at a token rent"), ("outp", "Beach outpost trailer and gear", 95000, "Estimate")): inp(k, l, v, '$#,##0.00' if k == "solar" else USD, n)
ft_ = 3.28084; U_ = {}
Q3 = lambda f: [f(p) for p in (1, 2, 3)]; one = lambda n: [n, 0, 0]
IT = [("u_clr", "Clearing and erosion control, per acre", 14000, "acre", [N.ACRES*.55, N.ACRES*.2, N.ACRES*.15], "Earthwork"),
 ("u_earth", "Cut, move, compact, per cubic yard", 22, "cu yd", [N.CUT*1.308*.65, N.CUT*1.308*.2, N.CUT*1.308*.15], "Earthwork"),
 ("u_asph", "Asphalt road on stone base, per sq yd", 78, "sq yd", Q3(lambda p: N.road_m2(p, False)*1.19599), "Roads and walks"),
 ("u_lane", "Reinforced grass fire lane, per sq yd", 92, "sq yd", Q3(lambda p: N.road_m2(p, True)*1.19599), "Roads and walks"),
 ("u_walk", "Concrete walk, per sq ft", 13, "sq ft", Q3(lambda p: (N.walk_m2(p) - (sum(w*N.LineString(L_).length for n_, L_, w, q in N.WALKS if n_ in ("Outer trail", "Trail link")) if p == 3 else 0))*N.SF), "Roads and walks"),
 ("u_trail", "Stone-dust trail, per sq ft", 5, "sq ft", [0, 0, sum(w*N.LineString(L_).length for n_, L_, w, q in N.WALKS if n_ in ("Outer trail", "Trail link"))*N.SF], "Roads and walks"),
 ("u_w6", "Water main, 6 in, per ft", 95, "ft", Q3(lambda p: N.ln("uwater", p, .15)*ft_), "Water and fire"), ("u_w4", "Building water line, 4 in, per ft", 68, "ft", Q3(lambda p: N.ln("uwater", p, .1)*ft_), "Water and fire"),
 ("u_hyd", "Fire hydrant with valve, each", 7500, "each", Q3(lambda p: N.count("uwater", "hydrant", p)), "Water and fire"), ("u_val", "Building valve, each", 1600, "each", Q3(lambda p: N.count("uwater", "service", p)), "Water and fire"),
 ("u_meter", "Road connection, meter, backflow preventer", 48000, "each", one(1), "Water and fire"), ("u_fire", "Fire tank and pump", 185000, "each", one(1), "Water and fire"),
 ("u_rain", "Rain harvest line, per ft", 62, "ft", Q3(lambda p: N.ln("urain", p)*ft_), "Water and fire"),
 ("u_s8", "Sewer main, 8 in, 7 to 14 ft deep, per ft", 145, "ft", Q3(lambda p: N.ln("usewer", p, .2)*ft_), "Sewer"), ("u_s4", "Sewer lateral, 4 in, per ft", 75, "ft", Q3(lambda p: N.ln("usewer", p, .1)*ft_), "Sewer"),
 ("u_mh", "Manhole, each", 6800, "each", Q3(lambda p: N.count("usewer", "manhole", p)), "Sewer"), ("u_plant", "Packaged treatment plant, 6,600 gal a day", 340000, "each", one(1), "Sewer"), ("u_drip", "Drip field, per sq ft", 9, "sq ft", one(N.FIELD_M2*N.SF), "Sewer"),
 ("u_st", "Storm drain, 18 in, per ft", 120, "ft", Q3(lambda p: N.ln("ustorm", p)*ft_), "Storm water"), ("u_in", "Storm inlet, each", 5200, "each", Q3(lambda p: N.count("ustorm", "inlet", p)), "Storm water"), ("u_bas", "Basin, shaped and planted, each", 38000, "each", one(2), "Storm water"),
 ("u_pw", "Main duct bank with cable, per ft", 210, "ft", Q3(lambda p: N.ln("upower", p, .1)*ft_), "Power, data and lights"), ("u_pf", "Building feeder, per ft", 105, "ft", Q3(lambda p: N.ln("upower", p, .08)*ft_), "Power, data and lights"),
 ("u_tr", "Pad transformer, each", 32000, "each", Q3(lambda p: N.count("upower", "transformer", p)), "Power, data and lights"), ("u_mt", "Main transformer and utility connection", 165000, "each", one(1), "Power, data and lights"), ("u_da", "Data conduit and fiber, per ft", 26, "ft", Q3(lambda p: N.ln("udata", p)*ft_), "Power, data and lights"), ("u_li", "Road light, each", 5200, "each", Q3(lambda p: sum(l[2] == p for l in N.LIGHTS)), "Power, data and lights")]
sec("Soft costs and growth", ("Rate",))
for k, l, v, n in (("design", "Architects and engineers", .09, "Of construction"), ("permit", "Permits, legal, studies, survey", .045, "Of construction"), ("brisk", "Builder's risk and bonds", .025, "Of construction"), ("cont", "Contingency", .15, "Of construction, soft cost and equipment"), ("esc", "Construction escalation a year", .04, "From 2026"), ("infl", "Operating inflation a year", .03, "From 2026"), ("res", "Months of running costs raised with each phase", 6, "Operating reserve")): inp(k, l, v, NUM if k == "res" else PCT, n)
sec("Program by stage", ("Pilot", "Phase 1", "Phase 2", "Phase 3")); ST = {}
def stage(key, label, vals, fmt=NUM, note="", inpf=True):
    global r; put(I, f"A{r}", label)
    for c, v in zip("BCDE", vals): put(I, f"{c}{r}", v, fmt, INP if inpf else BASE)
    put(I, f"F{r}", note, font=Font(name="Arial", size=10, color="5D7076"), al="left"); ST[key] = f"Inputs!$B${r}:$E${r}"; ST[key+"_r"] = r; r += 1
casas = [0, 40, 60, 100]
stage("casa", "Casa suites", casas, note="From the model: 20 a casa", inpf=False); stage("quar", "Quarantine, isolation and nursery places", [0, 14, 18, 18], note="From the model", inpf=False); stage("cott", "Forever cottage dogs", [0, 0, 0, 36], note="From the model: six homes of six", inpf=False); stage("sat", "Satellites open", [0, 0, 2, 4], note="Ponce, Mayagüez, then Arecibo, Fajardo"); stage("satsu", "Suites in each satellite", [16]*4, note="From the model", inpf=False)
stage("occ", "Average occupancy", [.85]*4, PCT, "15% kept free so dogs are never crowded"); stage("los", "Average stay in a casa, days", [45]*4); stage("slos", "Average stay in a satellite, days", [21]*4); stage("surg", "Spay and neuter surgeries a year", [800, 3600, 5500, 7500], note="Phase 1 is about 20 a day, 180 days"); stage("vis", "Low-cost clinic visits a year", [0, 2400, 3600, 4500])
sec("Prices and grants earned", ("Each",))
for k, l, v, n in (("fee", "Adoption fee", 150, ""), ("ploc", "Share adopted in Puerto Rico", .35, "The rest go to mainland partners"), ("xfer", "Mainland partner contribution per dog", 200, "Estimate"), ("sfee", "Average paid per surgery, owners and towns", 55, "Many are free; towns and grants pay for some"), ("vfee", "Clinic visit", 35, ""), ("muni", "Town contract, per satellite a year", 60000, "None signed"), ("muni1", "Yabucoa area contract a year, from phase 1", 40000, "None signed"), ("shop", "Shop, classes, hall rental, visits, phase 1", 60000, "Doubles by phase 3")): inp(k, l, v, PCT if k == "ploc" else USD, n)
sec("Running costs", ("Each",))
for k, l, v, n in (("food", "Food, bedding, cleaning, per dog a day", 3.25, ""), ("med", "Vet supplies and tests, per dog taken in", 325, "Heartworm and tick disease are common"), ("fly", "Transport, per dog sent to the mainland", 330, "The Sato Project spent $534,049 on transport in 2022"), ("scon", "Supplies per surgery", 42, ""), ("util", "Net utilities, per square foot a year", 1.4, "After solar"), ("ins", "Property insurance, share of building cost", .015, "Windstorm cover in Puerto Rico is costly; get quotes"), ("maint", "Repairs, share of building cost", .01, ""), ("burden", "Payroll taxes and benefits", .18, "Includes Christmas bonus and health contribution"), ("admin", "Fundraising, audit, IT, legal, share of payroll", .12, ""), ("veh", "Vehicles and fuel, per van a year", 14000, "")): inp(k, l, v, PCT if v < 1 else '$#,##0.00', n)
sec("Staff, full-time equivalents", ("Pilot", "Phase 1", "Phase 2", "Phase 3")); J0 = r
JOBS = [("Executive director", 78000, [.5, 1, 1, 1]), ("Veterinarians", 105000, [.3, 2, 3, 4]), ("Vet technicians", 34000, [1, 4, 7, 10]), ("Dog carers", 26500, [0, 8, 20, 34]), ("Behavior and training", 38000, [0, 1, 2, 3]), ("Adoption, foster and volunteers", 34000, [.5, 2, 3, 4]), ("Satellite managers", 44000, [0, 0, 2, 4]), ("Rescue and transport drivers", 31000, [1, 2, 3, 4]), ("Facilities and grounds", 36000, [0, 2, 3, 4]), ("Fundraising and communications", 55000, [.5, 1, 2, 2]), ("Finance and administration", 42000, [.2, 1, 1.5, 2])]
JR = []
for j, w_, f in JOBS: stage("j_"+j, j, f, '0.0', f"${w_:,} a year"); JR.append((ST["j_"+j+"_r"], w_))
wr = r+1; head(I, wr, ["Pay a year", "Pay", "", "", "", "Basis"]); PR = {}
for i, (j, w_, f) in enumerate(JOBS): rr = wr+1+i; put(I, f"A{rr}", j); put(I, f"B{rr}", w_, USD, INP); PR[JR[i][0]] = rr
put(I, f"F{wr+1}", "Estimates for eastern Puerto Rico. The minimum wage is $10.50 an hour, or $21,840 a year", font=Font(name="Arial", size=10, color="5D7076"), al="left"); I.freeze_panes = "B4"
# ---------------- site work takeoff
G = sheet("Site work", [48, 10, 12, 12, 12, 12, 15, 15, 15, 15]); title(G, "Roads and utilities", "Quantities are measured from the 3D model. Blue unit prices are 2026 allowances with no quotes behind them yet."); head(G, 4, ["Item", "Unit", "Unit price", "Phase 1 qty", "Phase 2 qty", "Phase 3 qty", "Phase 1", "Phase 2", "Phase 3", "Total"]); gr = 5; grp = None; SUBS = []; g0 = 5
def sub():
    global gr
    put(G, f"A{gr}", f"{grp}, total", font=BOLD); [put(G, f"{c}{gr}", f"=SUM({c}{g0}:{c}{gr-1})", USD, BOLD) for c in "GHIJ"]; [setattr(G[f"{c}{gr}"], "border", TOP) for c in "ABCDEFGHIJ"]; SUBS.append(gr); gr += 2
for k_, l_, v_, u_, q_, g_ in IT:
    if g_ != grp:
        if grp: sub()
        grp = g_; put(G, f"A{gr}", g_, font=BOLD); gr += 1; g0 = gr
    put(G, f"A{gr}", l_.split(", per ")[0].split(", each")[0]); put(G, f"B{gr}", u_, al="right"); put(G, f"C{gr}", v_, USD, INP)
    for c, d, qv in zip("DEF", "GHI", q_): put(G, f"{c}{gr}", round(qv, 1) if u_ == "acre" else round(qv), '#,##0.0;-#,##0.0;"-"' if u_ == "acre" else NUM); put(G, f"{d}{gr}", f"={c}{gr}*$C{gr}", USD)
    put(G, f"J{gr}", f"=SUM(G{gr}:I{gr})", USD); gr += 1
sub(); dr = gr
put(G, f"A{gr}", "Direct cost", font=BOLD); [put(G, f"{c}{gr}", "="+"+".join(f"{c}{q}" for q in SUBS), USD, BOLD) for c in "GHIJ"]; gr += 1
put(G, f"A{gr}", "Small items not listed"); put(G, f"C{gr}", .08, PCT, INP); [put(G, f"{c}{gr}", f"={c}{dr}*$C{gr}", USD) for c in "GHIJ"]; gr += 1
put(G, f"A{gr}", "Contractor general conditions and profit"); put(G, f"C{gr}", .18, PCT, INP); [put(G, f"{c}{gr}", f"=({c}{dr}+{c}{dr+1})*$C{gr}", USD) for c in "GHIJ"]; gr += 1
put(G, f"A{gr}", "Site work and utilities", font=BOLD); [put(G, f"{c}{gr}", f"=SUM({c}{dr}:{c}{gr-1})", USD, BOLD) for c in "GHIJ"]; [setattr(G[f"{c}{gr}"], "border", TOP) for c in "ABCDEFGHIJ"]; GT = gr; assert GT == GTX, GT
put(G, f"A{gr+2}", "If a public sewer reaches the road, the treatment plant and drip fields drop out. Rock, slides or a long run to the nearest water main would add cost.", font=Font(name="Arial", size=10, italic=True)); G.freeze_panes = "B5"
# ---------------- capital
C = sheet("Capital", [40, 9, 12, 14, 15, 15, 15, 15, 15]); title(C, "Capital cost", "Square feet come from the 3D model. 2026 dollars until the escalation line."); head(C, 4, ["Building", "Count", "Sq ft each", "$ per sq ft", "Pilot", "Phase 1", "Phase 2", "Phase 3", "Total"]); r = 5; CNT = {k: {1: 0, 2: 0, 3: 0} for k in "ABCDEFGHI"}
for n, b, x, y, t, ph in PLACE: CNT[b][ph] += 1
CNT["S"] = {1: 0, 2: 2, 3: 2}; F0 = r
for k in "ABCDEFGHIS":
    q = CNT[k]; put(C, f"A{r}", B[k]["name"][0].upper()+B[k]["name"][1:]); put(C, f"B{r}", sum(q.values()), NUM); put(C, f"C{r}", round(area(k)*N.SF), NUM); put(C, f"D{r}", f"={REF['c_'+k]}", USD); put(C, f"E{r}", 0, USD)
    for c, p in zip("FGH", (1, 2, 3)): put(C, f"{c}{r}", f"={q[p]}*$C{r}*$D{r}", USD)
    put(C, f"I{r}", f"=SUM(E{r}:H{r})", USD); r += 1
def crow(label, vals, bold=False, fmt=USD):
    global r; put(C, f"A{r}", label, font=BOLD if bold else BASE)
    for c, v in zip("EFGH", vals): put(C, f"{c}{r}", v, fmt, BOLD if bold else BASE)
    put(C, f"I{r}", f"=SUM(E{r}:H{r})", fmt, BOLD if bold else BASE)
    if bold: [setattr(C[f"{c}{r}"], "border", TOP) for c in "ABCDEFGHI"]
    r += 1; return r-1
cov = {p: sum(covered(b) for _, b, *_, ph in PLACE if ph == p)*N.SF for p in (1, 2, 3)}; cov[2] += 2*covered("S")*N.SF; cov[3] += 2*covered("S")*N.SF
crow("Covered porches and outdoor runs", [0]+[f"={round(cov[p])}*{REF['c_cov']}" for p in (1, 2, 3)]); crow("Site work and utilities", [0, f"={REF['site1']}", f"={REF['site2']}", f"={REF['site3']}"])
kwp = {p: 0 for p in (1, 2, 3)}; import ifcopenshell, ifcopenshell.util.element as ue
f = ifcopenshell.open("docs/ifc/campus.ifc")
for e in f.by_type("IfcSolarDevice"): q = ue.get_psets(e)["Massing_Lucero"]; kwp[q["Phase"]] += q["kWp"]
sk = ifcopenshell.open("docs/ifc/satellite.ifc"); skw = sum(ue.get_psets(e)["Massing_Lucero"]["kWp"] for e in sk.by_type("IfcSolarDevice")); print("kWp", kwp, "satellite", skw)
crow("Solar panels", [0, f"={kwp[1]:.0f}*1000*{REF['solar']}", f"={kwp[2]+2*skw:.0f}*1000*{REF['solar']}", f"={kwp[3]+2*skw:.0f}*1000*{REF['solar']}"]); crow("Batteries", [0, f"=300*{REF['batt']}", f"=(150+2*60)*{REF['batt']}", f"=(150+2*60)*{REF['batt']}"]); crow("Generator, pumps, tanks, treatment", [0, f"={REF['gen']}", 0, 0]); F1 = r-1
con = crow("Construction", [f"=SUM({c}{F0}:{c}{F1})" for c in "EFGH"], True)
eq = crow("Equipment, vehicles, satellite sites", [f"={REF['outp']}", f"={REF['eqh']}+{REF['ffe']}+{N.SUITES[1]}*{REF['eqk']}", f"={N.SUITES[2]+32}*{REF['eqk']}+2*{REF['satsite']}+60000", f"={N.SUITES[3]+32}*{REF['eqk']}+2*{REF['satsite']}+90000"])
so = crow("Design, permits, builder's risk", [15000]+[f"={c}{con}*({REF['design']}+{REF['permit']}+{REF['brisk']})" for c in "FGH"]); ct = crow("Contingency", [f"=({c}{con}+{c}{eq}+{c}{so})*{REF['cont']}" for c in "EFGH"]); ld = crow("Land", [0, f"={REF['land']}", 0, 0]); tb = crow("Total in 2026 dollars", [f"=SUM({c}{con}:{c}{ld})" for c in "EFGH"], True)
my = crow("Midpoint of spending", [2027, 2028.7, 2031, 2033], fmt='0.0'); C[f"I{my}"].value = None
es = crow("Escalation", [f"=({c}{tb}-{c}{ld})*((1+{REF['esc']})^({c}{my}-2026)-1)" for c in "EFGH"]); tc = crow("Total to build", [f"={c}{tb}+{c}{es}" for c in "EFGH"], True)
rs = crow("Operating reserve raised with the phase", [0]+[f"={REF['res']}/12*{q}" for q in ("Operations!G31", "(Operations!I31-Operations!H31)", "(Operations!K31-Operations!J31)")]); tr = crow("Total to raise", [f"={c}{tc}+{c}{rs}" for c in "EFGH"], True); C.freeze_panes = "B5"
# ---------------- operations
O = sheet("Operations", [44, 3, 3]+[13.5]*10); title(O, "Ten-year operations", "Future dollars. Pilot 2028, campus opens 2030, phase 2 opens 2032, phase 3 opens 2034."); head(O, 4, ["", "", ""]+YRS)
for c, y in zip(YC, YRS): O[f"{c}4"].number_format = "0"
def orow(rw, label, fn, fmt=NUM, bold=False):
    put(O, f"A{rw}", label, font=BOLD if bold else BASE)
    for i, c in enumerate(YC): put(O, f"{c}{rw}", fn(c, i), fmt, BOLD if bold else BASE)
    if bold: [setattr(O[f"{L(k)}{rw}"], "border", TOP) for k in range(1, 14)]
STG = [0, 1, 1, 2, 2, 3, 3, 4, 4, 4]; ix = lambda k, c: f"IF({c}$5=0,0,INDEX({ST[k]},MAX(1,{c}$5)))"; ui = lambda c: f"(1+{REF['infl']})^({c}$4-2026)"
orow(5, "Stage (1 pilot, 2 to 4 are phases 1 to 3)", lambda c, i: STG[i], '0'); [setattr(O[f"{c}5"], "font", INP) for c in YC]
orow(6, "First-year ramp", lambda c, i: [0, .7, 1, .7, 1, .85, 1, .85, 1, 1][i], '0%'); [setattr(O[f"{c}6"], "font", INP) for c in YC]
orow(7, "Average dogs in care", lambda c, i: f"=({ix('casa', c)}+{ix('quar', c)}+{ix('sat', c)}*{ix('satsu', c)})*{ix('occ', c)}*{c}6+{ix('cott', c)}*{c}6")
orow(8, "Dogs rehomed through the campus", lambda c, i: f"={ix('casa', c)}*{ix('occ', c)}*{c}6*365/IF({c}$5=0,1,{ix('los', c)})")
orow(9, "Dogs rehomed through satellites", lambda c, i: f"={ix('sat', c)}*{ix('satsu', c)}*{ix('occ', c)}*{c}6*365/IF({c}$5=0,1,{ix('slos', c)})")
orow(10, "Dogs rehomed", lambda c, i: f"={c}8+{c}9", NUM, True); orow(11, "Spay and neuter surgeries", lambda c, i: f"={ix('surg', c)}*{c}6", NUM, True)
orow(13, "Adoption fees", lambda c, i: f"={c}10*{REF['ploc']}*{REF['fee']}*{ui(c)}", USD); orow(14, "Mainland partners", lambda c, i: f"={c}10*(1-{REF['ploc']})*{REF['xfer']}*{ui(c)}", USD); orow(15, "Surgeries", lambda c, i: f"={c}11*{REF['sfee']}*{ui(c)}", USD); orow(16, "Clinic visits", lambda c, i: f"={ix('vis', c)}*{c}6*{REF['vfee']}*{ui(c)}", USD)
orow(17, "Town contracts", lambda c, i: f"=({ix('sat', c)}*{REF['muni']}+IF({c}$5>=2,{REF['muni1']},0))*{ui(c)}", USD); orow(18, "Shop, classes, rentals", lambda c, i: f"=IF({c}$5<2,0,{REF['shop']}*{c}$5/2)*{c}6*{ui(c)}", USD); orow(19, "Earned income", lambda c, i: f"=SUM({c}13:{c}18)", USD, True)
pay = "+".join(f"INDEX(Inputs!$B${a}:$E${a},MAX(1,{{c}}$5))*Inputs!$B${b}" for a, b in PR.items())
orow(21, "Pay", lambda c, i: f"=IF({c}$5=0,0,({pay.format(c=c)}))*{ui(c)}", USD); orow(22, "Payroll taxes and benefits", lambda c, i: f"={c}21*{REF['burden']}", USD); orow(23, "Food, bedding, cleaning", lambda c, i: f"={c}7*365*{REF['food']}*{ui(c)}", USD); orow(24, "Medical for sheltered dogs", lambda c, i: f"={c}10*{REF['med']}*{ui(c)}", USD); orow(25, "Transport to the mainland", lambda c, i: f"={c}10*(1-{REF['ploc']})*{REF['fly']}*{ui(c)}", USD); orow(26, "Surgery supplies", lambda c, i: f"={c}11*{REF['scon']}*{ui(c)}", USD)
sfst = [0, 0, round(N.AREA_P[1]*N.SF), round((N.AREA_P[1]+N.AREA_P[2]+2*area("S"))*N.SF), round((N.A_CAMPUS+4*area("S"))*N.SF)]
bl = lambda c: f"(IF({c}$5>=2,Capital!$F${con},0)+IF({c}$5>=3,Capital!$G${con},0)+IF({c}$5>=4,Capital!$H${con},0))*(1+{REF['esc']})^({c}$4-2026)"
orow(27, "Utilities", lambda c, i: f"={sfst[STG[i]]}*{REF['util']}*{ui(c)}", USD); orow(28, "Insurance", lambda c, i: f"={bl(c)}*{REF['ins']}", USD); orow(29, "Repairs", lambda c, i: f"={bl(c)}*{REF['maint']}", USD); orow(30, "Vehicles, fundraising, audit, IT", lambda c, i: f"={c}21*{REF['admin']}+CHOOSE({c}$5+1,0,1,2,5,8)*{REF['veh']}*{ui(c)}", USD); orow(31, "Running costs", lambda c, i: f"=SUM({c}21:{c}30)", USD, True)
orow(33, "Gifts and grants needed each year", lambda c, i: f"={c}31-{c}19", USD, True); orow(34, "Share of costs earned", lambda c, i: f"=IF({c}31=0,0,{c}19/{c}31)", '0%'); orow(35, "Full-time jobs", lambda c, i: f"=IF({c}$5=0,0,"+"+".join(f"INDEX(Inputs!$B${a}:$E${a},MAX(1,{c}$5))" for a in PR)+")", '0.0'); O.freeze_panes = "D5"
# ---------------- funding
F = sheet("Funding", [44, 3, 3]+[13.5]*10); title(F, "Money in and out by year", "Nothing here is committed. The plan borrows nothing, because the running budget has no surplus to repay a loan."); head(F, 4, ["", "", ""]+YRS)
SP = {"E": [1]+[0]*9, "F": [.12, .33, .55]+[0]*7, "G": [0, 0, 0, .3, .7]+[0]*5, "H": [0]*5+[.3, .7]+[0]*3}
def frow(rw, label, fn, fmt=USD, bold=False):
    put(F, f"A{rw}", label, font=BOLD if bold else BASE)
    for i, c in enumerate(YC): put(F, f"{c}{rw}", fn(c, i), fmt, BOLD if bold else BASE)
    if bold: [setattr(F[f"{L(k)}{rw}"], "border", TOP) for k in range(1, 14)]
for c in YC: F[f"{c}4"].number_format = "0"
for j, (k, n) in enumerate((("E", "Pilot"), ("F", "Phase 1"), ("G", "Phase 2"), ("H", "Phase 3"))):
    frow(5+j, f"{n}: share spent", lambda c, i, k=k: SP[k][i], '0%'); [setattr(F[f"{c}{5+j}"], "font", INP) for c in YC]; frow(10+j, f"{n}: build cost", lambda c, i, k=k, j=j: f"=Capital!${k}${tc}*{c}{5+j}")
frow(14, "Reserve set aside", lambda c, i: f"=IF({c}$4=2029,Capital!$F${rs},IF({c}$4=2031,Capital!$G${rs},IF({c}$4=2033,Capital!$H${rs},0)))"); frow(15, "Capital to raise", lambda c, i: f"=SUM({c}10:{c}14)", USD, True); frow(16, "Yearly gifts and grants for running costs", lambda c, i: f"=Operations!{c}33"); frow(17, "Total to raise in the year", lambda c, i: f"={c}15+{c}16", USD, True); frow(18, "Raised so far, running total", lambda c, i: f"={c}17" if i == 0 else f"={YC[i-1]}18+{c}17")
put(F, "A21", "Possible sources for capital", font=BOLD, fill=HEAD); put(F, "D21", "Share", font=BOLD, fill=HEAD); put(F, "E21", "Amount", font=BOLD, fill=HEAD); put(F, "F21", "Status and first check", font=BOLD, fill=HEAD)
SRC = [("Major gifts and naming rights", .35, "18 campus buildings, 4 satellites and 4 play yards to name"), ("Animal-welfare foundations", .22, "Ask about shelter construction and spay-neuter; many fund programs, not buildings"), ("Federal and Puerto Rico grants", .23, "USDA Community Facilities: check the rural population limit. Hazard-mitigation money for the refuge"), ("Company partners", .10, "Pet food, airlines, solar, cement"), ("Public campaign and monthly donors", .10, "Bricks, kennels, sponsored dogs")]
for i, (a, s_, n) in enumerate(SRC): rr = 22+i; put(F, f"A{rr}", a); put(F, f"D{rr}", s_, '0%', INP); put(F, f"E{rr}", f"=D{rr}*Capital!$I${tr}", USD); put(F, f"F{rr}", n)
put(F, "A27", "Total", font=BOLD); put(F, "D27", "=SUM(D22:D26)", '0%', BOLD); put(F, "E27", "=SUM(E22:E26)", USD, BOLD); put(F, "A28", "The Grants tab compares these targets with the awards we could actually find.", font=Font(name="Arial", size=10, italic=True)); F.freeze_panes = "D5"
# ---------------- what if
W = sheet("What if", [58, 18, 18, 18, 48]); title(W, "What changes the answer", "2036, the first settled year with every phase open."); head(W, 4, ["Case", "Capital to raise", "Yearly gifts needed", "Change a year", "How it is worked out"]); base = "Operations!M33"; cap = f"Capital!I{tr}"
CAS = [("Base plan", f"={cap}", f"={base}", ""), ("Buildings cost 25% more", f"={cap}+.25*Capital!I{con}*(1+{REF['design']}+{REF['permit']}+{REF['brisk']})*(1+{REF['cont']})*Capital!I{tc}/Capital!I{tb}", f"={base}+.25*(Operations!M28+Operations!M29)", "Insurance and repairs rise with it"), ("Buildings cost 20% less", f"={cap}-.2*Capital!I{con}*(1+{REF['design']}+{REF['permit']}+{REF['brisk']})*(1+{REF['cont']})*Capital!I{tc}/Capital!I{tb}", f"={base}-.2*(Operations!M28+Operations!M29)", "Insurance and repairs fall with it"), ("Earned income 30% lower", f"={cap}", f"={base}+.3*Operations!M19", ""), ("Pay 15% higher", f"={cap}", f"={base}+.15*(Operations!M21+Operations!M22)*(1+{REF['admin']})", ""), ("Insurance doubles after a storm", f"={cap}", f"={base}+Operations!M28", ""), ("Flights cost twice as much", f"={cap}", f"={base}+Operations!M25", ""), ("Stop after phase 1", f"=Capital!E{tr}+Capital!F{tr}", f"=Operations!H33*(1+{REF['infl']})^5", "2031 gap moved to 2036 dollars")]
for i, (a, b_, c_, n) in enumerate(CAS): rr = 5+i; put(W, f"A{rr}", a, font=BOLD if i == 0 else BASE); put(W, f"B{rr}", b_, USD); put(W, f"C{rr}", c_, USD); put(W, f"D{rr}", f"=C{rr}-C$5", '+$#,##0;-$#,##0;"-"'); put(W, f"E{rr}", n, font=Font(name="Arial", size=10, color="5D7076"))
# ---------------- summary
put(S, "A21", "All-in cost per square foot, 2026 dollars, without land"); put(S, "D21", f"=(Capital!I{tb}-Capital!I{ld})/{sfst[4]}", USD); put(S, "F21", "A Tennessee county shelter finished in 2025 came to about $668", al="left")
title(S, "Lucero dog sanctuary: pro forma", "Concept budget, December 29, 2026. Unit prices are estimates to be replaced by bids. Nothing is funded yet."); head(S, 4, ["Capital", "Pilot and phase 1", "Phase 2", "Phase 3", "Total", ""])
for i, (l, rw) in enumerate((("Build cost, with escalation and land", tc), ("Operating reserve", rs), ("Total to raise", tr))):
    q = 5+i; bo = BOLD if i == 2 else BASE; put(S, f"A{q}", l, font=bo); put(S, f"B{q}", f"=Capital!E{rw}+Capital!F{rw}", USD, bo); put(S, f"C{q}", f"=Capital!G{rw}", USD, bo); put(S, f"D{q}", f"=Capital!H{rw}", USD, bo); put(S, f"E{q}", f"=SUM(B{q}:D{q})", USD, bo)
put(S, "A8", "Opens"); [put(S, f"{c}8", v, "0", al="right") for c, v in zip("BCD", (2030, 2032, 2034))]
head(S, 10, ["A settled year", "2031, phase 1", "2033, phase 2", "2036, all open", "", ""])
for i, (l, rw, fm) in enumerate((("Average dogs in care", 7, NUM), ("Dogs rehomed", 10, NUM), ("Spay and neuter surgeries", 11, NUM), ("Full-time jobs", 35, '0'), ("Running costs", 31, USD), ("Earned income", 19, USD), ("Gifts and grants needed each year", 33, USD), ("Share of costs earned", 34, '0%'))):
    q = 11+i; put(S, f"A{q}", l, font=BOLD if rw == 33 else BASE); [put(S, f"{c}{q}", f"=Operations!{o}{rw}", fm, BOLD if rw == 33 else BASE) for c, o in zip("BCD", "HJM")]
put(S, "A20", "Total raised by 2036, capital and running costs", font=BOLD); put(S, "D20", "=Funding!M18", USD, BOLD)
for i, t in enumerate(("How to read this", "This is a charity, not an investment. There is no profit and no return to investors, so no IRR is shown.", "The yearly gap matters more than the building. Phase 1 should not start until three years of it are pledged.", "For scale, The Sato Project raised $2.6 million in 2024 after 13 years of work.", "Not financial, tax or legal advice. A Puerto Rico accountant should review it before anyone relies on it.")): put(S, f"A{23+i}", t, font=BOLD if i == 0 else BASE)
from grants import HEAD as GH, ROWS as GRW
Z = wb.create_sheet("Grants", 6); Z.sheet_view.showGridLines = False
for i, x in enumerate([38, 40, 18, 20, 32, 52, 60]): Z.column_dimensions[L(i+1)].width = x
title(Z, "Grants to go after", "Checked December 29, 2026. Nothing has been applied for. Blank amounts were not published."); head(Z, 4, GH, "left"); Z["C4"].alignment = Alignment(horizontal="right", wrap_text=True)
for i, r in enumerate(GRW):
    for c, v in zip("ABCDEFG", r): put(Z, f"{c}{5+i}", v, USD if c == "C" else None); Z[f"{c}{5+i}"].alignment = Alignment(wrap_text=True, vertical="top", horizontal="right" if c == "C" else "left")
for i, (l, v) in enumerate((("One of each award with a known amount", "=SUM(C5:C15)"), ("Grants and foundations in the funding plan", "=Funding!E23+Funding!E24"), ("Still without a named source", "=C18-C17"))): put(Z, f"A{17+i}", l, font=BOLD if i == 2 else BASE); put(Z, f"C{17+i}", v, USD, BOLD if i == 2 else BASE)
Z.freeze_panes = "B5"
for w in wb: w.page_setup.orientation = "landscape"; w.page_setup.fitToWidth = 1; w.page_setup.fitToHeight = 0; w.sheet_properties.pageSetUpPr.fitToPage = True
wb.save("docs/lucero-pro-forma.xlsx")
