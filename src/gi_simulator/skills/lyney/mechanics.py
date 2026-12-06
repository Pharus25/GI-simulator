"""林尼：迫牌易位式、隐具魔术箭、怪笑猫猫帽、眩惑光戏法、大魔术·灵迹巡游、突破与命座规则；
不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/lyney.json、constellations/lyney.json；帧数、快照与附着按 gcsim。
怪笑猫猫帽嘲讽、瞄准弱点必暴以及突破三小地图显示枫丹特产不模拟；单目标下默认怪笑帽帽猫与礼花均命中主目标。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    EnergyEvent,
    FollowupAction,
    HealingEffect,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.health import HealthChange
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    aimed_shot,
    burst_hit,
    charged_attack_1,
    explosive_firework,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3_hit_1,
    normal_attack_3_hit_2,
    normal_attack_4,
    plunge_collision,
    prop_arrow,
    pyrotechnic_strike,
    pyrotechnic_strike_reprised,
    skill_hit,
    spiritbreath_thorn,
)
from .definition import (
    A1_ATK_BONUS_PERCENT,
    A1_ENERGY_RESTORE,
    A1_NAME,
    A4_BASE_BONUS,
    A4_EXTRA_PER_PYRO,
    A4_MAX_BONUS,
    A4_NAME,
    AIM_PARAMS,
    C1_NAME,
    C2_CRIT_DAMAGE_PER_STACK,
    C2_TERM,
    C4_DURATION,
    C4_NAME,
    C4_PYRO_RES_SHRED,
    C6_DAMAGE_RATIO,
    C6_TERM,
    CHARACTER_ID,
    DEFAULT_C6_TRAVEL,
    DEFAULT_PYROTECHNIC_TRAVEL,
    DEFAULT_TRAVEL,
    DEFINITION,
    HAT_MAX_BASE,
    HAT_MAX_C1,
    NORMAL_PARAMS,
    PROP_HP_THRESHOLD,
    PROP_HP_TOLERANCE,
    PROP_MAX_STACKS,
    SKILL_NAME,
)
from .models import GrinMalkinHatState, LyneyState

ID = CHARACTER_ID
SOURCE = 'character:lyney'
NORMALS = tuple(f'normal_attack_{step}' for step in range(1, 5))
BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
    'normal_attack_4': (normal_attack_4,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
    'aimed_shot': (aimed_shot,),
    'charged_attack_1': (charged_attack_1,),
}
PYROTECHNIC_A1_KEYS = frozenset(('pyrotechnic_strike_a1', 'pyrotechnic_explode_a1'))
PYROTECHNIC_KEYS = frozenset(('pyrotechnic_strike', 'pyrotechnic_strike_a1', 'pyrotechnic_explode', 'pyrotechnic_explode_a1'))


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> LyneyState | None:
    return request.character_states.get(ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, reason, status='triggered' if triggered else 'skipped',
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def state_event(effects: ActionEffects, key: str, operation: str, duration: float | None = None) -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f'lyney.{key}', operation=operation, duration=duration))


def initialize_state(request: ActionRequest) -> None:
    idx, member = owner(request)
    if idx is None or member is None:
        return
    state = request.character_states.setdefault(ID, LyneyState())
    if state.c2_stacks > 0 and cons_of(member) < 2:
        raise ValueError('Lyney C2 stacks require constellation 2')


def parse_travel(params, *, allowed=NORMAL_PARAMS, default=DEFAULT_TRAVEL, label='normal/aimed attack') -> int:
    unknown = set(params) - allowed
    if unknown:
        raise ValueError(f'Lyney {label} does not accept parameters: {", ".join(sorted(unknown))}')
    travel = params.get('travel', default)
    if type(travel) is not int or travel < 0:
        raise ValueError(f'Lyney travel param must be a non-negative integer, got {travel!r}')
    return travel


def parse_aim_params(params) -> tuple[int, int, int, int]:
    """瞄准蓄力参数：``(hold, travel, c6_travel, pyrotechnic_travel)``。"""
    unknown = set(params) - AIM_PARAMS
    if unknown:
        raise ValueError(f'Lyney charged_attack does not accept parameters: {", ".join(sorted(unknown))}')
    hold = params.get('hold', 2)
    travel = params.get('travel', DEFAULT_TRAVEL)
    c6_travel = params.get('c6_travel', DEFAULT_C6_TRAVEL)
    pyrotechnic_travel = params.get('pyrotechnic_travel', DEFAULT_PYROTECHNIC_TRAVEL)
    weakspot = params.get('weakspot', 0)
    if type(hold) is not int or hold not in (0, 1, 2):
        raise ValueError(f'Lyney hold param must be 0, 1 or 2, got {hold!r}')
    for name, val in (('travel', travel), ('c6_travel', c6_travel), ('pyrotechnic_travel', pyrotechnic_travel)):
        if type(val) is not int or val < 0:
            raise ValueError(f'Lyney {name} param must be a non-negative integer, got {val!r}')
    if type(weakspot) is not int or weakspot not in (0, 1):
        raise ValueError(f'Lyney weakspot param must be 0 or 1, got {weakspot!r}')
    return hold, travel, c6_travel, pyrotechnic_travel


def max_hat_count(member) -> int:
    return HAT_MAX_C1 if cons_of(member) >= 1 else HAT_MAX_BASE


def increase_prop_surplus(state: LyneyState, count: int = 1) -> int:
    before = state.prop_surplus_stacks
    state.prop_surplus_stacks = min(PROP_MAX_STACKS, state.prop_surplus_stacks + count)
    return state.prop_surplus_stacks - before


def drain_for_prop_arrow(request: ActionRequest, state: LyneyState, effects: ActionEffects, normal_level: int) -> bool:
    """发射隐具魔术箭时生命值高于 60% 则消耗 20% 最大生命值（最低降至 60%）并获得 1 层隐具余数。"""
    health = request.health_states.get(ID)
    if health is None:
        # 显式计算未传 health_states 时按满血处理
        increase_prop_surplus(state, 1)
        record_rule('prop_surplus', True, '隐具魔术箭获得 1 层隐具余数（未提供生命状态，按满血计算）',
                    stacks=state.prop_surplus_stacks)
        return True
    ratio = health.current / health.maximum
    if ratio < PROP_HP_THRESHOLD or abs(ratio - PROP_HP_THRESHOLD) < PROP_HP_TOLERANCE:
        record_rule('prop_surplus', False, '林尼生命值不高于 60%，未消耗生命值与获得隐具余数', ratio=ratio)
        return False
    cost_ratio = DEFINITION.named_parameter('prop_hp_cost', normal_level)
    drain_amount = min(health.maximum * cost_ratio, health.current - health.maximum * PROP_HP_THRESHOLD)
    if drain_amount > 0:
        settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=-drain_amount, reason='drain')], effects)
    increase_prop_surplus(state, 1)
    record_rule('prop_surplus', True, '隐具魔术箭消耗生命值并获得 1 层隐具余数',
                drain=drain_amount, stacks=state.prop_surplus_stacks)
    return True


def summon_hat(state: LyneyState, member, hp_drained: bool, normal_level: int) -> list[GrinMalkinHatState]:
    """向状态中新增一顶怪笑猫猫帽；超过上限时移除并返还被顶替的帽子。"""
    cap = max_hat_count(member)
    evicted: list[GrinMalkinHatState] = []
    while len(state.hats) >= cap:
        evicted.append(state.hats.pop(0))
    hat = GrinMalkinHatState(hat_id=state.next_hat_id, hp_drained=hp_drained, talent_level=normal_level)
    state.next_hat_id += 1
    state.hats.append(hat)
    return evicted


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """二命「巧言贴耳的诱引」：在场上每 2 秒叠 1 层暴伤 +20%，至多 3 层。只读查询。"""
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or index != own_idx or state is None:
        return []
    if state.c2_stacks > 0 and cons_of(member) >= 2:
        return [_buff('c2', name=C2_TERM, crit_damage=C2_CRIT_DAMAGE_PER_STACK * state.c2_stacks)]
    return []


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """礼花术弹突破一/六命与战技隐具余数倍率修正，以及突破二「完场喝彩」实时火附着增伤。"""
    own_idx, member = owner(request)
    if own_idx is None or member is None or request.caster_index != own_idx:
        return
    skill = resolution.skill
    if skill.reaction_damage is not None:
        return
    source_key = skill.source.key if skill.source is not None else ''
    state = state_of(request)

    if source_key == 'pyrotechnic_strike':
        if skill.name == C6_TERM:
            resolution.talent_multiplier *= C6_DAMAGE_RATIO
        elif (
            member.character.ascension >= 1
            and (getattr(request.action, 'key', None) in PYROTECHNIC_A1_KEYS or A1_NAME in skill.name)
        ):
            normal_level = skill.source.level if skill.source is not None else 10
            base_mult = DEFINITION.parameter('combat1', 'param15', normal_level)
            resolution.talent_multiplier *= (base_mult + A1_ATK_BONUS_PERCENT / 100.0) / base_mult
            record_rule('a1_dmg', True, f'{A1_NAME}：礼花术弹倍率提高 {A1_ATK_BONUS_PERCENT:.0f}%')

    if source_key == 'skill' and state is not None and state.last_skill_stacks > 0:
        skill_level = skill.source.level if skill.source is not None else 10
        base_mult = DEFINITION.parameter('combat2', 'param1', skill_level)
        bonus = DEFINITION.named_parameter('skill_bonus_per_stack', skill_level) * state.last_skill_stacks
        resolution.talent_multiplier *= (base_mult + bonus) / base_mult
        record_rule('skill_stacks', True, f'{SKILL_NAME}：消耗 {state.last_skill_stacks} 层隐具余数提升倍率',
                    stacks=state.last_skill_stacks)

    if member.character.ascension < 4:
        return
    auras = context.enemy_auras
    if auras is None or 'pyro' not in auras:
        record_rule('a4', False, f'{A4_NAME}：目标未处于火元素影响下')
        return
    pyro_count = sum(1 for m in request.party if m.character.element == Element.PYRO)
    bonus = min(A4_MAX_BONUS, A4_BASE_BONUS + max(0, pyro_count - 1) * A4_EXTRA_PER_PYRO)
    resolution.buffs.append(_buff('a4', name=A4_NAME, damage_bonus=bonus))
    record_rule('a4', True, f'{A4_NAME}：目标处于火元素影响下，提高造成伤害', pyro_count=pyro_count, bonus=bonus)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """突破一命中回能（3 点）与四命火元素重击降低目标火元素抗性 20%（6 秒）。"""
    own_idx, member = owner(request)
    if own_idx is None or member is None or request.caster_index != own_idx or not context.hit:
        return
    skill = resolution.skill
    is_a1 = (
        getattr(request.action, 'key', None) in PYROTECHNIC_A1_KEYS
        or (skill.source is not None and skill.source.key == 'pyrotechnic_strike' and A1_NAME in skill.name)
    )
    if is_a1 and member.character.ascension >= 1:
        effects.energy_events.append(
            EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=A1_ENERGY_RESTORE, reason='a1')
        )
        record_rule('a1', True, f'{A1_NAME}：礼花术弹命中敌人，恢复 {A1_ENERGY_RESTORE} 点元素能量')
    if (
        cons_of(member) >= 4
        and skill.reaction_damage is None
        and skill.element == Element.PYRO
        and skill.damage_type == 'charged'
    ):
        effects.applied_effects.append(AppliedEffect(
            effect_id='lyney.c4',
            source_id=ID,
            target='enemy',
            duration=C4_DURATION,
            origin=origin('c4'),
            buff=_buff('c4', name=C4_NAME, elemental_resistance_shred={Element.PYRO: C4_PYRO_RES_SHRED}),
        ))
        record_rule('c4', True, f'{C4_NAME}：火元素重击命中，目标火元素抗性降低 20%', duration=C4_DURATION)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    own_idx, member = owner(request)
    if own_idx is None or member is None:
        raise ValueError('Lyney must be in the party')
    state = request.character_states.setdefault(ID, LyneyState())
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]]
        return effects

    if key == 'charged_attack':
        hold, _, _, _ = parse_aim_params(request.action.params)
        level = DEFINITION.action_level(request, 'combat1')
        if hold == 0:
            effects.damages = [aimed_shot(level=level, level_mode='final')]
            return effects
        if hold == 1:
            effects.damages = [charged_attack_1(level=level, level_mode='final')]
            return effects
        # hold == 2：隐具魔术箭（六命在放箭时先发射礼花术弹·重奏，再射出隐具魔术箭）
        if cons_of(member) >= 6:
            effects.damages = [
                pyrotechnic_strike_reprised(level=level, level_mode='final'),
                prop_arrow(level=level, level_mode='final'),
            ]
        else:
            effects.damages = [prop_arrow(level=level, level_mode='final')]
        if not state.battle_managed:
            hp_drained = drain_for_prop_arrow(request, state, effects, level)
            hat_count = 1
            if cons_of(member) >= 1 and state.c1_ready:
                state.c1_ready = False
                hat_count = 2
                increase_prop_surplus(state, 1)
                record_rule('c1', True, f'{C1_NAME}：额外召唤怪笑猫猫帽并获得 1 层隐具余数')
            for _ in range(hat_count):
                for evicted in summon_hat(state, member, hp_drained, level):
                    action_key = 'pyrotechnic_strike_a1' if evicted.hp_drained else 'pyrotechnic_strike'
                    effects.followups.append(FollowupAction(
                        source_id=ID,
                        skill=_hat_followup_skill(action_key, evicted.talent_level, member.character.ascension),
                        reason='hat_replaced',
                        phase='after_hit',
                    ))
            if state.thorn_ready:
                state.thorn_ready = False
                effects.followups.append(FollowupAction(
                    source_id=ID,
                    skill=spiritbreath_thorn(level=level, level_mode='final'),
                    reason='spiritbreath_thorn',
                    phase='after_hit',
                ))
        return effects

    if key in PYROTECHNIC_KEYS:
        level = DEFINITION.action_level(request, 'combat1')
        is_a1 = key in PYROTECHNIC_A1_KEYS and member.character.ascension >= 1
        a1 = A1_ATK_BONUS_PERCENT if is_a1 else 0.0
        suffix = f' · {A1_NAME}' if is_a1 else ''
        effects.damages = [pyrotechnic_strike(level=level, level_mode='final', a1_bonus=a1, name_suffix=suffix)]
        return effects

    if key == 'spiritbreath_thorn':
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [spiritbreath_thorn(level=level, level_mode='final')]
        return effects

    if key == 'skill':
        if state.burst_active and not state.battle_managed:
            return _end_burst_with_firework(request, state, member, effects)
        skill_level = DEFINITION.action_level(request, 'combat2')
        stacks = state.prop_surplus_stacks
        state.prop_surplus_stacks = 0
        state.last_skill_stacks = stacks
        effects.damages = [skill_hit(level=skill_level, level_mode='final', stacks=stacks)]
        if stacks > 0:
            heal_ratio = DEFINITION.named_parameter('skill_heal_per_stack', skill_level) * 100.0 * stacks
            effects.healings.append(HealingEffect(
                target='caster',
                healing=Healing(
                    name=SKILL_NAME,
                    multiplier=heal_ratio,
                    scaling_stat='hp',
                ),
            ))
        if not state.battle_managed:
            for hat in state.hats:
                action_key = 'pyrotechnic_explode_a1' if hat.hp_drained else 'pyrotechnic_explode'
                effects.followups.append(FollowupAction(
                    source_id=ID,
                    skill=_hat_followup_skill(action_key, hat.talent_level, member.character.ascension),
                    reason='skill_explode',
                    phase='after_hit',
                ))
            state.hats.clear()
        return effects

    if key == 'skill_burst':
        if not state.battle_managed and state.burst_active:
            return _end_burst_with_firework(request, state, member, effects)
        return effects

    if key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [burst_hit(level=burst_level, level_mode='final')]
        if not state.battle_managed:
            state.burst_active = True
        return effects

    if key == 'burst_tick':
        burst_level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [burst_hit(level=burst_level, level_mode='final')]
        return effects

    if key == 'explosive_firework':
        burst_level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [explosive_firework(level=burst_level, level_mode='final')]
        if not state.battle_managed:
            normal_level = DEFINITION.action_level(request, 'combat1')
            state.burst_active = False
            increase_prop_surplus(state, 1)
            for evicted in summon_hat(state, member, False, normal_level):
                action_key = 'pyrotechnic_strike_a1' if evicted.hp_drained else 'pyrotechnic_strike'
                effects.followups.append(FollowupAction(
                    source_id=ID,
                    skill=_hat_followup_skill(action_key, evicted.talent_level, member.character.ascension),
                    reason='hat_replaced',
                    phase='after_hit',
                ))
        return effects

    raise ValueError(f'Unsupported lyney action: {key}')


def _hat_followup_skill(action_key: str, level: int, asc: int) -> object:
    is_a1 = action_key in PYROTECHNIC_A1_KEYS and asc >= 1
    a1 = A1_ATK_BONUS_PERCENT if is_a1 else 0.0
    suffix = f' · {A1_NAME}' if is_a1 else ''
    return pyrotechnic_strike(level=level, level_mode='final', a1_bonus=a1, name_suffix=suffix)
def _end_burst_with_firework(request: ActionRequest, state: LyneyState, member, effects: ActionEffects) -> ActionEffects:
    burst_level = DEFINITION.action_level(request, 'combat3')
    normal_level = DEFINITION.action_level(request, 'combat1')
    state.burst_active = False
    effects.damages = [explosive_firework(level=burst_level, level_mode='final')]
    increase_prop_surplus(state, 1)
    for evicted in summon_hat(state, member, False, normal_level):
        action_key = 'pyrotechnic_strike_a1' if evicted.hp_drained else 'pyrotechnic_strike'
        effects.followups.append(FollowupAction(
            source_id=ID,
            skill=_hat_followup_skill(action_key, evicted.talent_level, member.character.ascension),
            reason='hat_replaced',
            phase='after_hit',
        ))
    return effects
