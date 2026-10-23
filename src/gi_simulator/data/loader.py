"""Load bundled JSON records into validated domain models."""

from importlib.resources import files

from enka.enums.gi import Element, FightPropType
from enka.models.gi import Character, FightProp

from gi_simulator.models import Skill
from gi_simulator.data.skill_rules import skill_definition
from gi_simulator.data.upstream import read_character_data, read_skill_parameters, character_properties, validate_skill_arrays

_STAT_TYPES = {
    "base_attack": FightPropType.FIGHT_PROP_BASE_ATTACK,
    "attack_percent": FightPropType.FIGHT_PROP_ATTACK_PERCENT,
    "base_hp": FightPropType.FIGHT_PROP_BASE_HP,
    "hp_percent": FightPropType.FIGHT_PROP_HP_PERCENT,
    "base_defense": FightPropType.FIGHT_PROP_BASE_DEFENSE,
    "defense_percent": FightPropType.FIGHT_PROP_DEFENSE_PERCENT,
    "elemental_mastery": FightPropType.FIGHT_PROP_ELEMENT_MASTERY,
    "crit_rate": FightPropType.FIGHT_PROP_CRITICAL,
    "crit_damage": FightPropType.FIGHT_PROP_CRITICAL_HURT,
    "energy_recharge": FightPropType.FIGHT_PROP_CHARGE_EFFICIENCY,
    "healing_bonus": FightPropType.FIGHT_PROP_HEAL_ADD,
    "physical_damage_bonus": FightPropType.FIGHT_PROP_PHYSICAL_ADD_HURT,
    "fire_damage_bonus": FightPropType.FIGHT_PROP_FIRE_ADD_HURT,
    "water_damage_bonus": FightPropType.FIGHT_PROP_WATER_ADD_HURT,
    "wind_damage_bonus": FightPropType.FIGHT_PROP_WIND_ADD_HURT,
    "electro_damage_bonus": FightPropType.FIGHT_PROP_ELEC_ADD_HURT,
    "grass_damage_bonus": FightPropType.FIGHT_PROP_GRASS_ADD_HURT,
    "ice_damage_bonus": FightPropType.FIGHT_PROP_ICE_ADD_HURT,
    "rock_damage_bonus": FightPropType.FIGHT_PROP_ROCK_ADD_HURT,
}

def load_skill_parameters(character_key: str, *, level: int = 10) -> dict:
    """Read imported skill parameters at one talent level; ratios stay ratios.

    Includes healing coefficients/flat values without treating healing as damage.
    Nested attack lists preserve the attack-sequence/hit grouping.
    """
    if type(level) is not int or not 1 <= level <= 15:
        raise ValueError("Skill level must be an integer from 1 to 15")

    def select(values):
        if isinstance(values[0], list):
            return [select(item) for item in values]
        return values[level - 1]

    return {key: select(values) for key, values in
            read_skill_parameters(character_key).items()}


def _load_skill(character: str, key: str, *, level: int | None = None) -> Skill:
    selected = 10 if level is None else level
    if type(selected) is not int or not 1 <= selected <= 15:
        raise ValueError("Skill level must be an integer from 1 to 15")
    root = files('gi_simulator').joinpath('data', 'genshindb')
    definition = skill_definition(root, character, key)
    values = definition.pop('values')
    validate_skill_arrays({'values': values})
    return Skill(**definition, multiplier=values[selected - 1] * 100)


def load_character(key: str, *, level: int | None = None, ascension: int | None = None) -> Character:
    """Load upstream character data directly into the existing Enka model."""
    level = 90 if level is None else level
    ascension = 6 if ascension is None else ascension
    data = read_character_data()
    source_key, element = _resolve_character(data, str(key))
    raw, props = character_properties(data, source_key, level, ascension)
    stats = {prop: FightProp(type=prop, value=props.get(str(prop.value), 0))
             for prop in _STAT_TYPES.values()}
    return Character.model_construct(id=raw['id'], name=raw['name'], level=level,
                                     ascension=ascension, element=Element(element), stats=stats)


def _resolve_character(snapshot: dict, key: str) -> tuple[str, str]:
    """Resolve IDs/names and retain Enka's multi-element form identifiers."""
    characters = snapshot['characters']
    if key in characters:
        return key, characters[key]['element']
    for source_key, record in characters.items():
        if key == record['key']:
            return source_key, record['element']
    base, separator, form = key.partition('-')
    forms = {
        '10000005': (501, ('None', 'Fire', 'Water', 'Wind', 'Ice', 'Rock', 'Electric', 'Grass')),
        '10000007': (701, ('None', 'Fire', 'Water', 'Wind', 'Ice', 'Rock', 'Electric', 'Grass')),
        '10000117': (11701, ('None', 'Fire', 'Water', 'Electric', 'Ice', 'Wind', 'Rock', 'Grass')),
        '10000118': (11801, ('None', 'Fire', 'Water', 'Electric', 'Ice', 'Wind', 'Rock', 'Grass')),
    }
    if separator and base in forms and base in characters and form.isdigit():
        start, elements = forms[base]
        index = int(form) - start
        if 0 <= index < len(elements):
            return base, elements[index]
    raise KeyError(f'Unknown character: {key}')
