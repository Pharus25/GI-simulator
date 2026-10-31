"""Vodyanitsa's single components and explicit actions, backed by pinned data."""
import hashlib
import json
from importlib.resources import files
from gi_simulator.data.upstream import read_json, validate_skill_arrays
from gi_simulator.data.skill_data import read_damage_skill
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import SkillSource
from gi_simulator.models.constellations import constellation_level, talent_level

CHARACTER_ID = 10000140
_DAMAGE_COMPONENTS = {
    **{f'normal_attack_{i}': ('combat1', f'param{i}', 'hydro', 'attack', 'normal') for i in range(1, 5)},
    'charged_attack': ('combat1', 'param5', 'hydro', 'attack', 'charged'),
    'plunge_collision': ('combat1', 'param7', 'hydro', 'attack', 'plunge'),
    'low_plunge': ('combat1', 'param8', 'hydro', 'attack', 'plunge'),
    'high_plunge': ('combat1', 'param9', 'hydro', 'attack', 'plunge'),
    'skill_initial': ('combat2', 'param1', 'hydro', 'hp', 'skill'),
    'horn_tick': ('combat2', 'param4', 'hydro', 'hp', 'skill'),
    'burst': ('combat3', 'param1', 'hydro', 'hp', 'burst'),
}


def parameter(combat, param, level):
    return read_json('stats/talents.json')['vodyanitsa'][combat][param][level - 1]


def damage(key, level=10, level_mode='base'):
    rule = _DAMAGE_COMPONENTS[key]
    skill = read_damage_skill('vodyanitsa', rule[:4], level=level)
    skill.damage_type = rule[4]
    skill.source = SkillSource(character_id=CHARACTER_ID, character_key='vodyanitsa',
                               key=key, level=level, level_mode=level_mode)
    return skill


def action(key, level=10, level_mode='base'):
    if key not in {*_DAMAGE_COMPONENTS, 'skill', 'healing_tick'}:
        raise ValueError(f'Unsupported Vodyanitsa action: {key}')
    return SkillAction(character_id=CHARACTER_ID, character_key='vodyanitsa', key=key,
                       level=level, level_mode=level_mode)


def resolve_constellation_skill(skill, character, override=None):
    source = skill.source
    if source is None or source.character_id != character.id or source.character_key != 'vodyanitsa':
        return skill
    SkillSource.model_validate(source.model_dump())
    rule = _DAMAGE_COMPONENTS[source.key]
    level = talent_level(rule[0], source.level, constellation_level(character, override), source.level_mode)
    return skill.model_copy(deep=True, update={'multiplier': damage(source.key, level, 'final').multiplier})


def build_effects(request):
    from .state import build_effects
    return build_effects(request)


def linked_rules():
    rules = json.loads(files('gi_simulator').joinpath('data/vodyanitsa_rules.json').read_text(encoding='utf-8'))
    if rules['linked_ids'] != ['N11400001', 'N11400002'] or rules['charges'] != dict(
            hp_threshold=40000, hp_cap=65000, elemental_per_hp=.14, stellar_per_hp=.26,
            lead=25, chorus=10, duration=30):
        raise ValueError('Vodyanitsa linked talent rules changed; review mechanics')
    return rules


def validate_data(directory):
    rules = linked_rules()
    for kind, signature in rules['description_hashes'].items():
        record = read_json(f'ChineseSimplified/{kind}/vodyanitsa.json', directory)
        if record['id'] != 14001 or record['name'] != '沃雅妮莎':
            raise ValueError('Unexpected Vodyanitsa identity')
        if kind == 'talents' and any(f'LINK#{link}' not in record['passive2']['descriptionRaw'] for link in rules['linked_ids']):
            raise ValueError('Vodyanitsa linked talent references changed; review mechanics')
        descriptions = {k: v['description'] for k, v in record.items()
                        if isinstance(v, dict) and 'description' in v}
        actual = hashlib.sha256(json.dumps(descriptions, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if actual != signature:
            raise ValueError('Vodyanitsa descriptions changed; review mechanics')
    for rule in _DAMAGE_COMPONENTS.values():
        read_damage_skill('vodyanitsa', rule[:4], directory=directory)
    for combat in ('combat1', 'combat2', 'combat3'):
        validate_skill_arrays(read_json('stats/talents.json', directory)['vodyanitsa'][combat])


def normal_attack_1(*, level=10, level_mode='base'): return damage('normal_attack_1', level, level_mode)
def normal_attack_2(*, level=10, level_mode='base'): return damage('normal_attack_2', level, level_mode)
def normal_attack_3(*, level=10, level_mode='base'): return damage('normal_attack_3', level, level_mode)
def normal_attack_4(*, level=10, level_mode='base'): return damage('normal_attack_4', level, level_mode)
def charged_attack(*, level=10, level_mode='base'): return damage('charged_attack', level, level_mode)
def plunge_collision(*, level=10, level_mode='base'): return damage('plunge_collision', level, level_mode)
def low_plunge(*, level=10, level_mode='base'): return damage('low_plunge', level, level_mode)
def high_plunge(*, level=10, level_mode='base'): return damage('high_plunge', level, level_mode)
def skill_initial(*, level=10, level_mode='base'): return damage('skill_initial', level, level_mode)
def horn_tick(*, level=10, level_mode='base'): return damage('horn_tick', level, level_mode)
def burst(*, level=10, level_mode='base'): return damage('burst', level, level_mode)
def cast_normal_attack_1(*, level=10, level_mode='base'): return action('normal_attack_1', level, level_mode)
def cast_normal_attack_2(*, level=10, level_mode='base'): return action('normal_attack_2', level, level_mode)
def cast_normal_attack_3(*, level=10, level_mode='base'): return action('normal_attack_3', level, level_mode)
def cast_normal_attack_4(*, level=10, level_mode='base'): return action('normal_attack_4', level, level_mode)
def cast_charged_attack(*, level=10, level_mode='base'): return action('charged_attack', level, level_mode)
def cast_plunge_collision(*, level=10, level_mode='base'): return action('plunge_collision', level, level_mode)
def cast_low_plunge(*, level=10, level_mode='base'): return action('low_plunge', level, level_mode)
def cast_high_plunge(*, level=10, level_mode='base'): return action('high_plunge', level, level_mode)
def cast_skill(*, level=10, level_mode='base'): return action('skill', level, level_mode)
def cast_horn_tick(*, level=10, level_mode='base'): return action('horn_tick', level, level_mode)
def cast_healing_tick(*, level=10, level_mode='base'): return action('healing_tick', level, level_mode)
def cast_burst(*, level=10, level_mode='base'): return action('burst', level, level_mode)


def combat_hooks():
    from . import state
    return state
