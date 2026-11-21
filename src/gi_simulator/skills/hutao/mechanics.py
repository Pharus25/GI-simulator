"""胡桃：彼岸蝶舞、血梅香、安神秘法、突破与二命；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/hutao.json、constellations/hutao.json。
未提供生命状态时不扣血，生命值按满血计算。四命（击败敌人）与六命（免死）不模拟。
"""
from enka.enums.gi import Element, FightPropType
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.stats import fight_value
from gi_simulator.equipment.weapons.builds import weapon_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.health import HealthChange
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (CHARACTER_ID, DEFINITION, PARAMITA_NAME, BURST_NAME, A1_NAME, A4_NAME, C2_NAME, ATTACK_CAP,
                         LOW_HP, A1_CRIT_RATE, A1_DURATION, A4_PYRO_BONUS, C2_HP, PARAMITA_FRAMES, BLOSSOM_FRAMES)
from .models import HutaoState

ID = CHARACTER_ID
SOURCE = 'character:hutao'
BASIC_ATTACKS = {
    **{f'normal_attack_{n}': (f'normal_attack_{n}',) for n in (1, 2, 3, 4, 6)},
    'normal_attack_5': ('normal_attack_5_1', 'normal_attack_5_2'),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, duration=None, operation='refresh'):
    effects.state_events.append(StateEvent(source_id=ID, key=f'hutao.{key}', operation=operation, duration=duration))


def health_ratio(request):
    health = request.health_states.get(ID)
    return 1.0 if health is None else health.current / health.maximum


def base_attack(member):
    return (fight_value(member.character, FightPropType.FIGHT_PROP_BASE_ATTACK)
            + weapon_stats(member.character, member.weapon).get('base_attack', 0))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, HutaoState())
    if not isinstance(state, HutaoState):
        raise ValueError('Invalid Hu Tao state')


# ---- Buff 与命中修正 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """彼岸蝶舞的攻击力提升；突破四：生命值不高于 50% 时火伤加成。"""
    state = request.character_states.get(ID)
    own, member = owner(request)
    if state is None or member is None or index != own:
        return []
    result = []
    if state.paramita and state.paramita_attack:
        result.append(_buff('paramita', name=PARAMITA_NAME, flat_attack=state.paramita_attack))
    if member.character.ascension >= 4 and health_ratio(request) <= LOW_HP / 100:
        result.append(_buff('a4', name=A4_NAME, elemental_damage_bonus={Element.PYRO: A4_PYRO_BONUS}))
    return result


def apply_hit_modifiers(request, resolution, context, effects):
    """二命：血梅香伤害提高胡桃生命值上限的 10%。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key != 'blood_blossom':
        return
    index, member = owner(request)
    if cons_of(member) < 2:
        return
    addition = resolve_member_stats(request, index)['hp'] * C2_HP / 100
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=C2_NAME, origin=origin('c2'), recipient_id=ID,
                                                values={'additive_base_damage': addition}, category='modifier'))


# ---- 彼岸蝶舞 ----------------------------------------------------------------------------------

def enter_paramita(request, effects, state, member, level):
    """消耗 30% 当前生命值，按进入时的生命值上限确定攻击力提升（不超过基础攻击力的 400%）。"""
    index, _ = owner(request)
    health = request.health_states.get(ID)
    if health is not None:
        cost = health.current * DEFINITION.named_parameter('skill_hp_cost', level)
        settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=-cost, reason='drain')], effects)
        record_rule('skill_cost', True, '施放战技消耗生命值', amount=cost)
    hp = resolve_member_stats(request, index)['hp']
    bonus = min(DEFINITION.named_parameter('paramita_attack', level) * hp, base_attack(member) * ATTACK_CAP / 100)
    state.paramita, state.paramita_attack, state.skill_level = True, bonus, level
    state_event(effects, 'paramita', PARAMITA_FRAMES / 60)
    record_rule('paramita', True, f'进入{PARAMITA_NAME}', attack=bonus)


def end_paramita(request):
    """彼岸蝶舞结束（到期或退场）：返回突破一为其他队伍角色施加的暴击率提升。"""
    effects = ActionEffects()
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None or not state.paramita:
        return effects
    state.paramita, state.paramita_attack = False, 0
    record_rule('paramita_end', True, f'{PARAMITA_NAME}结束')
    if member.character.ascension >= 1:
        for target in range(len(request.party)):
            if target != index:
                effects.applied_effects.append(AppliedEffect(
                    effect_id='hutao.a1', source_id=ID, target='member', target_index=target, duration=A1_DURATION,
                    origin=origin('a1'), buff=_buff('a1', name=A1_NAME, crit_rate=A1_CRIT_RATE)))
    return effects


def apply_blossom(effects, state):
    state.blossom = True
    state_event(effects, 'blossom', BLOSSOM_FRAMES / 60)


# ---- 动作 ------------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Hu Tao actions require Hu Tao as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
        if state.paramita:
            # 彼岸蝶舞：普攻、重击、下落转为火元素伤害（不能被附魔覆盖）。
            damages = [d.model_copy(update={'element': Element.PYRO}) for d in damages]
            if key == 'charged_attack':
                apply_blossom(effects, state)
        effects.damages = damages
    elif key == 'skill':
        enter_paramita(request, effects, state, member, DEFINITION.action_level(request, 'combat2'))
    elif key == 'blood_blossom':
        if not state.blossom:
            raise ValueError('Blood Blossom is not active')
        effects.damages.append(DEFINITION.damage('blood_blossom', state.skill_level, 'final'))
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        low = health_ratio(request) <= LOW_HP / 100
        effects.damages.append(DEFINITION.damage('burst_low_hp' if low else 'burst', level, 'final'))
        heal = DEFINITION.named_parameter('burst_heal_low_hp' if low else 'burst_heal', level)
        effects.healings.append(HealingEffect(target='caster', healing=Healing(
            name=BURST_NAME, scaling_stat=ScalingStat.HP, multiplier=heal * 100)))
        record_rule('burst', True, f'施放{BURST_NAME}', low_hp=low)
        if cons_of(member) >= 2:
            apply_blossom(effects, state)
    else:
        raise ValueError(f'Unsupported Hu Tao action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('blossom',)


def expire_hutao(request, key):
    """显式接口：清除状态并返回 (新请求, 效果)：paramita（结束彼岸蝶舞，含突破一）或 blossom。"""
    request = request.model_copy(deep=True)
    if key == 'paramita':
        return request, end_paramita(request)
    expire_in_place(request, key)
    return request, ActionEffects()


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'blossom':
        state.blossom, state.blossom_ticking = False, False
    else:
        raise ValueError(f'Unknown Hu Tao effect: {key}')
