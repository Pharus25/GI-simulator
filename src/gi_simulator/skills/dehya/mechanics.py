"""迪希雅：熔铁流狱（净焰剑狱、剑域炽焰、赤鬃之血）、炎啸狮子咬、突破天赋与命座规则；
不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/dehya.json、constellations/dehya.json；
机制细节、帧数、ICD 与产球按 gcsim（../gcsim/internal/characters/dehya/）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    FollowupAction,
    HealingEffect,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    charged_attack,
    flame_manes_fist,
    high_plunge,
    incineration_drive,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
)
from .definition import (
    A1_ICD,
    A1_NAME,
    A1_REDUCTION_DURATION,
    A1_REDUCTION_MULT,
    A4_DOT_COUNT,
    A4_DOT_HEAL,
    A4_HP_THRESHOLD,
    A4_ICD,
    A4_INITIAL_HEAL,
    A4_NAME,
    BURST_NAME,
    C1_BURST_HP_RATIO,
    C1_HP_BONUS,
    C1_NAME,
    C1_SKILL_HP_RATIO,
    C2_DAMAGE_BONUS,
    C2_EXTEND_DURATION,
    C2_NAME,
    C4_ENERGY,
    C4_HEAL_RATIO,
    C4_ICD,
    C4_NAME,
    C6_CRIT_DMG_PER_STACK,
    C6_CRIT_RATE,
    C6_EXTEND_DURATION,
    C6_ICD,
    C6_MAX_STACKS,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    FIELD_TERM,
    FIST_TERM,
    KICK_TERM,
    RECAST_TERM,
    REDMANES_BLOOD_DURATION,
    REDMANES_BLOOD_TERM,
    SKILL_DURATION,
    SKILL_ICD,
    SKILL_NAME,
)
from .models import DehyaState

ID = CHARACTER_ID
SOURCE = 'character:dehya'
BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'normal_attack_4': (normal_attack_4,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}
FIELD_EXCLUDED = frozenset(('skill_initial', 'skill_recast', 'skill_field'))
EXPIRY_KEYS = ('field', 'field_icd', 'burst', 'c4_icd', 'c6_icd', 'a1_reduction', 'a1_icd', 'a4_icd')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def state_of(request):
    return request.character_states.get(ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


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


def ensure_state(request: ActionRequest) -> DehyaState:
    state = state_of(request)
    if state is None:
        state = DehyaState()
        request.character_states[ID] = state
    return state


def trigger_a1_reduction(request: ActionRequest) -> bool:
    """突破一：通过剑域炽焰或炎啸狮子咬回收净焰剑狱后的 6 秒内，赤鬃之血伤害降低 60%（2 秒冷却）。"""
    _, member = owner(request)
    state = ensure_state(request)
    if member is None or member.character.ascension < 1:
        return False
    if not state.a1_reduction_ready:
        return False
    state.a1_reduction_ready = False
    state.a1_reduction_active = True
    record_rule('a1', True, f'{A1_NAME}：回收{FIELD_TERM}，{REDMANES_BLOOD_TERM}自伤降低 60%',
                duration=A1_REDUCTION_DURATION)
    return True


def trigger_a4_heal(request: ActionRequest, effects: ActionEffects) -> bool:
    """突破二：生命值低于 40% 时立即恢复 20% 生命值上限，并在后续 10 秒内每 2 秒恢复 6%。"""
    own_idx, member = owner(request)
    state = ensure_state(request)
    if own_idx is None or member is None or member.character.ascension < 4:
        return False
    if not state.a4_ready:
        return False
    health = request.health_states.get(ID)
    max_hp = resolve_member_stats(request, own_idx)['hp']
    if health is None or max_hp <= 0 or health.current / max_hp >= A4_HP_THRESHOLD:
        return False
    state.a4_ready = False
    effects.state_events.append(StateEvent(source_id=ID, key='dehya.a4_icd', operation='refresh', duration=A4_ICD))
    effects.healings.append(HealingEffect(
        target='member',
        target_index=own_idx,
        healing=Healing(name=A4_NAME, scaling_stat=ScalingStat.HP, multiplier=A4_INITIAL_HEAL * 100),
    ))
    record_rule('a4', True, f'{A4_NAME}：生命值低于 40%，触发恢复',
                initial_heal=max_hp * A4_INITIAL_HEAL, dot_count=A4_DOT_COUNT, dot_ratio=A4_DOT_HEAL)
    return True


def mitigate_damage(request: ActionRequest, raw_amount: float) -> tuple[float, float]:
    """赤鬃之血消解部分伤害；返回（消解量，剩余受伤量）。"""
    own_idx, member = owner(request)
    state = ensure_state(request)
    if own_idx is None or member is None or not state.field_active or raw_amount <= 0:
        return 0.0, raw_amount
    max_hp = resolve_member_stats(request, own_idx)['hp']
    cap_ratio = DEFINITION.named_parameter('redmanes_blood_cap', state.skill_level)
    if state.redmanes_blood >= cap_ratio * max_hp:
        return 0.0, raw_amount
    ratio = DEFINITION.named_parameter('skill_mitigation', state.skill_level)
    mitigated = raw_amount * ratio
    state.redmanes_blood += mitigated
    remaining = max(0.0, raw_amount - mitigated)
    record_rule('redmanes_blood', True, f'{REDMANES_BLOOD_TERM}消解伤害',
                mitigated=mitigated, remaining=remaining, stored=state.redmanes_blood)
    return mitigated, remaining


def expire_in_place(request: ActionRequest, name: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if name == 'field':
        state.field_active = False
        state.has_recast_skill = False
    elif name == 'field_icd':
        state.field_icd_ready = True
    elif name == 'burst':
        state.burst_active = False
    elif name == 'c4_icd':
        state.c4_ready = True
    elif name == 'c6_icd':
        state.c6_ready = True
    elif name == 'a1_reduction':
        state.a1_reduction_active = False
    elif name == 'a1_icd':
        state.a1_reduction_ready = True
    elif name == 'a4_icd':
        state.a4_ready = True


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    own_idx, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    state = ensure_state(request)

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])

    if key == 'charged_attack_final':
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage('charged_attack_final', level, 'final')])

    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        if state.battle_managed:
            record_rule('skill', True, f'施放{SKILL_NAME}')
            return ActionEffects(damages=[DEFINITION.damage('skill_initial', level, 'final')])
        if state.field_active and not state.has_recast_skill:
            return _build_skill_recast(request, state, level, cons)
        state.has_recast_skill = False
        state.has_c2_damage_buff = False
        state.field_active = True
        state.field_icd_ready = True
        record_rule('skill', True, f'施放{SKILL_NAME}，产生{FIELD_TERM}', duration=SKILL_DURATION)
        return ActionEffects(
            damages=[DEFINITION.damage('skill_initial', level, 'final')],
            state_events=[
                StateEvent(source_id=ID, key='dehya.field', operation='refresh', duration=SKILL_DURATION),
                StateEvent(source_id=ID, key='dehya.field_icd', operation='clear'),
            ],
        )

    if key == 'skill_recast':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        if state.battle_managed:
            record_rule('skill_recast', True, f'施放{RECAST_TERM}')
            return ActionEffects(damages=[DEFINITION.damage('skill_recast', level, 'final')])
        return _build_skill_recast(request, state, level, cons)

    if key == 'skill_field':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        return ActionEffects(damages=[DEFINITION.damage('skill_field', level, 'final')])

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_level = level
        state.c6_stacks = 0
        state.c4_ready = True
        state.c6_ready = True
        if not state.battle_managed:
            state.burst_active = True
            state.burst_counter = 1
            if state.field_active:
                trigger_a1_reduction(request)
            record_rule('burst', True, f'施放{BURST_NAME}，进入炽炎狮子状态')
            return ActionEffects(
                damages=[flame_manes_fist(level=level, level_mode='final')],
                state_events=[
                    StateEvent(source_id=ID, key='dehya.burst', operation='refresh', duration=4.1),
                ],
            )
        record_rule('burst', True, f'施放{BURST_NAME}')
        return ActionEffects(damages=[])

    if key == 'flame_manes_fist':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_level = level
        return ActionEffects(damages=[flame_manes_fist(level=level, level_mode='final')])

    if key == 'incineration_drive':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_level = level
        return ActionEffects(damages=[incineration_drive(level=level, level_mode='final')])

    raise ValueError(f'Unsupported dehya action: {key}')


def _build_skill_recast(request: ActionRequest, state: DehyaState, level: int, cons: int) -> ActionEffects:
    state.has_recast_skill = True
    state.field_active = True
    trigger_a1_reduction(request)
    events = []
    if cons >= 2 and not state.battle_managed:
        events.append(StateEvent(source_id=ID, key='dehya.field', operation='extend', duration=C2_EXTEND_DURATION))
        record_rule('c2', True, f'{C2_NAME}：{RECAST_TERM}延长{FIELD_TERM}持续时间', extend=C2_EXTEND_DURATION)
    record_rule('skill_recast', True, f'施放{RECAST_TERM}，重放{FIELD_TERM}')
    return ActionEffects(
        damages=[DEFINITION.damage('skill_recast', level, 'final')],
        state_events=events,
    )


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or index != own_idx:
        return []
    cons = cons_of(member)
    result = []
    if cons >= 1:
        result.append(_buff('c1', name=C1_NAME, hp_percent=C1_HP_BONUS))
    if cons >= 6:
        stacks = state.c6_stacks if state is not None else 0
        result.append(_buff(
            'c6',
            name=C6_NAME,
            crit_rate=C6_CRIT_RATE,
            crit_damage=stacks * C6_CRIT_DMG_PER_STACK,
            damage_types=['burst'],
        ))
    return result


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None:
        return
    cons = cons_of(member)
    key = source.key

    if key in ('skill_initial', 'skill_recast', 'skill_field'):
        max_hp = resolve_member_stats(request, own_idx)['hp']
        if key == 'skill_field':
            hp_ratio = DEFINITION.named_parameter('skill_field_hp', state.skill_level)
            hp_dmg = max_hp * hp_ratio
            resolution.additive_base_damage += hp_dmg
            resolution.modifier_usages.append(BuffUsage(
                name=f'{SKILL_NAME}·{FIELD_TERM}',
                origin=origin('skill'),
                recipient_id=ID,
                values={'additive_base_damage': hp_dmg},
                category='modifier',
            ))
            if state.has_c2_damage_buff and cons >= 2:
                resolution.buffs.append(_buff('c2', name=C2_NAME, damage_bonus=C2_DAMAGE_BONUS))
                record_rule('c2', True, f'{C2_NAME}：{FIELD_TERM}下次协同攻击伤害提升', bonus=C2_DAMAGE_BONUS)
        if cons >= 1:
            c1_dmg = max_hp * C1_SKILL_HP_RATIO
            resolution.additive_base_damage += c1_dmg
            resolution.modifier_usages.append(BuffUsage(
                name=C1_NAME,
                origin=origin('c1'),
                recipient_id=ID,
                values={'additive_base_damage': c1_dmg},
                category='modifier',
            ))
    elif key in ('flame_manes_fist', 'incineration_drive'):
        max_hp = resolve_member_stats(request, own_idx)['hp']
        param_name = 'burst_punch_hp' if key == 'flame_manes_fist' else 'burst_kick_hp'
        hp_ratio = DEFINITION.named_parameter(param_name, state.burst_level)
        hp_dmg = max_hp * hp_ratio
        resolution.additive_base_damage += hp_dmg
        resolution.modifier_usages.append(BuffUsage(
            name=f'{BURST_NAME}·{FIST_TERM if key == "flame_manes_fist" else KICK_TERM}',
            origin=origin('burst'),
            recipient_id=ID,
            values={'additive_base_damage': hp_dmg},
            category='modifier',
        ))
        if cons >= 1:
            c1_dmg = max_hp * C1_BURST_HP_RATIO
            resolution.additive_base_damage += c1_dmg
            resolution.modifier_usages.append(BuffUsage(
                name=C1_NAME,
                origin=origin('c1'),
                recipient_id=ID,
                values={'additive_base_damage': c1_dmg},
                category='modifier',
            ))


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, _health_events=None) -> None:
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None:
        return
    cons = cons_of(member)
    key = source.key

    if key == 'skill_field' and state.has_c2_damage_buff:
        state.has_c2_damage_buff = False

    if key in ('flame_manes_fist', 'incineration_drive'):
        if cons >= 4 and state.c4_ready:
            state.c4_ready = False
            effects.state_events.append(StateEvent(
                source_id=ID, key='dehya.c4_icd', operation='refresh', duration=C4_ICD,
            ))
            effects.energy_events.append(EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY, reason=C4_NAME,
            ))
            effects.healings.append(HealingEffect(
                target='member',
                target_index=own_idx,
                healing=Healing(name=C4_NAME, scaling_stat=ScalingStat.HP, multiplier=C4_HEAL_RATIO * 100),
            ))
            record_rule('c4', True, f'{C4_NAME}：命中回复能量与生命值', energy=C4_ENERGY)

        if (
            cons >= 6
            and key == 'flame_manes_fist'
            and context.critical
            and state.burst_active
            and state.c6_stacks < C6_MAX_STACKS
            and state.c6_ready
        ):
            state.c6_ready = False
            state.c6_stacks += 1
            effects.state_events.append(StateEvent(
                source_id=ID, key='dehya.c6_icd', operation='refresh', duration=C6_ICD,
            ))
            effects.state_events.append(StateEvent(
                source_id=ID, key='dehya.burst', operation='extend', duration=C6_EXTEND_DURATION,
            ))
            record_rule('c6', True, f'{C6_NAME}：{FIST_TERM}暴击叠加暴伤并延长持续时间',
                        stacks=state.c6_stacks, extend=C6_EXTEND_DURATION)


def _trigger_field_coordinated(request: ActionRequest, effects: ActionEffects, trigger_source) -> None:
    state = state_of(request)
    if state is None or not state.field_active:
        return
    if not state.field_icd_ready:
        record_rule('skill', False, f'{FIELD_TERM}协同攻击冷却中')
        return
    state.field_icd_ready = False
    effects.state_events.append(StateEvent(
        source_id=ID, key='dehya.field_icd', operation='refresh', duration=SKILL_ICD,
    ))
    effects.followups.append(FollowupAction(
        source_id=ID,
        reason=FIELD_TERM,
        phase='after_hit',
        skill=DEFINITION.damage('skill_field', state.skill_level, 'final'),
    ))
    record_rule('skill', True, f'{FIELD_TERM}触发协同攻击', trigger_source=trigger_source)


def on_party_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """领域存在时，场上攻击命中敌人每 2.5 秒触发 1 次协同攻击。"""
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or not state.field_active:
        return
    if event.result.expected <= 0:
        return
    source = event.skill.source
    if not state.battle_managed and source is not None and source.character_id == ID and source.key in FIELD_EXCLUDED:
        return
    _trigger_field_coordinated(request, effects, event.source_id)


def on_reaction_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """剧变与直接月/星反应伤害同样使敌人受到伤害，可触发协同攻击（同 gcsim OnEnemyDamage）。"""
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or not state.field_active:
        return
    if event.result.expected <= 0:
        return
    _trigger_field_coordinated(request, effects, getattr(event, 'source_id', None))


def on_health_events(request: ActionRequest, events, effects: ActionEffects) -> None:
    """生命值变化后检查突破二低血量回血。"""
    _, member = owner(request)
    if member is None or member.character.ascension < 4:
        return
    if any(event.target_id == ID and event.after < event.before for event in events):
        trigger_a4_heal(request, effects)
