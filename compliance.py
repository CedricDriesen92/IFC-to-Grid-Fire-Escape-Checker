"""Checks of KB 7 July 1994 beyond the distances to the exits, as a list of findings.

A finding: {'code', 'status', 'article', 'floor', 'space_id', 'guids', 'cell', 'params'}. The text is made from the
code and params at display time (i18n.finding_text), so one analysis serves every language.

status:
- 'fail': the model shows the rule is not met (positive evidence: a rating that falls short, a measured length);
- 'check': measured, but the KB gives no measuring method (dead ends, opposite zones) or the outcome depends on
  something the model cannot show (an exception, a value from the grid near a limit);
- 'no_data': the model does not hold what the check needs (no rating, no occupancy, nothing modelled);
- 'pass'."""
import re
from typing import Any, Dict, List, Optional

import numpy as np
from scipy import ndimage
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

import kb_rules
from grid_codec import CODES

STAIR = CODES['stair']
DOOR = CODES['door']
WALL, WALLA = CODES['wall'], CODES['walla']

STATUS_ORDER = {'fail': 0, 'check': 1, 'no_data': 2, 'pass': 3}

PARKING_WORDS = re.compile(r"parking|parkeer|garage|stationnement|car ?park|autostaanplaats|stalling|"
                           r"automobili|stov[eė]jim", re.IGNORECASE)
STAIRWELL_WORDS = re.compile(r"trap|stair|escalier|laipt|treppe|cage d", re.IGNORECASE)
# Shafts and lifts: not rooms people stay in, and a compartment of them may span storeys (2.1 d, technical rooms).
SHAFT_WORDS = re.compile(r"\blift|elevator|ascenseur|schacht|koker|\bshaft|gaine|\bvide\b|\bvoid\b|"
                         r"vertical circulation|liftas|\bduct", re.IGNORECASE)
ROUTE_WORDS = re.compile(r"\bgang|corridor|couloir|\bhal\b|\bhall|circulation|d[ée]gagement|overloop|lobby|\bsas\b|"
                         r"inkom|entr[ée]e\b|entrance|vestibul|evacuat|vlucht|koridor|corridoio|traffic|landing|"
                         r"bordes|palier|passage|doorgang|galerij|coursive|gallery|koridor", re.IGNORECASE)
# A space whose standing cells are at least this share stair is a stairwell.
STAIR_SHARE = 0.15
DEAD_END_TOLERANCE = 1.0     # m: two routes closer than this have not split yet
STAIR_TREAD_TOLERANCE = 0.02  # m outside the treads the flight's going allows before properties and shape disagree
SWING_PROBE = 0.6            # m from the door centre, to see which space the leaf opens into
WIDTH_TOLERANCE = 0.005      # m: rounding of widths in the model


def space_kind(space: Dict[str, Any], codes: np.ndarray) -> str:
    """'parking', 'shaft' (lift, duct), 'stairwell', 'route' (an evacuation route: corridor, hall, landing) or
    'room'."""
    name = space.get('name') or ''
    if PARKING_WORDS.search(name):
        return 'parking'
    if SHAFT_WORDS.search(name) and not STAIRWELL_WORDS.search(name):
        return 'shaft'
    pts = np.asarray(space.get('points') or [], dtype=np.int64).reshape(-1, 2)
    f = space['floor']
    share = float((codes[f][pts[:, 0], pts[:, 1]] == STAIR).mean()) if len(pts) else 0.0
    if share >= STAIR_SHARE or (STAIRWELL_WORDS.search(name) and share > 0):
        return 'stairwell'
    if STAIRWELL_WORDS.search(name) and space.get('fire_exit'):
        return 'stairwell'
    if space.get('fire_exit') or ROUTE_WORDS.search(name):
        return 'route'
    return 'room'


class Checker:
    def __init__(self, project, pf, spaces, routes, comps, height_class: str, building: Dict[str, Any],
                 evacuation: List[int]):
        self.p = project
        self.m = project.meta
        self.pf = pf
        self.spaces = spaces
        self.routes = {r['space_id']: r for r in routes}
        self.comps = comps
        self.cls = height_class
        self.R = kb_rules.rules(height_class)
        self.building = building
        self.evacuation = set(evacuation)
        self.gs = float(self.m['grid_size'])
        self.codes = np.stack(project.codes) if project.codes else None
        self.findings: List[Dict[str, Any]] = []
        self.kind = {s['id']: space_kind(s, self.codes) for s in spaces}
        self.doors = {}
        for d in self.m.get('doors') or []:
            self.doors.setdefault(d['guid'], d)
        self.walls = self.m.get('walls')
        groups = getattr(pf, 'last_groups', None) or []
        self.groups = groups
        self.field = getattr(pf, 'last_field', None)

    # ------------------------------------------------------------------ helpers

    def add(self, code: str, status: str, article: Optional[str], floor: Optional[int] = None,
            space: Optional[Dict[str, Any]] = None, guids: Optional[List[str]] = None, cell=None, **params):
        self.findings.append({'code': code, 'status': status, 'article': article, 'floor': floor,
                              'space_id': space['id'] if space else None,
                              'space': space['name'] if space else None,
                              'guids': [g for g in (guids or []) if g][:50],
                              'cell': [int(v) for v in cell] if cell is not None else None,
                              'params': params})

    def art(self, key: str) -> str:
        return kb_rules.article(self.cls, key)

    def index(self, node) -> int:
        return self.pf.index(tuple(int(v) for v in node))

    def exits_of_space(self, space_id: str) -> List[int]:
        """The exit groups a space's routes use: its nearest exit, and its second exit when one was measured."""
        r = self.routes.get(space_id)
        out = []
        if not r or r.get('furthest_point') is None or self.field is None:
            return out
        g = int(self.field[2][self.index(r['furthest_point'])])
        if g >= 0:
            out.append(g)
        if r.get('second_group') is not None:
            out.append(r['second_group'])
        return out

    def floor_name(self, f: Optional[int]) -> str:
        if f is None:
            return ''
        floors = self.m['floors']
        return (floors[f].get('name') if 0 <= f < len(floors) else None) or str(f)

    # ------------------------------------------------------------------ run

    def run(self) -> List[Dict[str, Any]]:
        steps = [self.height_class, self.parkings, self.single_exit_mg, self.distance_to_route, self.dead_ends,
                 self.widths, self.opposite_zones, self.between_stairwells, self.compartment_size,
                 self.stairwell_enclosures, self.corridor_enclosures, self.stair_geometry, self.smoke_vents,
                 self.lighting_and_signs]
        for step in steps:
            try:
                step()
            except Exception as e:  # one check failing must not lose the others
                import logging
                logging.getLogger(__name__).exception(f"Check {step.__name__} failed")
                self.add('check_error', 'no_data', None, check=step.__name__, error=str(e)[:200])
        self.findings.sort(key=lambda f: (STATUS_ORDER.get(f['status'], 9), f['code'], f['floor'] if f['floor'] is not None else -1))
        return self.findings

    # ------------------------------------------------------------------ building

    def height_class(self):
        b = self.building
        status = 'check' if b.get('h') is None or b.get('near_limit') else 'pass'
        self.add('height_class', status, 'Annex 1 1.2', used=self.cls, auto=b.get('class'), h=b.get('h'),
                 top=self.floor_name(b.get('top')), base=self.floor_name(b.get('base')),
                 set_by='set' if b.get('set') else 'auto', near_limit=bool(b.get('near_limit')))

    def parkings(self):
        for s in self.spaces:
            if self.kind[s['id']] == 'parking':
                self.add('parking', 'check', f"{self.cls} 5.2", s['floor'], s)

    def single_exit_mg(self):
        """MG 2.2.1: one exit only when occupants reach a facade opening (or terrace) the fire brigade's ladders reach."""
        if self.cls != 'MG':
            return
        for c in self.comps.values():
            if c['needed'] != 1:
                continue
            reached = [self.routes[sid].get('exits_reachable') or 0 for sid in c['spaces'] if sid in self.routes
                       and self.routes[sid].get('distance') is not None and self.kind.get(sid) != 'parking']
            if reached and min(reached) < 2:
                self.add('mg_single_exit', 'check', self.art('exits'), compartment=c['name'])

    # ------------------------------------------------------------------ routes

    def _route_space_nodes(self, kinds=('route', 'stairwell')) -> np.ndarray:
        pf = self.pf
        chunks = []
        for s in self.spaces:
            if self.kind[s['id']] not in kinds:
                continue
            pts = np.asarray(s.get('points') or [], dtype=np.int64).reshape(-1, 2)
            if len(pts) == 0:
                continue
            f = s['floor']
            ok = pf.passable[f, pts[:, 0], pts[:, 1]]
            chunks.append((f * pf.R + pts[ok, 0]) * pf.C + pts[ok, 1])
        return np.concatenate(chunks) if chunks else np.empty(0, np.int64)

    def distance_to_route(self):
        """4.4.1.1: no point further than 30 m (day) / 20 m (night) from the evacuation route linking the exits.
        Evacuation routes are the spaces named as corridors, halls, landings (or marked FireExit) and stairwells;
        the exits themselves count too."""
        pf = self.pf
        route_nodes = self._route_space_nodes()
        art = self.art('distances')
        if len(route_nodes) == 0:
            self.add('to_route_unknown', 'no_data', art)
            return
        floors_with_routes = set((route_nodes // (pf.R * pf.C)).tolist())
        exit_nodes = np.concatenate([g['nodes'] for g in self.groups]) if self.groups else np.empty(0, np.int64)
        sources = np.unique(np.concatenate([route_nodes, exit_nodes]))
        dist, pred = dijkstra(pf.planar, directed=True, indices=sources, min_only=True, return_predecessors=True)[:2]
        limits = self.R['distances']
        for s in self.spaces:
            if self.kind[s['id']] != 'room':
                continue
            r = self.routes.get(s['id'])
            if not r or r.get('distance') is None:
                continue
            pts = np.asarray(s['points'], dtype=np.int64).reshape(-1, 2)
            nodes = (s['floor'] * pf.R + pts[:, 0]) * pf.C + pts[:, 1]
            d = dist[nodes]
            ok = np.isfinite(d)
            if not ok.any():
                continue
            worst = int(nodes[ok][np.argmax(d[ok])])
            path = pf.smooth_path(pf._follow(pred, worst))
            length = pf._calculate_real_distance(path)
            use = r.get('use')
            day, night = limits['daytime']['toEvacRoute'], limits['nighttime']['toEvacRoute']
            limit = night if use == 'night' else day
            if length > limit:
                status = 'fail'
            elif use is None and length > night:
                status = 'check'   # within the day limit, over the night limit; the use is not known
            else:
                status = 'pass'
            if status != 'pass' and s['floor'] not in floors_with_routes:
                status = 'check'   # no corridor known on this floor: measured to the exits only
            if status == 'pass':
                continue  # passes are counted, not listed per space
            self.add('to_route', status, art, s['floor'], s, cell=pf.node(worst), distance=round(length, 1),
                     limit=limit if status == 'fail' else night, use=use or '')
        self.add('to_route_summary', 'pass', art, checked=sum(1 for s in self.spaces if self.kind[s['id']] == 'room'))

    def dead_ends(self):
        """4.4.1.1: dead-end evacuation routes at most 15 m. Measured per corridor from its point furthest from the
        exits: the length the routes to its nearest and to a second exit share before they part (more than
        DEAD_END_TOLERANCE apart). With only one exit reachable on the floor the whole route to it is a dead end.
        The KB does not say how a dead end is measured, so an excess is 'check'."""
        pf = self.pf
        art = self.art('distances')
        limit = self.R['dead_end']
        if self.field is None:
            return
        dist, pred, nearest, _ = self.field
        tol = DEAD_END_TOLERANCE / self.gs
        for s in self.spaces:
            if self.kind[s['id']] != 'route':
                continue
            r = self.routes.get(s['id'])
            if not r or r.get('distance') is None or r.get('furthest_point') is None:
                continue
            start = self.index(r['furthest_point'])
            first = pf._follow(pred, start)
            single = (r.get('exits_reachable') or 0) < 2
            if single:
                if r.get('exit_identity_uncertain'):
                    continue
                length = r['distance']
            else:
                other, _ = pf._second_route(start, int(nearest[start]), self.groups)
                if not other:
                    continue
                tree = cKDTree(np.asarray([(x, y) for x, y, f in other if f == first[0][2]], dtype=float))
                k = 0
                for k, (x, y, f) in enumerate(first):
                    if f != first[0][2] or tree.query((x, y))[0] > tol:
                        break
                length = pf._calculate_real_distance(first[:k + 1]) if k > 0 else 0.0
            if length <= limit:
                continue
            self.add('dead_end', 'check', art, s['floor'], s, cell=r['furthest_point'], length=round(length, 1),
                     limit=limit, single=single)

    def _exit_width(self, g: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Usable width of an exit: the IFC width of its door, the width of its stair flight, else measured on the
        grid (twice the distance from its middle to the nearest wall)."""
        pf = self.pf
        nodes = g['nodes']
        f = int(nodes[0] // (pf.R * pf.C))
        rows = (nodes // pf.C) % pf.R
        cols = nodes % pf.C
        r0, r1, c0, c1 = rows.min(), rows.max(), cols.min(), cols.max()
        if g['kind'] == 'stairwell':
            best = None
            for st in self.m.get('stairs') or []:
                if st.get('cell') is None or st.get('width') is None or st.get('floor') is None:
                    continue
                if abs(st['floor'] - f) > 1:
                    continue
                r, c = st['cell']
                near = (r0 - 30 <= r <= r1 + 30) and (c0 - 30 <= c <= c1 + 30)
                if near and (best is None or st['width'] < best):
                    best = st['width']
            if best is not None:
                return {'width': best, 'source': 'ifc'}
        else:
            widths = []
            for d in self.m.get('doors') or []:
                if d.get('floor') != f or not d.get('width'):
                    continue
                x0, x1, y0, y1 = d['cells']
                if x0 <= r1 and r0 <= x1 and y0 <= c1 and c0 <= y1:
                    widths.append(d['width'])
            if widths:
                return {'width': max(widths), 'source': 'ifc'}
        pad = int(np.ceil(2.0 / self.gs))
        a0, a1 = max(r0 - pad, 0), min(r1 + pad + 1, pf.R)
        b0, b1 = max(c0 - pad, 0), min(c1 + pad + 1, pf.C)
        window = self.codes[f, a0:a1, b0:b1]
        free = (window != WALL) & (window != WALLA)
        edt = ndimage.distance_transform_edt(free) * self.gs
        inside = edt[rows - a0, cols - b0]
        if g['kind'] == 'stairwell':
            value = 2 * float(np.median(inside)) + self.gs
        else:
            value = 2 * float(inside.max()) + self.gs
        return {'width': round(value, 2), 'source': 'grid'}

    def widths(self):
        """4.4.1.1 / 4.2.3.2 with annex 1, 5.6: the exits of a compartment together give at least btr, its
        occupancy times 1 cm (doors, routes), 1.25 cm (stairs down) or 2 cm (stairs up), in 0.60 m units; each
        at least 0.80 m."""
        art = self.art('width')
        unit = self.R['unit']
        no_occupancy = 0
        for c in self.comps.values():
            sids = [sid for sid in c['spaces'] if self.kind.get(sid) != 'parking']
            if not sids:
                continue
            groups = sorted({g for sid in sids for g in self.exits_of_space(sid)})
            if not groups:
                continue
            if c.get('occupancy') is None:
                no_occupancy += 1
                continue
            floors = [self.routes[sid]['floor'] for sid in sids if sid in self.routes]
            floor = max(set(floors), key=floors.count) if floors else None
            evac_level = min(self.evacuation) if self.evacuation else 0
            if floor is None or floor in self.evacuation:
                per, kind = self.R['width_per_person']['route'], 'route'
            elif floor > evac_level:
                per, kind = self.R['width_per_person']['stair_down'], 'stair_down'
            else:
                per, kind = self.R['width_per_person']['stair_up'], 'stair_up'
            required = kb_rules.required_width(c['occupancy'], per, unit)
            # Several rooms can end at different accesses to one stair. A door and its stair
            # are in series. Keep the narrowest sampled width once for that destination.
            by_exit = {}
            for gi in groups:
                access = self.groups[gi]
                by_exit.setdefault(access['exit_id'], []).append(access)
            if 0 in by_exit or any(sum(g['kind'] == 'stairwell door' for g in accesses) > 1
                                   for accesses in by_exit.values()):
                self.add('width_access_unknown', 'no_data', art, floor, compartment=c['name'])
                continue
            known = []
            for accesses in by_exit.values():
                widths = [self._exit_width(g) for g in accesses]
                if all(widths):
                    known.append(min(widths, key=lambda m: m['width']))
            provided = sum(kb_rules.width_units(m['width'] + WIDTH_TOLERANCE, unit) * unit for m in known)
            narrow = [m['width'] for m in known if m['width'] + WIDTH_TOLERANCE < self.R['min_width']]
            from_grid = any(m['source'] == 'grid' for m in known)
            if provided + 1e-9 >= required and not narrow:
                status = 'pass'
            elif len(known) < len(by_exit):
                status = 'no_data'
            else:
                status = 'check' if from_grid else 'fail'
            self.add('width', status, art, floor, compartment=c['name'], occupancy=c['occupancy'],
                     required=round(required, 2), provided=round(provided, 2), exits=len(by_exit),
                     widths=[m['width'] for m in known], kind=kind, source='grid' if from_grid else 'ifc',
                     narrow=narrow)
        if no_occupancy:
            self.add('width_no_occupancy', 'no_data', art, count=no_occupancy)

    def opposite_zones(self):
        """2.2.2: exits in opposite zones of the compartment. The KB gives no geometric test; here two exits count as
        opposite when they are at least half the compartment's diagonal apart, else 'check'."""
        pf = self.pf
        art = self.art('zones')
        for c in self.comps.values():
            if c['needed'] < 2:
                continue
            sids = [sid for sid in c['spaces'] if self.kind.get(sid) != 'parking']
            groups = sorted({g for sid in sids for g in self.exits_of_space(sid)})
            groups = [gi for gi in groups if self.groups[gi]['exit_id']]
            if len({self.groups[gi]['exit_id'] for gi in groups}) < 2:
                continue
            pts = [np.asarray(s['points'], dtype=float).reshape(-1, 2) for s in self.spaces
                   if s['id'] in set(sids) and s.get('points')]
            if not pts:
                continue
            allp = np.vstack(pts)
            diagonal = float(np.hypot(*(allp.max(axis=0) - allp.min(axis=0)))) * self.gs
            centres = []
            for g in groups:
                nodes = self.groups[g]['nodes']
                centres.append([float(((nodes // pf.C) % pf.R).mean()), float((nodes % pf.C).mean())])
            centres = np.asarray(centres)
            separation = max(float(np.linalg.norm(centres[i] - centres[j]))
                             for i in range(len(groups)) for j in range(i)
                             if self.groups[groups[i]]['exit_id'] != self.groups[groups[j]]['exit_id']) * self.gs
            status = 'pass' if separation >= diagonal / 2 else 'check'
            self.add('zones', status, art, compartment=c['name'], separation=round(separation, 1),
                     half_diagonal=round(diagonal / 2, 1))

    def between_stairwells(self):
        """MG and HG 4.4.3: on a storey that is not an evacuation level, the walk between stairwell entrances (HG:
        their sasses) is less than 60 m. Measured from each stairwell to the nearest other one on the floor."""
        limit = self.R.get('between_stairwells')
        if not limit:
            return
        pf = self.pf
        art = self.art('between_stairwells')
        by_floor: Dict[int, List[int]] = {}
        for gi, g in enumerate(self.groups):
            if g['kind'] == 'stairwell' and g['exit_id']:
                by_floor.setdefault(int(g['nodes'][0] // (pf.R * pf.C)), []).append(gi)
        components = pf._planar_components()
        for f, gis in sorted(by_floor.items()):
            if f in self.evacuation or len(gis) < 2:
                continue
            for gi in gis:
                others = [o for o in gis if self.groups[o]['exit_id'] != self.groups[gi]['exit_id'] and
                          np.intersect1d(components[self.groups[o]['nodes']], components[self.groups[gi]['nodes']]).size]
                if not others:
                    continue
                d = dijkstra(pf.planar, directed=True, indices=self.groups[gi]['nodes'], min_only=True,
                             limit=(limit + 20) / self.gs)
                nearest = min(float(d[self.groups[o]['nodes']].min()) for o in others) * self.gs
                if nearest < limit:
                    continue
                node = pf.node(int(self.groups[gi]['nodes'][0]))
                self.add('between_stairwells', 'fail', art, f, cell=node,
                         distance=round(nearest, 1) if np.isfinite(nearest) else None, limit=limit)

    # ------------------------------------------------------------------ IFC data

    def compartment_size(self):
        """2.1: a compartment is smaller than 2500 m² (LG: 3500 m² for a one-compartment single-storey building) and
        one storey high, except a duplex (2 storeys, at most 2500 m² together), a triplex (3 storeys, at most
        300 m², with full automatic fire detection) and parkings. Without compartments in the model, a floor over
        the limit means the compartments are not known (no_data). Area: the net area of the spaces, a little under
        the gross area the KB uses."""
        art = self.art('compartment')
        single_storey = len(self.m['floors']) == 1 and self.R.get('single_storey_area')
        limit = int(self.R['single_storey_area'] if single_storey else self.R['compartment_area'])
        by_id = {s['id']: s for s in self.spaces}
        for c in self.comps.values():
            members = [by_id[sid] for sid in c['spaces'] if sid in by_id]
            if members and all(self.kind[s['id']] in ('parking', 'stairwell', 'shaft') for s in members):
                continue  # parkings may be any size; stairwells and shafts are no compartment of their own here
            rooms = [s for s in members if self.kind[s['id']] not in ('stairwell', 'parking', 'shaft')]
            area = sum(s.get('area') or 0 for s in rooms)
            floors = sorted({s['floor'] for s in rooms})
            if c['id'].startswith('floor-'):
                if area >= limit:
                    self.add('compartment_unknown', 'no_data', art, floors[0] if floors else None,
                             compartment=c['name'], area=round(area), limit=limit)
                continue
            if area >= limit:
                self.add('compartment_area', 'fail', art, floors[0] if floors else None, compartment=c['name'],
                         area=round(area), limit=limit)
            else:
                self.add('compartment_area', 'pass', art, floors[0] if floors else None, compartment=c['name'],
                         area=round(area), limit=limit)
            if len(floors) == 2:
                status = 'pass' if area < self.R['compartment_area'] else 'fail'
                self.add('compartment_storeys', status, art, floors[0], compartment=c['name'], storeys=2,
                         area=round(area), kind='duplex')
            elif len(floors) == 3:
                status = 'check' if area <= 300 else 'fail'
                self.add('compartment_storeys', status, art, floors[0], compartment=c['name'], storeys=3,
                         area=round(area), kind='triplex')
            elif len(floors) > 3:
                self.add('compartment_storeys', 'fail', art, floors[0], compartment=c['name'], storeys=len(floors),
                         area=round(area), kind='more')

    def _rated(self, items: List[Optional[bool]]) -> str:
        if any(v is False for v in items):
            return 'fail'
        if items and all(v is True for v in items):
            return 'pass'
        return 'no_data'

    def _door_side(self, door: Dict[str, Any], inside: set) -> Optional[bool]:
        """True when the door leaf opens into the given cells (a stairwell), False when it opens away from them,
        None when the swing is unknown or neither side is in them."""
        swing = door.get('swing')
        if not swing:
            return None
        x0, x1, y0, y1 = door['cells']
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        step = SWING_PROBE / self.gs
        ahead = (int(round(cx + swing[0] * step)), int(round(cy + swing[1] * step)))
        behind = (int(round(cx - swing[0] * step)), int(round(cy - swing[1] * step)))
        if ahead in inside and behind not in inside:
            return True
        if behind in inside and ahead not in inside:
            return False
        return None

    def _enclosure(self, s: Dict[str, Any], kind: str, wall_minutes: int, door_minutes: int, art: str,
                   closer: bool = False, swing_in: bool = False, min_width: Optional[float] = None,
                   door_art: Optional[str] = None):
        """Walls and doors around one stairwell or corridor: fire ratings, and for the doors the closer, the swing
        and the width when the annex asks for them."""
        if s.get('walls') is None or self.walls is None:
            self.add(f'{kind}_reconvert', 'no_data', art, s['floor'], s)
            return
        walls = [self.walls[i] for i in s['walls'] if 0 <= i < len(self.walls)]
        walls = [w for w in walls if not w.get('is_external')]
        results = [kb_rules.rating_meets(w.get('fire_rating'), wall_minutes) for w in walls]
        failing = [w['guid'] for w, ok in zip(walls, results) if ok is False]
        self.add(f'{kind}_walls', self._rated(results), art, s['floor'], s,
                 guids=failing or [w['guid'] for w, ok in zip(walls, results) if ok is None],
                 required=f"EI {wall_minutes}", walls=len(walls), rated=sum(1 for v in results if v is not None),
                 failing=len(failing))
        doors = [self.doors[g] for g in (s.get('doors') or []) if g in self.doors and not self.doors[g].get('is_external')]
        if not doors:
            return
        art = door_art or art
        results = [kb_rules.rating_meets(d.get('fire_rating'), door_minutes, door=True) for d in doors]
        failing = [d['guid'] for d, ok in zip(doors, results) if ok is False]
        self.add(f'{kind}_doors', self._rated(results), art, s['floor'], s,
                 guids=failing or [d['guid'] for d, ok in zip(doors, results) if ok is None],
                 required=f"EI1 {door_minutes}", doors=len(doors), rated=sum(1 for v in results if v is not None),
                 failing=len(failing))
        if closer:
            results = [d.get('self_closing') for d in doors]
            failing = [d['guid'] for d, v in zip(doors, results) if v is False]
            self.add(f'{kind}_closers', self._rated(results), art, s['floor'], s,
                     guids=failing or [d['guid'] for d, v in zip(doors, results) if v is None], doors=len(doors),
                     given=sum(1 for v in results if v is not None), failing=len(failing))
        if swing_in:
            inside = set(map(tuple, np.asarray(s.get('points') or [], dtype=np.int64).reshape(-1, 2).tolist()))
            results = [self._door_side(d, inside) for d in doors]
            failing = [d['guid'] for d, v in zip(doors, results) if v is False]
            not_hinged = [d['guid'] for d in doors if d.get('hinged') is False]
            status = 'fail' if failing or not_hinged else self._rated(results)
            self.add(f'{kind}_swing', status, art, s['floor'], s,
                     guids=failing + not_hinged or [d['guid'] for d, v in zip(doors, results) if v is None],
                     doors=len(doors), given=sum(1 for v in results if v is not None), failing=len(failing),
                     not_hinged=len(not_hinged))
        if min_width:
            widths = [d.get('width') for d in doors]
            failing = [d['guid'] for d, w in zip(doors, widths) if w is not None and w + WIDTH_TOLERANCE < min_width]
            known = [w for w in widths if w is not None]
            status = 'fail' if failing else ('pass' if len(known) == len(doors) else 'no_data')
            self.add(f'{kind}_door_width', status, art, s['floor'], s, guids=failing, doors=len(doors),
                     narrowest=round(min(known), 2) if known else None, limit=min_width)

    def stairwell_enclosures(self):
        """4.2.2.1 walls (LG, MG EI 60; HG EI 120); 4.2.2.3 doors EI1 30 (MG: self-closing, opening in the escape
        direction, at least 0.80 m wide; HG: the sas doors, the same)."""
        R = self.R
        if not any(self.kind[s['id']] == 'stairwell' for s in self.spaces):
            self.add('no_stairwells', 'no_data', self.art('stairwell_wall'), detected=self._unnamed())
        for s in self.spaces:
            if self.kind[s['id']] != 'stairwell':
                continue
            self._enclosure(s, 'stairwell', R['stairwell_wall'], R['stairwell_door'], self.art('stairwell_wall'),
                            closer=R['stairwell_door_self_closing'], swing_in=R['stairwell_door_swing'],
                            min_width=R['min_width'] if R['stairwell_door_swing'] else None,
                            door_art=self.art('stairwell_door'))

    def _unnamed(self) -> bool:
        """True when no space comes from an IfcSpace (all were found on the grid, so none has a name)."""
        return not any(s.get('source') == 'ifc' for s in self.spaces)

    def corridor_enclosures(self):
        """Walls EI 30 and access doors EI1 30 of evacuation routes (LG 4.4.1.2, MG and HG 4.4.3). Not required for
        compartments with day occupancy only under 1250 m² (LG, MG); the exemptions with sprinklers and full
        detection (and every HG exemption) depend on what the model does not show. A route on an evacuation level
        that counts as an exit (FireExit): EI 60 walls and self-closing EI1 30 doors (HG: EI 120 / EI1 60)."""
        R = self.R
        art = self.art('corridor')
        comp_of = {}
        for c in self.comps.values():
            for sid in c['spaces']:
                comp_of[sid] = c
        uses = {r['space_id']: r.get('use') for r in self.routes.values()}
        if not any(self.kind[s['id']] == 'route' for s in self.spaces):
            self.add('no_corridors', 'no_data', art, detected=self._unnamed())
        for s in self.spaces:
            if self.kind[s['id']] != 'route':
                continue
            if s.get('fire_exit') and s['floor'] in self.evacuation:
                self._enclosure(s, 'exit_route', R['exit_route_wall'], R['exit_route_door'], self.art('exit_kinds'),
                                closer=True)
                continue
            c = comp_of.get(s['id'])
            if c and self.cls in ('LG', 'MG') and (c.get('area') or 0) < 1250:
                comp_uses = [uses.get(sid) for sid in c['spaces']]
                if all(u == 'day' for u in comp_uses):
                    continue  # exempt
                if not any(u == 'night' for u in comp_uses):
                    self.add('corridor_exempt_unknown', 'check', art, s['floor'], s, compartment=c['name'],
                             area=round(c.get('area') or 0))
                    continue
            self._enclosure(s, 'corridor', R['corridor_wall'], R['corridor_door'], art)

    def stair_geometry(self):
        """4.2.3.1: riser at most 18 cm, tread at least 20 cm, slope at most 75 %; 4.2.3.2: width at least 0.80 m.
        Riser and tread from the IFC (Pset_StairFlightCommon), the width from the flight's footprint."""
        R = self.R
        art = self.art('stairs')
        for st in self.m.get('stairs') or []:
            riser, tread, width = st.get('riser'), st.get('tread'), st.get('width')
            problems = []
            if riser is not None and riser > R['stair_riser_max'] + 0.0005:
                problems.append('riser')
            if tread is not None and tread < R['stair_tread_min'] - 0.0005:
                problems.append('tread')
            slope = riser / tread if riser and tread else None
            if slope is not None and slope > R['stair_slope_max'] + 0.005:
                problems.append('slope')
            narrow = width is not None and width + 0.01 < R['min_width']
            band = self._tread_band(st)
            disagree = bool(band and tread) and not (band[0] - STAIR_TREAD_TOLERANCE <= tread <= band[1] + STAIR_TREAD_TOLERANCE)
            geo_tread = (band[0] if tread < band[0] else band[1]) if disagree else None
            if problems:
                # properties and shape disagree on the tread: a person decides (a riser over 18 cm fails regardless)
                status = 'check' if disagree and 'riser' not in problems else 'fail'
            elif riser is None or tread is None:
                status = 'no_data'
            elif narrow:
                status = 'check'   # the footprint width includes stringers and walls of the flight
            elif disagree and geo_tread < R['stair_tread_min']:
                status = 'check'   # the properties pass, the shape says the treads are too short
            else:
                status = 'pass'
                geo_tread = None
            if narrow:
                problems.append('width')
            cell = st['cell'] + [st['floor']] if st.get('cell') and st.get('floor') is not None else None
            self.add('stair', status, art, st.get('floor'), guids=[st.get('guid')], cell=cell, name=st.get('name') or '',
                     riser=round(riser, 3) if riser else None, tread=round(tread, 3) if tread else None,
                     slope=round(slope * 100) if slope else None, width=width, problems=problems,
                     **({'geo_tread': round(geo_tread, 3)} if geo_tread is not None else {}))

    @staticmethod
    def _tread_band(st: Dict[str, Any]) -> Optional[tuple]:
        """The treads the flight's going (the long side of its footprint) allows for its number of risers: going / n
        when the footprint takes in the top step, going / (n - 1) when it does not. The rise is not used: the
        flight's height includes the slab under the steps. None without the number of risers or the going."""
        n, run = st.get('risers'), st.get('run')
        if not n or n < 3 or not run:
            return None
        return run / n, run / (n - 1)

    def smoke_vents(self):
        """4.2.2.6: at the top of each inner stairwell an opening of at least 1 m² to the open air (LG: 0.5 m² for a
        stairwell serving at most two storeys of at most 300 m²). Looked for as a smoke vent element (by class or
        name) over the stairwell on its top floor; its area is not checked."""
        art = self.art('smoke_vent')
        vents = [e for e in self.m.get('equipment') or [] if e['kind'] == 'smoke_vent' and e.get('cell')]
        pf = self.pf
        labels, _ = pf._stair_groups()
        reach = int(np.ceil(3.0 / self.gs))
        evacuation = set(self.evacuation)
        for group, floors in pf._stairs_to_evacuation(evacuation).items():
            above = [f for f in floors if evacuation and f > max(evacuation)]
            if not above:
                continue
            top = max(floors)
            cells = np.argwhere(labels[top] == group)
            if len(cells) == 0:
                continue
            r0, c0 = cells.min(axis=0) - reach
            r1, c1 = cells.max(axis=0) + reach
            found = [v for v in vents if v.get('floor') in (top, top + 1)
                     and r0 <= v['cell'][0] <= r1 and c0 <= v['cell'][1] <= c1]
            cell = [int(cells[0][0]), int(cells[0][1]), top]
            if found:
                self.add('smoke_vent', 'pass', art, top, guids=[v['guid'] for v in found], cell=cell)
            else:
                self.add('smoke_vent', 'check' if vents else 'no_data', art, top, cell=cell, modelled=len(vents))

    def lighting_and_signs(self):
        """Safety lighting (6.5.4) and exit signs (4.5) modelled per floor. The KB names neither the places that need
        safety lighting (outside parkings) nor sign positions, so a floor without any is 'check', and a model with
        none at all is 'no_data'."""
        equipment = self.m.get('equipment') or []
        occupied = sorted({s['floor'] for s in self.spaces})
        for kind, key in (('emergency_light', 'lighting'), ('exit_sign', 'signage')):
            found = [e for e in equipment if e['kind'] == kind]
            art = self.art(key)
            if not found:
                self.add(kind, 'no_data', art)
                continue
            per_floor = {f: sum(1 for e in found if e.get('floor') == f) for f in occupied}
            missing = [f for f, n in per_floor.items() if n == 0]
            for f in missing:
                self.add(kind, 'check', art, f, count=0)
            self.add(kind, 'pass' if not missing else 'check', art, count=len(found),
                     floors=len(occupied) - len(missing), of=len(occupied))


def run_checks(project, pf, spaces, routes, comps, height_class, building, evacuation) -> Dict[str, Any]:
    checker = Checker(project, pf, spaces, routes, comps, height_class, building, evacuation)
    findings = checker.run()
    counts = {k: sum(1 for f in findings if f['status'] == k) for k in STATUS_ORDER}
    return {'findings': findings, 'counts': counts, 'kinds': checker.kind}
