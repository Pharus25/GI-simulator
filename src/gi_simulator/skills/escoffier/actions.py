"""爱可菲：手写的单段伤害接口、完整施放接口、天赋与命座规则。"""
from enka.enums.gi import Element

from gi_simulator.data.skill_data import read_damage_skill
from gi_simulator.data.upstream import read_json, validate_skill_arrays
from gi_simulator.models.actions import (
    ActionEffects, ActionRequest, AppliedEffect, HealingEffect, PeriodicEffect, SkillAction,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.healing import Healing
from gi_simulator.models.skill import Skill, SkillSource
from gi_simulator.models.constellations import LevelMode, constellation_level, talent_level

__all__ = [
    'normal_attack_1', 'normal_attack_2', 'normal_attack_3_hit_1', 'normal_attack_3_hit_2',
    'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge',
    'skill_initial', 'skill_tick', 'arkhe', 'burst',
    'cast_normal_attack_1', 'cast_normal_attack_2', 'cast_normal_attack_3',
    'cast_charged_attack', 'cast_plunge_collision', 'cast_low_plunge', 'cast_high_plunge',
    'cast_skill', 'cast_burst', 'cast_skill_tick', 'recovery_tick',
    'cast_c6_followup', 'c6_followup',
]

# 仅保存参数位置和伤害类型；倍率与技能名称从上游 JSON 读取。
_DAMAGE_COMPONENTS = {
    'normal_attack_1': ('combat1', 'param1', 'none', 'attack'),
    'normal_attack_2': ('combat1', 'param2', 'none', 'attack'),
    'normal_attack_3_hit_1': ('combat1', 'param3', 'none', 'attack'),
    'normal_attack_3_hit_2': ('combat1', 'param4', 'none', 'attack'),
    'charged_attack': ('combat1', 'param5', 'none', 'attack'),
    'plunge_collision': ('combat1', 'param7', 'none', 'attack'),
    'low_plunge': ('combat1', 'param8', 'none', 'attack'),
    'high_plunge': ('combat1', 'param9', 'none', 'attack'),
    'skill_initial': ('combat2', 'param1', 'ice', 'attack'),
    'skill_tick': ('combat2', 'param2', 'ice', 'attack'),
    'arkhe': ('combat2', 'param4', 'ice', 'attack'),
    'burst': ('combat3', 'param1', 'ice', 'attack'),
}


def _damage(name: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    skill = read_damage_skill('escoffier', _DAMAGE_COMPONENTS[name], level=level)
    skill.source = SkillSource(character_id=CHARACTER_ID, character_key='escoffier', key=name,
                               level=10 if level is None else level, level_mode=level_mode)
    if name.startswith('normal_'):
        skill.damage_type = 'normal'
    elif name == 'charged_attack':
        skill.damage_type = 'charged'
    elif name in ('plunge_collision', 'low_plunge', 'high_plunge'):
        skill.damage_type = 'plunge'
    elif name in ('skill_initial', 'skill_tick'):
        skill.damage_type = 'skill'
    elif name == 'burst':
        skill.damage_type = 'burst'
    return skill


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 一段伤害'
    return _damage('normal_attack_1', level=level, level_mode=level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 二段伤害'
    return _damage('normal_attack_2', level=level, level_mode=level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 三段伤害 [param3]'
    return _damage('normal_attack_3_hit_1', level=level, level_mode=level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 三段伤害 [param4]'
    return _damage('normal_attack_3_hit_2', level=level, level_mode=level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 重击伤害'
    return _damage('charged_attack', level=level, level_mode=level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 下坠期间伤害'
    return _damage('plunge_collision', level=level, level_mode=level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 低空/高空坠地冲击伤害 [param8]'
    return _damage('low_plunge', level=level, level_mode=level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 低空/高空坠地冲击伤害 [param9]'
    return _damage('high_plunge', level=level, level_mode=level_mode)


def skill_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '低温烹饪 · 技能伤害'
    return _damage('skill_initial', level=level, level_mode=level_mode)


def skill_tick(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '低温烹饪 · 冻霜芭菲伤害'
    return _damage('skill_tick', level=level, level_mode=level_mode)


def arkhe(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '低温烹饪 · 流涌之刃伤害'
    return _damage('arkhe', level=level, level_mode=level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '花刀技法 · 技能伤害'
    return _damage('burst', level=level, level_mode=level_mode)


CHARACTER_ID = 10000112
# ChineseSimplified/talents/escoffier.json passive1 / passive2.
# These constants occur in descriptions, not in level-dependent numeric arrays.
RECOVERY_PERCENT = 138.24
RECOVERY_DURATION = 9
RECOVERY_INTERVAL = 1
RESISTANCE_SHRED = (5, 10, 15, 55)
SHRED_DURATION = 12


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return SkillAction(character_key='escoffier', character_id=CHARACTER_ID, key=key, level=level, level_mode=level_mode)


def cast_normal_attack_1(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第一段。"""
    return _action('normal_attack_1', level, level_mode)


def cast_normal_attack_2(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第二段。"""
    return _action('normal_attack_2', level, level_mode)


def cast_normal_attack_3(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第三段，按顺序包含两次伤害。"""
    return _action('normal_attack_3', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """一次重击；不计算体力消耗。"""
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """下坠期间的一次碰撞伤害，按实际命中情况单独调用。"""
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """低空下落攻击的落地伤害，不包含下坠期间的碰撞。"""
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """高空下落攻击的落地伤害，不包含下坠期间的碰撞。"""
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """点按低温烹饪：初始伤害、命中减抗、后续攻击说明。"""
    return _action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """花刀技法：伤害、全队治疗、命中减抗、持续治疗说明。"""
    return _action('burst', level, level_mode)


def cast_skill_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """冻霜芭菲：计算一次持续攻击，调用者确认该次攻击发生。"""
    return _action('skill_tick', level, level_mode)


def recovery_tick() -> SkillAction:
    """康复食疗：计算一次当前场上角色治疗，调用者确认效果仍生效。"""
    return _action('recovery_tick', 10)


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != CHARACTER_ID or request.action.character_id != CHARACTER_ID:
        raise ValueError('Escoffier actions require Escoffier as caster')
    key, level = request.action.key, request.action.level
    base_level = level
    cons = constellation_level(caster, request.party[request.caster_index].constellation)
    combat = 'combat2' if key in ('skill', 'skill_tick') else 'combat3' if key == 'burst' else 'combat1'
    from .. import team_skill_bonus
    bonus = team_skill_bonus(request) if combat == 'combat2' and request.action.level_mode == 'base' else 0
    level = talent_level(combat, min(15, level + bonus), cons, request.action.level_mode)
    if not 1 <= level <= 15:
        raise ValueError('Skill level must be between 1 and 15')
    basic_attacks = {
        'normal_attack_1': (normal_attack_1,),
        'normal_attack_2': (normal_attack_2,),
        'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
        'charged_attack': (charged_attack,),
        'plunge_collision': (plunge_collision,),
        'low_plunge': (low_plunge,),
        'high_plunge': (high_plunge,),
    }
    if key in basic_attacks:
        # These attacks do not trigger Escoffier's skill/burst-only resistance debuff.
        return ActionEffects(damages=[factory(level=level) for factory in basic_attacks[key]])
    if key not in ('skill', 'burst', 'skill_tick', 'recovery_tick', 'c6_followup'):
        raise ValueError(f'Unsupported Escoffier action: {key}')
    ascension = caster.ascension
    text = read_json('ChineseSimplified/talents/escoffier.json')
    values = read_json('stats/talents.json')['escoffier']

    def parameter(combat, param):
        array = values[combat][param]
        validate_skill_arrays({param: array})
        return array[level - 1]

    effects = ActionEffects()
    if key == 'recovery_tick':
        if ascension < 1:
            raise ValueError('Recovery healing requires ascension 1')
        effects.healings.append(HealingEffect(
            healing=Healing(name=text['passive1']['name'], multiplier=RECOVERY_PERCENT),
            target='active',
        ))
        return effects

    damage_factory = {'c6_followup': c6_followup, 'skill': skill_initial,
                      'skill_tick': skill_tick, 'burst': burst}
    effects.damages.append(damage_factory[key](level=level, level_mode='final'))
    if key == 'burst':
        effects.healings.append(HealingEffect(
            healing=Healing(name=text['combat3']['name'],
                            multiplier=parameter('combat3', 'param2') * 100,
                            flat=parameter('combat3', 'param3')),
            target='party',
        ))
        if ascension >= 1:
            effects.periodic_effects.append(PeriodicEffect(
                effect_id='escoffier.recovery', source_id=caster.id,
                name=text['passive1']['name'], target='active', duration=RECOVERY_DURATION + (6 if cons >= 4 else 0),
                interval=RECOVERY_INTERVAL, action=recovery_tick(),
            ))
    elif key == 'skill':
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='escoffier.cold_storage', source_id=caster.id,
            name=text['combat2']['name'], target='enemy',
            duration=parameter('combat2', 'param3'), action=cast_skill_tick(level=base_level, level_mode=request.action.level_mode),
            # Upstream does not specify the tick interval as a numeric parameter.
            interval=None,
        ))

    if ascension >= 4 and request.hit:
        count = sum(member.character.element in (Element.HYDRO, Element.CRYO)
                    for member in request.party)
        if count:
            amount = RESISTANCE_SHRED[count - 1]
            effects.applied_effects.append(AppliedEffect(
                effect_id='escoffier.inspiration', source_id=caster.id, target='enemy',
                duration=SHRED_DURATION, buff=Buff(
                    name=text['passive2']['name'],
                    elemental_resistance_shred={Element.HYDRO: amount, Element.CRYO: amount},
                ),
            ))
    return effects


def validate_data(directory) -> None:
    """Validate every upstream parameter used by this character before installation."""
    for rule in _DAMAGE_COMPONENTS.values():
        read_damage_skill('escoffier', rule, directory=directory)
    values = read_json('stats/talents.json', directory)['escoffier']
    validate_skill_arrays({
        'healing_ratio': values['combat3']['param2'],
        'healing_flat': values['combat3']['param3'],
        'skill_duration': values['combat2']['param3'],
    })
    text = read_json('ChineseSimplified/talents/escoffier.json', directory)
    for passive in ('passive1', 'passive2'):
        if not text[passive]['name']:
            raise ValueError(f'Missing Escoffier {passive} name')


def resolve_constellation_skill(skill: Skill, character, override=None) -> Skill:
    """Resolve tagged skills without changing the caller's multiplier or metadata."""
    source = skill.source
    if source is None or source.character_key != 'escoffier' or source.character_id != character.id:
        return skill
    SkillSource.model_validate(source.model_dump())
    rule = _DAMAGE_COMPONENTS[source.key]
    level = talent_level(rule[0], source.level, constellation_level(character, override), source.level_mode)
    return skill.model_copy(deep=True, update={
        'multiplier': read_damage_skill('escoffier', rule, level=level).multiplier,
    })


def c6_followup(*, level: int | None = None, level_mode: LevelMode = 'final') -> Skill:
    """A single fixed-scaling special parfait; no talent-level scaling."""
    # Keep the shared factory signature while rejecting invalid inputs consistently.
    SkillSource(character_id=CHARACTER_ID, character_key='escoffier', key='c6_followup',
                level=10 if level is None else level, level_mode=level_mode)
    return Skill(name='特级冻霜芭菲', multiplier=500, element='ice', damage_type='skill')


def cast_c6_followup() -> SkillAction:
    """Caller confirms active cold storage, a qualifying hit, and the 0.5s cooldown."""
    return _action('c6_followup', 10)
