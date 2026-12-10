"""Texts of the rule messages and the PDF report in English, Dutch and French."""
from typing import Any, Optional

LANGUAGES = ('en', 'nl', 'fr')
# Reports, BCF issues and screen texts are English only for now; the Dutch and French texts stay for later.
OUTPUT_LANGUAGE = 'en'


def output_language(requested: Optional[str] = None) -> str:
    """The language of all output, whatever a request or a project setting asks for."""
    return OUTPUT_LANGUAGE

MESSAGES = {
    'no_route': {
        'en': "No escape route found",
        'nl': "Geen evacuatieweg gevonden",
        'fr': "Aucun chemin d'évacuation trouvé",
    },
    'exit_identity_uncertain': {
        'en': "At least {reached} reachable exit(s). Verify which stairwell each tagged access serves.",
        'nl': "Minstens {reached} bereikbare uitgang(en). Controleer bij welk trappenhuis elke gemarkeerde toegang hoort.",
        'fr': "Au moins {reached} sortie(s) accessible(s). Vérifiez quelle cage d’escalier dessert chaque accès marqué.",
    },
    'needs_exits': {
        'en': "Needs {needed} exits ({cls} 2.2.1), can reach {reached}",
        'nl': "Vereist {needed} uitgangen ({cls} 2.2.1), bereikt er {reached}",
        'fr': "Exige {needed} sorties ({cls} 2.2.1), en atteint {reached}",
    },
    'nearest_exit': {
        'en': "Distance to nearest exit ({distance:.1f} m) exceeds maximum ({limit} m)",
        'nl': "Afstand tot dichtstbijzijnde uitgang ({distance:.1f} m) overschrijdt het maximum ({limit} m)",
        'fr': "Distance jusqu'à la sortie la plus proche ({distance:.1f} m) dépasse le maximum ({limit} m)",
    },
    'second_exit': {
        'en': "Distance to second exit ({distance:.1f} m) exceeds maximum ({limit} m)",
        'nl': "Afstand tot tweede uitgang ({distance:.1f} m) overschrijdt het maximum ({limit} m)",
        'fr': "Distance jusqu'à une deuxième sortie ({distance:.1f} m) dépasse le maximum ({limit} m)",
    },
    'second_exit_beyond': {
        'en': "Distance to second exit is more than {beyond:.0f} m (maximum {limit} m)",
        'nl': "Afstand tot tweede uitgang is meer dan {beyond:.0f} m (maximum {limit} m)",
        'fr': "Distance jusqu'à une deuxième sortie de plus de {beyond:.0f} m (maximum {limit} m)",
    },
    'diag_no_exit_on_floor': {
        'en': 'No exit on this floor: no outside door, and no stair to the evacuation level',
        'nl': 'Geen uitgang op deze bouwlaag: geen buitendeur en geen trap naar het evacuatieniveau',
        'fr': "Aucune sortie à ce niveau : ni porte extérieure, ni escalier vers le niveau d'évacuation",
    },
    'diag_narrow': {
        'en': 'Only reachable through a passage narrower than the clear width (bottleneck marked)',
        'nl': 'Enkel bereikbaar via een doorgang smaller dan de vrije breedte (knelpunt aangeduid)',
        'fr': 'Accessible seulement par un passage plus étroit que la largeur libre (goulot indiqué)',
    },
    'diag_walled_off': {
        'en': 'Walled off from every exit on this floor; check the doors and walls',
        'nl': 'Afgesloten van elke uitgang op deze bouwlaag; controleer deuren en wanden',
        'fr': 'Séparé de toutes les sorties de ce niveau ; vérifier portes et murs',
    },
    # report
    'title': {'en': "Escape routes report", 'nl': "Rapport evacuatiewegen", 'fr': "Rapport des chemins d'évacuation"},
    'file': {'en': "File", 'nl': "Bestand", 'fr': "Fichier"},
    'scope': {
        'en': 'Checked against KB 7 July 1994 (coordinated text of 20 May 2022), annex {annex} ({class_name}): number and position of exits (2.2), distances, dead ends and widths (4.4.1.1), what counts as an exit (4.4.1.2), compartments (2.1), stairwells and stairs (4.2), evacuation routes (4.4), signage and safety lighting where modelled.',
        'nl': 'Getoetst aan KB 7 juli 1994 (gecoördineerde versie van 20 mei 2022), bijlage {annex} ({class_name}): aantal en ligging van de uitgangen (2.2), afstanden, doodlopende delen en breedtes (4.4.1.1), wat als uitgang telt (4.4.1.2), compartimenten (2.1), trappenhuizen en trappen (4.2), evacuatiewegen (4.4), signalisatie en veiligheidsverlichting voor zover gemodelleerd.',
        'fr': "Vérifié selon l'AR du 7 juillet 1994 (version coordonnée du 20 mai 2022), annexe {annex} ({class_name}) : nombre et position des sorties (2.2), distances, culs-de-sac et largeurs (4.4.1.1), ce qui compte comme sortie (4.4.1.2), compartiments (2.1), cages d'escalier et escaliers (4.2), chemins d'évacuation (4.4), signalisation et éclairage de sécurité s'ils sont modélisés.",
    },
    'scope_legacy': {
        'en': 'Checked against KB 7 July 1994, annex 2/1 (low buildings): number of exits (LG 2.2.1), distance to the nearest and a second exit (LG 4.4.1.1), and what counts as an exit (LG 4.4.1.2).',
        'nl': 'Getoetst aan KB 7 juli 1994, bijlage 2/1 (lage gebouwen): aantal uitgangen (LG 2.2.1), afstand tot de dichtstbijzijnde en een tweede uitgang (LG 4.4.1.1) en wat als uitgang telt (LG 4.4.1.2).',
        'fr': "Vérifié selon l'AR du 7 juillet 1994, annexe 2/1 (bâtiments bas) : nombre de sorties (LG 2.2.1), distance jusqu'à la sortie la plus proche et une deuxième sortie (LG 4.4.1.1), et ce qui compte comme sortie (LG 4.4.1.2).",
    },
    'class_LG': {'en': "low buildings", 'nl': "lage gebouwen", 'fr': "bâtiments bas"},
    'class_MG': {'en': "medium-height buildings", 'nl': "middelhoge gebouwen", 'fr': "bâtiments moyens"},
    'class_HG': {'en': "high buildings", 'nl': "hoge gebouwen", 'fr': "bâtiments élevés"},
    'building': {'en': "Building", 'nl': "Gebouw", 'fr': "Bâtiment"},
    'building_class': {'en': "Height class {cls}: {class_name}.", 'nl': "Hoogteklasse {cls}: {class_name}.",
                       'fr': "Classe de hauteur {cls} : {class_name}."},
    'class_set_by_hand': {'en': "The class was set by hand in the app.", 'nl': "De klasse werd manueel ingesteld in de app.",
                          'fr': "La classe a été fixée à la main dans l'application."},
    'findings': {'en': "Other checks", 'nl': "Overige controles", 'fr': "Autres contrôles"},
    'readiness': {'en': "What the model holds", 'nl': "Wat het model bevat", 'fr': "Contenu du modèle"},
    'col_status': {'en': "Status", 'nl': "Status", 'fr': "Statut"},
    'col_article': {'en': "Article", 'nl': "Artikel", 'fr': "Article"},
    'col_finding': {'en': "Finding", 'nl': "Bevinding", 'fr': "Constat"},
    'status_fail': {'en': "fails", 'nl': "voldoet niet", 'fr': "non conforme"},
    'status_check': {'en': "check", 'nl': "na te gaan", 'fr': "à vérifier"},
    'status_no_data': {'en': "no data", 'nl': "geen gegevens", 'fr': "pas de données"},
    'status_pass': {'en': "OK", 'nl': "in orde", 'fr': "conforme"},
    'passes_hidden': {'en': "{count} more checks pass.", 'nl': "{count} andere controles zijn in orde.", 'fr': "{count} autres contrôles sont conformes."},
    'compartments': {'en': "Compartments", 'nl': "Compartimenten", 'fr': "Compartiments"},
    'occupancy': {'en': "occupancy", 'nl': "bezetting", 'fr': "occupation"},
    'persons': {'en': "persons", 'nl': "personen", 'fr': "personnes"},
    'not_given': {'en': "not given", 'nl': "niet opgegeven", 'fr': "non indiquée"},
    'exits_required': {'en': "exits required", 'nl': "vereiste uitgangen", 'fr': "sorties requises"},
    'violations': {'en': "Spaces with violations", 'nl': "Ruimten met overtredingen", 'fr': "Locaux avec non-conformités"},
    'none_found': {'en': "No violations found.", 'nl': "Geen overtredingen gevonden.", 'fr': "Aucune non-conformité."},
    'overview': {'en': "Overview of all spaces", 'nl': "Overzicht van alle ruimten", 'fr': "Aperçu de tous les locaux"},
    'floor': {'en': "Floor", 'nl': "Bouwlaag", 'fr': "Niveau"},
    'no_routes_floor': {'en': "No spaces on this floor.", 'nl': "Geen ruimten op deze bouwlaag.", 'fr': "Aucun local à ce niveau."},
    'col_space': {'en': "Space", 'nl': "Ruimte", 'fr': "Local"},
    'col_use': {'en': "Use", 'nl': "Gebruik", 'fr': "Usage"},
    'col_exit_m': {'en': "To exit (m)", 'nl': "Tot uitgang (m)", 'fr': "Vers sortie (m)"},
    'col_exit': {'en': "Exit", 'nl': "Uitgang", 'fr': "Sortie"},
    'col_second': {'en': "2nd exit (m)", 'nl': "2e uitgang (m)", 'fr': "2e sortie (m)"},
    'col_issues': {'en': "Issues", 'nl': "Opmerkingen", 'fr': "Remarques"},
    'day': {'en': "day", 'nl': "dag", 'fr': "jour"},
    'night': {'en': "night", 'nl': "nacht", 'fr': "nuit"},
    'unknown': {'en': "day/night", 'nl': "dag/nacht", 'fr': "jour/nuit"},
    'daytime': {'en': "Day occupancy", 'nl': "Dagbezetting", 'fr': "Occupation de jour"},
    'nighttime': {'en': "Night occupancy", 'nl': "Nachtbezetting", 'fr': "Occupation de nuit"},
    'general': {'en': "General", 'nl': "Algemeen", 'fr': "Général"},
    'not_checked': {'en': "Not checked", 'nl': "Niet gecontroleerd", 'fr': "Non vérifié"},
    'outside': {'en': "outside", 'nl': "buiten", 'fr': "extérieur"},
    'stairwell': {'en': "stairwell", 'nl': "trappenhuis", 'fr': "cage d'escalier"},
    'stairwell door': {'en': "stairwell door", 'nl': "deur trappenhuis", 'fr': "porte de cage d'escalier"},
    'evacuation route': {'en': "evacuation route", 'nl': "evacuatieweg", 'fr': "chemin d'évacuation"},
    'exit': {'en': "exit", 'nl': "uitgang", 'fr': "sortie"},
    'legend_ok': {'en': "route OK", 'nl': "route in orde", 'fr': "chemin conforme"},
    'legend_problem': {'en': "route with a problem", 'nl': "route met een probleem", 'fr': "chemin non conforme"},
    'legend_night': {'en': "problem at night only", 'nl': "enkel 's nachts een probleem", 'fr': "non conforme la nuit seulement"},
    'legend_second': {'en': "route to a second exit", 'nl': "route naar een tweede uitgang", 'fr': "chemin vers une deuxième sortie"},
    'legend_exit': {'en': "exit", 'nl': "uitgang", 'fr': "sortie"},
    'legend_furthest': {'en': "furthest point of a space", 'nl': "verste punt van een ruimte", 'fr': "point le plus éloigné d'un local"},
}

NOT_CHECKED_LEGACY = {
    'en': [
        "Distance to the evacuation route connecting the exits, 30 m day / 20 m night (LG 4.4.1.1): the grid does not show evacuation routes",
        "Dead ends of at most 15 m (LG 4.4.1.1)",
        "Width per occupant, 1 cm per person in 0.60 m units (LG 4.4.1.1, annex 1, 5.6.7); only the 0.80 m minimum is checked",
        "External stairs as exits, fire resistance of protected routes, enclosed stairwells (LG 4.4.1.2, 4.2)",
        "Exits in opposite zones of the compartment (LG 2.2.2)",
        "Parkings (LG 5.2) are not left out",
    ],
    'nl': [
        "Afstand tot de evacuatieweg die de uitgangen verbindt, 30 m dag / 20 m nacht (LG 4.4.1.1): het raster toont geen evacuatiewegen",
        "Doodlopende evacuatiewegen van ten hoogste 15 m (LG 4.4.1.1)",
        "Breedte volgens de bezetting, 1 cm per persoon in eenheden van 0,60 m (LG 4.4.1.1, bijlage 1, 5.6.7); enkel het minimum van 0,80 m wordt gecontroleerd",
        "Buitentrappen als uitgang, brandweerstand van beschermde evacuatiewegen, omsloten trappenhuizen (LG 4.4.1.2, 4.2)",
        "Uitgangen in tegenovergestelde zones van het compartiment (LG 2.2.2)",
        "Parkings (LG 5.2) worden niet uitgesloten",
    ],
    'fr': [
        "Distance jusqu'au chemin d'évacuation reliant les sorties, 30 m jour / 20 m nuit (LG 4.4.1.1) : la grille ne montre pas les chemins d'évacuation",
        "Culs-de-sac de 15 m au plus (LG 4.4.1.1)",
        "Largeur selon l'occupation, 1 cm par personne par unités de 0,60 m (LG 4.4.1.1, annexe 1, 5.6.7) ; seul le minimum de 0,80 m est vérifié",
        "Escaliers extérieurs comme sorties, résistance au feu des chemins protégés, cages d'escalier fermées (LG 4.4.1.2, 4.2)",
        "Sorties dans des zones opposées du compartiment (LG 2.2.2)",
        "Les parkings (LG 5.2) ne sont pas exclus",
    ],
}

# What the project analysis (routes and the checks of compliance.py) does not cover.
NOT_CHECKED = {
    'en': [
        "The height h runs from the evacuation level, not from the lowest road usable by fire engines, and only floors with spaces count (annex 1, 1.2.1): set the class by hand when they differ",
        "Exceptions that depend on installations the model does not show: sprinklers, smoke and heat exhaust, full automatic fire detection (2.1, 4.4.1.2, 4.4.3)",
        "Parkings: annex 7, chapter 3 (their routes are left out)",
        "Fire resistance of structure, floors, ceilings, ducts and facades, reaction to fire (3, annex 5/1); lifts, technical rooms, kitchens and halls (5, 6)",
        "Area of stairwell smoke vents (4.2.2.6) and of HG sasses (4.2.2.3), storey numbers (4.5), door locks (4.4.1.2), handrails and solid risers (4.2.3.1)",
        "Dead ends and opposite zones: the KB gives no measuring method; the measures used are explained in the findings ('check')",
        "Door swing is a KB rule only for MG and HG stairwell doors; sliding and revolving doors are not covered by annexes 2/1 to 4/1 (see the Belgian Code of Well-being at Work, 'Codex welzijn op het werk')",
    ],
    'nl': [
        "De hoogte h wordt gemeten vanaf het evacuatieniveau, niet vanaf het laagste peil van de voor brandweerwagens bruikbare weg, en enkel bouwlagen met ruimten tellen (bijlage 1, 1.2.1): kies de klasse manueel als dat verschilt",
        "Uitzonderingen die afhangen van installaties die het model niet toont: sprinklers, rook- en warmteafvoer, automatische branddetectie met totale bewaking (2.1, 4.4.1.2, 4.4.3)",
        "Parkings: bijlage 7, hoofdstuk 3 (hun routes worden weggelaten)",
        "Brandweerstand van structuur, vloeren, plafonds, leidingen en gevels, reactie bij brand (3, bijlage 5/1); liften, technische lokalen, keukens en zalen (5, 6)",
        "Oppervlakte van rookluiken in trappenhuizen (4.2.2.6) en van sassen in HG (4.2.2.3), bouwlaagnummers (4.5), deurvergrendeling (4.4.1.2), leuningen en massieve stootborden (4.2.3.1)",
        "Doodlopende delen en tegenovergestelde zones: het KB geeft geen meetmethode; de gebruikte maat staat bij de bevindingen ('na te gaan')",
        "De draairichting van deuren is enkel een KB-regel voor trappenhuisdeuren in MG en HG; schuif- en draaideuren vallen niet onder bijlagen 2/1 tot 4/1 (zie de Codex welzijn op het werk)",
    ],
    'fr': [
        "La hauteur h est mesurée depuis le niveau d'évacuation, pas depuis le niveau le plus bas des voies utilisables par les véhicules des pompiers, et seuls les niveaux avec des locaux comptent (annexe 1, 1.2.1) : choisir la classe à la main si elles diffèrent",
        "Exceptions liées à des installations que le modèle ne montre pas : sprinklers, évacuation de fumées et de chaleur, détection automatique à surveillance totale (2.1, 4.4.1.2, 4.4.3)",
        "Parkings : annexe 7, chapitre 3 (leurs chemins sont omis)",
        "Résistance au feu de la structure, des planchers, plafonds, conduits et façades, réaction au feu (3, annexe 5/1) ; ascenseurs, locaux techniques, cuisines et salles (5, 6)",
        "Surface des exutoires des cages d'escalier (4.2.2.6) et des sas en HG (4.2.2.3), numéros de niveau (4.5), verrouillage des portes (4.4.1.2), mains courantes et contremarches pleines (4.2.3.1)",
        "Culs-de-sac et zones opposées : l'AR ne donne pas de méthode de mesure ; la mesure utilisée est expliquée dans les constats ('à vérifier')",
        "Le sens d'ouverture des portes n'est une règle de l'AR que pour les portes des cages d'escalier en MG et HG ; les portes coulissantes et tournantes ne sont pas visées par les annexes 2/1 à 4/1 (voir le Code du bien-être au travail)",
    ],
}


def t(lang: str, key: str, **values: Any) -> str:
    texts = MESSAGES.get(key)
    if texts is None:
        return key
    text = texts.get(lang if lang in LANGUAGES else 'en', texts['en'])
    return text.format(**values) if values else text


def not_checked(lang: str, height_class: Optional[str] = None):
    """What a project analysis does not check (with a height class), or the legacy route check (without)."""
    table = NOT_CHECKED if height_class else NOT_CHECKED_LEGACY
    return table.get(lang if lang in LANGUAGES else 'en')


def scope(lang: str, height_class: Optional[str] = None) -> str:
    if not height_class:
        return t(lang, 'scope_legacy')
    annex = {'LG': '2/1', 'MG': '3/1', 'HG': '4/1'}.get(height_class, '2/1')
    return t(lang, 'scope', annex=annex, class_name=t(lang, f'class_{height_class}'))


def finding_text(lang: str, finding) -> str:
    from i18n_findings import finding_text as text
    return text(lang if lang in LANGUAGES else 'en', finding)


def readiness_text(lang: str, check) -> str:
    from i18n_findings import readiness_text as text
    return text(lang if lang in LANGUAGES else 'en', check)
