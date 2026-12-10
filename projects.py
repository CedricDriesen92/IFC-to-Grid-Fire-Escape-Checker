"""Projects kept on the server: the grids of one model with its settings, edits (undo/redo), analysis results and
background conversion jobs. Each project is saved under uploads/projects/<id>/ and reloaded on demand."""
import json
import os
import re
import shutil
import threading
import time
import traceback
import uuid
from typing import Any, Dict, List, Optional

import numpy as np

import compliance
import i18n
import kb_rules
from grid_codec import CODES, NAMES, to_codes, pack
from grid_management import GridManager, buffer_floor
from pathfinding import Pathfinder, check_escape_route_rules, detect_exits_with_note, evacuation_levels

PROJECT_DIR = os.path.join('uploads', 'projects')
ANALYSIS_VERSION = 2  # physical stairwell identities for exit counts, second routes and widths
UNDO_LIMIT = 200
SAVE_DELAY = 2.0  # seconds after the last change
# Projects kept in memory: a large model's walking graph and results take gigabytes, so projects not used for
# IDLE_SECONDS, and the least recently used beyond MAX_LOADED, are saved and dropped (reloaded on the next request).
MAX_LOADED = 3
IDLE_SECONDS = 15 * 60
JOB_KEEP_SECONDS = 10 * 60  # finished jobs (and their results) are forgotten after this

DEFAULT_SETTINGS = {
    'wall_buffer': None,         # cells; the clear width is 2 * wall_buffer cells (default: 0.80 m, see Project)
    'allow_diagonal': True,
    'minimize_cost': False,
    'space_source': 'ifc',       # 'ifc' (IfcSpaces, detected where none) or 'detected'
    'include_empty': False,
    'occupancy': None,           # default occupancy of a compartment without its own (persons)
    'require_second_exit': False,
    'stairs_as_exits': True,
    'language': 'en',
    'height_class': None,        # 'LG', 'MG' or 'HG'; None: from the building height (annex 1, 1.2)
}
# Space names of a storey of technical rooms only, which annex 1, 1.2.1 leaves out of the height.
TECHNICAL_WORDS = re.compile(r"techn|machine|install|hvac|ventilat|lift|elevator|ascenseur|schacht|shaft|gaine|"
                             r"\bdak\b|roof|toiture|stookplaats|chauffer", re.IGNORECASE)


def _now() -> float:
    return time.time()


class Project:
    def __init__(self, pid: str, name: str, meta: Dict[str, Any], codes: List[np.ndarray],
                 settings: Optional[Dict[str, Any]] = None, overrides: Optional[Dict[str, Any]] = None,
                 exits: Optional[List[List[int]]] = None, created: Optional[float] = None):
        self.id = pid
        self.root = PROJECT_DIR      # where this project is saved, fixed when it is created or loaded
        self.name = name
        self.meta = meta
        self.codes = [np.ascontiguousarray(c, dtype=np.uint8) for c in codes]
        self.settings = {**DEFAULT_SETTINGS, **(settings or {})}
        if self.settings['wall_buffer'] is None:   # 0.80 m clear width (LG 4.4.1.1) at any grid size
            self.settings['wall_buffer'] = max(1, round(0.4 / float(meta['grid_size'])))
        self.overrides = {'use': {}, 'occupancy': {}, **(overrides or {})}
        self.exits = exits            # None: detected; else exits placed by hand
        self.created = created or _now()
        self.updated = self.created
        self.undo: List[Dict[str, Any]] = []
        self.redo: List[Dict[str, Any]] = []
        self.lock = threading.RLock()
        self.results: Optional[Dict[str, Any]] = None
        self._pathfinder: Optional[Pathfinder] = None
        self.exit_note: Optional[Dict[str, Any]] = None  # what to check about the detected exits
        self._save_timer: Optional[threading.Timer] = None
        self.buffered = [buffer_floor(c, self.settings['wall_buffer']) for c in self.codes]

    # ------------------------------------------------------------------ state

    @property
    def directory(self) -> str:
        return os.path.join(self.root, self.id)

    def cancel_save(self) -> None:
        if self._save_timer is not None:
            self._save_timer.cancel()

    def summary(self) -> Dict[str, Any]:
        return {'id': self.id, 'name': self.name, 'floors': len(self.codes), 'created': self.created,
                'updated': self.updated, 'source': self.meta.get('source_file')}

    def state(self) -> Dict[str, Any]:
        """Everything the app needs to show and edit the project."""
        with self.lock:
            meta = {k: v for k, v in self.meta.items() if k not in ('ifc_spaces',)}
            return {
                **self.summary(),
                'meta': meta,
                'ifc_space_count': len(self.meta.get('ifc_spaces') or []),
                'readiness': self.readiness(i18n.output_language()),
                'settings': self.settings,
                'overrides': self.overrides,
                'exits': self.exits,
                'original': pack(self.codes),
                'buffered': pack(self.buffered),
                'can_undo': bool(self.undo),
                'can_redo': bool(self.redo),
                'results': self.results,
            }

    def readiness(self, lang: str) -> Optional[Dict[str, Any]]:
        """What the model gives the checks (from the conversion), in words; None for older projects and grid files."""
        report = self.meta.get('readiness')
        if not report:
            return None
        return {'files': report.get('files') or [],
                'checks': [{**c, 'text': i18n.readiness_text(lang, c)} for c in report.get('checks') or []]}

    def _changed(self, analysis_stale: bool = True) -> None:
        self.updated = _now()
        self._pathfinder = None
        if analysis_stale and self.results is not None:
            self.results['stale'] = True
        self.save_soon()

    # ------------------------------------------------------------------ edits

    def edit(self, floor: int, cells: List[List[int]], cell_type: str) -> Dict[str, Any]:
        """Set cells of one floor to a type; returns the cells that changed in the original and buffered grids."""
        with self.lock:
            grid = self.codes[floor]
            cells = np.asarray(cells, dtype=np.int64).reshape(-1, 2)
            inside = (cells[:, 0] >= 0) & (cells[:, 0] < grid.shape[0]) & (cells[:, 1] >= 0) & (cells[:, 1] < grid.shape[1])
            cells = np.unique(cells[inside], axis=0)
            code = CODES[cell_type]
            old = grid[cells[:, 0], cells[:, 1]] if len(cells) else np.empty(0, np.uint8)
            changed = old != code
            cells, old = cells[changed], old[changed]
            if len(cells) == 0:
                return self._diff(floor, cells, None)
            grid[cells[:, 0], cells[:, 1]] = code
            self.undo.append({'floor': floor, 'cells': cells, 'old': old, 'new': np.full(len(cells), code, np.uint8)})
            del self.undo[:-UNDO_LIMIT]
            self.redo.clear()
            diff = self._rebuffer(floor, cells)
            self._changed()
            return diff

    def fill(self, floor: int, row: int, col: int, cell_type: str) -> Dict[str, Any]:
        """Flood fill (4-connected) from a cell with a type."""
        from scipy import ndimage
        with self.lock:
            grid = self.codes[floor]
            if not (0 <= row < grid.shape[0] and 0 <= col < grid.shape[1]):
                return self._diff(floor, np.empty((0, 2), np.int64), None)
            labels, _ = ndimage.label(grid == grid[row, col])
            cells = np.argwhere(labels == labels[row, col])
            return self.edit(floor, cells.tolist(), cell_type)

    def undo_last(self, redo: bool = False) -> Optional[Dict[str, Any]]:
        with self.lock:
            source, target = (self.redo, self.undo) if redo else (self.undo, self.redo)
            if not source:
                return None
            step = source.pop()
            values = step['new'] if redo else step['old']
            grid = self.codes[step['floor']]
            grid[step['cells'][:, 0], step['cells'][:, 1]] = values
            target.append(step)
            diff = self._rebuffer(step['floor'], step['cells'])
            self._changed()
            return diff

    def _rebuffer(self, floor: int, cells: np.ndarray) -> Dict[str, Any]:
        before = self.buffered[floor]
        after = buffer_floor(self.codes[floor], self.settings['wall_buffer'])
        self.buffered[floor] = after
        return self._diff(floor, cells, np.argwhere(after != before))

    def _diff(self, floor: int, cells: np.ndarray, buffered_cells: Optional[np.ndarray]) -> Dict[str, Any]:
        grid = self.codes[floor]
        buffered = self.buffered[floor]
        out = {'floor': floor,
               'original': [[int(r), int(c), int(grid[r, c])] for r, c in cells],
               'buffered': [] if buffered_cells is None else [[int(r), int(c), int(buffered[r, c])] for r, c in buffered_cells],
               'can_undo': bool(self.undo), 'can_redo': bool(self.redo)}
        return out

    def floors_action(self, action: str, floor: int) -> None:
        with self.lock:
            if action == 'add':
                self.codes.append(np.zeros_like(self.codes[0]))
                last = self.meta['floors'][-1]
                self.meta['floors'].append({'elevation': last['elevation'] + last.get('height', 3.0),
                                            'height': last.get('height', 3.0), 'name': f"Level {len(self.codes) - 1}"})
            elif action == 'remove':
                if not 0 < floor < len(self.codes):
                    raise ValueError("Cannot remove this floor")
                del self.codes[floor]
                del self.meta['floors'][floor]
                # rooms, doors and exits of the removed floor go; those above move down one floor
                def shifted(items, key):
                    return [{**i, key: i[key] - 1 if i[key] > floor else i[key]} for i in items or [] if i.get(key) != floor]
                self.meta['ifc_spaces'] = shifted(self.meta.get('ifc_spaces'), 'floor')
                self.meta['doors'] = shifted(self.meta.get('doors'), 'floor')
                self.meta['stairs'] = shifted(self.meta.get('stairs'), 'floor')
                self.meta['equipment'] = shifted(self.meta.get('equipment'), 'floor')
                if self.exits is not None:
                    self.exits = [[r, c, f - 1 if f > floor else f] for r, c, f in self.exits if f != floor]
            elif action == 'clear':
                self.codes[floor].fill(0)
            else:
                raise ValueError(f"Unknown floor action {action}")
            self.undo.clear()
            self.redo.clear()
            self.buffered = [buffer_floor(c, self.settings['wall_buffer']) for c in self.codes]
            self._changed()

    def update_settings(self, changes: Dict[str, Any]) -> bool:
        """Returns True when the buffered grids changed (the app reloads them)."""
        with self.lock:
            rebuffer = 'wall_buffer' in changes and int(changes['wall_buffer']) != self.settings['wall_buffer']
            for key, value in changes.items():
                if key == 'height_class' and value not in kb_rules.CLASSES:
                    value = None  # automatic, from the storey heights
                if key in DEFAULT_SETTINGS:
                    self.settings[key] = value
            if rebuffer:
                self.settings['wall_buffer'] = int(self.settings['wall_buffer'])
                self.buffered = [buffer_floor(c, self.settings['wall_buffer']) for c in self.codes]
            self._changed()
            return rebuffer

    def update_overrides(self, use: Optional[Dict[str, Any]] = None, occupancy: Optional[Dict[str, Any]] = None) -> None:
        with self.lock:
            for key, value in (use or {}).items():
                if value in ('day', 'night'):
                    self.overrides['use'][key] = value
                else:
                    self.overrides['use'].pop(key, None)
            for key, value in (occupancy or {}).items():
                if value in (None, ''):
                    self.overrides['occupancy'].pop(key, None)
                else:
                    self.overrides['occupancy'][key] = float(value)
            self.updated = _now()
            if self.results is not None:
                self.results['stale'] = True
            self.save_soon()

    def set_exits(self, exits: Optional[List[List[int]]]) -> None:
        with self.lock:
            self.exits = [list(map(int, e)) for e in exits] if exits is not None else None
            self._changed()

    # --------------------------------------------------------------- analysis

    def pathfinder(self) -> Pathfinder:
        if self._pathfinder is None:
            m = self.meta
            pf = Pathfinder(self.codes, self.buffered, m['grid_size'], m['floors'], m['bbox'],
                            bool(self.settings['allow_diagonal']), bool(self.settings['minimize_cost']))
            pf.create_graph()
            self._pathfinder = pf
        return self._pathfinder

    def spaces(self) -> List[Dict[str, Any]]:
        m = self.meta
        gm = GridManager(self.buffered, m['grid_size'], m['floors'], m['bbox'])
        return gm.detect_spaces(bool(self.settings['include_empty']), m.get('ifc_spaces'), self.settings['space_source'])

    def detected_exits(self) -> List[List[int]]:
        m = self.meta
        exits, self.exit_note = detect_exits_with_note(self.buffered, m['grid_size'], m['floors'], m['bbox'],
                                                       m.get('doors'), self.codes)
        return [list(e) for e in exits]

    def building(self, spaces: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Height h (annex 1, 1.2.1, approximated: see kb_rules.building_height) and the class it gives, from the
        floors that hold spaces: IfcSpaces, or detected regions on a floor with doors (a roof slab has none). A top
        floor whose spaces are all technical rooms is left out."""
        floors = self.meta['floors']
        by_floor: Dict[int, List[Dict[str, Any]]] = {}
        for s in spaces:
            by_floor.setdefault(s['floor'], []).append(s)
        occupied = []
        for f, items in by_floor.items():
            if any(s.get('source') == 'ifc' for s in items):
                occupied.append(f)
            elif f < len(self.codes) and (self.codes[f] == CODES['door']).any():
                occupied.append(f)
        occupied.sort()
        if len(occupied) > 1:
            top = occupied[-1]
            names = [s['name'] for s in by_floor[top] if s.get('source') == 'ifc']
            if names and all(TECHNICAL_WORDS.search(n) for n in names):
                occupied = occupied[:-1]
        evacuation = evacuation_levels(floors)
        info = kb_rules.building_height(floors, occupied, evacuation[0] if evacuation else None)
        chosen = self.settings.get('height_class')
        info['set'] = chosen in kb_rules.CLASSES
        info['class_used'] = chosen if info['set'] else (info['class'] or 'LG')
        return info

    def compartments(self, spaces: List[Dict[str, Any]], height_class: str = 'LG') -> Dict[str, Any]:
        """Fire compartments: those of the IFC (IfcSpatialZone / IfcZone), else one per floor (LG 2.1: a compartment
        is one storey high). Occupancy: set in the app, else the zone's, else the sum of its spaces', else the
        project default."""
        floors = self.meta['floors']
        zones = self.meta.get('compartments') or []
        of_space = {}
        comps: Dict[str, Dict[str, Any]] = {}
        for z in zones:
            comps[z['id']] = {'id': z['id'], 'name': z['name'], 'zone_occupancy': z.get('occupancy'), 'spaces': []}
            for guid in z['spaces']:
                of_space[guid] = z['id']
        for s in spaces:
            cid = of_space.get(s.get('guid'))
            if cid is None:
                cid = f"floor-{s['floor']}"
                if cid not in comps:
                    comps[cid] = {'id': cid, 'name': f"{floors[s['floor']].get('name') or s['floor']}", 'zone_occupancy': None, 'spaces': []}
            comps[cid]['spaces'].append(s)
            s['compartment'] = cid
        default = self.settings.get('occupancy')
        out = {}
        for cid, c in comps.items():
            space_occ = [s.get('occupancy') for s in c['spaces'] if s.get('occupancy') is not None]
            if cid in self.overrides['occupancy']:
                occ, source = self.overrides['occupancy'][cid], 'set'
            elif c['zone_occupancy'] is not None:
                occ, source = float(c['zone_occupancy']), 'ifc zone'
            elif space_occ:
                occ, source = float(sum(space_occ)), 'ifc spaces'
            elif default not in (None, ''):
                occ, source = float(default), 'default'
            else:
                occ, source = None, None
            area = sum(s.get('area') or 0 for s in c['spaces'])
            needed = max(kb_rules.required_exits(occ, height_class), 2 if self.settings['require_second_exit'] else 1)
            out[cid] = {'id': cid, 'name': c['name'], 'occupancy': occ, 'occupancy_source': source, 'needed': needed,
                        'area': area, 'estimate_s10': int(np.ceil(area / 10)) if area else None,
                        'spaces': [s['id'] for s in c['spaces']]}
        return out

    def analyse(self, progress=None) -> Dict[str, Any]:
        """Run the checks; progress(fraction, message), if given, hears each step (as the IFC conversion does)."""
        report = progress or (lambda fraction, message: None)
        with self.lock:
            t0 = time.time()
            lang = i18n.output_language(self.settings.get('language'))
            report(0.0, "Finding the spaces")
            spaces = self.spaces()
            building = self.building(spaces)
            cls = building['class_used']
            comps = self.compartments(spaces, cls)
            report(0.1, "Finding the exits")
            exits = self.exits if self.exits is not None else self.detected_exits()
            if self._pathfinder is None:
                report(0.15, "Building the walking graph")
            pf = self.pathfinder()
            with_second = any(c['needed'] >= 2 for c in comps.values())
            routes = pf.calculate_escape_routes(spaces, exits, bool(self.settings['stairs_as_exits']), with_second,
                                                self.meta.get('doors'), lambda f, m: report(0.25 + 0.7 * f, m))
            report(0.9, "Checking the rules")
            codes = np.stack(self.codes)
            for space, route in zip(spaces, routes):
                use = self.overrides['use'].get(space['id']) or space.get('use')
                source = 'set' if space['id'] in self.overrides['use'] else space.get('use_source')
                comp = comps[space['compartment']]
                kind = compliance.space_kind(space, codes)
                route.update({'space_id': space['id'], 'use': use, 'use_source': source, 'compartment': comp['id'],
                              'floor': space['floor'], 'area': space.get('area'), 'needed': comp['needed'],
                              'kind': kind, 'parking': kind == 'parking'})
                route['violations'] = check_escape_route_rules(route, pf.grid_size, False, None, use, lang,
                                                               comp['needed'], cls)
            report(0.93, "Checking walls, doors, stairs and equipment")
            checks = compliance.run_checks(self, pf, spaces, routes, comps, cls, building,
                                           evacuation_levels(self.meta['floors']))
            for f in checks['findings']:
                f['text'] = i18n.finding_text(lang, f)
            exit_cells = [{'cell': list(map(int, e)), 'kind': 'outside'} for e in exits]
            self.results = {
                'spaces': [{k: v for k, v in s.items() if k not in ('points', 'cells')} for s in spaces],
                'routes': routes,
                'exits': exit_cells,
                'exits_detected': self.exits is None,
                'exits_note': self.exit_note if self.exits is None else None,
                'compartments': list(comps.values()),
                'building': building,
                'findings': checks['findings'],
                'finding_counts': checks['counts'],
                'not_checked': i18n.not_checked(lang, cls),
                'language': lang,
                'seconds': round(time.time() - t0, 2),
                'analysis_version': ANALYSIS_VERSION,
                'stale': False,
            }
            return self.results

    def routes_in(self, lang: str) -> List[Dict[str, Any]]:
        """The last results' routes with their messages in another language (no new analysis)."""
        results = self.results or self.analyse()
        if lang == results.get('language'):
            return results['routes']
        gs = self.meta['grid_size']
        cls = (results.get('building') or {}).get('class_used', 'LG')
        return [{**r, 'violations': check_escape_route_rules(r, gs, False, None, r.get('use'), lang, r.get('needed'),
                                                             cls)}
                for r in results['routes']]

    def find_path(self, start: Dict[str, int], goals: List[Dict[str, int]]) -> Dict[str, Any]:
        with self.lock:
            pf = self.pathfinder()
            path, lengths = pf.find_path(start, goals)
            return {'path': path, 'path_lengths': lengths}

    def attach_ifc(self, path: str) -> None:
        """The IFC to add the routes to, for a project loaded from a grid file."""
        with self.lock:
            os.makedirs(self.directory, exist_ok=True)
            target = os.path.join(self.directory, 'model.ifc')
            shutil.copyfile(path, target)
            self.meta['ifc_file'] = target
            self.meta['ifc_files'] = [target]
            self.save()

    # ---------------------------------------------------------------- exports

    def export_grid(self) -> Dict[str, Any]:
        m = self.meta
        return {'grids': pack(self.codes), 'grid_size': m['grid_size'], 'floors': m['floors'], 'bbox': m['bbox'],
                'unit_size': 1.0, 'doors': m.get('doors', []), 'ifc_spaces': m.get('ifc_spaces', []),
                'compartments': m.get('compartments', []), 'original_ifc_filename': m.get('source_file'),
                'walls': m.get('walls'), 'stairs': m.get('stairs', []), 'equipment': m.get('equipment', []),
                'readiness': m.get('readiness'),
                'settings': self.settings, 'overrides': self.overrides, 'exits': self.exits}

    # ------------------------------------------------------------------- disk

    def save_soon(self) -> None:
        if self._save_timer is not None:
            self._save_timer.cancel()
        self._save_timer = threading.Timer(SAVE_DELAY, self.save)
        self._save_timer.daemon = True
        self._save_timer.start()

    def save_now_if_pending(self) -> None:
        """Save at once when a save is waiting (before the project is dropped from memory), and keep the results."""
        if self._save_timer is not None and self._save_timer.is_alive():
            self._save_timer.cancel()
            self.save()
        if self.results is not None:
            os.makedirs(self.directory, exist_ok=True)
            tmp = os.path.join(self.directory, 'results.tmp.json')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(self.results, f)
            os.replace(tmp, os.path.join(self.directory, 'results.json'))

    def save(self) -> None:
        with self.lock:
            os.makedirs(self.directory, exist_ok=True)
            np.savez_compressed(os.path.join(self.directory, 'grids.tmp.npz'), *self.codes)
            os.replace(os.path.join(self.directory, 'grids.tmp.npz'), os.path.join(self.directory, 'grids.npz'))
            state = {'id': self.id, 'name': self.name, 'meta': self.meta, 'settings': self.settings,
                     'overrides': self.overrides, 'exits': self.exits, 'created': self.created, 'updated': self.updated}
            tmp = os.path.join(self.directory, 'project.tmp.json')
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(state, f)
            os.replace(tmp, os.path.join(self.directory, 'project.json'))

    @classmethod
    def load(cls, pid: str) -> 'Project':
        directory = os.path.join(PROJECT_DIR, pid)
        with open(os.path.join(directory, 'project.json'), encoding='utf-8') as f:
            state = json.load(f)
        with np.load(os.path.join(directory, 'grids.npz')) as data:
            codes = [data[f'arr_{i}'] for i in range(len(data.files))]
        project = cls(state['id'], state['name'], state['meta'], codes, state.get('settings'), state.get('overrides'),
                      state.get('exits'), state.get('created'))
        project.updated = state.get('updated', project.created)
        results_path = os.path.join(directory, 'results.json')
        if os.path.isfile(results_path):   # kept when the project was dropped from memory
            try:
                with open(results_path, encoding='utf-8') as f:
                    saved = json.load(f)
                    if isinstance(saved, dict) and saved.get('analysis_version') == ANALYSIS_VERSION:
                        project.results = saved
            except (OSError, ValueError):
                project.results = None
            os.remove(results_path)
        return project


class ProjectStore:
    def __init__(self):
        self.projects: Dict[str, Project] = {}
        self.used: Dict[str, float] = {}
        self.order: Dict[str, int] = {}   # use counter: breaks ties of equal times (the clock ticks in ~15 ms steps)
        self._tick = 0
        self.lock = threading.Lock()

    def _touch(self, pid: str) -> None:
        """Mark a project used and drop others from memory: idle ones, and the least recently used beyond
        MAX_LOADED. A project busy in another thread (its lock held: an analysis running) stays."""
        now = _now()
        self._tick += 1
        self.used[pid] = now
        self.order[pid] = self._tick
        loaded = len(self.projects)
        for _, used, other in sorted((self.order.get(p, 0), t, p) for p, t in self.used.items() if p != pid):
            if loaded <= MAX_LOADED and now - used < IDLE_SECONDS:
                continue
            project = self.projects.get(other)
            if project is None:
                self.used.pop(other, None)
                self.order.pop(other, None)
                continue
            if not project.lock.acquire(blocking=False):
                continue
            try:
                project.save_now_if_pending()
            finally:
                project.lock.release()
            del self.projects[other]
            del self.used[other]
            self.order.pop(other, None)
            loaded -= 1

    def create(self, name: str, meta: Dict[str, Any], codes: List[np.ndarray], settings=None, overrides=None,
               exits=None, ifc_path: Optional[str] = None, ifc_paths: Optional[List[str]] = None) -> Project:
        pid = uuid.uuid4().hex[:12]
        project = Project(pid, name, meta, codes, settings, overrides, exits)
        os.makedirs(project.directory, exist_ok=True)
        paths = ifc_paths or ([ifc_path] if ifc_path else [])
        if paths:
            targets = []
            for i, path in enumerate(paths):
                target = os.path.join(project.directory, 'model.ifc' if len(paths) == 1 else f'model_{i}.ifc')
                shutil.copyfile(path, target)
                targets.append(target)
            project.meta['ifc_file'] = targets[0]
            project.meta['ifc_files'] = targets
        project.save()
        with self.lock:
            self.projects[pid] = project
            self._touch(pid)
        return project

    def get(self, pid: str) -> Project:
        with self.lock:
            if pid not in self.projects:
                if not os.path.isfile(os.path.join(PROJECT_DIR, pid, 'project.json')):
                    raise KeyError(pid)
                self.projects[pid] = Project.load(pid)
            self._touch(pid)
            return self.projects[pid]

    def list(self) -> List[Dict[str, Any]]:
        out = []
        if os.path.isdir(PROJECT_DIR):
            for pid in os.listdir(PROJECT_DIR):
                path = os.path.join(PROJECT_DIR, pid, 'project.json')
                if not os.path.isfile(path):
                    continue
                try:
                    with open(path, encoding='utf-8') as f:
                        state = json.load(f)
                    out.append({'id': pid, 'name': state['name'], 'floors': len(state['meta']['floors']),
                                'created': state.get('created'), 'updated': state.get('updated'),
                                'source': state['meta'].get('source_file')})
                except Exception:
                    continue
        return sorted(out, key=lambda p: p.get('updated') or 0, reverse=True)


def project_from_grid_file(data: Dict[str, Any]) -> Dict[str, Any]:
    """meta and codes from a saved grid JSON (packed or nested names)."""
    codes = to_codes(data['grids'])
    meta = {'grid_size': float(data['grid_size']) * float(data.get('unit_size') or 1.0), 'floors': data['floors'],
            'bbox': data['bbox'], 'doors': data.get('doors', []), 'ifc_spaces': data.get('ifc_spaces', []),
            'compartments': data.get('compartments', []), 'warnings': data.get('warnings', {}),
            'walls': data.get('walls'), 'stairs': data.get('stairs', []), 'equipment': data.get('equipment', []),
            'readiness': data.get('readiness'),
            'source_file': data.get('original_ifc_filename')}
    return {'meta': meta, 'codes': codes, 'settings': data.get('settings'), 'overrides': data.get('overrides'),
            'exits': data.get('exits')}


class Jobs:
    """Background jobs (IFC conversion) with progress."""

    def __init__(self):
        self.jobs: Dict[str, Dict[str, Any]] = {}
        self.lock = threading.Lock()

    def start(self, work, description: str) -> str:
        jid = uuid.uuid4().hex[:12]
        job = {'id': jid, 'status': 'running', 'progress': 0.0, 'message': description, 'result': None, 'error': None,
               'started': _now(), 'finished': None}
        with self.lock:
            for old in [k for k, j in self.jobs.items() if j['finished'] and _now() - j['finished'] > JOB_KEEP_SECONDS]:
                del self.jobs[old]
            self.jobs[jid] = job

        def progress(fraction: float, message: str) -> None:
            job['progress'] = round(float(fraction), 3)
            job['message'] = message

        def run():
            try:
                job['result'] = work(progress)
                job['status'] = 'done'
                job['progress'] = 1.0
            except Exception as e:  # reported to the app
                traceback.print_exc()
                job['status'] = 'error'
                job['error'] = str(e)
            job['finished'] = _now()

        threading.Thread(target=run, daemon=True).start()
        return jid

    def get(self, jid: str) -> Dict[str, Any]:
        with self.lock:
            job = self.jobs.get(jid)
        if job is None:
            raise KeyError(jid)
        return {k: v for k, v in job.items()}
