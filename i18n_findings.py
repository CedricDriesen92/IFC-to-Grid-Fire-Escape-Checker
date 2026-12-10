"""Texts of the findings (compliance.py), the readiness report (ifc_fire_data.readiness) and the height class, in
English, Dutch and French. A finding's text is looked up by '<code>_<status>' first, then '<code>'."""
from typing import Any, Dict

FINDINGS = {
    'height_class': {
        'en': "Height class {used}{set_note}: h ≈ {h} m, from the floor of {top} to the evacuation level {base} (estimated: the KB measures to the lowest road usable by fire engines)",
        'nl': "Hoogteklasse {used}{set_note}: h ≈ {h} m, van de vloer van {top} tot het evacuatieniveau {base} (geschat: het KB meet tot het laagste peil van de voor brandweerwagens bruikbare weg)",
        'fr': "Classe de hauteur {used}{set_note} : h ≈ {h} m, du plancher de {top} au niveau d'évacuation {base} (estimé : l'AR mesure jusqu'au niveau le plus bas des voies utilisables par les véhicules des pompiers)",
    },
    'parking': {
        'en': "Parking: travel distances (4.4.1) do not apply; annex 7, chapter 3 is not checked and its routes are left out",
        'nl': "Parking: de afstanden van 4.4.1 gelden niet; bijlage 7, hoofdstuk 3 wordt niet gecontroleerd en de routes worden weggelaten",
        'fr': "Parking : les distances du 4.4.1 ne s'appliquent pas ; l'annexe 7, chapitre 3 n'est pas vérifiée et ses chemins sont omis",
    },
    'mg_single_exit': {
        'en': "{compartment}: one exit is enough only if the occupants reach a facade opening or terrace accessible to the fire brigade's ladders",
        'nl': "{compartment}: één uitgang volstaat enkel als de gebruikers een gevelopening of terras bereiken dat toegankelijk is voor de ladders van de brandweer",
        'fr': "{compartment} : une seule sortie ne suffit que si les occupants atteignent une baie ou une terrasse accessible aux échelles des pompiers",
    },
    'to_route_fail': {
        'en': "{distance} m from the evacuation route linking the exits (maximum {limit} m{use_note})",
        'nl': "{distance} m van de evacuatieweg die de uitgangen verbindt (maximum {limit} m{use_note})",
        'fr': "{distance} m du chemin d'évacuation reliant les sorties (maximum {limit} m{use_note})",
    },
    'to_route_check': {
        'en': "{distance} m from the evacuation route linking the exits: over {limit} m for night occupancy, or no corridor known on this floor",
        'nl': "{distance} m van de evacuatieweg die de uitgangen verbindt: meer dan {limit} m bij nachtbezetting, of geen gang bekend op deze bouwlaag",
        'fr': "{distance} m du chemin d'évacuation reliant les sorties : plus de {limit} m en occupation de nuit, ou aucun couloir connu à ce niveau",
    },
    'to_route_unknown': {
        'en': "Distance to the evacuation route not checked: no space is named or marked (FireExit) as a corridor, hall or stairwell",
        'nl': "Afstand tot de evacuatieweg niet gecontroleerd: geen ruimte is benoemd of gemarkeerd (FireExit) als gang, hal of trappenhuis",
        'fr': "Distance au chemin d'évacuation non vérifiée : aucun local n'est nommé ou marqué (FireExit) comme couloir, hall ou cage d'escalier",
    },
    'no_stairwells': {
        'en': "Stairwell walls, doors and the distance between stairwells not checked: no space is recognised as a stairwell (named so, or mostly stair cells){detected}",
        'nl': "Wanden en deuren van trappenhuizen en de afstand tussen trappenhuizen niet gecontroleerd: geen ruimte herkend als trappenhuis (zo benoemd, of grotendeels traptegels){detected}",
        'fr': "Murs et portes des cages d'escalier et distance entre cages non vérifiés : aucun local reconnu comme cage d'escalier (nommé ainsi, ou surtout des cases d'escalier){detected}",
    },
    'no_corridors': {
        'en': "Dead ends and corridor walls and doors not checked: no space is named or marked (FireExit) as a corridor, hall or landing{detected}",
        'nl': "Doodlopende delen en wanden en deuren van gangen niet gecontroleerd: geen ruimte benoemd of gemarkeerd (FireExit) als gang, hal of overloop{detected}",
        'fr': "Culs-de-sac, murs et portes des couloirs non vérifiés : aucun local nommé ou marqué (FireExit) comme couloir, hall ou palier{detected}",
    },
    'to_route_summary': {
        'en': "Distance to the evacuation route checked for {checked} rooms",
        'nl': "Afstand tot de evacuatieweg gecontroleerd voor {checked} lokalen",
        'fr': "Distance au chemin d'évacuation vérifiée pour {checked} locaux",
    },
    'dead_end': {
        'en': "Dead end of {length} m (maximum {limit} m){single_note}; the KB does not say how a dead end is measured",
        'nl': "Doodlopend gedeelte van {length} m (maximum {limit} m){single_note}; het KB zegt niet hoe het gemeten wordt",
        'fr': "Cul-de-sac de {length} m (maximum {limit} m){single_note} ; l'AR ne précise pas comment le mesurer",
    },
    'width': {
        'en': "{compartment}: exits {provided} m wide in 0.60 m units, {required} m needed for {occupancy} persons{narrow_note}",
        'nl': "{compartment}: uitgangen {provided} m breed in eenheden van 0,60 m, {required} m nodig voor {occupancy} personen{narrow_note}",
        'fr': "{compartment} : sorties de {provided} m en unités de 0,60 m, {required} m requis pour {occupancy} personnes{narrow_note}",
    },
    'width_access_unknown': {
        'en': "{compartment}: verify which stairwells the measured accesses serve and how their widths combine",
        'nl': "{compartment}: controleer tot welke trappenhuizen de gemeten toegangen leiden en hoe hun breedtes meetellen",
        'fr': "{compartment} : vérifiez les cages d’escalier desservies par les accès mesurés et la combinaison de leurs largeurs",
    },
    'width_no_occupancy': {
        'en': "Width per occupant not checked for {count} compartments without an occupancy",
        'nl': "Breedte volgens de bezetting niet gecontroleerd voor {count} compartimenten zonder bezetting",
        'fr': "Largeur selon l'occupation non vérifiée pour {count} compartiments sans occupation",
    },
    'zones_pass': {
        'en': "{compartment}: exits {separation} m apart, at least half the diagonal ({half_diagonal} m)",
        'nl': "{compartment}: uitgangen {separation} m uit elkaar, minstens de halve diagonaal ({half_diagonal} m)",
        'fr': "{compartment} : sorties distantes de {separation} m, au moins la demi-diagonale ({half_diagonal} m)",
    },
    'zones_check': {
        'en': "{compartment}: exits only {separation} m apart (half the diagonal is {half_diagonal} m); are they in opposite zones?",
        'nl': "{compartment}: uitgangen slechts {separation} m uit elkaar (halve diagonaal {half_diagonal} m); liggen ze in tegenovergestelde zones?",
        'fr': "{compartment} : sorties distantes de {separation} m seulement (demi-diagonale {half_diagonal} m) ; sont-elles dans des zones opposées ?",
    },
    'between_stairwells': {
        'en': "Walk to the nearest other stairwell {distance} m (less than {limit} m required)",
        'nl': "Af te leggen weg tot het dichtstbijzijnde andere trappenhuis {distance} m (minder dan {limit} m vereist)",
        'fr': "Trajet jusqu'à la cage d'escalier la plus proche {distance} m (moins de {limit} m requis)",
    },
    'compartment_unknown': {
        'en': "{area} m² of spaces on this floor are in no compartment of the model (compartments are under {limit} m²): model the compartments or check them by hand",
        'nl': "{area} m² ruimten op deze bouwlaag horen bij geen compartiment van het model (compartimenten zijn kleiner dan {limit} m²): modelleer de compartimenten of controleer ze manueel",
        'fr': "{area} m² de locaux à ce niveau n'appartiennent à aucun compartiment du modèle (moins de {limit} m² par compartiment) : modéliser les compartiments ou les vérifier à la main",
    },
    'compartment_area_fail': {
        'en': "{compartment}: {area} m² of spaces, the limit is under {limit} m² unless automatic extinguishing and smoke and heat exhaust are fitted",
        'nl': "{compartment}: {area} m² ruimten, de grens is kleiner dan {limit} m², tenzij met automatische blusinstallatie en rook- en warmteafvoer",
        'fr': "{compartment} : {area} m² de locaux, la limite est de moins de {limit} m², sauf extinction automatique et évacuation de fumées et de chaleur",
    },
    'compartment_area_pass': {
        'en': "{compartment}: {area} m² (under {limit} m²)",
        'nl': "{compartment}: {area} m² (kleiner dan {limit} m²)",
        'fr': "{compartment} : {area} m² (moins de {limit} m²)",
    },
    'compartment_storeys_pass': {
        'en': "{compartment}: duplex over 2 storeys, {area} m² together (under 2500 m²)",
        'nl': "{compartment}: duplex over 2 bouwlagen, samen {area} m² (kleiner dan 2500 m²)",
        'fr': "{compartment} : duplex sur 2 niveaux, {area} m² au total (moins de 2500 m²)",
    },
    'compartment_storeys_check': {
        'en': "{compartment}: triplex over 3 storeys ({area} m²): allowed with automatic fire detection of full coverage",
        'nl': "{compartment}: triplex over 3 bouwlagen ({area} m²): toegelaten met automatische branddetectie van het type totale bewaking",
        'fr': "{compartment} : triplex sur 3 niveaux ({area} m²) : admis avec une détection automatique d'incendie à surveillance totale",
    },
    'compartment_storeys_fail': {
        'en': "{compartment}: spans {storeys} storeys with {area} m² (a compartment is one storey; duplex up to 2500 m², triplex up to 300 m²)",
        'nl': "{compartment}: beslaat {storeys} bouwlagen met {area} m² (een compartiment is één bouwlaag; duplex tot 2500 m², triplex tot 300 m²)",
        'fr': "{compartment} : s'étend sur {storeys} niveaux avec {area} m² (un compartiment = un niveau ; duplex jusqu'à 2500 m², triplex jusqu'à 300 m²)",
    },
    'walls': {
        'en': "Walls of {what} ({required} required): {rated} of {walls} have a rating, {failing} fall short",
        'nl': "Wanden van {what} ({required} vereist): {rated} van {walls} hebben een brandweerstand, {failing} onvoldoende",
        'fr': "Parois de {what} ({required} requis) : {rated} sur {walls} ont une résistance, {failing} insuffisantes",
    },
    'doors': {
        'en': "Doors of {what} ({required} required): {rated} of {doors} have a rating, {failing} fall short",
        'nl': "Deuren van {what} ({required} vereist): {rated} van {doors} hebben een brandweerstand, {failing} onvoldoende",
        'fr': "Portes de {what} ({required} requis) : {rated} sur {doors} ont une résistance, {failing} insuffisantes",
    },
    'closers': {
        'en': "Doors of {what} self-closing: given for {given} of {doors}, {failing} are not",
        'nl': "Deuren van {what} zelfsluitend: opgegeven voor {given} van {doors}, {failing} zijn het niet",
        'fr': "Portes de {what} à fermeture automatique : indiqué pour {given} sur {doors}, {failing} ne le sont pas",
    },
    'swing': {
        'en': "Doors of {what} open in the escape direction (into the stairwell): known for {given} of {doors}, {failing} open the other way, {not_hinged} are not hinged",
        'nl': "Deuren van {what} draaien in de vluchtzin (naar het trappenhuis): gekend voor {given} van {doors}, {failing} draaien andersom, {not_hinged} zijn geen draaideur",
        'fr': "Portes de {what} s'ouvrant dans le sens de l'évacuation (vers la cage) : connu pour {given} sur {doors}, {failing} dans l'autre sens, {not_hinged} non battantes",
    },
    'door_width': {
        'en': "Doors of {what} at least {limit} m wide: narrowest {narrowest} m",
        'nl': "Deuren van {what} minstens {limit} m breed: smalste {narrowest} m",
        'fr': "Portes de {what} d'au moins {limit} m : la plus étroite {narrowest} m",
    },
    'reconvert': {
        'en': "Walls and doors of {what} not known: convert the IFC again to read them",
        'nl': "Wanden en deuren van {what} niet gekend: converteer het IFC opnieuw om ze in te lezen",
        'fr': "Parois et portes de {what} inconnues : reconvertir l'IFC pour les lire",
    },
    'corridor_exempt_unknown': {
        'en': "Corridor walls and doors need no rating if the compartment ({area} m²) has day occupancy only; the use of some spaces is not known",
        'nl': "Wanden en deuren van de gang hebben geen brandweerstand nodig als het compartiment ({area} m²) enkel dagbezetting heeft; het gebruik van sommige ruimten is niet gekend",
        'fr': "Les parois et portes du couloir ne demandent pas de résistance si le compartiment ({area} m²) n'a qu'une occupation de jour ; l'usage de certains locaux est inconnu",
    },
    'stair': {
        'en': "Stair flight {name}: riser {riser_cm} cm (max 18), tread {tread_cm} cm (min 20), slope {slope} % (max 75), width {width} m (min 0.80){problem_note}",
        'nl': "Trap {name}: optrede {riser_cm} cm (max 18), aantrede {tread_cm} cm (min 20), helling {slope} % (max 75), breedte {width} m (min 0,80){problem_note}",
        'fr': "Volée {name} : hauteur de marche {riser_cm} cm (max 18), giron {tread_cm} cm (min 20), pente {slope} % (max 75), largeur {width} m (min 0,80){problem_note}",
    },
    'smoke_vent_pass': {
        'en': "Smoke vent found at the top of the stairwell (its area of at least 1 m² is not checked)",
        'nl': "Rookluik gevonden bovenaan het trappenhuis (de oppervlakte van minstens 1 m² wordt niet gecontroleerd)",
        'fr': "Exutoire trouvé en haut de la cage d'escalier (sa surface d'au moins 1 m² n'est pas vérifiée)",
    },
    'smoke_vent_check': {
        'en': "No smoke vent found at the top of this stairwell (an opening of at least 1 m² to the open air is required)",
        'nl': "Geen rookluik gevonden bovenaan dit trappenhuis (een opening van minstens 1 m² naar de open lucht is vereist)",
        'fr': "Aucun exutoire trouvé en haut de cette cage d'escalier (une ouverture d'au moins 1 m² vers l'air libre est requise)",
    },
    'smoke_vent_no_data': {
        'en': "Stairwell smoke vent (at least 1 m² at the top) not modelled",
        'nl': "Rookluik bovenaan het trappenhuis (minstens 1 m²) niet gemodelleerd",
        'fr': "Exutoire en haut de la cage d'escalier (au moins 1 m²) non modélisé",
    },
    'emergency_light_no_data': {
        'en': "Safety lighting not modelled (none found by class or name)",
        'nl': "Veiligheidsverlichting niet gemodelleerd (niets gevonden op klasse of naam)",
        'fr': "Éclairage de sécurité non modélisé (rien trouvé par classe ou par nom)",
    },
    'emergency_light': {
        'en': "Safety lighting: {count} fittings{floor_note}",
        'nl': "Veiligheidsverlichting: {count} armaturen{floor_note}",
        'fr': "Éclairage de sécurité : {count} luminaires{floor_note}",
    },
    'exit_sign_no_data': {
        'en': "Exit signs not modelled (none found by class or name)",
        'nl': "Pictogrammen nooduitgang niet gemodelleerd (niets gevonden op klasse of naam)",
        'fr': "Signalisation des sorties non modélisée (rien trouvé par classe ou par nom)",
    },
    'exit_sign': {
        'en': "Exit signs: {count}{floor_note}",
        'nl': "Pictogrammen nooduitgang: {count}{floor_note}",
        'fr': "Signalisation des sorties : {count}{floor_note}",
    },
    'check_error': {
        'en': "Check {check} could not run: {error}",
        'nl': "Controle {check} kon niet lopen: {error}",
        'fr': "Le contrôle {check} n'a pas pu tourner : {error}",
    },
}

WORDS = {
    'stairwell': {'en': "the stairwell", 'nl': "het trappenhuis", 'fr': "la cage d'escalier"},
    'corridor': {'en': "the corridor", 'nl': "de evacuatieweg", 'fr': "le chemin d'évacuation"},
    'exit_route': {'en': "the exit route on the evacuation level", 'nl': "de evacuatieweg op het evacuatieniveau", 'fr': "le chemin d'évacuation au niveau d'évacuation"},
    'set': {'en': " (set by hand; {auto} from the height)", 'nl': " (manueel; {auto} volgens de hoogte)", 'fr': " (choisie ; {auto} selon la hauteur)"},
    'near_limit': {'en': "; close to a class limit, check h", 'nl': "; dicht bij een klassegrens, controleer h", 'fr': " ; proche d'une limite de classe, vérifier h"},
    'unknown_h': {'en': "Height class {used}: h could not be estimated", 'nl': "Hoogteklasse {used}: h kon niet geschat worden", 'fr': "Classe de hauteur {used} : h n'a pas pu être estimé"},
    'night': {'en': ", night occupancy", 'nl': ", nachtbezetting", 'fr': ", occupation de nuit"},
    'day': {'en': ", day occupancy", 'nl': ", dagbezetting", 'fr': ", occupation de jour"},
    'detected_note': {'en': "; the spaces were found on the grid and have no names (no IfcSpaces)",
                      'nl': "; de ruimten zijn op het raster gevonden en hebben geen naam (geen IfcSpaces)",
                      'fr': " ; les locaux ont été trouvés sur la grille et n'ont pas de nom (pas d'IfcSpaces)"},
    'single': {'en': ", only one exit reachable", 'nl': ", slechts één uitgang bereikbaar", 'fr': ", une seule sortie accessible"},
    'narrow': {'en': "; narrower than 0.80 m: {narrow} m", 'nl': "; smaller dan 0,80 m: {narrow} m", 'fr': " ; moins de 0,80 m : {narrow} m"},
    'grid': {'en': " (widths measured on the grid)", 'nl': " (breedtes gemeten op het raster)", 'fr': " (largeurs mesurées sur la grille)"},
    'floors': {'en': " on {floors} of {of} floors", 'nl': " op {floors} van {of} bouwlagen", 'fr': " sur {floors} de {of} niveaux"},
    'none_floor': {'en': " (none on this floor)", 'nl': " (geen op deze bouwlaag)", 'fr': " (aucun à ce niveau)"},
    'geometry': {'en': "; the flight's going gives about {tread} cm per tread: check the properties",
                 'nl': "; de lengte van de trap geeft ongeveer {tread} cm per aantrede: controleer de eigenschappen",
                 'fr': " ; la longueur de la volée donne environ {tread} cm par giron : vérifier les propriétés"},
    'problems': {'en': "; too {items}", 'nl': "; te {items}", 'fr': " ; {items}"},
    'riser': {'en': "high a riser", 'nl': "hoge optrede", 'fr': "marche trop haute"},
    'tread': {'en': "short a tread", 'nl': "korte aantrede", 'fr': "giron trop court"},
    'slope': {'en': "steep", 'nl': "steil", 'fr': "pente trop forte"},
    'width': {'en': "narrow (footprint)", 'nl': "smal (voetafdruk)", 'fr': "trop étroite (emprise)"},
    'unknown': {'en': "?", 'nl': "?", 'fr': "?"},
}

READINESS = {
    'no_doors': {
        'en': "No doors in {files}: rooms are closed off and exits cannot be found. Add the architectural model.",
        'nl': "Geen deuren in {files}: lokalen zijn afgesloten en uitgangen worden niet gevonden. Voeg het architectuurmodel toe.",
        'fr': "Aucune porte dans {files} : les locaux sont fermés et les sorties introuvables. Ajouter le modèle d'architecture.",
    },
    'door_external': {
        'en': "Doors: {external} of {total} marked as external (IsExternal given for {known})",
        'nl': "Deuren: {external} van {total} als buitendeur gemarkeerd (IsExternal opgegeven voor {known})",
        'fr': "Portes : {external} sur {total} marquées extérieures (IsExternal indiqué pour {known})",
    },
    'door_fire_rating': {
        'en': "Door fire rating (Pset_DoorCommon.FireRating): {rated} of {total}",
        'nl': "Brandweerstand deuren (Pset_DoorCommon.FireRating): {rated} van {total}",
        'fr': "Résistance au feu des portes (Pset_DoorCommon.FireRating) : {rated} sur {total}",
    },
    'door_self_closing': {
        'en': "Door closers (Pset_DoorCommon.SelfClosing): {given} of {total}",
        'nl': "Deurdrangers (Pset_DoorCommon.SelfClosing): {given} van {total}",
        'fr': "Ferme-portes (Pset_DoorCommon.SelfClosing) : {given} sur {total}",
    },
    'door_swing': {
        'en': "Door swing (2D plan symbol): {given} of {total}",
        'nl': "Draairichting deuren (2D-plansymbool): {given} van {total}",
        'fr': "Sens d'ouverture des portes (symbole 2D) : {given} sur {total}",
    },
    'wall_fire_rating': {
        'en': "Wall fire rating (Pset_WallCommon.FireRating) on walls around spaces: {rated} of {total}",
        'nl': "Brandweerstand wanden (Pset_WallCommon.FireRating) rond ruimten: {rated} van {total}",
        'fr': "Résistance au feu des murs (Pset_WallCommon.FireRating) autour des locaux : {rated} sur {total}",
    },
    'no_spaces': {
        'en': "No IfcSpaces: spaces are detected from the grid, names and uses are unknown",
        'nl': "Geen IfcSpaces: ruimten worden uit het raster afgeleid, namen en gebruik zijn onbekend",
        'fr': "Aucun IfcSpace : les locaux sont déduits de la grille, noms et usages inconnus",
    },
    'space_use': {
        'en': "Space use (day/night occupancy) from the IFC: {given} of {total}",
        'nl': "Gebruik van ruimten (dag-/nachtbezetting) uit het IFC: {given} van {total}",
        'fr': "Usage des locaux (occupation de jour/nuit) depuis l'IFC : {given} sur {total}",
    },
    'space_occupancy': {
        'en': "Occupancy numbers (persons) on spaces: {given} of {total}",
        'nl': "Bezetting (personen) op ruimten: {given} van {total}",
        'fr': "Nombre d'occupants sur les locaux : {given} sur {total}",
    },
    'spaces_on_no_floor': {
        'en': "{count} IfcSpaces on no floor (roof or a storey left out): {names}",
        'nl': "{count} IfcSpaces op geen bouwlaag (dak of weggelaten bouwlaag): {names}",
        'fr': "{count} IfcSpaces sur aucun niveau (toiture ou niveau omis) : {names}",
    },
    'compartments': {
        'en': "Compartments: {count} from {source_text}",
        'nl': "Compartimenten: {count} uit {source_text}",
        'fr': "Compartiments : {count} depuis {source_text}",
    },
    'no_stairs': {
        'en': "No stairs although the building has several floors ({proxies} proxies named like stairs: {examples}); use an element mapping",
        'nl': "Geen trappen hoewel het gebouw meerdere bouwlagen heeft ({proxies} proxies met een trapnaam: {examples}); gebruik een elementmapping",
        'fr': "Aucun escalier alors que le bâtiment a plusieurs niveaux ({proxies} proxies nommés comme escaliers : {examples}) ; utiliser un mapping d'éléments",
    },
    'stair_proxies': {
        'en': "{count} proxies named like stairs are not read as stairs ({examples}); an element mapping can include them",
        'nl': "{count} proxies met een trapnaam worden niet als trap gelezen ({examples}); een elementmapping kan ze opnemen",
        'fr': "{count} proxies nommés comme escaliers ne sont pas lus comme tels ({examples}) ; un mapping d'éléments peut les inclure",
    },
    'stair_dimensions': {
        'en': "Stair riser and tread (Pset_StairFlightCommon): {given} of {total} flights",
        'nl': "Optrede en aantrede (Pset_StairFlightCommon): {given} van {total} trappen",
        'fr': "Hauteur de marche et giron (Pset_StairFlightCommon) : {given} sur {total} volées",
    },
    'storeys_dropped': {
        'en': "Storeys left out (less than 1.6 m from another): {names}",
        'nl': "Weggelaten bouwlagen (minder dan 1,6 m van een andere): {names}",
        'fr': "Niveaux omis (à moins de 1,6 m d'un autre) : {names}",
    },
    'skipped_elements': {
        'en': "Elements without usable geometry: {counts}",
        'nl': "Elementen zonder bruikbare geometrie: {counts}",
        'fr': "Éléments sans géométrie exploitable : {counts}",
    },
    'files_aligned': {
        'en': "Files aligned: {apart_text}",
        'nl': "Bestanden uitgelijnd: {apart_text}",
        'fr': "Fichiers alignés : {apart_text}",
    },
    'equipment': {
        'en': "Safety equipment found: {emergency_light} safety lights, {exit_sign} exit signs, {smoke_vent} smoke vents, {extinguisher} extinguishers",
        'nl': "Veiligheidsuitrusting gevonden: {emergency_light} noodverlichting, {exit_sign} pictogrammen, {smoke_vent} rookluiken, {extinguisher} blustoestellen",
        'fr': "Équipements de sécurité trouvés : {emergency_light} éclairages de sécurité, {exit_sign} pictogrammes, {smoke_vent} exutoires, {extinguisher} extincteurs",
    },
}
READINESS_WORDS = {
    'zones': {'en': "compartment zones", 'nl': "compartimentzones", 'fr': "zones de compartiment"},
    'property': {'en': "a space property", 'nl': "een ruimte-eigenschap", 'fr': "une propriété des locaux"},
    'none': {'en': "none (each floor counts as one)", 'nl': "geen (elke bouwlaag telt als één)", 'fr': "aucun (chaque niveau compte pour un)"},
    'aligned': {'en': "yes", 'nl': "ja", 'fr': "oui"},
    'apart': {'en': "no, {files} lie apart from the first file", 'nl': "nee, {files} liggen naast het eerste bestand", 'fr': "non, {files} sont décalés du premier fichier"},
}


def _pick(texts: Dict[str, str], lang: str) -> str:
    return texts.get(lang, texts['en'])


def _cm(value):
    return '?' if value is None else f"{value * 100:.1f}".rstrip('0').rstrip('.')


def finding_text(lang: str, finding: Dict[str, Any]) -> str:
    code, status = finding['code'], finding['status']
    p = dict(finding.get('params') or {})
    w = lambda key, **kw: _pick(WORDS[key], lang).format(**kw)  # noqa: E731
    kind = None
    for prefix in ('stairwell', 'corridor', 'exit_route'):
        if code.startswith(prefix + '_') and code != 'corridor_exempt_unknown':
            kind, code = prefix, code[len(prefix) + 1:]
            p['what'] = w(prefix)
    if code == 'height_class':
        if p.get('h') is None:
            return w('unknown_h', used=p.get('used'))
        p['set_note'] = w('set', auto=p.get('auto') or '?') if p.get('set_by') == 'set' else ''
        text = _pick(FINDINGS['height_class'], lang).format(**p)
        return text + (w('near_limit') if p.get('near_limit') else '')
    if code == 'to_route':
        p['use_note'] = w(p['use']) if p.get('use') in ('day', 'night') else ''
    if code in ('no_stairwells', 'no_corridors'):
        p['detected'] = w('detected_note') if p.get('detected') else ''
    if code == 'dead_end':
        p['single_note'] = w('single') if p.get('single') else ''
    if code == 'width':
        p['narrow_note'] = (w('narrow', narrow=', '.join(f"{v:.2f}" for v in p['narrow'])) if p.get('narrow') else '') + \
                           (w('grid') if p.get('source') == 'grid' else '')
        p['occupancy'] = f"{p.get('occupancy'):g}" if isinstance(p.get('occupancy'), (int, float)) else p.get('occupancy')
    if code == 'stair':
        p['riser_cm'], p['tread_cm'] = _cm(p.get('riser')), _cm(p.get('tread'))
        p['slope'] = '?' if p.get('slope') is None else p['slope']
        p['width'] = '?' if p.get('width') is None else f"{p['width']:.2f}"
        items = [w(k) for k in p.get('problems') or []]
        p['problem_note'] = w('problems', items=', '.join(items)) if items else ''
        if p.get('geo_tread'):
            p['problem_note'] += w('geometry', tread=_cm(p['geo_tread']))
    if code in ('emergency_light', 'exit_sign') and status != 'no_data':
        if finding.get('floor') is not None:
            p['floor_note'] = w('none_floor')
        else:
            p['floor_note'] = w('floors', floors=p.get('floors'), of=p.get('of')) if p.get('of') else ''
    if code == 'door_width':
        p['narrowest'] = '?' if p.get('narrowest') is None else p['narrowest']
    texts = FINDINGS.get(f"{code}_{status}") or FINDINGS.get(code)
    if texts is None:
        return f"{finding['code']} ({status})"
    try:
        return _pick(texts, lang).format(**{k: ('?' if v is None else v) for k, v in p.items()})
    except (KeyError, ValueError, IndexError):
        return f"{finding['code']} ({status})"


def readiness_text(lang: str, check: Dict[str, Any]) -> str:
    p = dict(check.get('params') or {})
    code = check['code']
    if code == 'compartments':
        p['source_text'] = _pick(READINESS_WORDS[p.get('source') or 'none'], lang)
    if code == 'files_aligned':
        p['apart_text'] = _pick(READINESS_WORDS['apart'], lang).format(files=', '.join(p['apart'])) if p.get('apart') \
            else _pick(READINESS_WORDS['aligned'], lang)
    for key in ('files', 'names', 'examples'):
        if isinstance(p.get(key), list):
            p[key] = ', '.join(str(v) for v in p[key]) or '-'
    if isinstance(p.get('counts'), dict):
        p['counts'] = ', '.join(f"{k} {v}" for k, v in p['counts'].items())
    texts = READINESS.get(code)
    if texts is None:
        return code
    try:
        return _pick(texts, lang).format(**p)
    except (KeyError, ValueError, IndexError):
        return code
