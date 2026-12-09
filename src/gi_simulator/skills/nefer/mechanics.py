"""奈芙尔：动作效果、影舞、幻戏、伪秘之帷、月绽放修正与命座规则；不推进时钟、不抽随机数。"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from gi_simulator.skills import lunar
from .actions import (
    burst_1,
    burst_2,
    c6_phantasm_extra,
    c6_phantasm_self_2,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    phantasm_self_1,
    phantasm_self_2,
    phantasm_shade_1,
    phantasm_shade_2,
    phantasm_shade_3,
    plunge_collision,
    skill as skill_damage,
)
from .definition import (
    A1_NAME,
    A1_VEIL_EM_BONUS,
    BURST_NAME,
    C1_BASE_EM_BONUS,
    C2_SKILL_VEIL_STACKS,
    C2_VEIL_EM_BONUS,
    C4_DENDRO_SHRED,
    C4_DEW_SPEED_BONUS,
    C4_NAME,
    C4_SHRED_LINGER,
    C6_GLEAM_ELEVATION,
    CHARACTER_ID,
    DEFINITION,
    LUNAR_BASE_MAX,
    LUNAR_BASE_PER_EM,
    LUNAR_PASSIVE_NAME,
    PHANTASM_NAME,
    SHADOW_DANCE_NAME,
    SKILL_NAME,
    SLITHER_MAX_FRAMES,
    VEIL_BASE_DURATION,
    VEIL_BASE_MAX,
    VEIL_BONUS_PER_STACK,
    VEIL_C2_EXTRA_DURATION,
    VEIL_C2_MAX,
    VEIL_EM_DURATION,
    VEIL_NAME,
)
from .models import NeferInputs, NeferState

ID = CHARACTER_ID
SOURCE = 'character:nefer'
LB = Reaction.LUNAR_BLOOM
CHARGE_PARAMS = frozenset({'frames'})

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3, normal_attack_3),
    'normal_attack_4': (normal_attack_4,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}

DUAL_EM_KEYS = {
    'skill': ('skill_mastery', SKILL_NAME),
    'phantasm_self_1': ('phantasm_self_1_mastery', f'{PHANTASM_NAME}自身一段'),
    'phantasm_self_2': ('phantasm_self_2_mastery', f'{PHANTASM_NAME}自身二段'),
    'burst_1': ('burst_1_mastery', f'{BURST_NAME}一段'),
    'burst_2': ('burst_2_mastery', f'{BURST_NAME}二段'),
}

PHANTASM_SELF_KEYS = frozenset({'phantasm_self_1', 'phantasm_self_2'})
PHANTASM_LUNAR_KEYS = frozenset({
    'phantasm_shade_1',
    'phantasm_shade_2',
    'phantasm_shade_3',
    'c6_phantasm_self_2',
    'c6_phantasm_extra',
})
BURST_KEYS = frozenset({'burst_1', 'burst_2'})
EXPIRY_KEYS = ('shadow_dance', 'veil')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    from gi_simulator.engine.action_log import emit_trace
    emit_trace(
        'character_mechanism',
        SOURCE,
        message,
        mechanism_id=f'{SOURCE}.{key}',
        status='triggered' if applied else 'skipped',
        owner_id=ID,
        **details,
    )


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **fields) -> Buff:
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(
    effects: ActionEffects, key: str, operation: str, duration: float | None = None, amount: int | None = None
) -> None:
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'nefer.{key}', operation=operation, duration=duration, amount=amount)
    )


def mastery(request) -> float:
    index, _ = owner(request)
    return resolve_member_stats(request, index)['elemental_mastery']


def veil_cap(member) -> int:
    return VEIL_C2_MAX if (member.character.ascension >= 1 and cons_of(member) >= 2) else VEIL_BASE_MAX


def veil_duration(member) -> float:
    extra = VEIL_C2_EXTRA_DURATION if (member.character.ascension >= 1 and cons_of(member) >= 2) else 0.0
    return VEIL_BASE_DURATION + extra


def initialize_state(request) -> None:
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, NeferState())
    cap = veil_cap(member)
    if state.veil_stacks > cap:
        raise ValueError(f'Nefer Veil of Falsehood stacks ({state.veil_stacks}) exceed cap ({cap})')


def reaction_capabilities(request):
    """月兆祝赐：队伍的绽放转为月绽放；奈芙尔计为月兆角色。"""
    return lunar.capabilities(ID, {LB})


def gain_veil(effects: ActionEffects, state: NeferState, member, count: int, target_index: int) -> None:
    """获得伪秘之帷（每层独立计时）；叠至上限或上限时刷新则提升元素精通 8 秒。"""
    if count <= 0 or member.character.ascension < 1:
        return
    cons = cons_of(member)
    cap = veil_cap(member)
    state.veil_stacks = min(cap, state.veil_stacks + count)
    dur = veil_duration(member)
    state_event(effects, 'veil', 'refresh', dur, amount=count)
    record_rule('a1_deceit', True, f'获得{VEIL_NAME}', stacks=state.veil_stacks, cap=cap, duration=dur)
    if state.veil_stacks >= cap:
        em_bonus = C2_VEIL_EM_BONUS if cons >= 2 else A1_VEIL_EM_BONUS
        effects.applied_effects.append(AppliedEffect(
            effect_id='nefer.veil_em',
            source_id=ID,
            target='member',
            target_index=target_index,
            duration=VEIL_EM_DURATION,
            origin=origin('c2' if cons >= 2 else 'a1_deceit'),
            buff=_buff('a1_deceit', name=f'{VEIL_NAME}·精通', elemental_mastery=em_bonus),
        ))
        record_rule('a1_deceit', True, f'{VEIL_NAME}达到上限，元素精通提升', elemental_mastery=em_bonus)


def _inputs(request: ActionRequest) -> NeferInputs:
    raw = request.character_inputs.get(ID)
    if isinstance(raw, NeferInputs):
        return raw
    return NeferInputs()


def _absorb_if_any(request: ActionRequest, effects: ActionEffects, state: NeferState, member, own_index: int, inputs: NeferInputs) -> None:
    if inputs.absorbed_seeds <= 0:
        return
    if member.character.ascension < 1 or lunar.moonsign_level(request) < 2:
        record_rule('a1_deceit', False, f'未满足{A1_NAME}吸收条件')
        return
    gain_veil(effects, state, member, inputs.absorbed_seeds, own_index)


def _build_phantasm(request: ActionRequest, state: NeferState, member, own_index: int, inputs: NeferInputs) -> ActionEffects:
    if not state.shadow_dance or state.phantasm_charges <= 0:
        raise ValueError('Nefer phantasm requires Shadow Dance state and remaining charges')
    state.phantasm_charges -= 1
    level = DEFINITION.action_level(request, 'combat2')
    state.skill_level = level
    cons = cons_of(member)
    damages = [
        phantasm_self_1(level=level, level_mode='final'),
        c6_phantasm_self_2() if cons >= 6 else phantasm_self_2(level=level, level_mode='final'),
        phantasm_shade_1(level=level, level_mode='final'),
        phantasm_shade_2(level=level, level_mode='final'),
        phantasm_shade_3(level=level, level_mode='final'),
    ]
    if cons >= 6:
        damages.append(c6_phantasm_extra())
    effects = ActionEffects(damages=damages)
    _absorb_if_any(request, effects, state, member, own_index, inputs)
    if state.phantasm_charges <= 0:
        state.shadow_dance = False
        state_event(effects, 'shadow_dance', 'clear')
        if cons >= 4:
            effects.applied_effects.append(AppliedEffect(
                effect_id='nefer.c4_shred',
                source_id=ID,
                target='enemy',
                duration=C4_SHRED_LINGER,
                origin=origin('c4'),
                buff=_buff(
                    'c4',
                    name=f'{C4_NAME}·草抗降低',
                    elemental_resistance_shred={Element.DENDRO: C4_DENDRO_SHRED},
                ),
            ))
        record_rule('skill', True, f'{PHANTASM_NAME}次数耗尽，解除{SHADOW_DANCE_NAME}')
    record_rule('phantasm', True, f'施放{PHANTASM_NAME}', remaining_charges=state.phantasm_charges, c6=cons >= 6)
    return effects


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])

    own_index, member = owner(request)
    if member is None:
        raise ValueError('Nefer is not in party')
    state = request.character_states.setdefault(ID, NeferState())
    inputs = _inputs(request)

    if key == 'charged_attack':
        if inputs.phantasm:
            return _build_phantasm(request, state, member, own_index, inputs)
        frames = request.action.params.get('frames')
        if frames is not None and (frames < 0 or frames > SLITHER_MAX_FRAMES):
            raise ValueError(f'Nefer charged_attack frames must be between 0 and {SLITHER_MAX_FRAMES}, got {frames}')
        level = DEFINITION.action_level(request, 'combat1')
        effects = ActionEffects(damages=[charged_attack(level=level, level_mode='final')])
        _absorb_if_any(request, effects, state, member, own_index, inputs)
        return effects

    if key == 'phantasm':
        return _build_phantasm(request, state, member, own_index, inputs)

    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        cons = cons_of(member)
        state.skill_level = level
        state.shadow_dance = True
        state.phantasm_charges = int(DEFINITION.named_parameter('phantasm_charges', level))
        duration = DEFINITION.named_parameter('shadow_dance_duration', level)
        effects = ActionEffects(damages=[skill_damage(level=level, level_mode='final')])
        state_event(effects, 'shadow_dance', 'refresh', duration)
        record_rule('skill', True, f'进入{SHADOW_DANCE_NAME}', duration=duration, charges=state.phantasm_charges)
        if member.character.ascension >= 1 and cons >= 2:
            gain_veil(effects, state, member, C2_SKILL_VEIL_STACKS, own_index)
        if cons >= 4:
            effects.applied_effects.append(AppliedEffect(
                effect_id='nefer.c4_shred',
                source_id=ID,
                target='enemy',
                duration=duration + C4_SHRED_LINGER,
                origin=origin('c4'),
                buff=_buff(
                    'c4',
                    name=f'{C4_NAME}·草抗降低',
                    elemental_resistance_shred={Element.DENDRO: C4_DENDRO_SHRED},
                ),
            ))
            record_rule('c4', True, '影舞状态降低敌人草元素抗性', shred=C4_DENDRO_SHRED)
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_level = level
        state.burst_veil_stacks = state.veil_stacks
        state.veil_stacks = 0
        effects = ActionEffects(damages=[
            burst_1(level=level, level_mode='final'),
            burst_2(level=level, level_mode='final'),
        ])
        if state.burst_veil_stacks > 0:
            state_event(effects, 'veil', 'clear')
        record_rule('burst', True, f'施放{BURST_NAME}', consumed_veil=state.burst_veil_stacks)
        return effects

    raise ValueError(f'Unsupported nefer action: {key}')


def apply_hit_modifiers(request, resolution, context, effects) -> None:
    """战技/幻戏/爆发的双倍率精通部分、伪秘之帷增伤、一命幻戏基础提升、爆发消耗伪秘之帷增伤。"""
    skill = resolution.skill
    if request.party[request.caster_index].character.id != ID or skill.source is None or skill.source.character_id != ID:
        return
    _, member = owner(request)
    state = request.character_states[ID]
    cons = cons_of(member)
    key = skill.source.key

    veil_mult = 1.0 + VEIL_BONUS_PER_STACK * state.veil_stacks if state.veil_stacks > 0 else 1.0

    if key in DUAL_EM_KEYS:
        param_name, label = DUAL_EM_KEYS[key]
        lvl = state.burst_level if key in BURST_KEYS else state.skill_level
        addition = DEFINITION.named_parameter(param_name, lvl) * mastery(request)
        if key in PHANTASM_SELF_KEYS and veil_mult != 1.0:
            addition *= veil_mult
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(BuffUsage(
            name=f'{label}·元素精通',
            origin=origin('skill' if key == 'skill' else ('burst' if key in BURST_KEYS else 'phantasm')),
            recipient_id=ID,
            values={'additive_base_damage': addition},
            category='modifier',
        ))

    if key in PHANTASM_SELF_KEYS and veil_mult != 1.0:
        resolution.talent_multiplier *= veil_mult
        resolution.modifier_usages.append(BuffUsage(
            name=f'{VEIL_NAME}×{state.veil_stacks}',
            origin=origin('a1_deceit'),
            recipient_id=ID,
            values={'talent_multiplier': veil_mult},
            category='modifier',
        ))

    if key in PHANTASM_LUNAR_KEYS:
        mult = 1.0
        if cons >= 1:
            base_mult = skill.multiplier
            c1_mult = (base_mult + C1_BASE_EM_BONUS / 100.0) / base_mult
            mult *= c1_mult
        if veil_mult != 1.0:
            mult *= veil_mult
        if mult != 1.0:
            resolution.talent_multiplier *= mult
            resolution.modifier_usages.append(BuffUsage(
                name=f'{PHANTASM_NAME}修正',
                origin=origin('c1' if cons >= 1 else 'a1_deceit'),
                recipient_id=ID,
                values={'talent_multiplier': mult},
                category='modifier',
            ))

    if key in BURST_KEYS and state.burst_veil_stacks > 0:
        bonus_pct = DEFINITION.named_parameter('burst_veil_bonus', state.burst_level) * 100.0 * state.burst_veil_stacks
        resolution.buffs.append(_buff('burst', name=f'{BURST_NAME}·{VEIL_NAME}', damage_bonus=bonus_pct))


def prepare_reaction_damage(request, damage, effects) -> None:
    """月兆祝赐提升月绽放基础伤害；六命满辉时奈芙尔自身月绽放伤害擢升 15%。"""
    if damage.reaction != LB:
        return
    _, member = owner(request)
    if member is None:
        return
    cons = cons_of(member)
    em = mastery(request)
    base_bonus = lunar.base_bonus(em, 1, LUNAR_BASE_PER_EM, LUNAR_BASE_MAX)
    gleam = lunar.moonsign_level(request) >= 2
    for contribution in damage.contributors:
        fields = {'base_damage_bonus': base_bonus}
        if cons >= 6 and gleam and contribution.source_id == ID:
            fields['elevation'] = C6_GLEAM_ELEVATION
        contribution.modifiers.append(ReactionModifier(name=LUNAR_PASSIVE_NAME, reactions={LB}, **fields))


def verdant_dew_speed(request) -> float | None:
    """四命：奈芙尔在场上且处于影舞状态时，全队获取草露速度提升 25%。"""
    own_index, member = owner(request)
    if member is None or cons_of(member) < 4 or request.active_index != own_index:
        return None
    state = request.character_states.get(ID)
    if state is None or not state.shadow_dance:
        return None
    return C4_DEW_SPEED_BONUS


def expire_in_place(request, key: str) -> None:
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'shadow_dance':
        state.shadow_dance = False
        state.phantasm_charges = 0
    elif key == 'veil':
        state.veil_stacks = 0
    else:
        raise ValueError(f'Unknown Nefer effect: {key}')
    record_rule('expire', True, f'奈芙尔状态 {key} 结束')
