"""Tests of the KB 7 July 1994 rules (kb_rules), the building checks (compliance) and the IDS / BCF exports.
Run from the repository root: python -m pytest tests"""
import io
import json
import os
import shutil
import sys
import tempfile
import zipfile

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import kb_rules  # noqa: E402
import ifc_fire_data  # noqa: E402

GS = 0.1
FLOOR, WALL, STAIR = 1, 2, 4


# ------------------------------------------------------------------ rules

@pytest.mark.parametrize('text, minutes, door, expected', [
    ('EI 60', 60, False, True), ('EI 30', 60, False, False), ('REI 120', 120, False, True), ('REI120', 60, False, True),
    ('EI1 30', 30, True, True), ('EI2 30', 30, True, False), ('EI 30', 30, True, True), ('E 30', 30, True, False),
    ('R 60', 60, False, False), ('Rf 1 h', 60, False, True), ('Rf 1/2 h', 60, False, False), ('Rf 1/2 h', 30, True, True),
    ('60', 60, False, None), ('30', 60, False, False), ('', 30, False, None), (None, 30, False, None),
    ('EI1 30-Sa C5', 30, True, True), ('EI 60', 120, False, False), ('NPD', 30, True, False), ('npd', 60, False, False),
])
def test_fire_ratings_are_read_in_en_13501_and_rf_forms(text, minutes, door, expected):
    assert kb_rules.rating_meets(text, minutes, door=door) is expected


def test_placeholder_ratings_count_as_no_data():
    for value in ('Fire Rating', 'FireRating', '0', '', '-', None):
        assert ifc_fire_data.rating(value) is None
    assert ifc_fire_data.rating('EI 60') == 'EI 60'


@pytest.mark.parametrize('persons, cls, expected', [
    (None, 'LG', 1), (99, 'LG', 1), (100, 'LG', 2), (499, 'LG', 2),
    (49, 'MG', 1), (50, 'MG', 2),
    (None, 'HG', 2), (10, 'HG', 2),
    (500, 'LG', 3), (999, 'MG', 3), (1000, 'HG', 4), (2500, 'LG', 5),
])
def test_number_of_exits_follows_2_2_1_per_height_class(persons, cls, expected):
    assert kb_rules.required_exits(persons, cls) == expected


@pytest.mark.parametrize('h, cls', [(None, None), (0, 'LG'), (9.99, 'LG'), (10, 'MG'), (25, 'MG'), (25.01, 'HG'), (96, 'HG')])
def test_height_class_limits_of_annex_1(h, cls):
    assert kb_rules.class_for_height(h) == cls


def test_building_height_from_the_occupied_floors():
    floors = [{'elevation': -3.0}, {'elevation': 0.0}, {'elevation': 3.5}, {'elevation': 7.0}, {'elevation': 10.5},
              {'elevation': 14.0}]
    b = kb_rules.building_height(floors, occupied=[0, 1, 2, 3, 4], evacuation=1)   # the roof (5) holds no spaces
    assert b['h'] == pytest.approx(10.5) and b['class'] == 'MG' and b['top'] == 4 and b['base'] == 1
    assert b['near_limit']                                                         # within 1 m of 10 m
    assert kb_rules.building_height(floors, occupied=[1, 2], evacuation=1)['class'] == 'LG'
    assert kb_rules.building_height(floors, occupied=[], evacuation=1)['h'] is None
    # georeferenced storeys: the relative elevation decides
    geo = [{'elevation': 100.0, 'relative_elevation': 0.0}, {'elevation': 128.0, 'relative_elevation': 28.0}]
    assert kb_rules.building_height(geo, occupied=[0, 1], evacuation=0)['class'] == 'HG'


def test_widths_in_passage_units_of_annex_1():
    assert kb_rules.width_units(1.2) == 2 and kb_rules.width_units(1.19) == 1 and kb_rules.width_units(0.8) == 1
    assert kb_rules.required_width(100, 0.01) == pytest.approx(1.2)    # 1.0 m, rounded up to 2 units
    assert kb_rules.required_width(30, 0.01) == pytest.approx(0.6)
    assert kb_rules.required_width(0, 0.01) == 0.0


def test_rules_per_class():
    assert kb_rules.rules('LG')['stairwell_wall'] == 60 and kb_rules.rules('HG')['stairwell_wall'] == 120
    assert not kb_rules.rules('LG')['stairwell_door_self_closing'] and kb_rules.rules('MG')['stairwell_door_self_closing']
    for cls in kb_rules.CLASSES:                                      # 4.4.1.1 is the same in the three annexes
        assert kb_rules.rules(cls)['dead_end'] == 15
        assert kb_rules.rules(cls)['distances']['daytime']['toEvacRoute'] == 30
        assert kb_rules.rules(cls)['distances']['nighttime']['toSecondExit'] == 60
    assert kb_rules.article('MG', 'exits').startswith('MG')


# ------------------------------------------------------------------ projects with synthetic floors

@pytest.fixture
def store(monkeypatch):
    import projects
    directory = tempfile.mkdtemp(prefix='kb_projects_')
    monkeypatch.setattr(projects, 'PROJECT_DIR', directory)
    s = projects.ProjectStore()
    yield s
    for p in s.projects.values():
        p.cancel_save()
    shutil.rmtree(directory, ignore_errors=True)


def runs(r0, r1, c0, c1):
    return [[r, c0, c1] for r in range(r0, r1 + 1)]


def make_project(store, grid, spaces, exits, floors=None, **meta):
    """One floor (or more) of codes, IfcSpaces as {name, runs, ...}, exits placed by hand."""
    floors = floors or [{'elevation': 0.0, 'height': 3.0, 'name': 'L0'}]
    ifc_spaces = [{'guid': f"g{i}", 'floor': 0, 'use': 'day', 'use_source': 'ifc', **s} for i, s in enumerate(spaces)]
    m = {'grid_size': GS, 'floors': floors, 'bbox': {'min_x': 0.0, 'min_y': 0.0, 'min_z': 0.0}, 'doors': [],
         'ifc_spaces': ifc_spaces, 'compartments': [], 'warnings': {}, **meta}
    p = store.create('t', m, [np.asarray(grid, dtype=np.uint8)])
    p.set_exits([[r, c, 0] for r, c in exits])
    return p


def walled(rows, cols):
    g = np.full((rows, cols), WALL, dtype=np.uint8)
    return g


def dead_ends(p):
    return [f for f in p.analyse()['findings'] if f['code'] == 'dead_end']


def test_corridor_with_exits_at_both_ends_has_no_dead_end(store):
    g = walled(24, 320)
    g[4:20, 1:319] = FLOOR
    p = make_project(store, g, [{'name': 'Corridor', 'runs': runs(4, 19, 1, 318)}], [(12, 6), (12, 313)])
    assert dead_ends(p) == []


def test_corridor_with_one_exit_is_a_dead_end_over_15_m(store):
    g = walled(24, 210)
    g[4:20, 1:201] = FLOOR
    p = make_project(store, g, [{'name': 'Corridor', 'runs': runs(4, 19, 1, 200)}], [(12, 6)])
    found = dead_ends(p)
    assert len(found) == 1 and found[0]['status'] == 'check' and found[0]['params']['single']
    assert 18 <= found[0]['params']['length'] <= 21


def test_short_corridor_with_one_exit_passes(store):
    g = walled(24, 130)
    g[4:20, 1:121] = FLOOR                                            # 12 m
    p = make_project(store, g, [{'name': 'Corridor', 'runs': runs(4, 19, 1, 120)}], [(12, 6)])
    assert dead_ends(p) == []


def test_stub_off_a_through_corridor_is_a_dead_end(store):
    g = walled(232, 320)
    g[4:20, 1:319] = FLOOR                                            # 30 m through corridor, exits at both ends
    g[20:221, 150:166] = FLOOR                                        # a 20 m stub off its middle
    spaces = [{'name': 'Corridor', 'runs': runs(4, 19, 1, 318)}, {'name': 'Corridor stub', 'runs': runs(20, 220, 150, 165)}]
    p = make_project(store, g, spaces, [(12, 6), (12, 313)])
    found = dead_ends(p)
    assert [f['space'] for f in found] == ['Corridor stub']
    assert not found[0]['params']['single'] and 18 <= found[0]['params']['length'] <= 23


def test_wide_hall_with_exits_at_both_ends_has_no_dead_end(store):
    g = walled(48, 320)
    g[4:44, 1:319] = FLOOR                                            # 4 m wide, 30 m long
    p = make_project(store, g, [{'name': 'Hall', 'runs': runs(4, 43, 1, 318)}], [(24, 6), (24, 313)])
    assert dead_ends(p) == []


def test_height_class_is_automatic_and_can_be_set_by_hand(store):
    g = walled(24, 130)
    g[4:20, 1:121] = FLOOR
    floors = [{'elevation': 0.0, 'height': 3.0, 'name': 'L0'}]
    p = make_project(store, g, [{'name': 'Office', 'runs': runs(4, 19, 1, 120)}], [(12, 6)], floors=floors)
    b = p.analyse()['building']
    assert b['class_used'] == 'LG' and not b['set']
    p.update_settings({'height_class': 'HG'})
    res = p.analyse()
    assert res['building']['class_used'] == 'HG' and res['building']['set'] and res['building']['class'] == 'LG'
    assert all(f['article'] is None or not f['article'].startswith('LG') for f in res['findings'])
    p.update_settings({'height_class': 'XX'})                        # not a class: back to automatic
    assert p.settings['height_class'] is None and p.analyse()['building']['class_used'] == 'LG'


def test_stairwell_of_an_older_project_without_walls_is_not_failed(store):
    g = walled(24, 130)
    g[4:20, 1:121] = FLOOR
    g[6:18, 60:100] = STAIR
    p = make_project(store, g, [{'name': 'Stairwell', 'runs': runs(4, 19, 1, 120), 'walls': None, 'doors': None}], [(12, 6)])
    findings = p.analyse()['findings']
    assert not any(f['status'] == 'fail' and f['code'].startswith('stairwell_') for f in findings)
    assert any(f['code'] == 'stairwell_reconvert' and f['status'] == 'no_data' for f in findings)


def test_stairwell_walls_are_checked_against_the_class(store):
    g = walled(24, 130)
    g[4:20, 1:121] = FLOOR
    g[6:18, 60:100] = STAIR
    walls = [{'guid': 'w1', 'name': 'W1', 'fire_rating': 'EI 60', 'is_external': False},
             {'guid': 'w2', 'name': 'W2', 'fire_rating': 'EI 30', 'is_external': False},
             {'guid': 'w3', 'name': 'W3', 'fire_rating': None, 'is_external': False}]
    p = make_project(store, g, [{'name': 'Stairwell', 'runs': runs(4, 19, 1, 120), 'walls': [0, 1, 2], 'doors': []}],
                     [(12, 6)], walls=walls)
    found = {f['code']: f for f in p.analyse()['findings']}
    assert found['stairwell_walls']['status'] == 'fail' and found['stairwell_walls']['guids'] == ['w2']
    p.update_settings({'height_class': 'HG'})                        # EI 120 needed: w1 falls short too
    found = {f['code']: f for f in p.analyse()['findings']}
    assert sorted(found['stairwell_walls']['guids']) == ['w1', 'w2']


def test_unnamed_spaces_say_which_checks_are_skipped(store):
    g = walled(24, 130)
    g[4:20, 1:121] = FLOOR
    p = make_project(store, g, [], [(12, 6)])                         # no IfcSpaces: a region found on the grid
    found = {f['code']: f for f in p.analyse()['findings']}
    assert found['no_stairwells']['status'] == 'no_data' and found['no_corridors']['status'] == 'no_data'
    assert 'no names' in found['no_corridors']['text']


def stair_finding(store, **flight):
    g = walled(24, 130)
    g[4:20, 1:121] = FLOOR
    stairs = [{'guid': 's1', 'name': 'S1', 'floor': 0, 'cell': [12, 50], 'width': 1.0, **flight}]
    p = make_project(store, g, [{'name': 'Office', 'runs': runs(4, 19, 1, 120)}], [(12, 6)], stairs=stairs)
    return next(f for f in p.analyse()['findings'] if f['code'] == 'stair')


def test_stair_fails_when_properties_and_shape_agree(store):
    # 17 risers of 20 cm over 3.4 m, 16 treads of 25 cm over 4.0 m
    f = stair_finding(store, riser=0.20, tread=0.25, risers=17, rise=3.4, run=4.0)
    assert f['status'] == 'fail' and 'geo_tread' not in f['params']


def test_stair_is_a_check_when_the_shape_disagrees_with_the_properties(store):
    # the properties say a 12 cm tread, the flight is 4.0 m long for 16 treads (25 cm)
    f = stair_finding(store, riser=0.18, tread=0.12, risers=17, rise=3.06, run=4.0)
    assert f['status'] == 'check' and f['params']['geo_tread'] == pytest.approx(4.0 / 17, abs=1e-3)
    assert "going gives about" in f['text']


def test_stair_that_passes_on_paper_but_not_in_shape_is_a_check(store):
    # the properties say 25 cm treads, the 2.8 m flight holds 17 risers: about 17 cm per tread
    f = stair_finding(store, riser=0.17, tread=0.25, risers=17, rise=2.9, run=2.8)
    assert f['status'] == 'check' and f['params']['geo_tread'] < 0.20


def test_parkings_have_no_distance_rules(store):
    g = walled(24, 610)
    g[4:20, 1:601] = FLOOR                                            # 60 m: far over every limit
    p = make_project(store, g, [{'name': 'Parking -1', 'runs': runs(4, 19, 1, 600)}], [(12, 6)])
    res = p.analyse()
    route = res['routes'][0]
    assert route['parking'] and not any(route['violations'].values())


# ------------------------------------------------------------------ files: grid round trip, IDS, BCF

def test_grid_file_keeps_walls_stairs_equipment_and_readiness(store):
    import projects
    g = walled(24, 130)
    g[4:20, 1:121] = FLOOR
    extra = {'walls': [{'guid': 'w1', 'name': 'W1', 'fire_rating': 'EI 60', 'is_external': False}],
             'stairs': [{'guid': 's1', 'name': 'S1', 'riser': 0.17, 'tread': 0.28, 'floor': 0, 'cell': [10, 10]}],
             'equipment': [{'kind': 'exit_sign', 'guid': 'e1', 'name': 'Exit', 'class': 'IfcSign', 'cell': [5, 5]}],
             'readiness': {'files': [], 'checks': [{'code': 'no_doors', 'status': 'warn', 'params': {}}]}}
    p = make_project(store, g, [{'name': 'Office', 'runs': runs(4, 19, 1, 120)}], [(12, 6)], **extra)
    data = json.loads(json.dumps(p.export_grid()))
    again = projects.project_from_grid_file(data)['meta']
    for key, value in extra.items():
        assert again[key] == value


def test_ids_lists_the_properties_the_checks_read():
    import exports
    from ifctester import ids
    xml = exports.ids_xml()
    spec = ids.from_string(xml)
    names = [s.name for s in spec.specifications]
    assert any('fire rating' in n.lower() and 'Door' in n for n in names)
    assert any('WallStandardCase' in n for n in names)                 # IDS matches entities exactly
    assert 'Pset_StairFlightCommon' in xml and 'OccupancyType' in xml


def test_bcf_has_a_topic_per_problem_with_viewpoint(store):
    import exports
    from bcf.bcfxml import load
    g = walled(24, 210)
    g[4:20, 1:201] = FLOOR
    stairs = [{'guid': '1abcdefghijklmnopqrstu', 'name': 'Steep stair', 'riser': 0.20, 'tread': 0.25, 'risers': 15,
               'width': 1.0, 'floor': 0, 'cell': [12, 50]}]
    p = make_project(store, g, [{'name': 'Corridor', 'runs': runs(4, 19, 1, 200)}], [(12, 6)], stairs=stairs)
    res = p.analyse()
    body = exports.bcf_zip(p, res, 'en')
    names = zipfile.ZipFile(io.BytesIO(body)).namelist()
    assert 'bcf.version' in names
    path = os.path.join(tempfile.mkdtemp(prefix='bcf_'), 'issues.bcf')
    with open(path, 'wb') as f:
        f.write(body)
    bcf_file = load(path)            # keep it: the topics read from its open zip
    topics = bcf_file.topics
    titles = [t.markup.topic.title for t in topics.values()]
    assert any('riser' in t for t in titles) and any('Dead end' in t or 'dead end' in t for t in titles)
    stair = next(t for t in topics.values() if 'riser' in t.markup.topic.title)
    vp = list(stair.viewpoints.values())[0].visualization_info
    assert [c.ifc_guid for c in vp.components.selection.component] == ['1abcdefghijklmnopqrstu']
    assert vp.perspective_camera is not None


def test_api_exports_ids_and_bcf(monkeypatch):
    import projects
    import app as app_module
    directory = tempfile.mkdtemp(prefix='kb_api_')
    monkeypatch.setattr(projects, 'PROJECT_DIR', directory)
    client = app_module.app.test_client()
    try:
        r = client.get('/api/ids')
        assert r.status_code == 200 and b'<specification' in r.data
        g = walled(24, 210)
        g[4:20, 1:201] = FLOOR
        from grid_codec import pack
        data = {'grids': pack([g]), 'grid_size': GS, 'floors': [{'elevation': 0.0, 'height': 3.0, 'name': 'L0'}],
                'bbox': {'min_x': 0.0, 'min_y': 0.0}, 'doors': [], 'ifc_spaces': []}
        r = client.post('/api/projects', data={'file': (io.BytesIO(json.dumps(data).encode()), 'g.json')},
                        content_type='multipart/form-data')
        pid = r.get_json()['project']['id']
        assert 'readiness' in client.get(f'/api/projects/{pid}').get_json()
        res = client.post(f'/api/projects/{pid}/analyse').get_json()
        assert res['building']['class_used'] == 'LG' and 'findings' in res and 'finding_counts' in res
        assert all('text' in f for f in res['findings'])
        bcf = client.get(f'/api/projects/{pid}/export/bcf?lang=nl')
        assert bcf.status_code == 200 and zipfile.ZipFile(io.BytesIO(bcf.data)).namelist()[0] == 'bcf.version'
        pdf = client.get(f'/api/projects/{pid}/export/pdf?lang=en')
        assert pdf.status_code == 200
    finally:
        for p in app_module.store.projects.values():
            p.cancel_save()
        app_module.store.projects.clear()
        shutil.rmtree(directory, ignore_errors=True)


def test_a_riser_over_18_cm_fails_even_when_the_going_disagrees(store):
    # a turning flight: its footprint's long side (2.0 m) is not its going, but 20 cm risers fail on their own
    f = stair_finding(store, riser=0.20, tread=0.185, risers=16, rise=3.04, run=2.0)
    assert f['status'] == 'fail' and 'geo_tread' in f['params']


def test_output_is_english_whatever_language_is_asked(store):
    import i18n
    g = walled(24, 130)
    g[4:20, 1:121] = FLOOR
    p = make_project(store, g, [], [(12, 6)])
    p.update_settings({'language': 'nl'})                            # an older project set to Dutch
    res = p.analyse()
    english = {f['code']: i18n.finding_text('en', f) for f in res['findings']}
    assert res['language'] == 'en' and all(f['text'] == english[f['code']] for f in res['findings'])
    assert res['not_checked'] == i18n.not_checked('en', 'LG')
    assert i18n.output_language('fr') == 'en'
