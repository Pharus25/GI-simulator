"""闲云：朝起鹤云、暮集竹星、仙力助推、风翎、洞中仙与命座规则；不推进时钟、不抽随机数。"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    FollowupAction,
    HealingEffect,
    PeriodicEffect,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import cast_burst_heal_tick
from .definition import (
    A1_CRIT_RATES,
    A1_MAX_STACKS,
    A1_NAME,
    A4_C2_CAP,
    A4_C2_RATIO,
    A4_CAP,
    A4_ICD_DURATION,
    A4_NAME,
    A4_RATIO,
    ADEPTAL_ASSIST_MAX_STACKS,
    BURST_DURATION,
    BURST_NAME,
    C2_ATK_PERCENT,
    C2_DURATION,
    C2_NAME,
    C4_HEAL_RATIOS,
    C4_ICD_DURATION,
    C4_NAME,
    C6_CRIT_DAMAGE,
    C6_DURATION,
    C6_MAX_CHARGES,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    SKILL_MAX_LEAPS,
    SKILL_NAME,
    SKILL_STATE_DURATIONS,
)
from .models import XianyunInputs, XianyunState

ID = CHARACTER_ID
SOURCE = 'character:xianyun'
NORMALS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4')
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
DRIFTCLOUD_KEYS = ('driftcloud_wave_1', 'driftcloud_wave_2', 'driftcloud_wave_3')
SKILL_KEYS = ('skill', 'skill_2', 'skill_3')
EXPIRY_KEYS = ('skill_state', 'burst', 'a4_icd', 'c2', 'c4_icd', 'c6')


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> XianyunState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> XianyunInputs:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, XianyunInputs) else XianyunInputs()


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


def state_event(effects: ActionEffects, key: str, duration: float | None = None, operation: str = 'refresh') -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f'xianyun.{key}', operation=operation, duration=duration))


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = XianyunState()


def travel_param(params) -> int:
    value = params.get('travel', 10)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f'xianyun travel param must be a non-negative integer, got {value!r}')
    return value


def plunge_collision_enabled(params) -> bool:
    value = params.get('collision', 0)
    if value not in (0, 1):
        raise ValueError(f'xianyun collision param must be 0 or 1, got {value!r}')
    return bool(value)


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """只读收集：突破一「风翎」全队下落暴击率、二命「鹤唳远人间」自身攻击力提升。"""
    state = state_of(request)
    own, member = owner(request)
    if member is None or state is None:
        return []
    result: list[Buff] = []
    if member.character.ascension >= 1 and state.a1_stacks > 0:
        stacks = min(A1_MAX_STACKS, state.a1_stacks)
        result.append(_buff('a1', name=A1_NAME, crit_rate=A1_CRIT_RATES[stacks], damage_types=('plunge',)))
    if index == own and cons_of(member) >= 2 and state.c2_active:
        result.append(_buff('c2', name=C2_NAME, attack_percent=C2_ATK_PERCENT))
    return result


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()

    if key in NORMALS or key == 'charged_attack':
        travel_param(request.action.params)
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages.append(DEFINITION.damage(key, level, 'final'))
        return effects

    if key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        if key in ('low_plunge', 'high_plunge'):
            plunge_collision_enabled(request.action.params)
            if state.skill_state_active and state.skill_counter > 0:
                skill_level = DEFINITION.action_level(request, 'combat2')
                effects.damages.append(DEFINITION.damage(f'driftcloud_wave_{state.skill_counter}', skill_level, 'final'))
                return effects
            if plunge_collision_enabled(request.action.params):
                effects.damages.append(DEFINITION.damage('plunge_collision', level, 'final'))
            effects.damages.append(DEFINITION.damage(key, level, 'final'))
            return effects
        effects.damages.append(DEFINITION.damage('plunge_collision', level, 'final'))
        return effects

    if key in DRIFTCLOUD_KEYS:
        skill_level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(DEFINITION.damage(key, skill_level, 'final'))
        return effects

    if key in SKILL_KEYS:
        level = DEFINITION.action_level(request, 'combat2')
        if key == 'skill' or not state.skill_state_active or state.skill_counter >= SKILL_MAX_LEAPS:
            state.skill_counter = 0
            state.skill_enemies_hit = False
            if cons >= 6 and state.c6_charges > 0:
                state.skill_was_c6 = True
                state.c6_charges -= 1
            else:
                state.skill_was_c6 = False
        state.skill_state_active = True
        state.skill_counter += 1
        dur_seconds = SKILL_STATE_DURATIONS[state.skill_counter - 1] / 60.0
        state_event(effects, 'skill_state', dur_seconds)
        if cons >= 2:
            state.c2_active = True
            state_event(effects, 'c2', C2_DURATION)
            record_rule('c2', True, f'{C2_NAME}：攻击力提升 {C2_ATK_PERCENT:.0f}%')
        effects.damages.append(DEFINITION.damage('skyladder', level, 'final'))
        record_rule('skill', True, f'施放{SKILL_NAME}（第 {state.skill_counter} 次步天梯）', leaps=state.skill_counter)
        return effects

    if key == 'burst':
        base_level = request.action.level if member.talents is None else member.talents.burst
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(DEFINITION.damage('burst', level, 'final'))
        heal_pct = DEFINITION.named_parameter('burst_heal_percent', level) * 100
        heal_flat = DEFINITION.named_parameter('burst_heal_flat', level)
        effects.healings.append(
            HealingEffect(
                target='party',
                healing=Healing(name=f'{BURST_NAME}·治疗', multiplier=heal_pct, flat=heal_flat, scaling_stat='attack'),
            )
        )
        state.burst_active = True
        state.burst_level = level
        state.adeptal_assist_stacks = ADEPTAL_ASSIST_MAX_STACKS
        state.a4_atk = None
        state_event(effects, 'burst', BURST_DURATION)
        if cons >= 6:
            state.c6_charges = C6_MAX_CHARGES
            state_event(effects, 'c6', C6_DURATION)
            record_rule('c6', True, f'{C6_NAME}：开启 {C6_MAX_CHARGES} 次无冷却朝起鹤云窗口')
        effects.periodic_effects.append(
            PeriodicEffect(
                effect_id='xianyun.burst_heal',
                source_id=ID,
                name=f'{BURST_NAME}·持续治疗',
                target='party',
                duration=BURST_DURATION,
                action=cast_burst_heal_tick(level=base_level, level_mode=request.action.level_mode),
                interval=None,
                snapshot=False,
            )
        )
        record_rule('burst', True, f'施放{BURST_NAME}：召唤竹星与 {ADEPTAL_ASSIST_MAX_STACKS} 层仙力助推', level=level)
        return effects

    if key == 'burst_heal_tick':
        if not state.burst_active:
            raise ValueError('Xianyun Starwicker is not active')
        level = DEFINITION.action_level(request, 'combat3')
        dot_pct = DEFINITION.named_parameter('burst_dot_heal_percent', level) * 100
        dot_flat = DEFINITION.named_parameter('burst_dot_heal_flat', level)
        effects.healings.append(
            HealingEffect(
                target='party',
                healing=Healing(
                    name=f'{BURST_NAME}·竹星持续治疗',
                    multiplier=dot_pct,
                    flat=dot_flat,
                    scaling_stat='attack',
                ),
            )
        )
        return effects

    if key == 'starwicker':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(DEFINITION.damage('starwicker', level, 'final'))
        return effects

    raise ValueError(f'Unsupported Xianyun action: {key}')


def validate_action(request: ActionRequest, contexts) -> None:
    """步天梯在单目标下仅首次施放命中；同次鹤云幻化后续步天梯未命中。"""
    if request.party[request.caster_index].character.id != ID:
        return
    key = getattr(request.action, 'key', '')
    state = state_of(request)
    if key in ('skill_2', 'skill_3') and state is not None and state.skill_enemies_hit and contexts:
        contexts[0].hit = False


def apply_hit_modifiers(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    apply_c6_crit_damage(request, resolution)
    apply_adeptal_assistance(request, resolution, context, effects)


def apply_c6_crit_damage(request: ActionRequest, resolution) -> None:
    """六命：闲云冲击波暴击伤害按步天梯段数提升 15%/35%/70%。"""
    skill = resolution.skill
    source = skill.source
    if source is None or source.character_id != ID or source.key not in DRIFTCLOUD_KEYS:
        return
    _, member = owner(request)
    if member is None or cons_of(member) < 6:
        return
    leaps = int(source.key[-1])
    cd_bonus = C6_CRIT_DAMAGE[leaps]
    resolution.buffs.append(_buff('c6', name=C6_NAME, crit_damage=cd_bonus, damage_types=('plunge',)))
    record_rule('c6', True, f'{C6_NAME}：闲云冲击波暴击伤害提升 {cd_bonus:.0f}%', leaps=leaps)


def apply_adeptal_assistance(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """暮集竹星「仙力助推」与突破四「细想应是洞中仙」：场上角色下落坠地冲击触发协同伤害与固定值加伤。"""
    if not context.hit:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if member is None or state is None or not state.burst_active or state.adeptal_assist_stacks <= 0:
        return
    if request.caster_index != request.active_index:
        return
    skill = resolution.skill
    if skill.damage_type != 'plunge' or skill.reaction_damage is not None:
        return
    if skill.source is not None and skill.source.key == 'plunge_collision':
        return

    caster_id = request.party[request.caster_index].character.id
    state.adeptal_assist_stacks -= 1
    effects.followups.append(
        FollowupAction(
            source_id=ID,
            reason=f'{BURST_NAME}·竹星',
            phase='after_hit',
            skill=DEFINITION.damage('starwicker', state.burst_level, 'final'),
        )
    )
    record_rule(
        'burst',
        True,
        '消耗 1 层仙力助推，触发竹星协同攻击',
        recipient_id=caster_id,
        stacks_left=state.adeptal_assist_stacks,
    )

    if member.character.ascension >= 4 and state.a4_ready:
        cons = cons_of(member)
        atk = state.a4_atk if state.a4_atk is not None else resolve_member_stats(request, own_idx)['attack']
        ratio = A4_C2_RATIO if cons >= 2 else A4_RATIO
        cap = A4_C2_CAP if cons >= 2 else A4_CAP
        addition = min(cap, ratio * atk)
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(
            BuffUsage(
                name=A4_NAME,
                origin=origin('a4'),
                recipient_id=caster_id,
                values={'additive_base_damage': addition},
                category='modifier',
            )
        )
        state.a4_ready = False
        state_event(effects, 'a4_icd', A4_ICD_DURATION)
        record_rule('a4', True, f'{A4_NAME}：提升下落攻击坠地冲击伤害 {addition:.1f}', addition=addition, atk=atk)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """步天梯命中标记；闲云冲击波命中后触发突破一「风翎」、四命全队治疗并结束鹤云幻化。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return

    if source.key == 'skyladder':
        if context.hit:
            state.skill_enemies_hit = True
        return

    if source.key not in DRIFTCLOUD_KEYS:
        return

    leaps = state.skill_counter if state.skill_counter > 0 else int(source.key[-1])
    state.skill_state_active = False
    state.skill_counter = 0
    state.skill_enemies_hit = False
    state.skill_was_c6 = False

    if not context.hit:
        return

    if member.character.ascension >= 1:
        hits = 1 if state.battle_managed else inputs_of(request).driftcloud_hits
        state.a1_stacks += hits
        for _ in range(hits):
            state_event(effects, 'a1_stack', 20.0)
        record_rule('a1', True, f'{A1_NAME}：获得风翎', stacks=min(A1_MAX_STACKS, state.a1_stacks))

    if cons_of(member) >= 4 and state.c4_ready:
        ratio = C4_HEAL_RATIOS[leaps]
        effects.healings.append(
            HealingEffect(
                target='party',
                healing=Healing(name=C4_NAME, multiplier=ratio * 100, scaling_stat='attack'),
            )
        )
        state.c4_ready = False
        state_event(effects, 'c4_icd', C4_ICD_DURATION)
        record_rule('c4', True, f'{C4_NAME}：为全队恢复生命值', leaps=leaps, ratio=ratio)


def expire_xianyun(request: ActionRequest, key: str) -> ActionRequest:
    """显式接口：清除指定状态。"""
    updated = request.model_copy(deep=True)
    expire_in_place(updated, key)
    return updated


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == 'skill_state':
        state.skill_state_active = False
        state.skill_counter = 0
        state.skill_enemies_hit = False
        state.skill_was_c6 = False
    elif key == 'burst':
        state.burst_active = False
        state.adeptal_assist_stacks = 0
        state.a4_atk = None
    elif key == 'a4_icd':
        state.a4_ready = True
    elif key == 'c2':
        state.c2_active = False
    elif key == 'c4_icd':
        state.c4_ready = True
    elif key == 'c6':
        state.c6_charges = 0
    else:
        raise ValueError(f'Unknown Xianyun effect: {key}')
