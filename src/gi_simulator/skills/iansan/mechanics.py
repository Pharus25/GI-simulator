"""伊安珊：动作效果、夜魂加持、动能标示、突破天赋与命座规则。"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.common import cast_kind
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    EnergyEvent,
    HealingEffect,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import (
    CombatStatus,
    NightsoulBurstEvent,
    NightsoulConsumeEvent,
    NightsoulGenerateEvent,
    StateEvent,
)
from gi_simulator.models.healing import Healing
from gi_simulator.skills.nightsoul import consumed, generated
from .actions import (
    burst_principles,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    plunge_collision,
    skill_rush,
    swift_stormflight,
)
from .definition import (
    A1_ATK_PERCENT,
    A1_BASE_RESTORE,
    A1_DURATION,
    A1_ENHANCED_RESTORE,
    A1_ICD_FRAMES,
    A1_NAME,
    A1_STATUS_NAME,
    A4_DURATION,
    A4_HEAL_ATK_PERCENT,
    A4_ICD_FRAMES,
    A4_NAME,
    A4_STATUS_NAME,
    BLESSING_DURATION,
    BURST_NIGHTSOUL,
    BURST_THRESHOLD_NIGHTSOUL,
    C1_ENERGY,
    C1_ICD_FRAMES,
    C1_NAME,
    C1_THRESHOLD,
    C2_ATK_PERCENT,
    C2_NAME,
    C4_NAME,
    C4_OVERFLOW_RATIO,
    C4_RESTORE_PER_STACK,
    C4_STACKS,
    C6_BURST_BONUS_DURATION,
    C6_DAMAGE_BONUS,
    C6_DURATION_FRAMES,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    FAST_SKILL_DURATION,
    NIGHTSOUL_EXIT_THRESHOLD,
    NIGHTSOUL_MAX,
    TALENT_NAMES,
)
from .models import IansanState

ID = CHARACTER_ID
SOURCE = 'character:iansan'
BURST_NAME = TALENT_NAMES['combat3']

BASIC_ATTACKS = {
    'normal_attack_1': normal_attack_1,
    'normal_attack_2': normal_attack_2,
    'normal_attack_3': normal_attack_3,
    'charged_attack': charged_attack,
    'plunge_collision': plunge_collision,
    'low_plunge': low_plunge,
    'high_plunge': high_plunge,
}

EXPIRY_KEYS = ('blessing', 'fast_skill', 'burst', 'a1', 'a1_icd', 'a4', 'a4_icd', 'c1_icd', 'c6')


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> IansanState | None:
    return request.character_states.get(ID)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule: str, **fields) -> Buff:
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects: ActionEffects, key: str, duration: float | None = None, operation: str = 'refresh') -> None:
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'iansan.{key}', operation=operation, duration=duration)
    )


def own_key(request: ActionRequest, skill) -> str | None:
    source = skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source.key


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, IansanState())


def statuses(request: ActionRequest) -> list[CombatStatus]:
    state = state_of(request)
    if state is None or not state.blessing:
        return []
    return [CombatStatus(source_id=ID, target_id=ID, key='nightsoul_blessing')]


def expire_in_place(world: ActionRequest, name: str) -> None:
    state = state_of(world)
    if state is None:
        return
    if name == 'blessing':
        state.blessing = False
        state.nightsoul = 0.0
        state.burst_active = False
        state.burst_atk_bonus = 0.0
        state.a1_active = False
        state.c4_stacks = 0
    elif name == 'fast_skill':
        state.fast_skill = False
    elif name == 'burst':
        state.burst_active = False
        state.burst_atk_bonus = 0.0
        state.c4_stacks = 0
    elif name == 'a1':
        state.a1_active = False
    elif name == 'a1_icd':
        state.a1_icd = False
    elif name == 'a4':
        state.a4_active = False
    elif name == 'a4_icd':
        state.a4_icd = False
    elif name == 'c1_icd':
        state.c1_icd = False
    elif name == 'c6':
        state.c6_active = False
        state.c6_target_id = None


def enter_nightsoul(state: IansanState, effects: ActionEffects, points: float) -> None:
    """进入夜魂加持并设定夜魂值（对应 gcsim EnterTimedBlessing，不发出 NightsoulGenerateEvent）。"""
    state.blessing = True
    state.nightsoul = min(NIGHTSOUL_MAX, max(0.0, points))
    state_event(effects, 'blessing', duration=BLESSING_DURATION, operation='activate')
    record_rule('blessing', True, '进入夜魂加持', nightsoul=state.nightsoul)


def exit_nightsoul(state: IansanState, effects: ActionEffects | None = None) -> None:
    """结束夜魂加持并清除相关状态（不发出 NightsoulConsumeEvent）。"""
    if not state.blessing:
        return
    state.blessing = False
    state.nightsoul = 0.0
    state.burst_active = False
    state.burst_atk_bonus = 0.0
    state.a1_active = False
    state.c4_stacks = 0
    if effects is not None:
        state_event(effects, 'blessing', operation='clear')
        state_event(effects, 'burst', operation='clear')
        state_event(effects, 'a1', operation='clear')
    record_rule('blessing_end', True, '夜魂加持结束')


def generate_nightsoul(state: IansanState, effects: ActionEffects, points: float) -> float:
    """恢复夜魂值并发出 NightsoulGenerateEvent。"""
    before = state.nightsoul
    state.nightsoul = min(NIGHTSOUL_MAX, before + max(0.0, points))
    gained = state.nightsoul - before
    generated(effects, ID, gained)
    return gained


def consume_nightsoul(state: IansanState, effects: ActionEffects, amount: float, member=None) -> float:
    """消耗夜魂值并发出 NightsoulConsumeEvent；处理一命回能及 <= 0.2 退出。"""
    if not state.blessing or amount <= 0.0:
        return 0.0
    before = state.nightsoul
    state.nightsoul = max(0.0, before - amount)
    used = before - state.nightsoul
    consumed(effects, ID, used)
    if member is not None and cons_of(member) >= 1 and not state.c1_icd:
        state.c1_points += amount
        if state.c1_points >= C1_THRESHOLD:
            state.c1_points = 0.0
            state.c1_icd = True
            state_event(effects, 'c1_icd', duration=C1_ICD_FRAMES / 60.0)
            effects.energy_events.append(
                EnergyEvent(source_id=ID, target_id=ID, amount=C1_ENERGY, kind='direct_energy', reason=C1_NAME)
            )
            record_rule('c1', True, f'{C1_NAME}：消耗夜魂值恢复元素能量', amount=C1_ENERGY)
    if state.nightsoul <= NIGHTSOUL_EXIT_THRESHOLD:
        exit_nightsoul(state, effects)
    return used


def activate_a1(state: IansanState, effects: ActionEffects) -> None:
    state.a1_active = True
    state_event(effects, 'a1', duration=A1_DURATION)
    record_rule('a1', True, f'{A1_NAME}：获得{A1_STATUS_NAME}')


def update_burst_atk_bonus(request: ActionRequest, state: IansanState) -> float:
    """按伊安珊非额外攻击力与当前夜魂值计算动能标示提供的攻击力加成。"""
    if not state.burst_active:
        state.burst_atk_bonus = 0.0
        return 0.0
    own, _ = owner(request)
    if own is None:
        state.burst_atk_bonus = 0.0
        return 0.0
    non_extra_atk = resolve_member_stats(request, own, non_extra=True)['attack']
    if state.nightsoul < BURST_THRESHOLD_NIGHTSOUL:
        rate = DEFINITION.named_parameter('burst_low_atk_ratio', state.burst_level) * state.nightsoul
    else:
        rate = DEFINITION.named_parameter('burst_high_atk_ratio', state.burst_level)
    max_atk = DEFINITION.named_parameter('burst_max_atk', state.burst_level)
    state.burst_atk_bonus = min(non_extra_atk * rate, max_atk)
    return state.burst_atk_bonus


def a4_heal_effects(request: ActionRequest, state: IansanState, effects: ActionEffects) -> bool:
    own, member = owner(request)
    if member is None or member.character.ascension < 4 or not state.a4_active or state.a4_icd:
        return False
    state.a4_icd = True
    state_event(effects, 'a4_icd', duration=A4_ICD_FRAMES / 60.0)
    target_id = request.party[request.active_index].character.id
    effects.healings.append(
        HealingEffect(
            target='active',
            healing=Healing(
                name=A4_STATUS_NAME,
                multiplier=A4_HEAL_ATK_PERCENT,
                scaling_stat=ScalingStat.ATTACK,
            ),
        )
    )
    record_rule('a4_heal', True, f'{A4_NAME}：恢复当前场上角色生命值', target_id=target_id)
    return True


def restore_points_tick(request: ActionRequest, state: IansanState, member, effects: ActionEffects) -> bool:
    """动能标示每秒夜魂值恢复（移动距离不模拟，只结算 A1 与 C4）。"""
    if not state.burst_active:
        state.c4_stacks = 0
        return False
    # 本引擎不模拟角色移动距离，因此不计算基于移动距离的夜魂值恢复（gcsim burstMovementRestore）。
    points = 0.0
    if member.character.ascension >= 1 and state.a1_active:
        if state.a1_increase:
            state.a1_increase = False
            points += A1_ENHANCED_RESTORE
        else:
            points += A1_BASE_RESTORE
    if cons_of(member) >= 4:
        points += state.points_overflow * C4_OVERFLOW_RATIO
        if state.c4_stacks > 0:
            points += C4_RESTORE_PER_STACK
            state.c4_stacks -= 1
    state.points_overflow = max(state.nightsoul + points - NIGHTSOUL_MAX, 0.0)
    if state.points_overflow > 0.0 and cons_of(member) >= 6:
        state.c6_active = True
        state.c6_target_id = request.party[request.active_index].character.id
        state_event(effects, 'c6', duration=C6_DURATION_FRAMES / 60.0)
        record_rule('c6', True, f'{C6_NAME}：夜魂值溢出获得{C6_DAMAGE_BONUS}%伤害提升',
                    target_id=state.c6_target_id)
    if points > 0.0:
        generate_nightsoul(state, effects, points)
    if points >= 1.0:
        a4_heal_effects(request, state, effects)
    return True


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    state = state_of(request)
    own, member = owner(request)
    if state is None or member is None:
        return []
    result: list[Buff] = []
    if index == own and member.character.ascension >= 1 and state.a1_active:
        result.append(_buff('a1', name=A1_STATUS_NAME, attack_percent=A1_ATK_PERCENT))
    if state.burst_active and index == request.active_index and state.burst_atk_bonus > 0.0:
        result.append(_buff('burst', name=f'{BURST_NAME}·动能标示', flat_attack=state.burst_atk_bonus, extra=True))
    # 二命：按本地数据描述「若伊安珊处于队伍后台，还会使队伍中自己的当前场上角色的攻击力提升30%」；
    # 注：gcsim cons.go 未校验伊安珊在后台及队友在前台。
    if (
        cons_of(member) >= 2
        and member.character.ascension >= 1
        and state.a1_active
        and index != own
        and index == request.active_index
        and own != request.active_index
    ):
        result.append(_buff('c2', name=C2_NAME, attack_percent=C2_ATK_PERCENT))
    if (
        cons_of(member) >= 6
        and state.c6_active
        and state.c6_target_id is not None
        and request.party[index].character.id == state.c6_target_id
    ):
        result.append(_buff('c6', name=C6_NAME, damage_bonus=C6_DAMAGE_BONUS))
    return result


def prepare_action(request: ActionRequest, effects: ActionEffects) -> None:
    """四命：动能标示存在期间，除伊安珊外的当前场上角色施放元素爆发后，获得两层原力激扬（每次至多一次）。"""
    own, member = owner(request)
    state = state_of(request)
    if (
        member is None
        or state is None
        or cons_of(member) < 4
        or not state.burst_active
        or state.c4_generated
        or request.caster_index == own
        or request.caster_index != request.active_index
        or request.followup is not None
        or cast_kind(request) != 'burst'
    ):
        return
    state.c4_stacks = C4_STACKS
    state.c4_generated = True
    record_rule('c4', True, f'{C4_NAME}：队友施放元素爆发，获得{C4_STACKS}层原力激扬')


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    if not context.hit:
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or member.character.ascension < 1:
        return
    if own_key(request, resolution.skill) == 'swift_stormflight':
        activate_a1(state, effects)


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return
    if isinstance(event, NightsoulBurstEvent) and member.character.ascension >= 4:
        state.a4_active = True
        state_event(effects, 'a4', duration=A4_DURATION)
        record_rule('a4', True, f'{A4_NAME}：触发夜魂迸发，获得{A4_STATUS_NAME}')
    elif isinstance(event, (NightsoulGenerateEvent, NightsoulConsumeEvent)):
        if member.character.ascension < 1 or not state.a1_active or state.a1_icd:
            return
        active_id = request.party[request.active_index].character.id
        if event.source_id != active_id:
            return
        state.a1_icd = True
        state.a1_increase = True
        state_event(effects, 'a1_icd', duration=A1_ICD_FRAMES / 60.0)
        record_rule('a1_boost', True, f'{A1_NAME}：场上角色夜魂变化，下次恢复提高至4点', source_id=active_id)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    own, member = owner(request)
    if own is None or member is None or request.caster_index != own:
        raise ValueError(f'iansan is not the active caster for {key}')
    initialize_state(request)
    state = state_of(request)
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages.append(BASIC_ATTACKS[key](level=level, level_mode='final'))
        return effects

    if key == 'swift_stormflight':
        level = DEFINITION.action_level(request, 'combat1')
        state.fast_skill = False
        state_event(effects, 'fast_skill', operation='clear')
        effects.damages.append(swift_stormflight(level=level, level_mode='final'))
        return effects

    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        state.fast_skill = True
        state_event(effects, 'fast_skill', duration=FAST_SKILL_DURATION)
        if not state.battle_managed:
            enter_nightsoul(state, effects, NIGHTSOUL_MAX)
        effects.damages.append(skill_rush(level=level, level_mode='final'))
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_level = level
        if cons_of(member) >= 2 and member.character.ascension >= 1:
            activate_a1(state, effects)
        if cons_of(member) >= 4:
            state.c4_generated = False
            state.c4_stacks = 0
        duration = DEFINITION.named_parameter('burst_duration', level)
        if cons_of(member) >= 6:
            duration += C6_BURST_BONUS_DURATION
        state.burst_active = True
        state_event(effects, 'burst', duration=duration, operation='activate')
        if not state.battle_managed:
            if not state.blessing:
                enter_nightsoul(state, effects, BURST_NIGHTSOUL)
            else:
                generate_nightsoul(state, effects, BURST_NIGHTSOUL)
        update_burst_atk_bonus(request, state)
        effects.damages.append(burst_principles(level=level, level_mode='final'))
        return effects

    raise ValueError(f'Unsupported iansan action: {key}')
