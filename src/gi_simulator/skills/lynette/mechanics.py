"""琳妮特：动作效果与规则；不推进时钟、不抽随机数。

说明：
- 一命的风涡牵引与爆发惊奇猫猫盒的嘲讽效果在单目标模型中不模拟。
- 战技命中后失去当前生命值 6% 按本地描述「此后的 4 秒内，每秒消耗」实现为第 1~4 秒共 4 次（gcsim 的 skillDrain 在 count == 4 时返回，实际仅扣 3 次）。
- 爆发元素转化后，彩练术弹与突破四均按本地描述持续至盒子持续时间结束（12 秒，即盒子生成后 720 帧；gcsim 从转化时刻起按 754 帧计算）。
- 六命风元素附魔与 +20% 风伤按本地描述持续 6 秒（gcsim 使用 6.4 秒）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.health import HealthChange
from gi_simulator.models.healing import Healing
from .actions import (
    bogglecat_tick,
    burst_initial,
    charged_attack_hit_1,
    charged_attack_hit_2,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3_hit_1,
    normal_attack_3_hit_2,
    normal_attack_4,
    plunge_collision,
    skill_blade,
    skill_thrust,
    vivid_shot,
)
from .definition import (
    A1_ATK_BONUSES,
    A1_DURATION,
    A1_NAME,
    A4_BURST_DMG_BONUS,
    A4_NAME,
    BURST_NAME,
    C2_EXTRA_SHOTS,
    C2_NAME,
    C6_ANEMO_BONUS,
    C6_DURATION,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    SKILL_HOLD_MAX,
    SKILL_NAME,
)
from .models import LynetteInputs, LynetteState

ID = CHARACTER_ID
SOURCE = 'character:lynette'
EXPIRY_KEYS = ('a1', 'box', 'c6')
INFUSION_DAMAGE_TYPES = ('normal', 'charged', 'plunge')

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
    'normal_attack_4': (normal_attack_4,),
    'charged_attack': (charged_attack_hit_1, charged_attack_hit_2),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> LynetteState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> LynetteInputs:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, LynetteInputs) else LynetteInputs()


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


def state_event(effects: ActionEffects, key: str, duration: float | None = None, operation: str = 'refresh') -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f'lynette.{key}', operation=operation, duration=duration))


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = LynetteState()


def parse_hold_param(params: dict) -> int:
    hold = params.get('hold', 0)
    if not isinstance(hold, int) or isinstance(hold, bool) or hold < 0:
        raise ValueError(f'lynette skill hold param must be a non-negative integer, got {hold!r}')
    return min(hold, SKILL_HOLD_MAX)


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """只读收集：突破一全队攻击力、突破四爆发增伤（live）、六命风伤加成。"""
    state = state_of(request)
    own, member = owner(request)
    if state is None or member is None:
        return []
    result: list[Buff] = []
    if state.a1_active and member.character.ascension >= 1:
        element_count = min(4, max(1, len({m.character.element for m in request.party})))
        bonus = A1_ATK_BONUSES[element_count - 1]
        result.append(_buff('a1', name=A1_NAME, attack_percent=bonus))
    if index == own:
        if state.a4_active and member.character.ascension >= 4:
            result.append(_buff('a4', name=A4_NAME, damage_bonus=A4_BURST_DMG_BONUS, damage_types=('burst',)))
        if state.c6_active and cons_of(member) >= 6:
            result.append(_buff('c6', name=C6_NAME, elemental_damage_bonus={Element.ANEMO: C6_ANEMO_BONUS}))
    return result


def apply_c6_infusion(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """六命：战技突刺后 6 秒内，普攻、重击与下落攻击转为风元素伤害。"""
    caster = request.party[request.caster_index]
    if caster.character.id != ID:
        return
    state = state_of(request)
    if state is None or not state.c6_active or cons_of(caster) < 6:
        return
    if resolution.skill.damage_type not in INFUSION_DAMAGE_TYPES:
        return
    resolution.skill = resolution.skill.model_copy(update={'element': Element.ANEMO})
    record_rule('c6', True, f'{C6_NAME}：普攻/重击/下落转为风元素附魔', damage_type=resolution.skill.damage_type)


def make_skill_heal(level: int) -> HealingEffect:
    heal_pct = DEFINITION.named_parameter('skill_heal_percent', level)
    return HealingEffect(
        target='caster',
        healing=Healing(flat=0.0, multiplier=heal_pct * 100, scaling_stat='hp', name=SKILL_NAME),
    )


def apply_skill_drain(request: ActionRequest, effects: ActionEffects, level: int = 10):
    """战技命中后每秒消耗当前生命值的 6%；未初始化生命状态时跳过。"""
    health = request.health_states.get(ID)
    if health is None:
        return []
    drain_pct = DEFINITION.named_parameter('skill_drain_percent', level)
    cost = health.current * drain_pct
    if cost <= 0:
        return []
    events = settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=-cost, reason='drain')], effects)
    record_rule('skill', True, f'{SKILL_NAME}：消耗当前生命值', amount=cost, ratio=drain_pct)
    return events


def absorb_box(state: LynetteState, member, element: str) -> bool:
    """惊奇猫猫盒元素转化（仅一次），并按突破四条件激活爆发增伤。"""
    if not state.box_active or state.box_absorbed is not None:
        return False
    state.box_absorbed = element
    if member.character.ascension >= 4:
        state.a4_active = True
        record_rule('a4', True, f'{A4_NAME}：元素爆发伤害提升', element=element, bonus=A4_BURST_DMG_BONUS)
    record_rule('burst', True, f'{BURST_NAME}：惊奇猫猫盒元素转化', element=element)
    return True


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == 'a1':
        state.a1_active = False
    elif key == 'box':
        state.box_active = False
        state.box_absorbed = None
        state.a4_active = False
    elif key == 'c6':
        state.c6_active = False
    else:
        raise ValueError(f'Unknown Lynette effect: {key}')


def expire_lynette(request: ActionRequest, key: str) -> ActionRequest:
    updated = request.model_copy(deep=True)
    expire_in_place(updated, key)
    return updated


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = state_of(request)
    if state is None:
        state = LynetteState()
        request.character_states[ID] = state
    cons = cons_of(member)
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]]
        return effects

    if key == 'skill':
        hold = parse_hold_param(request.action.params)
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(skill_thrust(level=level, level_mode='final'))
        record_rule('skill', True, f'施放{SKILL_NAME}', hold=hold)
        if not state.battle_managed:
            inputs = inputs_of(request)
            if inputs.skill_hit:
                effects.healings.append(make_skill_heal(level))
                for _ in range(inputs.drain_ticks):
                    apply_skill_drain(request, effects, level)
            if cons >= 6:
                state.c6_active = True
                state_event(effects, 'c6', C6_DURATION)
                record_rule('c6', True, f'{C6_NAME}：获得风元素附魔与风元素伤害加成', duration=C6_DURATION)
        return effects

    if key == 'surging_blade':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(skill_blade(level=level, level_mode='final'))
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(burst_initial(level=level, level_mode='final'))
        if member.character.ascension >= 1:
            state.a1_active = True
            state_event(effects, 'a1', A1_DURATION)
            element_count = min(4, max(1, len({m.character.element for m in request.party})))
            record_rule('a1', True, f'{A1_NAME}：全队攻击力提升', elements=element_count, bonus=A1_ATK_BONUSES[element_count - 1])
        if not state.battle_managed:
            duration = DEFINITION.named_parameter('burst_duration', level)
            state.box_active = True
            state.box_absorbed = None
            state.a4_active = False
            state_event(effects, 'box', duration)
            inputs = inputs_of(request)
            if inputs.absorb_element is not None:
                absorb_box(state, member, inputs.absorb_element)
        return effects

    if key == 'bogglecat_tick':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(bogglecat_tick(level=level, level_mode='final'))
        return effects

    if key == 'vivid_shot':
        if state.box_absorbed is None:
            raise ValueError('Bogglecat Box has not absorbed an element')
        level = DEFINITION.action_level(request, 'combat3')
        count = 1 + C2_EXTRA_SHOTS if cons >= 2 else 1
        if cons >= 2:
            record_rule('c2', True, f'{C2_NAME}：额外发射一枚彩练术弹', count=count)
        effects.damages = [vivid_shot(element=state.box_absorbed, level=level, level_mode='final') for _ in range(count)]
        return effects

    raise ValueError(f'Unsupported lynette action: {key}')
