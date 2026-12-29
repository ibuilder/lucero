"""Builds the GitHub Pages site in docs/ from art/, docs/business-plan.md and the Ondine-style viewers in tools/pages/."""
import pathlib, re, shutil, markdown
R = pathlib.Path(__file__).parent.parent; D = R/"docs"; A = R/"art"
SRC = (A/"index.html").read_text(); BASE = re.search(r"<style>\n:root.*?</style>", SRC, re.S)[0]; FONT = re.search(r'<link rel="stylesheet".*?>', SRC)[0]; REPO = "https://github.com/ibuilder/lucero"
NAV_CSS = "<style>nav{display:flex;gap:4px 22px;flex-wrap:wrap;padding:6px max(16px,calc((100vw - 1200px)/2));background:var(--sun)}nav a{min-height:44px;display:flex;align-items:center;text-decoration:none;font-weight:700;color:var(--ink)}nav a[aria-current]{text-decoration:underline;text-decoration-thickness:3px;text-underline-offset:6px}</style>"
PAGES = [("index.html", "Overview"), ("plan.html", "Business plan"), ("models.html", "3D models"), ("drawings.html", "Drawings")]
nav = lambda cur: NAV_CSS+"<nav>"+"".join(f'<a href="{f}"'+(' aria-current="page"' if f == cur else "")+f">{n}</a>" for f, n in PAGES)+f'<a href="{REPO}">GitHub</a></nav>'
def head(title, desc): return f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">\n<title>{title}</title>\n<meta name="description" content="{desc}">\n{FONT}\n{BASE}</head><body>\n'
# overview
s = SRC.replace("<body>", "<body>\n"+nav("index.html"), 1); s = re.sub(r'<meta name="claude:search".*?>', '<meta name="description" content="A concept dog sanctuary campus in Puerto Rico: 3D model, plan set, business plan and pro forma."><meta property="og:title" content="Lucero dog sanctuary"><meta property="og:description" content="A concept campus for 154 dogs in Puerto Rico, with satellite shelters and a beach trailer."><meta property="og:image" content="https://ibuilder.github.io/lucero/cover.jpg">', s, count=1)
s = s.replace("https://cdn.jsdelivr.net/npm/three@0.147.0/build/three.min.js", "vendor/three-147.min.js").replace("https://cdn.jsdelivr.net/npm/three@0.147.0/examples/js/controls/OrbitControls.js", "vendor/OrbitControls-147.js")
n = len(__import__("json").loads((D/"drawings/index.json").read_text())); mb = lambda f: f"{(D/f).stat().st_size/1e6:.0f} MB" if (D/f).stat().st_size > 1e6 else f"{(D/f).stat().st_size/1e3:.0f} KB"
GET = f'''<style>.get{{list-style:none;padding:0;margin:18px 0 0;max-width:none;border-top:1.5px solid var(--line)}}.get li{{margin:0;border-bottom:1.5px solid var(--line);display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 20px;padding:14px 0;align-items:center}}.get a{{font-weight:700;font-size:18px;min-height:32px}}.get span{{grid-column:1;color:var(--soft)}}.get b{{grid-column:2;grid-row:1/3}}</style>
<section class="band"><h2>Read it, open it, take it apart</h2><ul class="get">
<li><a href="plan.html">Business plan</a><span>Need, site, program, costs, grants, risks</span></li>
<li><a href="lucero-pro-forma.xlsx" download>Pro forma</a><span>Working Excel file. Change an input and every sheet follows</span><b>{mb("lucero-pro-forma.xlsx")}</b></li>
<li><a href="drawings.html">Drawing set</a><span>{n} sheets: site, buildings, structure, services, power</span><b><a href="drawings/lucero-plan-set.pdf" download>{mb("drawings/lucero-plan-set.pdf")} PDF</a></b></li>
<li><a href="models.html">IFC models</a><span>Campus, satellite, trailer and each building, for Revit, Archicad or Solibri</span></li>
<li><a href="{REPO}">Source code</a><span>Python that builds every model, sheet and number, through the open-source <a href="https://github.com/ibuilder/massing">Massing</a> engine</span></li></ul></section>
'''
s = s.replace('<section class="band sun">', GET+'<section class="band sun">', 1); assert GET in s and "cdn.jsdelivr" not in s; (D/"index.html").write_text(s)
for f in ("viewer.js", "model.json", "cover.jpg"): shutil.copy(A/f, D/f)
shutil.copytree(A/"sheets", D/"sheets", dirs_exist_ok=True); (D/"sheets/E-102.jpg").unlink(missing_ok=True)
# plan
md = markdown.markdown((D/"business-plan.md").read_text(), extensions=["tables", "sane_lists"]).replace("<table>", '<div class="wide"><table>').replace("</table>", "</table></div>")
(D/"plan.html").write_text(head("Lucero business plan", "Business plan for a concept dog sanctuary in Puerto Rico.")+nav("plan.html")+'<style>main{max-width:820px;margin:0 auto;padding:28px 16px 72px}main h2{margin:44px 0 12px;font-size:clamp(26px,4vw,34px)}main li{margin-bottom:8px}main ul,main ol{padding-left:22px}.wide{overflow-x:auto;margin:0 0 18px}table{border-collapse:collapse;width:100%;font-size:15px}th,td{text-align:left;vertical-align:top;padding:9px 14px 9px 0;border-bottom:1px solid var(--line)}th{border-bottom:2px solid var(--ink)}main a{overflow-wrap:anywhere}</style><main>'+md+'<p><a href="lucero-pro-forma.xlsx" download>Download the pro forma</a></p></main></body></html>')
# viewers
SKIN = "<style>:root{--deep:var(--sun);--hot:#c23a2c;--pale:var(--sea)}input{font:700 16px 'Nunito Sans',sans-serif}</style>"
M = [("campus", "Campus"), ("satellite", "Satellite shelter"), ("beach-outpost", "Beach trailer"), *[("buildings/"+f.stem, f.stem.replace("-", " ").capitalize()) for f in sorted((D/"ifc/buildings").glob("*.ifc")) if f.stem != "satellite-shelter"]]
m = (R/"tools/pages/models.html").read_text(); body = m[m.index("<style>\n#bar"):]
body = re.sub(r"const F=\[\[.*?\]\],", "const F="+__import__("json").dumps(M)+",", body, count=1).replace("F[0][0]);", "'buildings/casa');").replace("#1c6472,#0d3a45 55%,#07232b", "#bfe6ee,#8fd0e0 55%,#6bb7cb").replace("background:#07232bee;", "background:#fffdf6;color:#14323a;").replace("|raft tether", "|sea").replace("Seabed datum", "Ground")
body = body.replace("'<a class=\"dl\"", "'<a class=\"dl\"").replace("$('bar').innerHTML=F.map(([f,n])=>`<button data-f=\"${f}\" aria-pressed=\"false\">${n}</button>`).join('')", "$('bar').innerHTML=F.map(([f,n])=>`<button data-f=\"${f}\" aria-pressed=\"false\">${n}${f==='campus'?' (28 MB)':''}</button>`).join('')")
(D/"models.html").write_text(head("Lucero 3D models", "Open the IFC models of the Lucero dog sanctuary in the browser, or download them.")+nav("models.html")+SKIN+body)
d = (R/"tools/pages/drawings.html").read_text(); body = d[d.index("<style>\nheader{"):].replace("#24454d", "light-dark(#cfe3e4,#0b2125)").replace("background:#0f3d48;color:var(--ink)", "background:var(--panel);color:var(--ink)").replace("drawings/drawing-set.pdf", "drawings/lucero-plan-set.pdf")
(D/"drawings.html").write_text(head("Lucero drawings", f"Read the {n}-sheet concept plan set in the browser.")+nav("drawings.html")+SKIN+body); print("site built,", n, "sheets,", len(M), "models")
