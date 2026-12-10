"""瑶瑶：动作效果与规则。"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    HealingEffect,
    PeriodicEffect,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    burst_initial,
    burst_radish,
    c6_mega_radish,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3_hit_1,
    normal_attack_3_hit_2,
    normal_attack_4,
    plunge_collision,
    skill_radish,
)
from .definition import (
    A4_DURATION_SECONDS,
    A4_HEAL_HP_RATIO,
    A4_NAME,
    A4_TICK_INTERVAL_FRAMES,
    BURST_DURATION_SECONDS,
    BURST_MAX_JUMPING,
    BURST_NAME,
    C1_DENDRO_DMG_BONUS,
    C1_DURATION_SECONDS,
    C1_NAME,
    C2_ENERGY,
    C2_ICD_FRAMES,
    C2_NAME,
    C4_DURATION_SECONDS,
    C4_EM_CAP,
    C4_HP_TO_EM_RATIO,
    C4_NAME,
    C6_HEAL_HP_RATIO,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    SKILL_MAX_THROWING,
    SKILL_NAME,
)
from .models import YaoyaoInputs, YaoyaoState

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
    'normal_attack_4': (normal_attack_4,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}

EXPIRY_KEYS = frozenset(('adeptal_legacy', 'c2_icd', 'throwing'))


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace(
        'character_rule',
        str(CHARACTER_ID),
        mechanism_id=f'character:yaoyao.{mechanism}',
        triggered=triggered,
        reason=reason,
        **details,
    )


def _origin(mechanism: str, label: str) -> BuffOrigin:
    return BuffOrigin(source=label, mechanism_id=f'character:yaoyao.{mechanism}', owner_id=CHARACTER_ID)


def _buff(mechanism: str, label: str, **kwargs) -> Buff:
    return register_buff_source(
        Buff(name=label, **kwargs),
        label,
        mechanism_id=f'character:yaoyao.{mechanism}',
        owner_id=CHARACTER_ID,
    )


def initialize(request: ActionRequest) -> None:
    request.character_states.setdefault(CHARACTER_ID, YaoyaoState())


def _state(request: ActionRequest) -> YaoyaoState:
    existing = request.character_states.get(CHARACTER_ID)
    if isinstance(existing, YaoyaoState):
        return existing
    state = YaoyaoState()
    request.character_states[CHARACTER_ID] = state
    return state


def _inputs(request: ActionRequest) -> YaoyaoInputs:
    existing = request.character_inputs.get(CHARACTER_ID)
    return existing if isinstance(existing, YaoyaoInputs) else YaoyaoInputs()


def _owner_index(request: ActionRequest) -> int | None:
    for idx, member in enumerate(request.party):
        if member.character.id == CHARACTER_ID:
            return idx
    return None


def _cons(request: ActionRequest) -> int:
    idx = _owner_index(request)
    if idx is None:
        return 0
    member = request.party[idx]
    return constellation_level(member.character, member.constellation)


def _ascension(request: ActionRequest) -> int:
    idx = _owner_index(request)
    if idx is None:
        return 0
    return request.party[idx].character.ascension


def _max_hp(request: ActionRequest) -> float:
    idx = _owner_index(request)
    if idx is None:
        return 0.0
    return float(resolve_member_stats(request, idx).get('hp', 0.0))


def _hp_healing(name: str, hp_ratio: float, flat: float = 0.0) -> Healing:
    return Healing(
        name=name,
        scaling_stat=ScalingStat.HP,
        multiplier=hp_ratio * 100.0,
        flat=flat,
    )


def apply_c4_buff(request: ActionRequest, effects: ActionEffects) -> None:
    """四命「爰爰可亲」：施放战技或爆发后，按生命值上限 0.3% 提升精通（上限 120，Extra 属性），持续 8 秒。"""
    if _cons(request) < 4:
        return
    idx = _owner_index(request)
    if idx is None:
        return
    bonus = min(C4_EM_CAP, _max_hp(request) * C4_HP_TO_EM_RATIO)
    effects.applied_effects.append(
        AppliedEffect(
            effect_id='yaoyao.c4',
            source_id=CHARACTER_ID,
            target='member',
            target_index=idx,
            duration=C4_DURATION_SECONDS,
            origin=_origin('c4', C4_NAME),
            buff=_buff('c4', C4_NAME, elemental_mastery=bonus, extra=True),
        )
    )
    record_rule('c4', True, '四命提升瑶瑶元素精通', elemental_mastery=bonus)


def c1_applied_effect(request: ActionRequest, target_index: int | None = None) -> AppliedEffect:
    """一命「妙受琼阁」：白玉萝卜炸裂时当前场上角色获得 +15% 草元素伤害加成，持续 8 秒。"""
    idx = request.active_index if target_index is None else target_index
    return AppliedEffect(
        effect_id='yaoyao.c1',
        source_id=CHARACTER_ID,
        target='member',
        target_index=idx,
        duration=C1_DURATION_SECONDS,
        origin=_origin('c1', C1_NAME),
        buff=_buff('c1', C1_NAME, elemental_damage_bonus={'dendro': C1_DENDRO_DMG_BONUS}),
    )


def a4_healing_effect(target_index: int | None = None) -> HealingEffect:
    """突破四「推己及人」：每秒恢复瑶瑶实时生命值上限 0.8% 的生命值。"""
    if target_index is None:
        return HealingEffect(target='active', healing=_hp_healing(A4_NAME, A4_HEAL_HP_RATIO))
    return HealingEffect(target='member', target_index=target_index, healing=_hp_healing(A4_NAME, A4_HEAL_HP_RATIO))


def c6_mega_radish_healing_effect() -> HealingEffect:
    """六命「慈惠仁心」：超厉害·大萝卜基于瑶瑶实时生命值上限 7.5% 治疗当前场上角色。"""
    return HealingEffect(target='active', healing=_hp_healing(C6_NAME, C6_HEAL_HP_RATIO))


def radish_hit_effects(request: ActionRequest, effects: ActionEffects, state: YaoyaoState) -> None:
    """普通白玉萝卜命中/治疗后的共同规则：一命草伤、二命回能、突破四持续治疗。"""
    cons = _cons(request)
    asc = _ascension(request)
    hits_party = _inputs(request).radish_hits_party
    if cons >= 1 and hits_party:
        effects.applied_effects.append(c1_applied_effect(request))
        record_rule('c1', True, '一命白玉萝卜炸裂提升当前场上角色草伤', dendro_damage_bonus=C1_DENDRO_DMG_BONUS)
    if asc >= 4 and hits_party and not state.battle_managed:
        effects.periodic_effects.append(
            PeriodicEffect(
                effect_id='yaoyao.a4_heal',
                source_id=CHARACTER_ID,
                name=A4_NAME,
                target='active',
                interval=A4_TICK_INTERVAL_FRAMES / 60.0,
                duration=A4_DURATION_SECONDS,
                action=DEFINITION.action('a4_heal', 10, 'base'),
            )
        )
    if cons >= 2 and state.adeptal_legacy_active:
        inputs = _inputs(request)
        ready = state.c2_ready if inputs.c2_ready is None else inputs.c2_ready
        if ready:
            effects.energy_events.append(
                EnergyEvent(
                    kind='direct_energy',
                    source_id=CHARACTER_ID,
                    target_id=CHARACTER_ID,
                    amount=C2_ENERGY,
                    reason=C2_NAME,
                )
            )
            state.c2_ready = False
            effects.state_events.append(
                StateEvent(
                    source_id=CHARACTER_ID,
                    target_id=CHARACTER_ID,
                    key='yaoyao.c2_icd',
                    operation='activate',
                    duration=C2_ICD_FRAMES / 60.0,
                )
            )
            record_rule('c2', True, '二命桂子仙机期间白玉萝卜命中恢复能量', energy=C2_ENERGY)


def _skill_radish_effects(request: ActionRequest, state: YaoyaoState) -> ActionEffects:
    effects = ActionEffects()
    if state.adeptal_legacy_active:
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(burst_radish(level=level, level_mode='final'))
        hp_ratio = DEFINITION.named_parameter('burst_heal_hp_percent', level)
        flat = DEFINITION.named_parameter('burst_heal_flat', level)
        effects.healings.append(HealingEffect(target='party', healing=_hp_healing(f'{BURST_NAME}·治疗', hp_ratio, flat)))
    else:
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(skill_radish(level=level, level_mode='final'))
        hp_ratio = DEFINITION.named_parameter('skill_heal_hp_percent', level)
        flat = DEFINITION.named_parameter('skill_heal_flat', level)
        effects.healings.append(HealingEffect(target='active', healing=_hp_healing(f'{SKILL_NAME}·治疗', hp_ratio, flat)))
    if not _inputs(request).radish_hits_party:
        effects.healings.clear()
    radish_hit_effects(request, effects, state)
    return effects


def _adeptal_radish_effects(request: ActionRequest, state: YaoyaoState) -> ActionEffects:
    level = DEFINITION.action_level(request, 'combat3')
    effects = ActionEffects(
        damages=[burst_radish(level=level, level_mode='final')],
        healings=[
            HealingEffect(
                target='party',
                healing=_hp_healing(
                    f'{BURST_NAME}·治疗',
                    DEFINITION.named_parameter('burst_heal_hp_percent', level),
                    DEFINITION.named_parameter('burst_heal_flat', level),
                ),
            )
        ],
    )
    if not _inputs(request).radish_hits_party:
        effects.healings.clear()
    radish_hit_effects(request, effects, state)
    return effects


def expire_in_place(request: ActionRequest, name: str) -> None:
    state = request.character_states.get(CHARACTER_ID)
    if not isinstance(state, YaoyaoState):
        return
    if name == 'adeptal_legacy':
        state.adeptal_legacy_active = False
        state.jumping_count = 0
    elif name == 'c2_icd':
        state.c2_ready = True
    elif name == 'throwing':
        state.throwing_count = max(0, state.throwing_count - 1)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    state = _state(request)

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])

    if key == 'skill':
        effects = ActionEffects()
        if not state.battle_managed:
            state.throwing_count = min(SKILL_MAX_THROWING, state.throwing_count + 1)
            duration = DEFINITION.named_parameter('skill_yuegui_duration', DEFINITION.action_level(request, 'combat2'))
            effects.state_events.append(
                StateEvent(source_id=CHARACTER_ID, target_id=CHARACTER_ID, key='yaoyao.throwing', operation='activate', duration=duration)
            )
        apply_c4_buff(request, effects)
        record_rule('skill', True, '施放云台团团降芦菔，召唤月桂·抛掷型')
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects = ActionEffects(damages=[burst_initial(level=level, level_mode='final')])
        state.adeptal_legacy_active = True
        if not state.battle_managed:
            state.jumping_count = BURST_MAX_JUMPING
            effects.state_events.append(
                StateEvent(
                    source_id=CHARACTER_ID,
                    target_id=CHARACTER_ID,
                    key='yaoyao.adeptal_legacy',
                    operation='activate',
                    duration=BURST_DURATION_SECONDS,
                )
            )
        apply_c4_buff(request, effects)
        record_rule('burst', True, '施放玉颗珊珊月中落，进入桂子仙机状态')
        return effects

    if key == 'skill_radish':
        return _skill_radish_effects(request, state)

    if key == 'adeptal_radish':
        return _adeptal_radish_effects(request, state)

    if key == 'mega_radish':
        effects = ActionEffects(damages=[c6_mega_radish()])
        # 按帧战斗中，超厉害·大萝卜的伤害使用月桂快照而治疗使用瑶瑶实时生命值，由适配器单独结算治疗。
        if not state.battle_managed:
            effects.healings.append(c6_mega_radish_healing_effect())
        record_rule('c6', True, '六命投掷超厉害·大萝卜')
        return effects

    if key == 'a4_heal':
        return ActionEffects(healings=[a4_healing_effect()])

    raise ValueError(f'Unsupported yaoyao action: {key}')
