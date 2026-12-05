"""Exports beside the PDF: an IDS file of the information the checks read from a model, and the findings as BCF 2.1
issues (one topic per finding or space with a problem, with the elements selected and a camera over the spot)."""
import io
import uuid
import zipfile
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from xml.sax.saxutils import escape

import numpy as np

import i18n

IDS_VERSIONS = ['IFC2X3', 'IFC4']
# A fire rating the checks can read: an EN 13501-2 class (EI 60, REI 120, EI1 30-Sa C5), an old Rf value (Rf 1 h),
# or NPD (no performance determined) for an element without one. Placeholders such as 'Fire Rating' or '0' do not
# match.
RATING_PATTERN = r"((R|E|RE|REI|EI|EW|REW|RW)[12]? ?[0-9]+.*)|([Rr][Ff] ?[0-9].*)|(NPD)"
SUBTYPES = {'IFCWALL': [('IFCWALLSTANDARDCASE', ('IFC2X3', 'IFC4'))], 'IFCDOOR': [('IFCDOORSTANDARDCASE', ('IFC4',))]}


def requirements_ids():
    """The information requirements of the checks, as an ifctester Ids (IDS 1.0)."""
    from ifctester import ids
    spec_ids = ids.Ids(title="Escape route checks, KB 7 July 1994 (basisnormen)",
                       description="Information an IFC model needs for the escape route checks of annexes 2/1, 3/1 "
                                   "and 4/1: doors, walls, spaces and stairs. Fire compartments (2.1, 2.2) are read "
                                   "from IfcZone or IfcSpatialZone groups, or from a space property named "
                                   "'Compartment'; without either each storey counts as one.",
                       author="escape-route-checker@example.org", purpose="Fire safety design check",
                       version="1.0", date=datetime.now().strftime('%Y-%m-%d'))

    def spec(name, entity, requirements, description, versions=None, min_occurs=0, predefined=None):
        versions = versions or IDS_VERSIONS
        # IDS 1.0 matches the entity exactly, so the standard-case subtypes get their own specification
        variants = [(entity, versions)] + [(sub, [v for v in versions if v in subversions])
                                           for sub, subversions in SUBTYPES.get(entity, [])]
        for ent, vers in variants:
            if not vers:
                continue
            label = name if ent == entity else f"{name} ({ent[3:].title().replace('standardcase', 'StandardCase')})"
            s = ids.Specification(name=label, ifcVersion=vers, description=description, minOccurs=min_occurs)
            s.applicability.append(ids.Entity(name=ent, predefinedType=predefined))
            for r in requirements:
                s.requirements.append(r)
            spec_ids.specifications.append(s)

    P = ids.Property
    rating = ids.Restriction(options={'pattern': RATING_PATTERN}, base='string')
    spec("Doors say whether they lead outside", "IFCDOOR",
         [P(propertySet="Pset_DoorCommon", baseName="IsExternal", dataType="IFCBOOLEAN")],
         "Exits on the evacuation level are doors to the open air (4.4.1.2).")
    spec("Doors have a fire rating", "IFCDOOR",
         [P(propertySet="Pset_DoorCommon", baseName="FireRating", dataType="IFCLABEL", value=rating,
            instructions="EN 13501-2 class such as EI1 30 or EI1 60; NPD for doors without one. Stairwell doors "
                         "need EI1 30 (4.2.2.3), doors to evacuation routes EI1 30 (LG 4.4.1.2, MG/HG 4.4.3).")],
         "Fire resistance of stairwell and corridor doors.")
    spec("Doors say whether they close by themselves", "IFCDOOR",
         [P(propertySet="Pset_DoorCommon", baseName="SelfClosing", dataType="IFCBOOLEAN")],
         "MG and HG stairwell doors are self-closing (4.2.2.3).")
    spec("Walls have a fire rating", "IFCWALL",
         [P(propertySet="Pset_WallCommon", baseName="FireRating", dataType="IFCLABEL", value=rating,
            instructions="EN 13501-2 class such as EI 60 or REI 120; NPD for walls without one. Stairwells "
                         "EI 60 (LG, MG) or EI 120 (HG), evacuation routes EI 30.")],
         "Fire resistance of the walls around stairwells and evacuation routes.")
    spec("Walls say whether they are external", "IFCWALL",
         [P(propertySet="Pset_WallCommon", baseName="IsExternal", dataType="IFCBOOLEAN")],
         "Outside walls are left out of the enclosure checks.")
    spec("Spaces have a name", "IFCSPACE", [ids.Attribute(name="LongName")],
         "Corridors, halls, stairwells, shafts and parkings are recognised by name (or FireExit).")
    spec("Spaces have an occupancy type", "IFCSPACE",
         [P(propertySet="Pset_SpaceOccupancyRequirements", baseName="OccupancyType", dataType="IFCLABEL",
            instructions="'Night occupancy' for rooms with sleeping occupants (annex 1, 1.16), anything else is "
                         "day occupancy.")],
         "Day or night occupancy sets the distance limits (4.4.1.1).")
    spec("Spaces have an occupancy number", "IFCSPACE",
         [P(propertySet="Pset_SpaceOccupancyRequirements", baseName="OccupancyNumber", dataType="IFCCOUNTMEASURE",
            cardinality="optional",
            instructions="Persons; else the compartment's occupancy is set in the app (S/10 or S/3, annex 1, 1.6.2).")],
         "Occupancy sets the number of exits (2.2.1) and their width (annex 1, 5.6).")
    spec("Evacuation routes and stairwells are marked", "IFCSPACE",
         [P(propertySet="Pset_SpaceFireSafetyRequirements", baseName="FireExit", dataType="IFCBOOLEAN",
            cardinality="optional")],
         "FireExit TRUE marks a protected evacuation route or a stairwell (4.4.1.2).", versions=['IFC4'])
    spec("Stair flights have riser and tread", "IFCSTAIRFLIGHT",
         [P(propertySet="Pset_StairFlightCommon", baseName="RiserHeight", dataType="IFCPOSITIVELENGTHMEASURE"),
          P(propertySet="Pset_StairFlightCommon", baseName="TreadLength", dataType="IFCPOSITIVELENGTHMEASURE")],
         "Riser at most 18 cm, tread at least 20 cm, slope at most 75 % (4.2.3.1).")
    spec("Storeys have an elevation", "IFCBUILDINGSTOREY", [ids.Attribute(name="Elevation")],
         "Floors, the evacuation level and the building height (annex 1, 1.2.1).")
    spec("Safety lighting is modelled", "IFCLIGHTFIXTURE", [], "Safety lighting (6.5.4).", versions=['IFC4'],
         min_occurs=1, predefined="SECURITYLIGHTING")
    return spec_ids


def ids_xml() -> str:
    return requirements_ids().to_string()


# ------------------------------------------------------------------ BCF

def _guid() -> str:
    return str(uuid.uuid4())


def _snapshot(codes: List[np.ndarray], floor: int, cell, grid_size: float) -> Optional[bytes]:
    """A plan around the spot (about 30 m across), walls dark, doors brown, stairs yellow, a red ring on the spot."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    grid = codes[floor]
    half = int(15 / grid_size)
    r, c = int(cell[0]), int(cell[1])
    r0, r1 = max(r - half, 0), min(r + half, grid.shape[0])
    c0, c1 = max(c - half, 0), min(c + half, grid.shape[1])
    crop = grid[r0:r1, c0:c1]
    palette = np.array([[255, 255, 255], [229, 209, 229], [20, 20, 20], [155, 107, 95], [225, 193, 105], [60, 60, 60]],
                       dtype=np.uint8)
    rgb = palette[np.clip(crop, 0, len(palette) - 1)]
    image = Image.fromarray(np.transpose(rgb, (1, 0, 2))[::-1])  # x to the right, y up
    scale = max(1, int(600 / max(image.size)))
    image = image.resize((image.size[0] * scale, image.size[1] * scale), Image.NEAREST)
    draw = ImageDraw.Draw(image)
    px, py = (r - r0 + 0.5) * scale, (c1 - c - 0.5) * scale
    radius = max(8, int(1.0 / grid_size * scale))
    draw.ellipse([px - radius, py - radius, px + radius, py + radius], outline=(220, 30, 30), width=4)
    out = io.BytesIO()
    image.save(out, format='PNG')
    return out.getvalue()


def _viewpoint(guid: str, guids: List[str], point: Optional[List[float]]) -> str:
    parts = [f'<?xml version="1.0" encoding="UTF-8"?>\n<VisualizationInfo Guid="{guid}">']
    parts.append('<Components>')
    if guids:
        parts.append('<Selection>' + ''.join(f'<Component IfcGuid="{escape(g)}"/>' for g in guids) + '</Selection>')
    parts.append('<Visibility DefaultVisibility="true"/>')
    parts.append('</Components>')
    if point is not None:
        x, y, z = point
        parts.append('<PerspectiveCamera>'
                     f'<CameraViewPoint><X>{x:.3f}</X><Y>{y - 12:.3f}</Y><Z>{z + 14:.3f}</Z></CameraViewPoint>'
                     '<CameraDirection><X>0</X><Y>0.6</Y><Z>-0.8</Z></CameraDirection>'
                     '<CameraUpVector><X>0</X><Y>0.8</Y><Z>0.6</Z></CameraUpVector>'
                     '<FieldOfView>60</FieldOfView></PerspectiveCamera>')
    parts.append('</VisualizationInfo>')
    return ''.join(parts)


def _markup(topic: Dict[str, Any], viewpoint_guid: str, has_snapshot: bool, created: str) -> str:
    labels = ''.join(f'<Labels>{escape(l)}</Labels>' for l in topic['labels'] if l)
    snapshot = '<Snapshot>snapshot.png</Snapshot>' if has_snapshot else ''
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<Markup>'
            f'<Topic Guid="{topic["guid"]}" TopicType="Issue" TopicStatus="Open">'
            f'<Title>{escape(topic["title"][:250])}</Title>'
            f'<Priority>{escape(topic["priority"])}</Priority>{labels}'
            f'<CreationDate>{created}</CreationDate><CreationAuthor>Escape Route Checker</CreationAuthor>'
            f'<Description>{escape(topic["description"])}</Description>'
            f'</Topic>'
            f'<Viewpoints Guid="{viewpoint_guid}"><Viewpoint>viewpoint.bcfv</Viewpoint>{snapshot}</Viewpoints>'
            f'</Markup>')


def bcf_zip(project, results: Dict[str, Any], lang: str = 'en', statuses=('fail', 'check')) -> bytes:
    """Findings with these statuses, and spaces whose routes break a rule, as BCF 2.1 topics."""
    meta = project.meta
    floors = meta['floors']
    gs = float(meta['grid_size'])
    bbox = meta['bbox']

    def world(cell) -> Optional[List[float]]:
        if cell is None or len(cell) < 3 or not 0 <= int(cell[2]) < len(floors):
            return None
        return [bbox['min_x'] + (cell[0] + 0.5) * gs, bbox['min_y'] + (cell[1] + 0.5) * gs,
                float(floors[int(cell[2])].get('elevation', 0)) + 1.0]

    topics = []
    floor_name = lambda f: (floors[f].get('name') or str(f)) if f is not None and 0 <= f < len(floors) else ''  # noqa: E731
    for f in results.get('findings') or []:
        if f['status'] not in statuses:
            continue
        text = i18n.finding_text(lang, f)
        where = ', '.join(t for t in (f.get('space'), floor_name(f.get('floor'))) if t)
        topics.append({'guid': _guid(), 'title': (f"{where}: " if where else '') + text,
                       'description': f"{text}\n{f.get('article') or ''} ({i18n.t(lang, 'status_' + f['status'])})",
                       'labels': [f.get('article'), f['code']], 'priority': 'Major' if f['status'] == 'fail' else 'Normal',
                       'guids': f.get('guids') or [], 'cell': f.get('cell')})
    space_guids = {s['id']: s.get('guid') for s in results.get('spaces') or []}
    for r in project.routes_in(lang):
        problems = [m for items in r['violations'].values() for m in items]
        if not problems:
            continue
        point = r.get('furthest_point')
        cell = list(point) if point is not None else None
        topics.append({'guid': _guid(), 'title': f"{r['space_name']}, {floor_name(r.get('floor'))}: {problems[0]}",
                       'description': '\n'.join(problems), 'labels': ['4.4.1.1', 'route'], 'priority': 'Major',
                       'guids': [g for g in [space_guids.get(r['space_id'])] if g], 'cell': cell})
    created = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S+00:00')
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('bcf.version', '<?xml version="1.0" encoding="UTF-8"?>\n'
                                  '<Version VersionId="2.1"><DetailedVersion>2.1</DetailedVersion></Version>')
        z.writestr('project.bcfp', f'<?xml version="1.0" encoding="UTF-8"?>\n<ProjectExtension>'
                                   f'<Project ProjectId="{_guid()}"><Name>{escape(project.name)}</Name></Project>'
                                   f'<ExtensionSchema></ExtensionSchema></ProjectExtension>')
        for t in topics:
            vp = _guid()
            snapshot = None
            if t['cell'] is not None and len(t['cell']) >= 3:
                snapshot = _snapshot(project.codes, int(t['cell'][2]), t['cell'], gs)
            z.writestr(f"{t['guid']}/markup.bcf", _markup(t, vp, snapshot is not None, created))
            z.writestr(f"{t['guid']}/viewpoint.bcfv", _viewpoint(vp, t['guids'], world(t['cell'])))
            if snapshot is not None:
                z.writestr(f"{t['guid']}/snapshot.png", snapshot)
    return out.getvalue()
