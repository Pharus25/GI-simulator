"""丝柯克的单段技能与动作。数值来自固定版本 genshin-db；不内置时钟。"""
from gi_simulator.data.upstream import read_json, validate_skill_arrays
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill

from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

from gi_simulator.catalog.characters import SKIRK

CHARACTER_ID = SKIRK.character_id

DEFINITION = CharacterDefinition.for_character(SKIRK, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack_hit': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'flash_normal_attack_1': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_2': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_3_hit_1': DamageComponent('combat2', 'param3', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_3_hit_2': DamageComponent('combat2', 'param4', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_4_hit_1': DamageComponent('combat2', 'param5', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_4_hit_2': DamageComponent('combat2', 'param6', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_5': DamageComponent('combat2', 'param7', 'cryo', 'attack', 'normal'),
    'flash_charged_attack_hit': DamageComponent('combat2', 'param8', 'cryo', 'attack', 'charged'),
    'flash_plunge_collision': DamageComponent('combat2', 'param10', 'cryo', 'attack', 'plunge'),
    'flash_low_plunge': DamageComponent('combat2', 'param11', 'cryo', 'attack', 'plunge'),
    'flash_high_plunge': DamageComponent('combat2', 'param12', 'cryo', 'attack', 'plunge'),
    'burst_slash': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
    'burst_final': DamageComponent('combat3', 'param2', 'cryo', 'attack', 'burst'),
    'c1_blade': DamageComponent(None, None, 'cryo', damage_type='charged', fixed_multiplier=500, name='湮远·晶刃'),
    'c6_normal': DamageComponent(None, None, 'cryo', damage_type='normal', fixed_multiplier=180, name='极恶技·斩·普攻'),
    'c6_burst': DamageComponent(None, None, 'cryo', damage_type='burst', fixed_multiplier=750, name='极恶技·斩·爆发'),
    'c6_counter': DamageComponent(None, None, 'cryo', damage_type='charged', fixed_multiplier=180, name='极恶技·斩·反击'),
}, talent_upgrades={'combat2': 5, 'combat3': 3}, extra_parameters={
    f'burst_param{i}': ('combat3', f'param{i}') for i in range(3, 8)
})
_DAMAGE_COMPONENTS = DEFINITION.components
talent_level = DEFINITION.talent_level


def _damage(key, level=10, level_mode='base'):
    return DEFINITION.damage(key, level, level_mode)


def _action(key, level=10, level_mode='base'):
    return DEFINITION.action(key, level, level_mode)

def normal_attack_1(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_5', level, level_mode)


def charged_attack_hit(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('charged_attack_hit', level, level_mode)


def plunge_collision(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('low_plunge', level, level_mode)


def high_plunge(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('high_plunge', level, level_mode)


def flash_normal_attack_1(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_1', level, level_mode)


def flash_normal_attack_2(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_2', level, level_mode)


def flash_normal_attack_3_hit_1(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_3_hit_1', level, level_mode)


def flash_normal_attack_3_hit_2(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_3_hit_2', level, level_mode)


def flash_normal_attack_4_hit_1(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_4_hit_1', level, level_mode)


def flash_normal_attack_4_hit_2(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_4_hit_2', level, level_mode)


def flash_normal_attack_5(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_5', level, level_mode)


def flash_charged_attack_hit(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_charged_attack_hit', level, level_mode)


def flash_plunge_collision(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_plunge_collision', level, level_mode)


def flash_low_plunge(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_low_plunge', level, level_mode)


def flash_high_plunge(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_high_plunge', level, level_mode)


def burst_slash(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('burst_slash', level, level_mode)


def burst_final(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('burst_final', level, level_mode)


def c1_blade(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('c1_blade', level, level_mode)


def c6_normal(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('c6_normal', level, level_mode)


def c6_burst(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('c6_burst', level, level_mode)


def c6_counter(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('c6_counter', level, level_mode)


def cast_normal_attack_1(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_1', level, level_mode)


def cast_normal_attack_2(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_2', level, level_mode)


def cast_normal_attack_3(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_3', level, level_mode)


def cast_normal_attack_4(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_4', level, level_mode)


def cast_normal_attack_5(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_5', level, level_mode)


def cast_flash_normal_attack_1(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_1', level, level_mode)


def cast_flash_normal_attack_2(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_2', level, level_mode)


def cast_flash_normal_attack_3(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_3', level, level_mode)


def cast_flash_normal_attack_4(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_4', level, level_mode)


def cast_flash_normal_attack_5(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_5', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('charged_attack', level, level_mode)


def cast_flash_charged_attack(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_flash_plunge_collision(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_plunge_collision', level, level_mode)


def cast_flash_low_plunge(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_low_plunge', level, level_mode)


def cast_flash_high_plunge(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('skill', level, level_mode)


def cast_hold_skill(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('skill_hold', level, level_mode)


def end_stance(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('end_stance', level, level_mode)


def cast_burst(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('burst', level, level_mode)


def cast_burst_ruin(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('burst_ruin', level, level_mode)


def cast_burst_extinction(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('burst_extinction', level, level_mode)


def absorb_rifts(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('absorb_rifts', level, level_mode)


def receive_hit(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('receive_hit', level, level_mode)


def record_rift(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('record_rift', level, level_mode)


__all__ = ['normal_attack_1',
 'normal_attack_2',
 'normal_attack_3_hit_1',
 'normal_attack_3_hit_2',
 'normal_attack_4',
 'normal_attack_5',
 'charged_attack_hit',
 'plunge_collision',
 'low_plunge',
 'high_plunge',
 'flash_normal_attack_1',
 'flash_normal_attack_2',
 'flash_normal_attack_3_hit_1',
 'flash_normal_attack_3_hit_2',
 'flash_normal_attack_4_hit_1',
 'flash_normal_attack_4_hit_2',
 'flash_normal_attack_5',
 'flash_charged_attack_hit',
 'flash_plunge_collision',
 'flash_low_plunge',
 'flash_high_plunge',
 'burst_slash',
 'burst_final',
 'c1_blade',
 'c6_normal',
 'c6_burst',
 'c6_counter',
 'cast_normal_attack_1',
 'cast_normal_attack_2',
 'cast_normal_attack_3',
 'cast_normal_attack_4',
 'cast_normal_attack_5',
 'cast_flash_normal_attack_1',
 'cast_flash_normal_attack_2',
 'cast_flash_normal_attack_3',
 'cast_flash_normal_attack_4',
 'cast_flash_normal_attack_5',
 'cast_charged_attack',
 'cast_flash_charged_attack',
 'cast_plunge_collision',
 'cast_low_plunge',
 'cast_high_plunge',
 'cast_flash_plunge_collision',
 'cast_flash_low_plunge',
 'cast_flash_high_plunge',
 'cast_skill',
 'cast_hold_skill',
 'end_stance',
 'cast_burst',
 'cast_burst_ruin',
 'cast_burst_extinction',
 'absorb_rifts',
 'receive_hit',
 'record_rift']

def action_combat(key):
    if key.startswith('flash_') or key in ('skill', 'skill_hold'):
        return 'combat2'
    if key.startswith('burst'):
        return 'combat3'
    return 'combat1'


def build_effects(request):
    from .state import build_effects as build
    return build(request)


def resolve_constellation_skill(skill, character, override=None):
    return DEFINITION.resolve_skill(skill, character, override)


def validate_data(directory):
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['skirk']
    validate_skill_arrays({**{f'e_{key}': value for key, value in values['combat2'].items()},
                           **{f'q_{key}': value for key, value in values['combat3'].items()}})
    text = read_json('ChineseSimplified/talents/skirk.json', directory)
    import hashlib
    import json
    for kind, expected in _RULE_SIGNATURES.items():
        record = read_json(f'ChineseSimplified/{kind}/skirk.json', directory)
        keys = ('combat2', 'combat3', 'passive1', 'passive2', 'passive3') if kind == 'talents' else tuple(f'c{i}' for i in range(1, 7))
        actual = hashlib.sha256(json.dumps({key: record[key]['description'] for key in keys},
                                          ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        if actual != expected:
            raise ValueError('Skirk mechanics descriptions changed; review calculation rules')
    for key in ('passive1', 'passive2', 'passive3'):
        if not text[key]['name'] or not text[key]['description']:
            raise ValueError(f'Missing Skirk {key}')


# Fixed description fingerprints guard handwritten resource, duration and constellation rules.
_RULE_SIGNATURES = {'talents': 'd82a5cd2f32413603eb0fcf548293e67065cb95f42a466c38a3f8642103e896a', 'constellations': '8374f5c2db01989a3378bf15dbaf11eab01f2923e4cc9b65805aaaf60db1eb50'}


def cast_normal_attack_3_hit_1(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_3_hit_1', level, level_mode)



def cast_normal_attack_3_hit_2(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_3_hit_2', level, level_mode)



def cast_charged_attack_hit(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('charged_attack_hit', level, level_mode)



def cast_flash_normal_attack_3_hit_1(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_3_hit_1', level, level_mode)



def cast_flash_normal_attack_3_hit_2(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_3_hit_2', level, level_mode)



def cast_flash_normal_attack_4_hit_1(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_4_hit_1', level, level_mode)



def cast_flash_normal_attack_4_hit_2(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_4_hit_2', level, level_mode)



def cast_flash_charged_attack_hit(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_charged_attack_hit', level, level_mode)


__all__ += ['cast_normal_attack_3_hit_1', 'cast_normal_attack_3_hit_2', 'cast_charged_attack_hit', 'cast_flash_normal_attack_3_hit_1', 'cast_flash_normal_attack_3_hit_2', 'cast_flash_normal_attack_4_hit_1', 'cast_flash_normal_attack_4_hit_2', 'cast_flash_charged_attack_hit']


def combat_hooks():
    from . import state as hooks
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=hooks.HOOK_ORDER,
        after_damage_phase=hooks.after_damage_phase,
        after_hit=hooks.after_hit,
        before_hit=hooks.before_hit,
        initialize=hooks.initialize,
        skill_level_bonuses=hooks.skill_level_bonuses,
        validate_action=hooks.validate_action,
        validate_request=hooks.validate_request,
        validate_switch=hooks.validate_switch)
