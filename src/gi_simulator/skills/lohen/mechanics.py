"""洛恩：动作效果、奇谋状态、欢悦/争胜与命座规则。"""
from enka.enums.gi import Element, FightPropType

from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.stats import fight_value
from gi_simulator.equipment.common import current_energy
from gi_simulator.equipment.weapons.builds import weapon_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction, SkillAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.skills.lohen.models import LohenHitInputs, LohenInputs, LohenState
from .actions import (
    burst as burst_hit,
    c2_blade as c2_blade_hit,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    normal_attack_5_hit_1,
    normal_attack_5_hit_2,
    plunge_collision,
    qimou_charged_attack,
    qimou_high_plunge,
    qimou_low_plunge,
    qimou_normal_attack_1,
    qimou_normal_attack_2,
    qimou_normal_attack_3,
    qimou_normal_attack_4,
    qimou_normal_attack_5_hit_1,
    qimou_normal_attack_5_hit_2,
    qimou_plunge_collision,
    skill_etched as skill_etched_hit,
)
from .definition import (
    A1_EXTRA_WILL,
    A1_NAME,
    A1_THRESHOLD_RATIO,
    A3_BASE_DURATION,
    A3_COOLDOWN,
    A3_EXTRA_DURATION,
    A3_NAME,
    A3_SKILL_LEVEL_BONUS,
    A4_ATK_PERCENT,
    A4_DURATION,
    A4_NAME,
    BLADE_TERM,
    BURST_HITS,
    BURST_NAME,
    BURST_QIMOU_EXTEND,
    C1_CAP_MULT,
    C1_GAIN_MULT,
    C1_NAME,
    C2_BLADE_COOLDOWN,
    C2_BLADE_DURATION,
    C2_EM_BONUS,
    C2_EM_DURATION,
    C2_NAME,
    C4_ENERGY_RESTORE,
    C4_NAME,
    C4_PENDING_DURATION,
    C6_CRIT_DAMAGE,
    C6_EXTEND_COOLDOWN,
    C6_EXTRA_CASTS,
    C6_NAME,
    C6_QIMOU_EXTEND,
    CHARACTER_ID,
    DEFINITION,
    ENERGY_MAX,
    ETCHED_HITS,
    ETCHED_MAX_CASTS,
    ETCHED_TERM,
    JOY_GAIN_CD,
    JOY_MAX,
    JOY_TERM,
    QIMOU_TERM,
    SKILL_NAME,
    WILL_BASE_CAP,
    WILL_BASE_GAIN,
    WILL_GAIN_CD,
    WILL_TERM,
)

ID = CHARACTER_ID

NORMAL_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3, normal_attack_3, normal_attack_3),
    'normal_attack_4': (normal_attack_4,),
    'normal_attack_5': (normal_attack_5_hit_1, normal_attack_5_hit_2),
    'charged_attack': (charged_attack, charged_attack),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}

QIMOU_ATTACKS = {
    'qimou_normal_attack_1': (qimou_normal_attack_1,),
    'qimou_normal_attack_2': (qimou_normal_attack_2,),
    'qimou_normal_attack_3': (qimou_normal_attack_3, qimou_normal_attack_3, qimou_normal_attack_3),
    'qimou_normal_attack_4': (qimou_normal_attack_4,),
    'qimou_normal_attack_5': (qimou_normal_attack_5_hit_1, qimou_normal_attack_5_hit_2),
    'qimou_charged_attack': (qimou_charged_attack, qimou_charged_attack),
    'qimou_plunge_collision': (qimou_plunge_collision,),
    'qimou_low_plunge': (qimou_low_plunge,),
    'qimou_high_plunge': (qimou_high_plunge,),
}

QIMOU_KEY_MAP = {
    'normal_attack_1': 'qimou_normal_attack_1',
    'normal_attack_2': 'qimou_normal_attack_2',
    'normal_attack_3': 'qimou_normal_attack_3',
    'normal_attack_4': 'qimou_normal_attack_4',
    'normal_attack_5': 'qimou_normal_attack_5',
    'charged_attack': 'qimou_charged_attack',
    'plunge_collision': 'qimou_plunge_collision',
    'low_plunge': 'qimou_low_plunge',
    'high_plunge': 'qimou_high_plunge',
}


def owner_of(request: ActionRequest, char_id: int):
    for idx, member in enumerate(request.party):
        if member.character.id == char_id:
            return idx, member
    return None, None


def state_of(request: ActionRequest, char_id: int) -> LohenState | None:
    return request.character_states.get(char_id)


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def character_input(request: ActionRequest, char_id: int, model):
    val = request.character_inputs.get(char_id)
    return val if isinstance(val, model) else model()


def hit_input_of(context, char_id: int, model):
    val = context.character_inputs.get(char_id)
    return val if isinstance(val, model) else model()


def _origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=f'character:{ID}', mechanism_id=f'character:lohen.{rule}', owner_id=ID)


def _buff(rule: str, **fields) -> Buff:
    return register_buff_source(
        Buff(**fields), f'character:{ID}', mechanism_id=f'character:lohen.{rule}', owner_id=ID,
    )


def _record(rule: str, triggered: bool, message: str, **values) -> None:
    emit_trace(
        'character_rule', f'character:{ID}', message,
        mechanism_id=f'character:lohen.{rule}',
        status='info' if triggered else 'skipped', **values,
    )


def max_will_cap(cons: int) -> int:
    return WILL_BASE_CAP * C1_CAP_MULT if cons >= 1 else WILL_BASE_CAP


def max_etched_casts(cons: int) -> int:
    return ETCHED_MAX_CASTS + (C6_EXTRA_CASTS if cons >= 6 else 0)


def initialize_state(request: ActionRequest) -> None:
    if ID not in request.character_states:
        request.character_states[ID] = LohenState()


def clear_qimou_in_place(state: LohenState) -> None:
    state.stance = 'normal'
    state.joy = 0
    state.will_to_win = 0
    state.etched_casts = 0
    state.etched_will_snapshot = 0
    state.c2_blade_ready = False


def skill_level_bonuses(request: ActionRequest) -> list[int]:
    state = state_of(request, ID)
    active = state is not None and state.a3_active
    emit_trace(
        'talent_bonus_read', f'character:{ID}', f'{A3_NAME}：读取「乘兴」战技等级加成',
        mechanism_id='character:lohen.a3',
        status='info' if active else 'skipped',
        skill_level_bonus=A3_SKILL_LEVEL_BONUS if active else 0,
    )
    return [A3_SKILL_LEVEL_BONUS] if active else []


def _teammate_has_equal_or_higher_talent(request: ActionRequest, lohen_skill_level: int) -> bool:
    for member in request.party:
        if member.character.id == ID:
            continue
        talents = member.talents
        if talents is None:
            # 战斗配置省略 talents 时默认 10 级
            max_lvl = 10
        else:
            max_lvl = max(talents.normal, talents.skill, talents.burst)
        if max_lvl >= lohen_skill_level:
            return True
    return False


def _cast_skill(request: ActionRequest, state: LohenState, member, inputs: LohenInputs) -> ActionEffects:
    cons = cons_of(member)
    skill_level = DEFINITION.action_level(request, 'combat2')
    if state.stance == 'qimou':
        if state.joy >= JOY_MAX and state.etched_casts < max_etched_casts(cons):
            return _cast_skill_etched(request, state, skill_level, cons)
        raise ValueError('Cannot recast Lohen skill while already in Qimou without full Joy')

    state.stance = 'qimou'
    state.joy = 0
    state.etched_casts = 0
    state.skill_level = skill_level
    qimou_duration = DEFINITION.named_parameter('qimou_duration', skill_level)
    events: list[StateEvent] = [
        StateEvent(source_id=ID, key='stance', operation='activate', duration=qimou_duration),
    ]
    energy_events: list[EnergyEvent] = []

    if inputs.a3_ready:
        a3_duration = A3_BASE_DURATION + (
            A3_EXTRA_DURATION if _teammate_has_equal_or_higher_talent(request, skill_level) else 0.0
        )
        state.a3_active = True
        state.skill_level = min(15, skill_level + A3_SKILL_LEVEL_BONUS)
        events.append(StateEvent(source_id=ID, key='a3_active', operation='refresh', duration=a3_duration))
        events.append(StateEvent(source_id=ID, key='a3_cd', operation='activate', duration=A3_COOLDOWN))
        _record('a3', True, f'{A3_NAME}：获得「乘兴」，战技等级 +{A3_SKILL_LEVEL_BONUS}', duration=a3_duration)
    else:
        _record('a3', False, f'{A3_NAME}：「乘兴」冷却中')

    if cons >= 4:
        eq_state = request.equipment_states.get(ID)
        cur_energy = current_energy(member.character, eq_state) if (eq_state is not None and eq_state.energy is not None) else ENERGY_MAX
        if cur_energy < ENERGY_MAX:
            energy_events.append(EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID,
                amount=C4_ENERGY_RESTORE, reason=C4_NAME,
            ))
            _record('c4', True, f'{C4_NAME}：切入{QIMOU_TERM}时能量未满，恢复 {C4_ENERGY_RESTORE} 点能量')
        else:
            state.c4_energy_pending = True
            events.append(StateEvent(
                source_id=ID, key='c4_energy_pending', operation='refresh', duration=C4_PENDING_DURATION,
            ))
            _record('c4', True, f'{C4_NAME}：切入{QIMOU_TERM}时能量已满，获得 15 秒爆发回能状态')

    _record('skill', True, f'{SKILL_NAME}：进入「{QIMOU_TERM}」状态', duration=qimou_duration)
    return ActionEffects(damages=[], state_events=events, energy_events=energy_events)


def _cast_skill_etched(request: ActionRequest, state: LohenState, skill_level: int, cons: int) -> ActionEffects:
    if state.stance != 'qimou':
        raise ValueError('Etched into Bone and Soul requires Qimou stance')
    if state.joy < JOY_MAX:
        raise ValueError(f'Etched into Bone and Soul requires {JOY_MAX} Joy (current: {state.joy})')
    limit = max_etched_casts(cons)
    if state.etched_casts >= limit:
        raise ValueError(f'Etched into Bone and Soul reached max casts ({limit}) in current Qimou')

    state.joy = 0
    state.etched_casts += 1
    state.etched_will_snapshot = state.will_to_win
    _record('skill_etched', True, f'施放「{ETCHED_TERM}」（第 {state.etched_casts}/{limit} 次）',
            will_to_win=state.etched_will_snapshot)
    damages = [skill_etched_hit(level=skill_level, level_mode='final') for _ in range(ETCHED_HITS)]
    return ActionEffects(damages=damages)


def _cast_burst(request: ActionRequest, state: LohenState, member, inputs: LohenInputs) -> ActionEffects:
    cons = cons_of(member)
    burst_level = DEFINITION.action_level(request, 'combat3')
    in_qimou = state.stance == 'qimou'
    events: list[StateEvent] = []
    energy_events: list[EnergyEvent] = []

    if in_qimou:
        events.append(StateEvent(source_id=ID, key='stance', operation='extend', duration=BURST_QIMOU_EXTEND))
        _record('burst', True, f'{BURST_NAME}：奇谋持续时间延长 {BURST_QIMOU_EXTEND} 秒')
        if cons >= 4:
            state.will_to_win = max_will_cap(cons)
            _record('c4', True, f'{C4_NAME}：奇谋中施放爆发，争胜积攒至上限 {state.will_to_win}')
        if cons >= 2 and inputs.c2_ready:
            state.c2_blade_ready = True
            events.append(StateEvent(source_id=ID, key='c2_blade_ready', operation='refresh', duration=C2_BLADE_DURATION))
            events.append(StateEvent(source_id=ID, key='c2_blade_cd', operation='activate', duration=C2_BLADE_COOLDOWN))
            _record('c2', True, f'{C2_NAME}：施放爆发获得「{BLADE_TERM}」')

    state.burst_will_snapshot = state.will_to_win
    state.burst_in_qimou = in_qimou
    if cons >= 6 and in_qimou:
        state.joy = JOY_MAX
        _record('c6', True, f'{C6_NAME}：奇谋中施放爆发不消耗争胜且欢悦回满')
    else:
        state.will_to_win = 0

    if cons >= 4 and state.c4_energy_pending:
        state.c4_energy_pending = False
        events.append(StateEvent(source_id=ID, key='c4_energy_pending', operation='clear'))
        energy_events.append(EnergyEvent(
            kind='direct_energy', source_id=ID, target_id=ID,
            amount=C4_ENERGY_RESTORE, reason=C4_NAME,
        ))
        _record('c4', True, f'{C4_NAME}：爆发后恢复 {C4_ENERGY_RESTORE} 点元素能量')

    damages = [burst_hit(level=burst_level, level_mode='final') for _ in range(BURST_HITS)]
    return ActionEffects(damages=damages, state_events=events, energy_events=energy_events)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key == 'c2_blade':
        return ActionEffects(damages=[c2_blade_hit()])

    state = state_of(request, ID)
    in_qimou = state is not None and state.stance == 'qimou'

    if key in NORMAL_ATTACKS:
        if in_qimou:
            q_key = QIMOU_KEY_MAP[key]
            level = DEFINITION.action_level(request, 'combat2')
            return ActionEffects(damages=[f(level=level, level_mode='final') for f in QIMOU_ATTACKS[q_key]])
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[f(level=level, level_mode='final') for f in NORMAL_ATTACKS[key]])

    if key in QIMOU_ATTACKS:
        if not in_qimou:
            raise ValueError(f'{key} requires Qimou stance')
        level = DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[f(level=level, level_mode='final') for f in QIMOU_ATTACKS[key]])

    _, member = owner_of(request, ID)
    if state is None or member is None:
        raise ValueError('Lohen must be in party with initialized state')
    inputs = character_input(request, ID, LohenInputs)

    if key == 'skill':
        return _cast_skill(request, state, member, inputs)
    if key == 'skill_etched':
        skill_level = DEFINITION.action_level(request, 'combat2')
        return _cast_skill_etched(request, state, skill_level, cons_of(member))
    if key == 'burst':
        return _cast_burst(request, state, member, inputs)
    raise ValueError(f'Unsupported lohen action: {key}')


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    state = state_of(request, ID)
    _, member = owner_of(request, ID)
    if state is None or member is None:
        return []
    target_id = request.party[index].character.id
    buffs: list[Buff] = []

    if state.a2_targets and member.character.ascension >= 4:
        if target_id == ID or target_id in state.a2_targets:
            buffs.append(_buff('a4', name=A4_NAME, attack_percent=A4_ATK_PERCENT))

    if cons_of(member) >= 2 and state.c2_em_active and target_id != ID:
        buffs.append(_buff('c2', name=C2_NAME, elemental_mastery=C2_EM_BONUS))

    return buffs


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    owner_idx, member = owner_of(request, ID)
    state = state_of(request, ID)
    if owner_idx is None or member is None or state is None:
        return
    if request.caster_index != owner_idx:
        return
    if not isinstance(request.action, SkillAction):
        return

    action_key = request.action.key
    cons = cons_of(member)

    if action_key == 'skill_etched' or (action_key == 'skill' and resolution.skill.damage_type == 'skill'):
        skill_level = DEFINITION.action_level(request, 'combat2')
        per_point = DEFINITION.named_parameter('skill_will_bonus_per_point', skill_level)
        if state.etched_will_snapshot > 0:
            mult = 1.0 + state.etched_will_snapshot * per_point
            resolution.talent_multiplier *= mult
            resolution.modifier_usages.append(_record_usage(
                'will_to_win', f'{WILL_TERM}（{ETCHED_TERM}）',
                {'talent_multiplier': mult},
            ))
        if cons >= 6:
            resolution.buffs.append(_buff('c6', name=C6_NAME, crit_damage=C6_CRIT_DAMAGE))

    elif action_key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        per_point = DEFINITION.named_parameter('burst_will_bonus_per_point', burst_level)
        if state.burst_will_snapshot > 0:
            mult = 1.0 + state.burst_will_snapshot * per_point
            resolution.talent_multiplier *= mult
            resolution.modifier_usages.append(_record_usage(
                'will_to_win', f'{WILL_TERM}（{BURST_NAME}）',
                {'talent_multiplier': mult},
            ))
        if cons >= 6 and state.burst_in_qimou:
            resolution.buffs.append(_buff('c6', name=C6_NAME, crit_damage=C6_CRIT_DAMAGE))


def _record_usage(rule: str, name: str, values: dict):
    from gi_simulator.models.trace import BuffUsage
    return BuffUsage(
        origin=_origin(rule), name=name, recipient_id=ID,
        values=values, category='modifier',
    )


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    owner_idx, member = owner_of(request, ID)
    state = state_of(request, ID)
    if owner_idx is None or member is None or state is None:
        return
    if request.caster_index != owner_idx or not isinstance(request.action, SkillAction):
        return

    cons = cons_of(member)
    action_key = request.action.key
    skill = resolution.skill

    # 奇谋状态下的普攻 / 重击命中：积攒欢悦 + 触发二命「破邪之刃」
    if state.stance == 'qimou' and skill.damage_type in ('normal', 'charged') and action_key != 'c2_blade':
        hit_inputs = hit_input_of(context, ID, LohenHitInputs)
        if state.etched_casts < max_etched_casts(cons) and hit_inputs.joy_ready:
            skill_level = DEFINITION.action_level(request, 'combat2')
            param_name = 'joy_charged_gain' if skill.damage_type == 'charged' else 'joy_normal_gain'
            gain = int(DEFINITION.named_parameter(param_name, skill_level))
            state.joy = min(JOY_MAX, state.joy + gain)
            effects.state_events.append(StateEvent(
                source_id=ID, key='joy_cd', operation='activate', duration=JOY_GAIN_CD,
            ))
            _record('skill', True, f'{QIMOU_TERM}命中积攒{JOY_TERM}', gain=gain, joy=state.joy)

        if cons >= 2 and state.c2_blade_ready:
            state.c2_blade_ready = False
            state.c2_em_active = True
            effects.state_events.append(StateEvent(source_id=ID, key='c2_blade_ready', operation='clear'))
            effects.state_events.append(StateEvent(
                source_id=ID, key='c2_em_active', operation='refresh', duration=C2_EM_DURATION,
            ))
            effects.followups.append(FollowupAction(
                source_id=ID, reason=BLADE_TERM, phase='after_hit',
                skill=c2_blade_hit(),
            ))
            _record('c2', True, f'{C2_NAME}：触发「{BLADE_TERM}」追加攻击与队友精通 +{C2_EM_BONUS}')

    # 特殊战技「镂骨彻心」命中：消耗所有争胜（六命除外）；二命赋予破邪之刃；六命回满欢悦并延长奇谋 1.25s（7s CD）
    if action_key == 'skill_etched' or (action_key == 'skill' and skill.damage_type == 'skill'):
        if cons < 6:
            state.will_to_win = 0
        inputs = character_input(request, ID, LohenInputs)
        if cons >= 2 and state.stance == 'qimou' and inputs.c2_ready:
            inputs.c2_ready = False
            state.c2_blade_ready = True
            effects.state_events.append(StateEvent(
                source_id=ID, key='c2_blade_ready', operation='refresh', duration=C2_BLADE_DURATION,
            ))
            effects.state_events.append(StateEvent(
                source_id=ID, key='c2_blade_cd', operation='activate', duration=C2_BLADE_COOLDOWN,
            ))
            _record('c2', True, f'{C2_NAME}：{ETCHED_TERM}命中获得「{BLADE_TERM}」')

        if cons >= 6:
            if state.etched_casts < max_etched_casts(cons):
                state.joy = JOY_MAX
            if state.stance == 'qimou' and inputs.c6_extend_ready:
                inputs.c6_extend_ready = False
                effects.state_events.append(StateEvent(
                    source_id=ID, key='stance', operation='extend', duration=C6_QIMOU_EXTEND,
                ))
                effects.state_events.append(StateEvent(
                    source_id=ID, key='c6_extend_cd', operation='activate', duration=C6_EXTEND_COOLDOWN,
                ))
                _record('c6', True, f'{C6_NAME}：{ETCHED_TERM}命中延长{QIMOU_TERM} {C6_QIMOU_EXTEND} 秒')


def on_party_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    if event.source_id == ID:
        return
    _, member = owner_of(request, ID)
    state = state_of(request, ID)
    if member is None or state is None or state.stance != 'qimou':
        return

    actor_id = event.source_id
    if actor_id in state.will_cd_actors:
        return

    cons = cons_of(member)
    cap = max_will_cap(cons)
    skill_level = DEFINITION.action_level(request, 'combat2')
    threshold_mult = DEFINITION.named_parameter('will_threshold_mult', skill_level)  # 10.0
    high_gain = int(DEFINITION.named_parameter('will_high_gain', skill_level))  # 20

    base_atk = (
        fight_value(member.character, FightPropType.FIGHT_PROP_BASE_ATTACK)
        + weapon_stats(member.character, member.weapon).get('base_attack', 0)
    )
    damage_value = event.result.critical if event.critical else event.result.non_critical

    gain = high_gain if damage_value >= base_atk * threshold_mult else WILL_BASE_GAIN
    if cons >= 1:
        gain *= C1_GAIN_MULT

    a1_extra = 0
    if member.character.ascension >= 1 and damage_value >= base_atk * A1_THRESHOLD_RATIO:
        a1_extra = A1_EXTRA_WILL
        _record('a1', True, f'{A1_NAME}：单次伤害达标，额外获得 {A1_EXTRA_WILL} 点{WILL_TERM}',
                damage=damage_value, threshold=base_atk * A1_THRESHOLD_RATIO)

    state.will_to_win = min(cap, state.will_to_win + gain + a1_extra)
    state.will_cd_actors.append(actor_id)
    effects.state_events.append(StateEvent(
        source_id=ID, key='will_cd', operation='activate', duration=WILL_GAIN_CD, target_id=actor_id,
    ))
    _record('will_to_win', True, f'队友伤害积攒{WILL_TERM}',
            actor=actor_id, gain=gain + a1_extra, will_to_win=state.will_to_win)


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    if not isinstance(event, ReactionEvent) or event.ongoing:
        return
    if event.source_id == ID or Element.CRYO not in event.elements:
        return
    _, member = owner_of(request, ID)
    state = state_of(request, ID)
    if member is None or state is None:
        return
    if member.character.ascension < 4 or state.stance != 'qimou':
        return
    if event.source_id not in state.a2_targets:
        state.a2_targets.append(event.source_id)
    effects.state_events.append(StateEvent(
        source_id=ID, key='a2_targets', operation='refresh',
        duration=A4_DURATION, target_id=event.source_id,
    ))
    _record('a4', True, f'{A4_NAME}：队友触发冰相关反应，双方攻击力 +{A4_ATK_PERCENT}%',
            actor=event.source_id)


def expire_in_place(state: LohenState, key: str, target: int | None = None) -> bool:
    if key == 'stance':
        clear_qimou_in_place(state)
        return True
    if key == 'a3_active':
        state.a3_active = False
        return True
    if key == 'c2_blade_ready':
        state.c2_blade_ready = False
        return True
    if key == 'c2_em_active':
        state.c2_em_active = False
        return True
    if key == 'c4_energy_pending':
        state.c4_energy_pending = False
        return True
    if key == 'will_cd':
        if target is not None:
            state.will_cd_actors = [a for a in state.will_cd_actors if a != target]
        return True
    if key == 'a2_targets':
        if target is not None:
            state.a2_targets = [a for a in state.a2_targets if a != target]
        return True
    return False
