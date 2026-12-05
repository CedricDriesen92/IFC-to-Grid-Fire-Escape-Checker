"""Figures of KB 7 July 1994 (basisnormen, coordinated text v3.0 of 20 May 2022) per height class.

Annex 1 (terminology) gives the classes; annex 2/1 (LG), 3/1 (MG) and 4/1 (HG) the rules for buildings whose
application was filed from 1 December 2012. Each figure carries the article it comes from; a check cites only an
article that states it. Not in these annexes, so not checked as KB rules: a general door swing rule, sliding or
revolving doors, where safety lighting goes (outside parkings), what "opposite zones" means geometrically, and how a
dead end is measured."""
import math
import re
from typing import Any, Dict, List, Optional

CLASSES = ('LG', 'MG', 'HG')
ANNEX = {'LG': '2/1', 'MG': '3/1', 'HG': '4/1'}
# Annex 1, 1.2.2: LG h < 10 m, MG 10 m <= h <= 25 m, HG h > 25 m.
LOW_LIMIT, HIGH_LIMIT = 10.0, 25.0
# Within this of a class limit the automatic class is flagged: h is a proxy (see building_height).
HEIGHT_MARGIN = 1.0

COMMON = {
    # 4.4.1.1, the same in the three annexes (metres).
    'distances': {'daytime': {'toEvacRoute': 30, 'toNearestExit': 45, 'toSecondExit': 80},
                  'nighttime': {'toEvacRoute': 20, 'toNearestExit': 30, 'toSecondExit': 60}},
    'dead_end': 15.0,                 # 4.4.1.1
    'min_width': 0.80,                # 4.4.1.1 routes and doors; 4.2.3.2 stairs
    'unit': 0.60,                     # annex 1, 5.6.3 doorgangseenheid
    'width_per_person': {'route': 0.01, 'stair_down': 0.0125, 'stair_up': 0.02},  # annex 1, 5.6.5
    'compartment_area': 2500.0,       # 2.1
    'stair_riser_max': 0.18,          # 4.2.3.1
    'stair_tread_min': 0.20,          # 4.2.3.1 (at every point; 0.24 m on the walking line for spiral stairs)
    'stair_slope_max': 0.75,          # 4.2.3.1 (37 degrees)
    'smoke_vent_area': 1.0,           # 4.2.2.6
    'corridor_wall': 30, 'corridor_door': 30,          # EI 30 / EI1 30 (LG 4.4.1.2; MG, HG 4.4.3)
}

RULES: Dict[str, Dict[str, Any]] = {
    'LG': {**COMMON,
           'single_storey_area': 3500.0,   # 2.1: one-compartment single-storey building, length <= 90 m
           'stairwell_wall': 60,           # 4.2.2.1 EI 60
           'stairwell_door': 30,           # 4.2.2.3 EI1 30 (self-closing not stated)
           'stairwell_door_self_closing': False,
           'stairwell_door_swing': False,
           'exit_route_wall': 60,          # 4.4.1.2: an evacuation route on an evacuation level counted as exit
           'exit_route_door': 30,
           'between_stairwells': None,
           'articles': {'exits': '2.2.1', 'zones': '2.2.2', 'distances': '4.4.1.1', 'exit_kinds': '4.4.1.2',
                        'corridor': '4.4.1.2', 'stairwell_wall': '4.2.2.1', 'stairwell_door': '4.2.2.3',
                        'stairs': '4.2.3.1', 'stair_width': '4.2.3.2', 'smoke_vent': '4.2.2.6',
                        'compartment': '2.1', 'signage': '4.5', 'lighting': '6.5.4', 'width': '4.4.1.1'}},
    'MG': {**COMMON,
           'single_storey_area': None,
           'stairwell_wall': 60,           # 4.2.2.1 EI 60
           'stairwell_door': 30,           # 4.2.2.3 self-closing EI1 30, opens in the escape direction, >= 0.80 m
           'stairwell_door_self_closing': True,
           'stairwell_door_swing': True,
           'exit_route_wall': 60,          # 4.4.2
           'exit_route_door': 30,
           'between_stairwells': 60.0,     # 4.4.3: walk between stairwell entrances < 60 m
           'articles': {'exits': '2.2.1', 'zones': '2.2.2', 'distances': '4.4.1.1', 'exit_kinds': '4.4.1.2',
                        'corridor': '4.4.3', 'stairwell_wall': '4.2.2.1', 'stairwell_door': '4.2.2.3',
                        'stairs': '4.2.3.1', 'stair_width': '4.2.3.2', 'smoke_vent': '4.2.2.6',
                        'compartment': '2.1', 'signage': '4.5', 'lighting': '6.5.4', 'width': '4.4.1.1',
                        'between_stairwells': '4.4.3'}},
    'HG': {**COMMON,
           'single_storey_area': None,
           'stairwell_wall': 120,          # 4.2.2.1 EI 120
           'stairwell_door': 30,           # 4.2.2.3 sas with self-closing EI1 30 doors opening in the escape direction
           'stairwell_door_self_closing': True,
           'stairwell_door_swing': True,
           'exit_route_wall': 120,         # 4.4.2
           'exit_route_door': 60,
           'between_stairwells': 60.0,     # 4.4.3: between the entrances of the stairwell sasses < 60 m
           'articles': {'exits': '2.2.1', 'zones': '2.2.2', 'distances': '4.4.1.1', 'exit_kinds': '4.4.1.2',
                        'corridor': '4.4.3', 'stairwell_wall': '4.2.2.1', 'stairwell_door': '4.2.2.3',
                        'stairs': '4.2.3.1', 'stair_width': '4.2.3.2', 'smoke_vent': '4.2.2.6',
                        'compartment': '2.1', 'signage': '4.5', 'lighting': '6.5.4', 'width': '4.4.1.1',
                        'between_stairwells': '4.4.3'}},
}


def rules(height_class: Optional[str]) -> Dict[str, Any]:
    return RULES.get(height_class or 'LG', RULES['LG'])


def article(height_class: Optional[str], key: str) -> str:
    """'LG 4.4.1.1' and the like."""
    cls = height_class if height_class in RULES else 'LG'
    return f"{cls} {RULES[cls]['articles'].get(key, '')}".strip()


def required_exits(occupancy: Optional[float], height_class: Optional[str] = 'LG') -> int:
    """2.2.1. LG: 1 below 100 persons, 2 from 100 to 499. MG: 2 from 50 to 499; below 50 one exit only when a facade
    opening or terrace reachable by the fire brigade's ladders exists, which a model does not show, so 1 is used and
    the case is flagged by the caller. HG: always at least 2. From 500 persons on (all classes): 2 + n, n the whole
    number immediately greater than occupancy / 1000."""
    cls = height_class if height_class in RULES else 'LG'
    if occupancy is not None and occupancy >= 500:
        return 2 + int(occupancy // 1000) + 1
    if cls == 'HG':
        return 2
    threshold = 50 if cls == 'MG' else 100
    if occupancy is None or occupancy < threshold:
        return 1
    return 2


def class_for_height(h: Optional[float]) -> Optional[str]:
    if h is None:
        return None
    if h < LOW_LIMIT:
        return 'LG'
    if h <= HIGH_LIMIT:
        return 'MG'
    return 'HG'


def building_height(floors: List[Dict[str, Any]], occupied: List[int], evacuation: Optional[int]) -> Dict[str, Any]:
    """h of annex 1, 1.2.1, approximated: the level of the highest occupied floor minus the level of the evacuation
    floor. The KB measures to the lowest road usable by fire engines around the building, which the model does not
    show, and leaves out a top storey of technical rooms only; occupied floors are those holding spaces.
    Returns h, the class it gives, the two floors used and whether h is within HEIGHT_MARGIN of a class limit."""
    if not floors or evacuation is None or not occupied:
        return {'h': None, 'class': None, 'top': None, 'base': evacuation, 'near_limit': False}

    def level(i):
        rel = floors[i].get('relative_elevation')
        return float(rel) if rel is not None else float(floors[i].get('elevation', 0))
    top = max(occupied, key=level)
    h = max(0.0, level(top) - level(evacuation))
    near = any(abs(h - limit) <= HEIGHT_MARGIN for limit in (LOW_LIMIT, HIGH_LIMIT))
    return {'h': round(h, 2), 'class': class_for_height(h), 'top': top, 'base': evacuation, 'near_limit': near}


# ------------------------------------------------------------------ fire ratings

_MINUTES = re.compile(r"(\d+(?:[.,]\d+)?)\s*(h|u|uur|hour|hours|heure|heures|min|')?", re.IGNORECASE)


def parse_rating(text: Optional[str]) -> Optional[Dict[str, Any]]:
    """A fire rating string as {'criteria': {'R', 'E', 'I'} subset, 'i_class': 1 | 2 | None, 'minutes': int}, or
    None when it cannot be read. Reads EN 13501-2 classes (EI 60, REI 90, EI1 30-Sa C5, EI2 30) and the old Belgian
    Rf (Rf 1 h, Rf 1/2 h, Rf 30 min), taken as EI of that duration."""
    if not text:
        return None
    t = str(text).strip().upper().replace(',', '.')
    m = re.search(r"\bRF\s*(\d+)\s*/\s*(\d+)\s*(H|U)", t)
    if m:
        return {'criteria': {'E', 'I'}, 'i_class': None, 'minutes': int(round(60 * int(m.group(1)) / int(m.group(2))))}
    m = re.search(r"\bRF\s*(\d+(?:\.\d+)?)\s*(H|U|UUR|MIN|')?", t)
    if m:
        value = float(m.group(1))
        unit = (m.group(2) or 'H')
        minutes = value * 60 if unit in ('H', 'U', 'UUR') else value
        return {'criteria': {'E', 'I'}, 'i_class': None, 'minutes': int(round(minutes))}
    # the I index (EI1, EI2) is only taken when the rest still is a standard duration: "EI120" is EI 120, not EI1 20
    m = re.search(r"\b(R?E?I?W?M?)([12])??\s*[- ]?\s*(15|20|30|45|60|90|120|180|240|360)\b", t)
    if m and m.group(1):
        letters = set(m.group(1)) & {'R', 'E', 'I'}
        if letters:
            return {'criteria': letters, 'i_class': int(m.group(2)) if m.group(2) else None,
                    'minutes': int(m.group(3))}
    m = re.fullmatch(r"(\d{2,3})\s*(MIN|M|')?", t)
    if m:  # a bare number of minutes: the class is not said
        return {'criteria': set(), 'i_class': None, 'minutes': int(m.group(1))}
    return None


def rating_meets(text: Optional[str], minutes: int, door: bool = False) -> Optional[bool]:
    """True when the rating gives E and I for at least minutes (EI or REI; for a door EI1, or EI without an index);
    False when it is readable and falls short (fewer minutes, no I, or EI2 on a door); None when it is missing or
    unreadable, or a bare number of minutes (the criteria are not said)."""
    if text is not None and str(text).strip().upper() == 'NPD':
        return False   # no performance determined: stated to have no fire resistance
    parsed = parse_rating(text)
    if parsed is None:
        return None
    if not parsed['criteria']:
        return None if parsed['minutes'] >= minutes else False
    if not {'E', 'I'} <= parsed['criteria']:
        return False
    if door and parsed['i_class'] == 2:
        return False
    return parsed['minutes'] >= minutes


def width_units(width: float, unit: float = 0.60) -> int:
    """Annex 1, 5.6.6: whole passage units in a usable width (a little tolerance for rounding of the model)."""
    return int(math.floor(width / unit + 1e-6))


def required_width(persons: float, per_person: float, unit: float = 0.60) -> float:
    """Annex 1, 5.6.5-5.6.7: btr, bt = persons x per_person rounded up to whole passage units."""
    bt = persons * per_person
    return unit * math.ceil(bt / unit - 1e-9) if bt > 0 else 0.0
