"""班尼特：动作效果、鼓舞领域与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/bennett.json、constellations/bennett.json；
领域判定间隔、加成持续时间与首次不治疗参考 gcsim。攻击力加成按施放时班尼特的基础攻击力计算。
二段蓄力与四命追击按 gcsim（四命追击由用户以动作参数 skill_hold[hold_c4=1] 指定）。不模拟领域为角色施加的火元素附着。
六命附魔不覆盖角色自身的元素伤害。
"""
from enka.enums.gi import Element, FightPropType
from gi_simulator.data.upstream import read_character_weapon_type
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.stats import fight_value
from gi_simulator.equipment.weapons.builds import weapon_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin
from .actions import cast_field_tick
from .definition import (CHARACTER_ID, DEFINITION, FIELD_NAME, C2_NAME, C6_NAME, FIELD_THRESHOLD, C1_EXTRA_RATIO,
                         C2_THRESHOLD, C2_ENERGY_RECHARGE, C6_PYRO_BONUS, C6_WEAPONS, FIELD_BUFF_DURATION)
from .models import BennettState

ID = CHARACTER_ID
SOURCE = 'character:bennett'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',),
    'normal_attack_4': ('normal_attack_4',),
    'normal_attack_5': ('normal_attack_5',),
    'charged_attack': ('charged_attack_hit_1', 'charged_attack_hit_2'),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
SKILL_KEYS = {
    'skill': ('skill_press',),
    'skill_hold': ('skill_hold_hit_1', 'skill_hold_hit_2'),
    'skill_hold_2': ('skill_hold_2_hit_1', 'skill_hold_2_hit_2', 'skill_hold_2_explosion'),
}
C4_MIN = 4
C4_FOLLOWUP = 'skill_hold_c4_followup'
# 一段蓄力的动作参数（与 gcsim 同名）：hold_c4=1 时打出四命追击。
HOLD_PARAMS = frozenset({'hold_c4'})


def parse_hold_c4(params) -> bool:
    value = (params or {}).get('hold_c4', 0)
    if type(value) is not int or value not in (0, 1):
        raise ValueError(f'Bennett skill_hold hold_c4 must be 0 or 1, got {value!r}')
    return value == 1


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def health_ratio(request, identity):
    health = request.health_states.get(identity)
    return 1.0 if health is None else health.current / health.maximum


def base_attack(member):
    """角色与武器的基础攻击力之和。"""
    return (fight_value(member.character, FightPropType.FIGHT_PROP_BASE_ATTACK)
            + weapon_stats(member.character, member.weapon).get('base_attack', 0))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, BennettState())


def collect_buffs(request, index):
    """二命：班尼特生命值低于百分之七十时元素充能效率提高。只读查询。"""
    own, member = owner(request)
    if member is None or index != own or cons_of(member) < 2:
        return []
    if health_ratio(request, ID) >= C2_THRESHOLD / 100:
        return []
    return [_buff('c2', name=C2_NAME, energy_recharge=C2_ENERGY_RECHARGE)]


# ---- 美妙旅程：鼓舞领域 -----------------------------------------------------------------

def open_field(request, effects, state, member, level, cons):
    duration = DEFINITION.named_parameter('burst_duration', level)
    ratio = DEFINITION.named_parameter('field_attack_ratio', level) * 100 + (C1_EXTRA_RATIO if cons >= 1 else 0)
    state.field_active, state.field_level, state.field_first_tick = True, level, True
    state.field_attack = ratio / 100 * base_attack(member)
    record_rule('field', True, '生成鼓舞领域', duration=duration, attack=state.field_attack)
    effects.periodic_effects.append(PeriodicEffect(
        effect_id='bennett.field', source_id=ID, name=FIELD_NAME, target='active', duration=duration,
        action=cast_field_tick(level=request.action.level, level_mode=request.action.level_mode),
        # 判定的首跳、间隔与次数见 timings.json periods；治疗加成锁定施放时的面板。
        interval=None, snapshot=True))


def field_tick(request, effects, state, cons):
    """一次领域判定：对当前场上角色按生命值给予攻击力加成或治疗。"""
    active = request.party[request.active_index]
    ratio = health_ratio(request, active.character.id)
    first, state.field_first_tick = state.field_first_tick, False
    if not first and ratio < FIELD_THRESHOLD / 100:
        level = state.field_level
        effects.healings.append(HealingEffect(target='active', healing=Healing(
            name=f'{FIELD_NAME}·治疗', scaling_stat=ScalingStat.HP,
            multiplier=DEFINITION.named_parameter('field_heal_percent', level) * 100,
            flat=DEFINITION.named_parameter('field_heal_flat', level))))
        record_rule('field_heal', True, '当前场上角色生命值较低，恢复生命值')
    if cons < 1 and ratio <= FIELD_THRESHOLD / 100:
        record_rule('field_attack', False, '当前场上角色生命值不高于百分之七十')
        return
    fields = {'name': f'{FIELD_NAME}·攻击力加成', 'flat_attack': state.field_attack, 'extra': True}
    rule = 'field_attack'
    if cons >= 6 and read_character_weapon_type(active.character.id, name=active.character.name) in C6_WEAPONS:
        fields['elemental_damage_bonus'] = {Element.PYRO: C6_PYRO_BONUS}
        record_rule('c6', True, '领域内的近战角色火元素伤害加成提高', bonus=C6_PYRO_BONUS)
    record_rule(rule, True, '当前场上角色获得攻击力加成', attack=state.field_attack)
    effects.applied_effects.append(AppliedEffect(
        effect_id='bennett.field_attack', source_id=ID, target='member', target_index=request.active_index,
        duration=FIELD_BUFF_DURATION, origin=origin(rule), buff=_buff(rule, **fields)))


def apply_c6_infusion(request, resolution, context, effects):
    """六命：持有鼓舞领域攻击力加成的近战角色，普攻、重击与下落攻击的物理伤害转为火元素伤害。"""
    _, owner_member = owner(request)
    if owner_member is None or cons_of(owner_member) < 6:
        return
    attacker = request.party[request.caster_index]
    skill = resolution.skill
    if (skill.element != Element.NONE or skill.damage_type not in ('normal', 'charged', 'plunge')
            or skill.source is None or skill.source.character_id != attacker.character.id):
        return
    if read_character_weapon_type(attacker.character.id, name=attacker.character.name) not in C6_WEAPONS:
        return
    if not any(getattr(e, 'effect_id', None) == 'bennett.field_attack' for e in attacker.buffs):
        return
    resolution.skill = skill.model_copy(update={'element': Element.PYRO})
    record_rule('c6_infusion', True, '鼓舞领域内的近战角色获得火元素附魔', target=attacker.character.id)


def in_field_buff(request):
    """班尼特自己当前是否持有鼓舞领域的攻击力加成（突破四判定）。"""
    index, member = owner(request)
    return member is not None and any(getattr(e, 'effect_id', None) == 'bennett.field_attack'
                                      for e in member.buffs)


# ---- 到期 ---------------------------------------------------------------------------------

def expire_bennett(request, key):
    """结束指定状态并返回新请求：field（鼓舞领域消失）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key != 'field':
        raise ValueError(f'Unknown Bennett effect: {key}')
    state.field_active = False
    record_rule('field', True, '鼓舞领域消失')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key in SKILL_KEYS:
        names = SKILL_KEYS[key]
        if key == 'skill_hold' and parse_hold_c4(request.action.params):
            if cons < C4_MIN:
                raise ValueError('Bennett skill_hold[hold_c4=1] requires constellation 4')
            record_rule('c4', True, '一段蓄力第二段攻击中进行普通攻击，施放追击')
            names += (C4_FOLLOWUP,)
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in names]
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(DEFINITION.damage('burst', level, 'final'))
        open_field(request, effects, state, member, level, cons)
    elif key == 'field_tick':
        if not state.field_active:
            raise ValueError('Inspiration Field tick requires an active field')
        field_tick(request, effects, state, cons)
    else:
        raise ValueError(f'Unsupported Bennett action: {key}')
    return effects
