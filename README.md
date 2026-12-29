# Lucero dog sanctuary

Concept campus near Yabucoa, Puerto Rico, with a satellite shelter prototype and a towable beach outpost. IFC4 models built through [Massing](https://github.com/ibuilder/massing), using the same setup as [Ondine](https://github.com/ibuilder/ondine).

**[See it live](https://ibuilder.github.io/lucero/)**: 3D campus, [business plan](https://ibuilder.github.io/lucero/plan.html), [IFC models](https://ibuilder.github.io/lucero/models.html), [drawings](https://ibuilder.github.io/lucero/drawings.html)

![The campus](docs/cover.jpg)

**Not for construction.** The ground is invented, nothing has been checked by an engineer, and no parcel or partner exists.

| Path | What it holds |
| --- | --- |
| `docs/ifc/` | Campus, satellite and outpost, plus each building alone in `buildings/` |
| `docs/drawings/` | 62 sheets at 11 x 17, singly and as `lucero-plan-set.pdf` |
| `docs/lucero-pro-forma.xlsx` | Live pro forma |
| `struct_sheets.py` | Foundation and roof framing plans, details, quantities and first-pass checks |
| `power_sheets.py` | One-line diagram, loads, cable sizes and storm backup |
| `grants.py` | Grant list used by the pro forma |
| `lucero/utilities.py` | Water, fire, sewer, storm, rain, power and data networks, read by the model, the plans and the cost takeoff |
| `docs/business-plan.md` | Business plan text |
| `art/`, `tools/site.py` | The 3D page, and the script that builds the website in `docs/` from it |
| `lucero/program.py` | Rooms, areas and site layout. Change these first |

## Rebuild

```sh
git clone https://github.com/ibuilder/massing
pip install ifcopenshell numpy manifold3d trimesh shapely cairosvg mapbox_earcut openpyxl pypdf matplotlib markdown
export PYTHONPATH=massing/services/data/src:.
python tools/buildings.py && python build.py && python tools/export.py
python draw.py && python proforma.py && python tools/site.py
python tests_clash.py docs/ifc/buildings/*.ifc docs/ifc/campus.ifc docs/ifc/satellite.ifc
```

## Massing problems found

- `clash.detect` reads geometry at each part's own origin, so it reports false collisions. It needs `use-world-coords`.
- `add_opening` centers the hole but draws the door or window from its corner, so each sits half a width off. `building.py` corrects it.

## Website

GitHub Pages serves the `docs/` folder on `main`. Run `python tools/site.py` after any rebuild.

MIT license. Third-party licenses are in `docs/vendor/`.
