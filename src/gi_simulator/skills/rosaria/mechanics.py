"""罗莎莉亚：动作效果、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/rosaria.json、constellations/rosaria.json；
帧数、快照、ICD 与产球按 gcsim。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from .actions import (
    burst_hit_1,
    burst_hit_2,
    cast_lance_tick,
    charged_attack,
    high_plunge,
    lance_dot,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    normal_attack_5_hit_1,
    normal_attack_5_hit_2,
    plunge_collision,
    skill_hit_1,
    skill_hit_2,
)
from .definition import (
    A1_CRIT_RATE,
    A1_DURATION,
    A1_NAME,
    A4_CRIT_SHARE_CAP,
    A4_CRIT_SHARE_RATIO,
    A4_DURATION,
    A4_NAME,
    BURST_BASE_DURATION,
    BURST_NAME,
    BURST_TICK_INTERVAL,
    C1_DURATION,
    C1_NAME,
    C1_NORMAL_DMG_BONUS,
    C2_EXTRA_DURATION,
    C2_NAME,
    C4_ENERGY,
    C4_NAME,
    C6_DURATION,
    C6_NAME,
    C6_PHYS_RES_SHRED,
    CHARACTER_ID,
    DEFINITION,
    SKILL_PARAMS,
)
from .models import RosariaState

ID = CHARACTER_ID
SOURCE = 'character:rosaria'
EXPIRY_KEYS = frozenset(('a1', 'a4', 'c1_dmg', 'c1_speed', 'c6'))

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3, normal_attack_3),
    'normal_attack_4': (normal_attack_4,),
    'normal_attack_5': (normal_attack_5_hit_1, normal_attack_5_hit_2),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> RosariaState | None:
    return request.character_states.get(ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace(
        'character_mechanism',
        SOURCE,
        reason,
        status='triggered' if triggered else 'skipped',
        mechanism_id=f'{SOURCE}.{mechanism}',
        owner_id=ID,
        **details,
    )


def state_event(effects: ActionEffects, key: str, operation: str, duration: float | None = None) -> None:
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'rosaria.{key}', operation=operation, duration=duration)
    )


def initialize_state(request: ActionRequest) -> None:
    idx, member = owner(request)
    if idx is None or member is None:
        return
    request.character_states.setdefault(ID, RosariaState())


def parse_skill_params(params) -> int:
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Rosaria skill does not accept parameters: {", ".join(sorted(unknown))}')
    nobehind = params.get('nobehind', 0)
    if type(nobehind) is not int or nobehind not in (0, 1):
        raise ValueError(f'Rosaria skill nobehind param must be 0 or 1, got {nobehind!r}')
    return nobehind


def build_effects(request: ActionRequest) -> ActionEffects:
    initialize_state(request)
    own_idx, member = owner(request)
    if own_idx is None or member is None:
        raise ValueError('Rosaria is not in the party')
    cons = cons_of(member)
    key = request.action.key
    params = request.action.params
    state = state_of(request)

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(
            damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]]
        )

    if key == 'skill':
        nobehind = parse_skill_params(params)
        level = DEFINITION.action_level(request, 'combat2')
        if state is not None:
            state.a1_skill_ready = member.character.ascension >= 1 and nobehind != 1
            state.c4_skill_ready = cons >= 4
        return ActionEffects(
            damages=[
                skill_hit_1(level=level, level_mode='final'),
                skill_hit_2(level=level, level_mode='final'),
            ]
        )

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects = ActionEffects(
            damages=[
                burst_hit_1(level=level, level_mode='final'),
                burst_hit_2(level=level, level_mode='final'),
            ]
        )
        if member.character.ascension >= 4:
            crit_rate_ratio = resolve_member_stats(request, own_idx, non_extra=True)['crit_rate']
            crit_share = min(A4_CRIT_SHARE_CAP, max(0.0, A4_CRIT_SHARE_RATIO * crit_rate_ratio * 100.0))
            if state is not None:
                state.a4_active = True
                state.a4_crit_rate = crit_share
            if crit_share > 0.0:
                a4_buff = _buff('a4', name=A4_NAME, crit_rate=crit_share, extra=True)
                for idx in range(len(request.party)):
                    if idx == own_idx:
                        continue
                    effect = AppliedEffect(
                        effect_id='rosaria.a4',
                        source_id=ID,
                        target='member',
                        target_index=idx,
                        duration=A4_DURATION,
                        buff=a4_buff,
                    )
                    effects.immediate_effects.append(effect)
                    effects.applied_effects.append(effect)
            state_event(effects, 'a4', 'refresh', A4_DURATION)
            record_rule('a4', True, f'{A4_NAME}：全队其他角色暴击率提高 {crit_share:.2f}%（持续 {A4_DURATION:.0f} 秒）',
                        crit_share=crit_share)

        duration = BURST_BASE_DURATION + (C2_EXTRA_DURATION if cons >= 2 else 0.0)
        if cons >= 2:
            record_rule('c2', True, f'{C2_NAME}：冰枪持续时间延长 {C2_EXTRA_DURATION:.0f} 秒')
        effects.periodic_effects.append(
            PeriodicEffect(
                effect_id='rosaria.lance',
                source_id=ID,
                name=BURST_NAME,
                target='enemy',
                interval=BURST_TICK_INTERVAL,
                duration=duration + 0.5,
                action=cast_lance_tick(level=level, level_mode='final'),
                snapshot=True,
            )
        )
        return effects

    if key == 'lance_tick':
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[lance_dot(level=level, level_mode='final')])

    raise ValueError(f'Unsupported rosaria action: {key}')


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    own_idx, member = owner(request)
    if own_idx is None or member is None or request.caster_index != own_idx:
        return
    if not context.hit:
        return
    skill = resolution.skill
    if skill.reaction_damage is not None:
        return

    action_char = getattr(request.action, 'character_id', None)
    if action_char not in (None, ID):
        return
    action_key = getattr(request.action, 'key', None)
    params = getattr(request.action, 'params', {})
    cons = cons_of(member)
    state = state_of(request)

    # 突破一：噬罪的告解从背后命中敌人（首段）
    if action_key == 'skill' and member.character.ascension >= 1:
        if state is not None and state.a1_skill_ready and params.get('nobehind', 0) != 1:
            state.a1_skill_ready = False
            state.a1_active = True
            effects.applied_effects.append(
                AppliedEffect(
                    effect_id='rosaria.a1',
                    source_id=ID,
                    target='member',
                    target_index=own_idx,
                    duration=A1_DURATION,
                    buff=_buff('a1', name=A1_NAME, crit_rate=A1_CRIT_RATE),
                )
            )
            state_event(effects, 'a1', 'refresh', A1_DURATION)
            record_rule('a1', True, f'{A1_NAME}：战技从背后命中，暴击率提高 {A1_CRIT_RATE:.0f}%')

    # 四命：噬罪的告解在前台暴击时恢复 5 点能量（每次施放至多 1 次）
    if action_key == 'skill' and cons >= 4 and request.active_index == own_idx and context.critical:
        if state is not None and state.c4_skill_ready:
            state.c4_skill_ready = False
            effects.energy_events.append(
                EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY, reason=C4_NAME)
            )
            record_rule('c4', True, f'{C4_NAME}：战技暴击恢复 {C4_ENERGY:.0f} 点元素能量')

    # 一命：罗莎莉亚在前台攻击暴击后，普通攻击伤害提高 10%、攻击速度提高 10%，持续 4 秒
    if cons >= 1 and request.active_index == own_idx and context.critical:
        if state is not None:
            state.c1_dmg_active = True
            state.c1_speed_active = True
        effects.applied_effects.append(
            AppliedEffect(
                effect_id='rosaria.c1_dmg',
                source_id=ID,
                target='member',
                target_index=own_idx,
                duration=C1_DURATION,
                buff=_buff('c1', name=C1_NAME, damage_bonus=C1_NORMAL_DMG_BONUS, damage_types={'normal'}),
            )
        )
        state_event(effects, 'c1_dmg', 'refresh', C1_DURATION)
        state_event(effects, 'c1_speed', 'refresh', C1_DURATION)
        record_rule('c1', True, f'{C1_NAME}：暴击后普攻增伤 {C1_NORMAL_DMG_BONUS:.0f}%、攻速提高 10%')

    # 六命：终命的圣礼攻击命中使敌人物理抗性降低 20%，持续 10 秒
    if action_key in ('burst', 'lance_tick') and cons >= 6:
        if state is not None:
            state.c6_active = True
        effects.applied_effects.append(
            AppliedEffect(
                effect_id='rosaria.c6',
                source_id=ID,
                target='enemy',
                duration=C6_DURATION,
                buff=_buff('c6', name=C6_NAME, elemental_resistance_shred={'none': C6_PHYS_RES_SHRED}),
            )
        )
        state_event(effects, 'c6', 'refresh', C6_DURATION)
        record_rule('c6', True, f'{C6_NAME}：敌人物理抗性降低 {C6_PHYS_RES_SHRED:.0f}%')


def expire_in_place(world, name: str) -> None:
    state = world.character_states.get(ID)
    if state is None:
        return
    if name == 'a1':
        state.a1_active = False
    elif name == 'a4':
        state.a4_active = False
        state.a4_crit_rate = 0.0
    elif name == 'c1_dmg':
        state.c1_dmg_active = False
    elif name == 'c1_speed':
        state.c1_speed_active = False
    elif name == 'c6':
        state.c6_active = False
