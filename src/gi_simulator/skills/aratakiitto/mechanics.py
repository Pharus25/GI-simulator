"""荒泷一斗：乱神之怪力、左一文字斩与荒泷逆袈裟、阿丑、怒目鬼王、突破与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/aratakiitto.json、constellations/aratakiitto.json；时序按 gcsim。
阿丑嘲讽与受击耐久度、怒目鬼王自身全抗性降低 20%、突破一抗打断、突破三砍树木材不模拟；
阿丑受击产层在按帧战斗中可通过 ``skill[ushihit=0..3]`` 模拟，显式接口可通过 ``ushi_take_damage()`` / ``ushi_exit()`` 推进。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.effects import apply_effects_in_place
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import NORMAL_KEYS
from .definition import (
    A1_MAX_STACKS,
    A1_NAME,
    A4_DEF_RATIO,
    A4_NAME,
    BURST_DURATION,
    BURST_NAME,
    C1_INITIAL_STACKS,
    C1_NAME,
    C2_CD_PER_GEO,
    C2_ENERGY_PER_GEO,
    C2_MAX_GEO,
    C2_NAME,
    C4_ATK_BONUS,
    C4_DEF_BONUS,
    C4_DURATION,
    C4_NAME,
    C6_CRIT_DAMAGE,
    C6_NAME,
    CHARACTER_ID,
    DEFAULT_SKILL_TRAVEL,
    DEFINITION,
    KESAGIRI_TERM,
    MAX_STACKS,
    MAX_USHI_HITS,
    ONI_KING_TERM,
    SAICHI_TERM,
    SKILL_NAME,
    STACKS_DURATION,
    STACK_TERM,
    USHI_DURATION,
    USHI_TERM,
)
from .models import AratakiittoInputs, AratakiittoState, SlashKind

ID = CHARACTER_ID
SOURCE = 'character:aratakiitto'
NORMALS = {f'normal_attack_{step}': keys for step, keys in NORMAL_KEYS.items()}
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
KESAGIRI_KEYS = frozenset(('kesagiri_combo_slash', 'kesagiri_final_slash'))
# 怒目鬼王岩附魔作用的分量：普攻、重击、下落。
INFUSABLE_KEYS = frozenset(
    [comp for comps in NORMAL_KEYS.values() for comp in comps]
    + ['saichimonji_slash', *KESAGIRI_KEYS, *PLUNGES]
)
EXPIRY_KEYS = ('stacks', 'burst', 'ushi')


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> AratakiittoState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> AratakiittoInputs:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, AratakiittoInputs) else AratakiittoInputs()


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, reason, status='triggered' if triggered else 'skipped',
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def state_event(effects: ActionEffects, key: str, duration: float | None = None, operation: str = 'refresh') -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f'aratakiitto.{key}', operation=operation, duration=duration))


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = AratakiittoState()


def parse_skill_params(params) -> tuple[int, int]:
    travel = params.get('travel', DEFAULT_SKILL_TRAVEL)
    if not isinstance(travel, int) or isinstance(travel, bool) or travel < 0:
        raise ValueError(f'aratakiitto travel param must be a non-negative integer, got {travel!r}')
    ushihit = params.get('ushihit', 0)
    if not isinstance(ushihit, int) or isinstance(ushihit, bool) or not 0 <= ushihit <= MAX_USHI_HITS:
        raise ValueError(f'aratakiitto ushihit param must be an integer in 0..{MAX_USHI_HITS}, got {ushihit!r}')
    return travel, ushihit


def parse_burst_prestack(params) -> bool:
    value = params.get('prestack', 0)
    if value not in (0, 1):
        raise ValueError(f'aratakiitto prestack param must be 0 or 1, got {value!r}')
    return bool(value)


def add_stacks(state: AratakiittoState, delta: int, effects: ActionEffects | None = None, *,
               mechanism: str = 'normal_stacks', reason: str = '') -> int:
    """增减乱神之怪力层数（0..5）；每次获得时刷新 60 秒持续时间。"""
    before = state.stacks
    state.stacks = max(0, min(MAX_STACKS, before + delta))
    if delta > 0 and effects is not None:
        state_event(effects, 'stacks', STACKS_DURATION)
    if reason:
        record_rule(mechanism, True, reason, before=before, delta=delta, stacks=state.stacks)
    return state.stacks


def next_slash(prev_slash: SlashKind, stacks: int, c6_preserve: bool) -> SlashKind:
    """按当前连斩状态、乱神之怪力层数与六命是否保留层数确定本次重击形态（与 gcsim SlashType.Next 一致）。"""
    if stacks <= 0:
        return 'saichi'
    if prev_slash == 'left':
        return 'final' if stacks == 1 and not c6_preserve else 'right'
    if prev_slash == 'right':
        return 'final' if stacks == 1 and not c6_preserve else 'left'
    if stacks == 1 and not c6_preserve:
        return 'final'
    return 'left'


def reset_charge_state(state: AratakiittoState) -> None:
    state.slash_state = 'idle'
    state.a1_stacks = 0


def geo_party_count(request: ActionRequest) -> int:
    count = sum(1 for member in request.party if member.character.element == Element.GEO)
    return min(C2_MAX_GEO, count)


def c4_effects(request: ActionRequest) -> list[AppliedEffect]:
    """四命：怒目鬼王状态结束后，队伍中所有角色防御力 +20%、攻击力 +20%，持续 10 秒。"""
    _, member = owner(request)
    if member is None or cons_of(member) < 4:
        return []
    buff = _buff('c4', name=C4_NAME, attack_percent=C4_ATK_BONUS, defense_percent=C4_DEF_BONUS)
    record_rule('c4', True, f'{C4_NAME}：怒目鬼王结束，全队防御力与攻击力提升',
                attack_percent=C4_ATK_BONUS, defense_percent=C4_DEF_BONUS, duration=C4_DURATION)
    return [
        AppliedEffect(
            effect_id='aratakiitto.c4',
            source_id=ID,
            target='member',
            target_index=i,
            duration=C4_DURATION,
            origin=origin('c4'),
            buff=buff,
        )
        for i in range(len(request.party))
    ]


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """只读收集：怒目鬼王锁面板攻击力提升、六命重击暴击伤害提升。"""
    state = state_of(request)
    own, member = owner(request)
    if member is None or index != own:
        return []
    result: list[Buff] = []
    if state is not None and state.burst_active and state.burst_flat_attack > 0:
        result.append(_buff('burst', name=ONI_KING_TERM, flat_attack=state.burst_flat_attack))
    if cons_of(member) >= 6:
        result.append(_buff('c6', name=C6_NAME, crit_damage=C6_CRIT_DAMAGE, damage_types=('charged',)))
    return result


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """突破四「赤鬼之血」：荒泷逆袈裟（连斩与终结，不含左一文字斩）附加防御力 35% 的基础伤害。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    state = state_of(request)
    if source.key in INFUSABLE_KEYS and state is not None and resolution.skill.reaction_damage is None:
        # gcsim itto.go Snapshot：岩附魔在命中（快照）时按怒目鬼王是否仍在持续判定，
        # 动作开始时仍在、命中前到期的一段打出物理伤害。
        # 未在持续时只撤销本角色动作开始时加上的岩附魔，不动其他来源（如班尼特六命）的附魔。
        if state.burst_active:
            element = Element.GEO
        elif resolution.skill.element == Element.GEO:
            element = Element.NONE
        else:
            element = resolution.skill.element
        if resolution.skill.element != element:
            resolution.skill = resolution.skill.model_copy(update={'element': element})
    if source.key not in KESAGIRI_KEYS:
        return
    own, member = owner(request)
    if member is None or member.character.ascension < 4:
        return
    defense = resolve_member_stats(request, own)['defense']
    addition = defense * A4_DEF_RATIO
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(
        name=A4_NAME,
        origin=origin('a4'),
        recipient_id=ID,
        values={'additive_base_damage': addition},
        category='modifier',
    ))
    record_rule('a4', True, f'{A4_NAME}：{KESAGIRI_TERM}附加防御力转化基础伤害',
                defense=defense, addition=addition)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """普攻二/四段（及怒目鬼王一/三段）命中与阿丑命中获得乱神之怪力。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    state = state_of(request)
    if state is None:
        return
    key = source.key
    if key == 'normal_attack_2':
        add_stacks(state, 1, effects, mechanism='normal_stacks', reason=f'普通攻击第二段命中，获得 1 层{STACK_TERM}')
    elif key == 'normal_attack_4':
        add_stacks(state, 2, effects, mechanism='normal_stacks', reason=f'普通攻击第四段命中，获得 2 层{STACK_TERM}')
    elif key in ('normal_attack_1', 'normal_attack_3') and state.burst_active:
        add_stacks(state, 1, effects, mechanism='normal_stacks', reason=f'{ONI_KING_TERM}期间普攻命中，获得 1 层{STACK_TERM}')
    elif key == 'skill':
        if state.ushi_active:
            add_stacks(state, 1, effects, mechanism='skill', reason=f'旧{USHI_TERM}被顶替离开，获得 1 层{STACK_TERM}')
        add_stacks(state, 1, effects, mechanism='skill', reason=f'{USHI_TERM}命中敌人，获得 1 层{STACK_TERM}')
        state.ushi_active = True
        state_event(effects, 'ushi', USHI_DURATION)


def _apply_geo_infusion(state: AratakiittoState, damages: list) -> list:
    if state.burst_active:
        return [d.model_copy(update={'element': Element.GEO}) for d in damages]
    return damages


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    params = getattr(request.action, 'params', {}) or {}
    own, member = owner(request)
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()

    if key in NORMALS:
        reset_charge_state(state)
        level = DEFINITION.action_level(request, 'combat1')
        damages = [DEFINITION.damage(comp, level, 'final') for comp in NORMALS[key]]
        effects.damages = _apply_geo_infusion(state, damages)
        return effects

    if key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        prev_slash = state.slash_state
        if prev_slash in ('idle', 'saichi', 'final'):
            state.a1_stacks = 0
        c6_preserve = cons >= 6 and inputs_of(request).c6_preserve_stack
        slash = next_slash(prev_slash, state.stacks, c6_preserve)
        state.slash_state = slash
        if slash == 'saichi':
            state.a1_stacks = 0
            comp = 'saichimonji_slash'
            record_rule('charged_attack', True, f'施展{SAICHI_TERM}', stacks=state.stacks)
        elif slash in ('left', 'right'):
            comp = 'kesagiri_combo_slash'
            if c6_preserve:
                record_rule('c6', True, f'{C6_NAME}：{KESAGIRI_TERM}未消耗{STACK_TERM}', stacks=state.stacks)
            else:
                add_stacks(state, -1, None, mechanism='charged_attack', reason=f'{KESAGIRI_TERM}连斩消耗 1 层{STACK_TERM}')
            if member.character.ascension >= 1:
                state.a1_stacks = min(A1_MAX_STACKS, state.a1_stacks + 1)
                record_rule('a1', True, f'{A1_NAME}：连续斩击攻速提升', a1_stacks=state.a1_stacks)
        else:
            comp = 'kesagiri_final_slash'
            add_stacks(state, -1, None, mechanism='charged_attack', reason=f'{KESAGIRI_TERM}终结一击消耗最后 1 层{STACK_TERM}')
        damages = [DEFINITION.damage(comp, level, 'final')]
        effects.damages = _apply_geo_infusion(state, damages)
        return effects

    if key in PLUNGES:
        reset_charge_state(state)
        level = DEFINITION.action_level(request, 'combat1')
        damages = [DEFINITION.damage(key, level, 'final')]
        effects.damages = _apply_geo_infusion(state, damages)
        return effects

    if key in ('skill', 'skill_hold'):
        parse_skill_params(params)
        reset_charge_state(state)
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(DEFINITION.damage('skill', level, 'final'))
        record_rule('skill', True, f'施放{SKILL_NAME}')
        return effects

    if key == 'burst':
        prestack = parse_burst_prestack(params)
        reset_charge_state(state)
        if not state.battle_managed and (prestack or inputs_of(request).burst_prestack):
            add_stacks(state, 1, effects, mechanism='burst', reason=f'N1 接爆发预叠 1 层{STACK_TERM}')
        level = DEFINITION.action_level(request, 'combat3')
        defense = resolve_member_stats(request, own)['defense']
        ratio = DEFINITION.named_parameter('burst_def_to_atk', level)
        flat_atk = defense * ratio
        state.burst_active = True
        state.burst_level = level
        state.burst_flat_attack = flat_atk
        state.c4_pending = cons >= 4
        state_event(effects, 'burst', BURST_DURATION)
        record_rule('burst', True, f'进入{ONI_KING_TERM}状态', burst_level=level, defense=defense,
                    flat_attack=flat_atk, duration=BURST_DURATION)
        if not state.battle_managed:
            if cons >= 1:
                add_stacks(state, C1_INITIAL_STACKS, effects, mechanism='c1',
                           reason=f'{C1_NAME}：施放爆发获得 {C1_INITIAL_STACKS} 层{STACK_TERM}')
            if cons >= 2:
                geo = geo_party_count(request)
                if geo > 0:
                    energy = geo * C2_ENERGY_PER_GEO
                    cd_reduce = geo * C2_CD_PER_GEO
                    effects.energy_events.append(EnergyEvent(
                        kind='direct_energy', source_id=ID, target_id=ID, amount=energy, reason=C2_NAME))
                    record_rule('c2', True, f'{C2_NAME}：回复能量并缩短爆发冷却',
                                geo_count=geo, energy=energy, cooldown_reduction=cd_reduce)
        return effects

    raise ValueError(f'Unsupported Arataki Itto action: {key}')


def end_burst_in_place(request: ActionRequest) -> list[AppliedEffect]:
    """结束怒目鬼王状态，并在四命待触发时返回全队增益列表（由调用方施加）。"""
    state = state_of(request)
    if state is None or not state.burst_active:
        return []
    state.burst_active = False
    state.burst_flat_attack = 0.0
    if state.c4_pending:
        state.c4_pending = False
        return c4_effects(request)
    return []


def expire_in_place(request: ActionRequest, name: str) -> list[AppliedEffect]:
    state = state_of(request)
    if state is None:
        return []
    if name == 'stacks':
        state.stacks = 0
        return []
    if name == 'burst':
        return end_burst_in_place(request)
    if name == 'ushi':
        if state.ushi_active:
            state.ushi_active = False
            add_stacks(state, 1, None, mechanism='skill', reason=f'{USHI_TERM}持续时间结束离开，获得 1 层{STACK_TERM}')
        return []
    raise ValueError(f'Unknown Arataki Itto expiry key: {name}')


def end_burst(request: ActionRequest) -> ActionRequest:
    """显式接口：提前结束怒目鬼王（如退场或到期），四命时为全队施加防御与攻击加成。"""
    updated = request.model_copy(deep=True)
    applied = end_burst_in_place(updated)
    if applied:
        apply_effects_in_place(updated, applied)
    return updated


def ushi_exit(request: ActionRequest) -> ActionRequest:
    """显式接口：阿丑离开场上并提供 1 层乱神之怪力。"""
    updated = request.model_copy(deep=True)
    expire_in_place(updated, 'ushi')
    return updated


def ushi_take_damage(request: ActionRequest) -> ActionRequest:
    """显式接口：阿丑受到伤害时提供 1 层乱神之怪力（每 2 秒至多一次，由调用方控制间隔）。"""
    updated = request.model_copy(deep=True)
    state = state_of(updated)
    if state is not None and state.ushi_active:
        add_stacks(state, 1, None, mechanism='skill', reason=f'{USHI_TERM}受到伤害，获得 1 层{STACK_TERM}')
    return updated


def advance_c1(request: ActionRequest, steps: int = 1) -> ActionRequest:
    """显式接口：推进一命后续每 0.5 秒获得 1 层乱神之怪力（共 3 次）。"""
    if not isinstance(steps, int) or isinstance(steps, bool) or steps < 0:
        raise ValueError(f'steps must be a non-negative integer, got {steps!r}')
    updated = request.model_copy(deep=True)
    state = state_of(updated)
    _, member = owner(updated)
    if state is not None and member is not None and cons_of(member) >= 1 and steps > 0:
        add_stacks(state, steps, None, mechanism='c1', reason=f'{C1_NAME}：后续定时获得 {steps} 层{STACK_TERM}')
    return updated
