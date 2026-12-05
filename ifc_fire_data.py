"""What the IFC says about fire safety beyond the grid: door ratings, closers, swing and width; wall ratings and which
spaces they bound; stair flight dimensions; safety equipment; and a readiness report of what the model holds.

Values are read as written. Placeholders ('0', '', 'none', '-') count as not given: a check needs positive evidence
to fail. Lengths in property sets are in project units and are scaled to metres here."""
import math
import os
import re
from collections import Counter
from typing import Any, Dict, List, Optional

import numpy as np
import ifcopenshell
import ifcopenshell.util.element
import ifcopenshell.util.placement
import ifcopenshell.util.unit

PLACEHOLDERS = {'', '0', 'none', 'n/a', 'na', '-', '--', 'nvt', 'n.v.t.', 'geen', 'aucun', 'aucune', 'unknown',
                'onbekend', 'nil', 'null', 'false', 'no', 'fire rating', 'firerating'}

# Equipment recognised by class, predefined type or name (Dutch, French, English; Lithuanian for the sample models).
EQUIPMENT_WORDS = {
    'emergency_light': re.compile(r"nood ?verl|nood ?licht|nood ?armatuur|veiligheids ?verl|evacuatie ?verl|"
                                  r"emergency ?(light|lum)|safety ?light|[ée]clairage de s[ée]curit[ée]|secours|"
                                  r"\bbaes\b|anti ?pani|avarin", re.IGNORECASE),
    'exit_sign': re.compile(r"pictogram|exit ?sign|nood ?uitgang|uitgang ?bord|vluchtweg ?(aand|bord)|"
                            r"evacuatie ?bord|sortie de secours|signal[ée]tique|signalisation|running ?man|"
                            r"\bexit\b|evakuac", re.IGNORECASE),
    'smoke_vent': re.compile(r"rook ?(luik|koepel|afvoer|klep|ventilat)|\brwa\b|smoke ?(vent|hatch|extract|outlet)|"
                             r"exutoire|d[ée]senfumage|d[uū]m[uų]", re.IGNORECASE),
    'extinguisher': re.compile(r"blus ?(toestel|apparaat)|brand ?blus|extinguisher|extincteur|haspel|hose ?reel|"
                               r"gesintuv", re.IGNORECASE),
}
EQUIPMENT_CLASSES = ['IfcLightFixture', 'IfcFlowTerminal', 'IfcBuildingElementProxy', 'IfcFurnishingElement',
                     'IfcSign', 'IfcWindow', 'IfcDamper', 'IfcFlowController', 'IfcDistributionControlElement',
                     'IfcAlarm', 'IfcFireSuppressionTerminal', 'IfcOpeningElement', 'IfcDiscreteAccessory']
# Door operation types that are not hinged doors (IFC2x3, IFC4, IFC4X3 names).
SLIDING_OPERATIONS = re.compile(r"SLIDING|FOLDING|ROLLINGUP|REVOLVING|LIFTING|SWING_FIXED", re.IGNORECASE)
STAIR_WORDS = re.compile(r"stair|trap|escalier|laipt|treppe|steps?\b", re.IGNORECASE)
WALL_CLASSES = ('IfcWall', 'IfcCurtainWall')


def unit_scale(ifc) -> float:
    try:
        return float(ifcopenshell.util.unit.calculate_unit_scale(ifc))
    except Exception:
        return 1.0


def rating(value: Any) -> Optional[str]:
    """A fire rating as written, or None for empty and placeholder values."""
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip()
    return None if text.lower() in PLACEHOLDERS else text


def boolean(value: Any) -> Optional[bool]:
    if isinstance(value, bool):
        return value
    if isinstance(value, str) and value.strip().lower() in ('true', 'yes', 'ja', 'oui', '1', '.t.'):
        return True
    if isinstance(value, str) and value.strip().lower() in ('false', 'no', 'nee', 'non', '0', '.f.'):
        return False
    return None


def length(value: Any, scale: float) -> Optional[float]:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v * scale if v > 0 else None


def operation_type(door) -> Optional[str]:
    op = getattr(door, 'OperationType', None)
    if op in (None, 'NOTDEFINED', 'USERDEFINED'):
        door_type = ifcopenshell.util.element.get_type(door)
        op = getattr(door_type, 'OperationType', None) if door_type is not None else op
    if op in (None, 'NOTDEFINED'):
        return None
    if op == 'USERDEFINED':
        return getattr(door, 'UserDefinedOperationType', None) or 'USERDEFINED'
    return str(op)


def _plan_items(representation):
    for item in representation.Items:
        if item.is_a('IfcMappedItem'):
            yield from _plan_items(item.MappingSource.MappedRepresentation)
        elif item.is_a('IfcGeometricSet') or item.is_a('IfcGeometricCurveSet'):
            yield from item.Elements
        else:
            yield item


def swing_from_plan(door, scale: float) -> Optional[np.ndarray]:
    """The side a hinged door opens to, as a world plan direction, from the swing arc of its 2D Plan representation
    (Revit and others draw one). The arc's middle lies on the side the leaf opens to; the door placement's local
    y axis does not say this by itself (the sample exporters put the arc on either side)."""
    if door.Representation is None or door.ObjectPlacement is None:
        return None
    plan = next((r for r in door.Representation.Representations
                 if r.RepresentationIdentifier in ('Plan', 'FootPrint', 'Annotation')), None)
    if plan is None:
        return None
    ys = []
    for item in _plan_items(plan):
        if not (item.is_a('IfcTrimmedCurve') and item.BasisCurve.is_a('IfcCircle')):
            continue
        try:
            t1 = next(float(t.wrappedValue) for t in item.Trim1 if t.is_a('IfcParameterValue'))
            t2 = next(float(t.wrappedValue) for t in item.Trim2 if t.is_a('IfcParameterValue'))
        except StopIteration:
            continue
        if not item.SenseAgreement:
            t1, t2 = t2, t1
        if t2 < t1:
            t2 += 360.0
        circle = item.BasisCurve
        centre = circle.Position.Location.Coordinates
        ref = getattr(circle.Position, 'RefDirection', None)
        angle0 = math.atan2(ref.DirectionRatios[1], ref.DirectionRatios[0]) if ref is not None else 0.0
        middle = math.radians((t1 + t2) / 2) + angle0
        ys.append(centre[1] + circle.Radius * math.sin(middle))
    if not ys:
        return None
    side = float(np.mean(ys))
    if abs(side) < 1e-6:
        return None
    matrix = ifcopenshell.util.placement.get_local_placement(door.ObjectPlacement)
    axis = np.asarray(matrix[:2, 1], dtype=float) * (1 if side > 0 else -1)
    norm = np.hypot(*axis)
    return axis / norm if norm > 1e-9 else None


def door_info(door, scale: float) -> Dict[str, Any]:
    psets = ifcopenshell.util.element.get_psets(door)
    common = psets.get('Pset_DoorCommon', {})
    op = operation_type(door)
    text = ' '.join(t for t in (door.Name, getattr(door, 'ObjectType', None)) if t)
    swing = None
    try:
        swing = swing_from_plan(door, scale)
    except Exception:
        swing = None
    hinged = None
    if op:
        hinged = not SLIDING_OPERATIONS.search(op)
    elif re.search(r"schuif|sliding|coulissant|draaideur|revolving|tambour|rolluik|sectional", text, re.IGNORECASE):
        hinged = False
    return {
        'fire_rating': rating(common.get('FireRating')),
        'self_closing': boolean(common.get('SelfClosing')),
        'operation': op,
        'hinged': hinged,
        'width': length(getattr(door, 'OverallWidth', None), scale),
        'swing': None if swing is None else [round(float(swing[0]), 4), round(float(swing[1]), 4)],
    }


def wall_info(wall) -> Dict[str, Any]:
    common = ifcopenshell.util.element.get_psets(wall).get('Pset_WallCommon', {})
    return {'guid': wall.GlobalId, 'name': wall.Name, 'fire_rating': rating(common.get('FireRating')),
            'is_external': boolean(common.get('IsExternal'))}


def stair_flight_info(flight, verts: Optional[np.ndarray], scale: float) -> Dict[str, Any]:
    """Riser and tread from Pset_StairFlightCommon (or the stair's Pset_StairCommon); width and rise from the
    geometry (the narrow side of the flight's footprint, the height it climbs)."""
    psets = ifcopenshell.util.element.get_psets(flight)
    own = psets.get('Pset_StairFlightCommon', {})
    parent = ifcopenshell.util.element.get_aggregate(flight)
    stair = ifcopenshell.util.element.get_psets(parent).get('Pset_StairCommon', {}) if parent is not None else {}
    common = {**stair, **{k: v for k, v in own.items() if v not in (None, '')}}
    risers = common.get('NumberOfRiser') or common.get('NumberOfRisers')
    out = {'guid': flight.GlobalId, 'name': flight.Name, 'stair': parent.GlobalId if parent is not None else None,
           'riser': length(common.get('RiserHeight'), scale), 'tread': length(common.get('TreadLength'), scale),
           'risers': int(risers) if isinstance(risers, (int, float)) and risers > 0 else None,
           'width': None, 'rise': None, 'z': None}
    if verts is not None and len(verts):
        from ifc_processing import door_rectangle  # the smallest rectangle around the footprint
        rect = door_rectangle(verts[:, :2])
        sides = sorted([float(np.hypot(*(rect[1] - rect[0]))), float(np.hypot(*(rect[3] - rect[0])))])
        out['width'] = round(sides[0], 3)
        out['run'] = round(sides[1], 3)   # the long side: the going of the flight, to compare with the properties
        out['rise'] = round(float(verts[:, 2].max() - verts[:, 2].min()), 3)
        out['z'] = float(verts[:, 2].min())
        out['xy'] = [float(verts[:, 0].mean()), float(verts[:, 1].mean())]
        if out['riser'] is None and out['risers'] and out['rise'] > 0.3:
            out['riser'] = round(out['rise'] / out['risers'], 4)
            out['riser_source'] = 'geometry'
    return out


def equipment_kind(element) -> Optional[str]:
    if element.is_a('IfcFireSuppressionTerminal'):
        return 'extinguisher'
    predefined = getattr(element, 'PredefinedType', None)
    element_type = ifcopenshell.util.element.get_type(element)
    type_predefined = getattr(element_type, 'PredefinedType', None) if element_type is not None else None
    if element.is_a('IfcLightFixture') and 'SECURITYLIGHTING' in (predefined, type_predefined):
        return 'emergency_light'
    if element.is_a('IfcSign'):
        return 'exit_sign'
    if element.is_a('IfcDamper') and str(predefined or type_predefined or '').startswith(('SMOKE', 'FIRESMOKE')):
        return 'smoke_vent'
    texts = [element.Name, getattr(element, 'ObjectType', None), getattr(element, 'Description', None)]
    if element_type is not None:
        texts += [element_type.Name, getattr(element_type, 'ElementType', None)]
    text = ' '.join(str(t) for t in texts if t)
    # windows and openings are only smoke vents; a sign is matched before a light ("sortie de secours")
    kinds = ('smoke_vent',) if element.is_a('IfcWindow') or element.is_a('IfcOpeningElement') else \
        ('smoke_vent', 'exit_sign', 'emergency_light', 'extinguisher')
    return next((kind for kind in kinds if EQUIPMENT_WORDS[kind].search(text)), None)


def scan_equipment(ifc, scale: float) -> List[Dict[str, Any]]:
    found, seen = [], set()
    for cls in EQUIPMENT_CLASSES:
        try:
            elements = ifc.by_type(cls)
        except RuntimeError:
            continue
        for element in elements:
            if element.id() in seen or element.ObjectPlacement is None:
                continue
            seen.add(element.id())
            kind = equipment_kind(element)
            if kind is None:
                continue
            try:
                matrix = ifcopenshell.util.placement.get_local_placement(element.ObjectPlacement)
            except Exception:
                continue
            x, y, z = (float(v) * scale for v in matrix[:3, 3])
            found.append({'kind': kind, 'guid': element.GlobalId, 'name': element.Name, 'class': element.is_a(),
                          'xyz': [x, y, z]})
    return found


def file_summary(ifc, path: str) -> Dict[str, Any]:
    """Schema, authoring tool, element counts and a guess at the discipline of one file."""
    def count(*classes):
        total = 0
        for cls in classes:
            try:
                total += len(ifc.by_type(cls))
            except RuntimeError:
                pass
        return total
    app = None
    try:
        apps = ifc.by_type('IfcApplication')
        if apps:
            app = ' '.join(str(t) for t in (apps[0].ApplicationFullName, apps[0].Version) if t)
    except RuntimeError:
        pass
    counts = {'walls': count('IfcWall', 'IfcCurtainWall'), 'doors': count('IfcDoor'), 'slabs': count('IfcSlab'),
              'stairs': count('IfcStair', 'IfcStairFlight'), 'spaces': count('IfcSpace'),
              'columns_beams': count('IfcColumn', 'IfcBeam'), 'proxies': count('IfcBuildingElementProxy'),
              'mep': count('IfcFlowSegment', 'IfcFlowFitting', 'IfcFlowTerminal'), 'storeys': count('IfcBuildingStorey')}
    if counts['doors'] or counts['spaces']:
        discipline = 'architecture'
    elif counts['mep'] > max(counts['walls'], counts['slabs']):
        discipline = 'services'
    elif counts['slabs'] or counts['columns_beams']:
        discipline = 'structure'
    else:
        discipline = 'other'
    return {'file': os.path.basename(str(path)), 'schema': ifc.schema, 'application': app, 'counts': counts,
            'discipline': discipline}


def readiness(processor) -> Dict[str, Any]:
    """Checks of what the model holds for the fire checks, each {'code', 'status': ok | warn | missing, 'params'}."""
    files = [file_summary(ifc, path) for ifc, path in zip(processor.files(), processor.file_paths)]
    checks = []

    def add(code, status, **params):
        checks.append({'code': code, 'status': status, 'params': params})

    doors = {d['guid']: d for d in processor.doors}  # one entry per door (a door on two floors is listed twice)
    n_doors = len(doors)
    if n_doors == 0:
        add('no_doors', 'missing', files=[f['file'] for f in files])
    else:
        external = sum(1 for d in doors.values() if d.get('is_external'))
        known = sum(1 for d in doors.values() if d.get('is_external') is not None)
        add('door_external', 'ok' if external else 'warn', external=external, known=known, total=n_doors)
        rated = sum(1 for d in doors.values() if d.get('fire_rating'))
        add('door_fire_rating', 'ok' if rated else 'warn', rated=rated, total=n_doors)
        closers = sum(1 for d in doors.values() if d.get('self_closing') is not None)
        add('door_self_closing', 'ok' if closers else 'warn', given=closers, total=n_doors)
        swings = sum(1 for d in doors.values() if d.get('swing'))
        add('door_swing', 'ok' if swings else 'warn', given=swings, total=n_doors)
    walls = processor.walls
    rated_walls = sum(1 for w in walls if w.get('fire_rating'))
    if processor.ifc_spaces:  # walls are only kept where they bound a space
        add('wall_fire_rating', 'ok' if rated_walls else 'warn', rated=rated_walls, total=len(walls))

    spaces = processor.ifc_spaces
    if not spaces:
        add('no_spaces', 'warn')
    else:
        with_use = sum(1 for s in spaces if s.get('use_source') == 'ifc')
        with_occ = sum(1 for s in spaces if s.get('occupancy') is not None)
        add('space_use', 'ok' if with_use == len(spaces) else 'warn', given=with_use, total=len(spaces))
        add('space_occupancy', 'ok' if with_occ else 'warn', given=with_occ, total=len(spaces))
    if processor.dropped_spaces:
        add('spaces_on_no_floor', 'warn', count=len(processor.dropped_spaces), names=processor.dropped_spaces[:10])
    source = processor.compartment_source
    add('compartments', 'ok' if source else 'warn', count=len(processor.compartments), source=source)

    stairs = [k for k, (_, t) in processor.targets.items() if t == 'stair']
    proxies = []
    for fi, ifc in enumerate(processor.files()):
        for p in ifc.by_type('IfcBuildingElementProxy'):
            text = ' '.join(t for t in (p.Name, getattr(p, 'ObjectType', None)) if t)
            if STAIR_WORDS.search(text) and (fi, p.id()) not in processor.targets:
                proxies.append(text[:60])
    if not stairs:
        add('no_stairs', 'missing' if len(processor.floors or []) > 1 else 'ok', proxies=len(proxies),
            examples=sorted(set(proxies))[:5])
    elif proxies:
        add('stair_proxies', 'warn', count=len(proxies), examples=sorted(set(proxies))[:5])
    flights = processor.stairs
    if flights:
        measured = sum(1 for s in flights if s.get('riser') and s.get('tread'))
        add('stair_dimensions', 'ok' if measured else 'warn', given=measured, total=len(flights))
    if processor.dropped_storeys:
        add('storeys_dropped', 'warn', names=processor.dropped_storeys[:10])
    if processor.skipped:
        add('skipped_elements', 'warn', counts=dict(processor.skipped))
    if len(files) > 1 and processor.file_bboxes:
        boxes = [b for b in processor.file_bboxes if b is not None]
        apart = []
        for i, a in enumerate(processor.file_bboxes):
            if a is None or i == 0 or processor.file_bboxes[0] is None:
                continue
            b = processor.file_bboxes[0]
            overlap = min(a[2], b[2]) - max(a[0], b[0]) > 0 and min(a[3], b[3]) - max(a[1], b[1]) > 0
            if not overlap:
                apart.append(files[i]['file'])
        add('files_aligned', 'warn' if apart else 'ok', apart=apart, count=len(boxes))
    kinds = Counter(e['kind'] for e in processor.equipment)
    add('equipment', 'ok' if kinds else 'warn', **{k: kinds.get(k, 0) for k in EQUIPMENT_WORDS})
    return {'files': files, 'checks': checks}
