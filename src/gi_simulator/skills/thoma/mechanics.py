"""托马：动作效果与规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/thoma.json、constellations/thoma.json。
烈烧佑命护盾在获取新护盾时按本地描述叠加剩余吸收量并刷新持续时间，不超过上限
（gcsim skill.go 对战技传入 shouldStack=false 取最大值，此处按本地描述统一叠加）。
"""
from typing import Literal

from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, ShieldEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    charged_attack, high_plunge, low_plunge, normal_attack_1, normal_attack_2, normal_attack_3, normal_attack_4,
    plunge_collision,
)
from .definition import (
    A1_MAX_STACKS, A1_NAME, A1_SHIELD_STRENGTH_PER_STACK, A4_HP_BONUS, A4_NAME, BURST_STATE_NAME,
    C2_EXTRA_DURATION_SECONDS, C4_ENERGY_RESTORE, C4_NAME, C6_DAMAGE_BONUS, C6_DURATION_SECONDS, C6_NAME,
    CHARACTER_ID, DEFINITION, SHIELD_NAME,
)
from .models import ThomaState

ID = CHARACTER_ID
SOURCE = 'character:thoma'

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3, normal_attack_3),
    'normal_attack_4': (normal_attack_4,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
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


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def own_hp(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['hp']


def initialize_state(request):
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, ThomaState())


def burst_duration(member, level):
    base = DEFINITION.named_parameter('burst_duration', level)
    return base + (C2_EXTRA_DURATION_SECONDS if cons_of(member) >= 2 else 0.0)


def shield_cap(hp, skill_level):
    return DEFINITION.named_parameter('shield_cap_hp', skill_level) * hp + DEFINITION.named_parameter('shield_cap_flat', skill_level)


def grant_shield(
    request,
    effects: ActionEffects,
    state: ThomaState,
    member,
    *,
    kind: Literal['skill', 'burst'],
    existing_hp: float | None = None,
    a1_ready: bool = True,
):
    """唤出或叠加烈烧佑命护盾，并触发突破一（甲衣交叠）与六命（炽烧的至心）。"""
    hp = own_hp(request)
    if kind == 'skill':
        base = (DEFINITION.named_parameter('skill_shield_hp', state.skill_level) * hp
                + DEFINITION.named_parameter('skill_shield_flat', state.skill_level))
        duration = DEFINITION.named_parameter('skill_shield_duration', state.skill_level)
    else:
        base = (DEFINITION.named_parameter('burst_shield_hp', state.burst_level) * hp
                + DEFINITION.named_parameter('burst_shield_flat', state.burst_level))
        duration = DEFINITION.named_parameter('burst_shield_duration', state.burst_level)
    cap = shield_cap(hp, state.skill_level)
    prior = state.shield_absorption if existing_hp is None else existing_hp
    absorption = min(prior + base, cap)
    state.shield_absorption = absorption
    effects.emitted_events.append(ShieldEvent(
        source_id=ID,
        element='pyro',
        target_id=request.party[request.active_index].character.id,
        absorption=absorption,
        duration=duration,
    ))
    record_rule('skill_shield', True, f'获得{SHIELD_NAME}', base=base, prior=prior, absorption=absorption, cap=cap)

    if member.character.ascension >= 1 and a1_ready and state.a1_stacks < A1_MAX_STACKS:
        state.a1_stacks += 1
        record_rule('a1', True, f'{A1_NAME}叠层', stacks=state.a1_stacks)

    if cons_of(member) >= 6:
        c6_buff = _buff(
            'c6',
            name=C6_NAME,
            damage_bonus=C6_DAMAGE_BONUS,
            damage_types=['normal', 'charged', 'plunge'],
        )
        effects.applied_effects.extend(
            AppliedEffect(
                effect_id='thoma.c6',
                source_id=ID,
                target='member',
                target_index=i,
                duration=C6_DURATION_SECONDS,
                origin=origin('c6'),
                buff=c6_buff,
            )
            for i in range(len(request.party))
        )
        record_rule('c6', True, f'{C6_NAME}提升全队普攻/重击/下落伤害', bonus=C6_DAMAGE_BONUS)


def collect_buffs(request, index):
    """突破一：当前场上角色获取或刷新烈烧佑命护盾时提升护盾强效。"""
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or member.character.ascension < 1 or state is None or state.a1_stacks <= 0:
        return []
    if index != request.active_index:
        return []
    return [_buff('a1', name=A1_NAME, shield_strength=A1_SHIELD_STRENGTH_PER_STACK * state.a1_stacks)]


def apply_hit_modifiers(request, resolution, context, effects):
    """突破四：炽火崩破伤害提高，提高值相当于托马生命值上限的 2.2%。"""
    source = resolution.skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return
    if source.key != 'fiery_collapse':
        return
    _, member = owner(request)
    if member is None or member.character.ascension < 4:
        return
    addition = own_hp(request) * A4_HP_BONUS
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(
        name=A4_NAME,
        origin=origin('a4'),
        recipient_id=ID,
        values={'additive_base_damage': addition},
        category='modifier',
    ))
    record_rule('a4', True, f'{A4_NAME}提升炽火崩破基础伤害', additive_base_damage=addition)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]]
        return effects
    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        effects.damages.append(DEFINITION.damage('skill_damage', level, 'final'))
        if not state.defer_shield:
            grant_shield(request, effects, state, member, kind='skill')
        return effects
    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_level = level
        state.burst_active = True
        duration = burst_duration(member, level)
        effects.damages.append(DEFINITION.damage('burst_damage', level, 'final'))
        effects.state_events.append(StateEvent(
            source_id=ID, key='thoma.burst', operation='refresh', duration=duration,
        ))
        record_rule('burst', True, f'施放{BURST_STATE_NAME}', duration=duration)
        if cons_of(member) >= 4 and not state.defer_shield:
            effects.energy_events.append(EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY_RESTORE, reason=C4_NAME,
            ))
            record_rule('c4', True, f'{C4_NAME}恢复元素能量', amount=C4_ENERGY_RESTORE)
        return effects
    if key == 'fiery_collapse':
        if not state.burst_active:
            raise ValueError('Fiery Collapse requires Crimson Ooyoroi to be active')
        effects.damages.append(DEFINITION.damage('fiery_collapse', state.burst_level, 'final'))
        if not state.defer_shield:
            grant_shield(request, effects, state, member, kind='burst')
        return effects
    raise ValueError(f'Unsupported thoma action: {key}')
