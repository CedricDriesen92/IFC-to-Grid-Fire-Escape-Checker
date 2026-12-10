# Escape Route Checker

Checks the escape routes in an IFC model against the Belgian basic fire-safety standards (KB 7 July 1994, coordinated
text of 20 May 2022): annex 2/1, 3/1 or 4/1 for low, medium-height or high buildings. The model becomes a grid per
floor that you can correct by hand. Every space is then checked for its distances to the evacuation route and the
exits, and the building for dead ends, widths, compartments, the fire ratings of stairwells and corridors, stair
geometry, smoke vents, safety lighting and signage. Results export as a PDF report (in English), as BCF issues, as
routes in the IFC, or as a grid file.

Run it with `pip install -r requirements.txt` and `python app.py`, then open http://localhost:8000.

![IFCoutput](https://github.com/user-attachments/assets/ffbaa049-91d3-4f99-a91b-a2b46688e471)

## Using the app

The sidebar has four steps, and the results open on the right.

1. Model: load an `.ifc` (converted in the background) or a saved grid `.json`, with an optional mapping file (see
   below). You can also select several IFC files of one building, such as parts or disciplines (architecture with
   the slabs in the structural model, say); they must share one coordinate system. Storeys of different files within
   0.5 m of each other become one floor. Each model becomes a project that saves as you work, in
   `uploads/projects/`. Recent projects reopen from the list, and the page address reopens the same project after a
   reload. After loading, "Model readiness" lists what the model gives the checks (fire ratings, door closers, door
   swing, space use and occupancy, compartments, stair dimensions, safety equipment) and what is missing. "Model
   requirements (IDS file)" downloads an IDS of those properties, to check a model in a BIM tool before uploading.
2. Check the grid: paint walls, doors, stairs, floor or empty cells with the brush, line and fill tools, and undo with
   Ctrl+Z. Set the clear width (0.80 m is the KB minimum), place exits by hand, or find a path between two points.
3. Check the routes: the height class is worked out from the storeys and can be set by hand (LG, MG or HG). Choose
   IfcSpaces or detected spaces and a default occupancy, then run the checks.
4. Export the PDF report, BCF issues (failures and points to check, with the elements selected and a plan snapshot),
   the IFC with routes (into the file you pick, for a project of several files), or the grid file.

The results list each space with its status, use (day or night, editable), distance to the exit, kind of exit and
distance to a second exit. Click a space to see its route on the plan. A space without a route says why: no exit on
its floor, only reachable through a passage narrower than the clear width (the bottleneck is marked), or walled off.
The compartments section sets the occupancy per compartment, which decides the number of exits. The S/10 button
estimates it at one person per 10 m² (annex 1, 1.6.2). The "Building checks" tab lists every other check as fail,
check (a person has to judge), no data (the model lacks the property) or pass, with its article; click one to see it on
the plan.

The wheel zooms, and the middle or right mouse button pans. T switches to a 3D view, which loads three.js from a
CDN the first time. Press ? for all shortcuts.

## How the checks work

- Height class (annex 1, 1.2): h is the level of the highest floor with spaces above the evacuation level, leaving
  out a top floor of technical rooms only. Under 10 m is LG, 10 to 25 m MG, over 25 m HG. The KB measures h to the
  lowest road fire engines can use, which a model does not show, so the app says when h is within 1 m of a limit and
  the class can be set by hand. The class picks the annex and its rules.

- Geometry: walls, slabs, doors and stairs, with their subtypes and parts, are triangulated in world coordinates and
  marked on the cells they cover. Doors follow their own orientation. Floor heights come from each storey's world
  placement, so georeferenced models work. The app reports elements without usable geometry.
- Spaces: IfcSpaces by default, with their names, use, occupancy and FireExit. "Night occupancy" in
  Pset_SpaceOccupancyRequirements.OccupancyType means night use and any other value day use, as in Rule Gen (D17).
  Without a value, a name such as "bedroom" suggests night use. Walkable area outside every IfcSpace is checked as
  extra regions, and floors without IfcSpaces use regions found on the grid.
- Compartments: IfcSpatialZones and IfcZones marked as fire compartments; otherwise each floor is one (LG 2.1).
  The occupancy set in the app comes first, then the zone's, then the sum of its spaces', then the default.
- Clear width: a buffer of N cells keeps passages and doors of 2N cells open (0.80 m for N = 4 at 0.1 m) and closes
  anything narrower.
- Exits (LG 4.4.1.2): doors to the outside on the evacuation level, the storey at ±0.00 (annex 1, 5.6.8). IsExternal
  decides when the IFC fills it, otherwise a clear line to the edge of the model. On other floors, stairs that reach
  the evacuation level (LG 4.2.2.2). FireExit spaces count too: a stairwell above or below the evacuation level, an
  evacuation route on it. Nearby FireExit doors supply access points for distance measurements. On a stair floor,
  a tagged footprint covering one whole door-closed walking region and one complete stair footprint identifies
  the same stair. A doorway connecting that region to one other region supplies another access to it. All accesses
  to the identified stair share one count, and a second path must lead to a different identified destination.
  Partial or overlapping footprints, unresolved flights and ambiguous doors can require review. The displayed
  count is then a lower bound. Separate stair destinations do not establish independent onward travel.
- Distances (LG 4.4.1.1): measured on the person's own floor to the nearest exit. The way through the stairwell and
  in the open air does not count. Routes from the furthest cells are straightened to lines of sight, because grid
  steps overstate walked length by up to 8 %. The second exit's route runs from the point furthest from a second
  exit and is drawn dashed. Its destination is distinct from the nearest exit at that starting cell. The
  space's longest nearest-exit route can start elsewhere.
- Route rules (4.4.1.1, the same in the three annexes): evacuation route within 30 m by day and 20 m by night,
  nearest exit within 45 / 30 m, second exit within 80 / 60 m, following each space's use (both when unknown).
  Evacuation routes are spaces named corridor, hall, landing and the like, or marked FireExit. The number of exits
  follows the compartment's occupancy (2.2.1): LG 1 below 100 persons and 2 up to 499; MG 2 from 50 persons; HG
  always 2; 2 + n from 500 persons in every class. Parkings are left out.
- Dead ends (4.4.1.1, at most 15 m): from a corridor's furthest point, the length its routes to the nearest and to a
  second exit share. Exits in opposite zones (2.2.2): exits at least half the compartment's diagonal apart pass.
  The KB gives no measuring method for either, so an excess is "check", not "fail".
- Widths (4.4.1.1, annex 1, 5.6): at least 0.80 m, and per compartment the exits together give the required width
  in passage units of 0.60 m (1 cm per person for routes and doors, 1.25 cm down and 2 cm up stairs). Door and stair
  widths come from the IFC where given, else from the grid. This check samples the displayed routes' endpoints.
  For a verified stair, its sampled entrance and stair widths contribute once at the narrower measured width.
  Unresolved endpoints or multiple sampled entrances to one stair require review. The calculation does not inventory
  all exits or determine the capacity of parallel entrances and shared downstream passages. Existing IFC width
  matching and grid estimates still depend on model quality and resolution.
- Compartments (2.1): under 2500 m² (LG single-storey buildings 3500 m²), one storey, or a duplex of two storeys up
  to 2500 m², or a triplex of three up to 300 m² with automatic fire detection (a check).
- Stairwells (4.2.2): walls EI 60 (HG EI 120) and doors EI1 30, self-closing and opening into the stairwell in MG and
  HG, from Pset_WallCommon and Pset_DoorCommon of the walls and doors around each stairwell space. Swing comes from
  the door's 2D plan symbol. A smoke vent at the top of each stairwell.
- Corridors (LG 4.4.1.2, MG and HG 4.4.3): walls EI 30 and doors EI1 30, not needed for compartments under 1250 m²
  with day occupancy only (LG, MG). Exit routes on the evacuation level: EI 60 and self-closing EI1 30 (HG EI 120 and
  EI1 60). MG and HG: at most 60 m between stairwell entrances.
- Stairs (4.2.3.1): risers at most 18 cm, treads at least 20 cm, slope at most 75 %, from Pset_StairFlightCommon.
- Safety lighting (6.5.4) and signage (4.5): present in the model by class (IfcLightFixture SECURITYLIGHTING,
  IfcSign) or name.
- A fire rating counts only when it is an EN 13501-2 class or an old Rf value, and NPD (no performance determined)
  means none. Empty values and placeholders such as "Fire Rating" are "no data", never a failure.
- Stair riser and tread come from the properties. When the flight's shape (its rise over the number of risers, its
  going over one riser fewer) disagrees with them, a failure becomes a "check".
- Not checked, and listed as such in the app and the report: h to the road level, exceptions that depend on
  sprinklers, smoke exhaust or full detection, parkings (annex 7), structural fire resistance and reaction to fire,
  vent and sas areas, storey numbers, door locks and handrails, and door swing outside MG and HG stairwells (the KB
  has no general rule; see the Code of Well-being at Work).

## Element mapping

Some exports model floors or stairs as `IfcBuildingElementProxy`. A mapping file says what they are. The first rule
that matches the IFC class (subtypes included) and a regular expression on Name or ObjectType wins:

```json
{"rules": [
  {"class": "IfcBuildingElementProxy", "name": "laipt\\w* mar", "as": "stair", "flat_stair": true},
  {"class": "IfcBuildingElementProxy", "name": "perdangos plok|grindu apdaila", "as": "floor"},
  {"class": "IfcFurnishingElement", "as": "ignore"}
]}
```

`as` is `stair`, `floor`, `wall`, `door` or `ignore`. With `flat_stair`, a flat stair symbol at floor level rises
to the next level where another flight starts. See `mappings/archicad-lithuanian-proxies.json`.

## API

Projects keep their state on the server. `POST /api/projects` takes an IFC (returns a job to poll at
`GET /api/jobs/<id>`) or a grid file. The project routes are `GET /api/projects/<id>` and `POST .../edit`,
`.../undo`, `.../settings`, `.../floors`, `.../exits`, `.../overrides`, `.../ifc`, `.../analyse` and `.../path`, plus
`GET .../export/{pdf,bcf,ifc,grid}` (reports and issues are in English). `GET /api/ids` gives the
IDS file. The older stateless routes such as `/api/process-file` still work. Grids travel
packed, one character per cell (`grid_codec.py`), or as nested names.

Tests: `python -m pytest tests`. The Duplex test needs `ExampleInputs/Duplex.ifc`.

## To do

- Command-line mode for batch checks.
- Something similar for point clouds, Gaussian splats or NeRF.
