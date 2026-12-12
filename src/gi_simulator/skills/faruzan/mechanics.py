"""珐露珊：非想风天、飓烈箭与风压坍陷、抟风秘道、烈风护持及命座规则。"""
from enka.enums.gi import FightPropType
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.stats import fight_value
from gi_simulator.equipment.weapons.builds import weapon_stats
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    BuffUsage,
    EnergyEvent,
    FollowupAction,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import Reaction, ReactionModifier
from gi_simulator.models.skill import Element
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    aimed_shot,
    burst_damage,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
    pressurized_collapse,
    skill_damage,
)
from .definition import (
    A4_BASE_ATK_RATIO,
    A4_ICD_SECONDS,
    A4_NAME,
    BURST_NAME,
    C4_ENERGY_SINGLE,
    C4_NAME,
    C6_ANEMO_CRIT_DAMAGE,
    C6_ICD_SECONDS,
    C6_NAME,
    CHARACTER_ID,
    DEFAULT_TRAVEL,
    DEFINITION,
    HURRICANE_GUARD_TERM,
    MANIFEST_GALE_DURATION_SECONDS,
    MANIFEST_GALE_TERM,
    PERFIDIOUS_WIND_TERM,
    PRAYERFUL_WIND_TERM,
    PRESSURIZED_COLLAPSE_TERM,
    SKILL_NAME,
)
from .models import FaruzanInputs, FaruzanState

ID = CHARACTER_ID
SOURCE = 'character:faruzan'
MANIFEST_GALE_STATE_KEY = 'faruzan.manifest_gale'
PRAYERFUL_WIND_EFFECT_ID = 'faruzan.prayerful_wind'
PERFIDIOUS_WIND_EFFECT_ID = 'faruzan.perfidious_wind'
A4_ICD_STATE_KEY = 'faruzan.a4_icd'
C6_ICD_STATE_KEY = 'faruzan.c6_icd'

A4_DAMAGE_TYPES = frozenset(('normal', 'charged', 'plunge', 'skill', 'burst'))

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'normal_attack_4': (normal_attack_4,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> FaruzanState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> FaruzanInputs | None:
    return request.character_inputs.get(ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule: str, **fields) -> Buff:
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects: ActionEffects, key: str, operation: str, duration: float | None = None) -> None:
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'faruzan.{key}', operation=operation, duration=duration)
    )


def base_attack(member) -> float:
    """珐露珊自身基础攻击力与武器基础攻击力之和。"""
    return (
        fight_value(member.character, FightPropType.FIGHT_PROP_BASE_ATTACK)
        + weapon_stats(member.character, member.weapon).get('base_attack', 0.0)
    )


def parse_travel(params: dict[str, int] | None, *, default: int = DEFAULT_TRAVEL) -> int:
    if not params or 'travel' not in params:
        return default
    travel = int(params['travel'])
    if travel < 0:
        raise ValueError(f'faruzan travel must be non-negative, got {travel}')
    return travel


def parse_aim_params(params: dict[str, int] | None) -> tuple[int, int]:
    hold = 1
    if params and 'hold' in params:
        hold = int(params['hold'])
    if hold not in (0, 1):
        raise ValueError(f'faruzan aimed hold must be 0 or 1, got {hold}')
    return hold, parse_travel(params)


def has_prayerful_wind(request: ActionRequest, member) -> bool:
    inputs = inputs_of(request)
    if inputs is not None and inputs.prayerful_wind_active is not None:
        return inputs.prayerful_wind_active
    return any(getattr(eff, 'effect_id', None) == PRAYERFUL_WIND_EFFECT_ID for eff in member.buffs)


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, FaruzanState())


def prayerful_wind_effects(request: ActionRequest, burst_level: int | None = None) -> list[AppliedEffect]:
    _, member = owner(request)
    if member is None:
        return []
    if burst_level is None:
        state = state_of(request)
        burst_level = state.burst_level if state is not None else DEFINITION.action_level(request, 'combat3')
    bonus = DEFINITION.named_parameter('anemo_damage_bonus', burst_level)
    duration = DEFINITION.named_parameter('prayerful_wind_duration', burst_level)
    buff = _buff(
        'burst',
        name=PRAYERFUL_WIND_TERM,
        elemental_damage_bonus={Element.ANEMO: bonus * 100},
    )
    return [
        AppliedEffect(
            effect_id=PRAYERFUL_WIND_EFFECT_ID,
            source_id=ID,
            target='member',
            target_index=i,
            duration=duration,
            origin=origin('burst'),
            buff=buff,
        )
        for i in range(len(request.party))
    ]


def perfidious_wind_effect(request: ActionRequest, burst_level: int | None = None) -> AppliedEffect | None:
    _, member = owner(request)
    if member is None:
        return None
    if burst_level is None:
        state = state_of(request)
        burst_level = state.burst_level if state is not None else DEFINITION.action_level(request, 'combat3')
    shred = DEFINITION.named_parameter('anemo_res_shred', burst_level)
    duration = DEFINITION.named_parameter('perfidious_wind_duration', burst_level)
    return AppliedEffect(
        effect_id=PERFIDIOUS_WIND_EFFECT_ID,
        source_id=ID,
        target='enemy',
        duration=duration,
        origin=origin('burst'),
        buff=_buff(
            'burst',
            name=PERFIDIOUS_WIND_TERM,
            elemental_resistance_shred={Element.ANEMO: shred * 100},
        ),
    )


def cast_skill(request: ActionRequest) -> ActionEffects:
    """施放非想风天：造成风伤，并获得疾风示现（1 命 2 次）。按帧模式下在第 12 帧由适配器激活。"""
    _, member = owner(request)
    level = DEFINITION.action_level(request, 'combat2')
    state = request.character_states.setdefault(ID, FaruzanState())
    state.skill_level = level
    damages = [skill_damage(level=level, level_mode='final')]
    if state.battle_managed:
        return ActionEffects(damages=damages)

    cons = cons_of(member) if member is not None else 0
    charges = 2 if cons >= 1 else 1
    state.manifest_gale_charges = charges
    record_rule('skill', True, f'施放{SKILL_NAME}，获得 {charges} 次{MANIFEST_GALE_TERM}',
                charges=charges, duration=MANIFEST_GALE_DURATION_SECONDS)
    return ActionEffects(
        damages=damages,
        state_events=[
            StateEvent(
                key=MANIFEST_GALE_STATE_KEY,
                source_id=ID,
                operation='refresh',
                duration=MANIFEST_GALE_DURATION_SECONDS,
            )
        ],
    )


def cast_charged(request: ActionRequest) -> ActionEffects:
    """瞄准射击：hold=0 物理瞄准；hold=1 满蓄力风箭，处于疾风示现时消耗次数并触发风压坍陷。

    本地描述规定「蓄力完毕的瞄准射击」才消耗疾风示现，因此 hold=0 不消耗次数（gcsim 未蓄满也会消耗）。
    """
    hold, _ = parse_aim_params(request.action.params)
    level = DEFINITION.action_level(request, 'combat1')
    if hold == 0:
        return ActionEffects(damages=[aimed_shot(level=level, level_mode='final')])

    damages = [charged_attack(level=level, level_mode='final')]
    state = state_of(request)
    inputs = inputs_of(request)
    followups = []
    state_events = []
    if (
        state is not None
        and not state.battle_managed
        and state.manifest_gale_charges > 0
        and (inputs is None or inputs.consume_manifest_gale)
    ):
        state.manifest_gale_charges -= 1
        if state.manifest_gale_charges == 0:
            state_events.append(StateEvent(key=MANIFEST_GALE_STATE_KEY, source_id=ID, operation='clear'))
        followups.append(
            FollowupAction(
                source_id=ID,
                reason=PRESSURIZED_COLLAPSE_TERM,
                phase='after_hit',
                skill=pressurized_collapse(level=state.skill_level, level_mode='final'),
            )
        )
        record_rule('skill', True, f'满蓄力命中消耗{MANIFEST_GALE_TERM}，触发{PRESSURIZED_COLLAPSE_TERM}',
                    remaining=state.manifest_gale_charges)
    return ActionEffects(damages=damages, state_events=state_events, followups=followups)


def cast_pressurized_collapse(request: ActionRequest) -> ActionEffects:
    """风压坍陷风涡结算（元素战技伤害）。按帧模式下由适配器 resolved 施加 A1 减抗、产球与 4 命回能。"""
    _, member = owner(request)
    skill_level = DEFINITION.action_level(request, 'combat2')
    burst_level = DEFINITION.action_level(request, 'combat3')
    damage = pressurized_collapse(level=skill_level, level_mode='final')
    state = state_of(request)
    if state is not None and state.battle_managed:
        return ActionEffects(damages=[damage])

    applied = []
    energy_events = []
    if member is not None and member.character.ascension >= 1:
        eff = perfidious_wind_effect(request, burst_level)
        if eff is not None:
            applied.append(eff)
        record_rule('a1', True, f'{PRESSURIZED_COLLAPSE_TERM}命中，施加{PERFIDIOUS_WIND_TERM}')
    if member is not None and cons_of(member) >= 4:
        energy_events.append(
            EnergyEvent(
                kind='direct_energy',
                source_id=ID,
                target_id=ID,
                amount=C4_ENERGY_SINGLE,
                reason=f'{SOURCE}.c4',
            )
        )
        record_rule('c4', True, f'{C4_NAME}：风涡命中恢复 {C4_ENERGY_SINGLE} 点能量', energy=C4_ENERGY_SINGLE)
    return ActionEffects(damages=[damage], applied_effects=applied, energy_events=energy_events)


def cast_burst(request: ActionRequest) -> ActionEffects:
    """施放抟风秘道。按帧模式下第 43 帧起周期刷新祈风之赐，第 54 帧命中后施加诡风之祸。"""
    burst_level = DEFINITION.action_level(request, 'combat3')
    state = request.character_states.setdefault(ID, FaruzanState())
    state.burst_level = burst_level
    damages = [burst_damage(level=burst_level, level_mode='final')]
    if state.battle_managed:
        return ActionEffects(damages=damages)

    applied = list(prayerful_wind_effects(request, burst_level))
    shred_eff = perfidious_wind_effect(request, burst_level)
    if shred_eff is not None:
        applied.append(shred_eff)
    record_rule('burst', True, f'施放{BURST_NAME}，施加{PRAYERFUL_WIND_TERM}与{PERFIDIOUS_WIND_TERM}')
    return ActionEffects(damages=damages, applied_effects=applied)


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """突破四「烈风护持」与 6 命风伤暴伤 +40%（均在命中时读取）。"""
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None:
        return
    if resolution.skill.element != Element.ANEMO:
        return
    attacker = request.party[request.caster_index]
    if not has_prayerful_wind(request, attacker):
        return

    if (
        member.character.ascension >= 4
        and state.a4_ready
        and resolution.skill.damage_type in A4_DAMAGE_TYPES
        and resolution.skill.reaction_damage is None
    ):
        addition = A4_BASE_ATK_RATIO * base_attack(member)
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(
            BuffUsage(
                name=HURRICANE_GUARD_TERM,
                origin=origin('a4'),
                recipient_id=attacker.character.id,
                values={'additive_base_damage': addition},
                category='modifier',
            )
        )
        state.a4_ready = False
        state_event(effects, 'a4_icd', 'refresh', A4_ICD_SECONDS)
        record_rule('a4', True, f'{A4_NAME}：附加 {addition:.1f} 基础伤害',
                    target=attacker.character.id, addition=addition)

    if cons_of(member) >= 6:
        resolution.buffs.append(
            _buff('c6_crit', name=f'{C6_NAME}·风伤暴伤', elemental_crit_damage={Element.ANEMO: C6_ANEMO_CRIT_DAMAGE})
        )
        record_rule('c6_crit', True, f'{C6_NAME}：风元素伤害暴伤 +{C6_ANEMO_CRIT_DAMAGE:.0f}%',
                    target=attacker.character.id)


def prepare_reaction_damage(request: ActionRequest, damage, effects: ActionEffects) -> None:
    """6 命：星扩散（风元素）同样享受祈风之赐的 +40% 风元素暴伤（对应 gcsim OnSpecialReactionAttack）。"""
    _, member = owner(request)
    if member is None or cons_of(member) < 6:
        return
    if damage.reaction != Reaction.STELLAR_SWIRL or damage.element != Element.ANEMO:
        return
    party_by_id = {m.character.id: m for m in request.party}
    for contribution in damage.contributors:
        contributor = party_by_id.get(contribution.source_id)
        if contributor is None or not has_prayerful_wind(request, contributor):
            continue
        contribution.modifiers.append(
            ReactionModifier(
                name=f'{C6_NAME}·风伤暴伤',
                origin=origin('c6_crit'),
                reactions={Reaction.STELLAR_SWIRL},
                crit_damage=C6_ANEMO_CRIT_DAMAGE,
            )
        )
        record_rule('c6_crit', True, f'{C6_NAME}：星扩散风伤暴伤 +{C6_ANEMO_CRIT_DAMAGE:.0f}%',
                    target=contribution.source_id)


def _try_trigger_c6_collapse(request: ActionRequest, source_id: int, damage_amount: float,
                              effects: ActionEffects, *, phase: str) -> None:
    if damage_amount <= 0:
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or cons_of(member) < 6 or not state.c6_ready:
        return
    active = request.party[request.active_index]
    if source_id != active.character.id:
        return
    if not has_prayerful_wind(request, active):
        return
    state.c6_ready = False
    state_event(effects, 'c6_icd', 'refresh', C6_ICD_SECONDS)
    effects.followups.append(
        FollowupAction(
            source_id=ID,
            reason=f'{C6_NAME}·{PRESSURIZED_COLLAPSE_TERM}',
            phase='after_hit',
            skill=pressurized_collapse(level=state.skill_level, level_mode='final'),
        )
    )
    record_rule('c6_collapse', True, f'{C6_NAME}：触发{PRESSURIZED_COLLAPSE_TERM}', target=source_id)


def on_party_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """6 命：当前场上、处于祈风之赐的角色造成非 0 伤害时触发风压坍陷（3 秒全队共享冷却）。"""
    result = event.result
    dmg = getattr(result, 'amount', None)
    if dmg is None:
        dmg = result.critical if event.critical else result.non_critical
    _try_trigger_c6_collapse(request, event.source_id, dmg, effects, phase='on_party_damage')


def on_reaction_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """6 命：场上角色触发的剧变反应非 0 伤害同样触发风压坍陷（gcsim OnEnemyDamage 包含反应伤害）。"""
    if event.result.breakdown.origin == 'direct':
        return
    dmg = event.result.amount if event.result.amount > 0 else event.result.expected
    _try_trigger_c6_collapse(request, event.source_id, dmg, effects, phase='on_reaction_damage')


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """显式单段风压坍陷命中后（非按帧战斗）：施加 A1 诡风之祸与 C4 回能。"""
    state = state_of(request)
    if state is not None and state.battle_managed:
        return
    skill = resolution.skill
    if not context.hit or skill.source is None or skill.source.character_id != ID:
        return
    if skill.source.key != 'pressurized_collapse':
        return
    if getattr(request.action, 'key', None) == 'pressurized_collapse':
        return
    _, member = owner(request)
    if member is None:
        return
    burst_level = state.burst_level if state is not None else DEFINITION.action_level(request, 'combat3')
    if member.character.ascension >= 1:
        eff = perfidious_wind_effect(request, burst_level)
        if eff is not None:
            effects.applied_effects.append(eff)
        record_rule('a1', True, f'{PRESSURIZED_COLLAPSE_TERM}命中，施加{PERFIDIOUS_WIND_TERM}')
    if cons_of(member) >= 4:
        effects.energy_events.append(
            EnergyEvent(
                kind='direct_energy',
                source_id=ID,
                target_id=ID,
                amount=C4_ENERGY_SINGLE,
                reason=f'{SOURCE}.c4',
            )
        )
        record_rule('c4', True, f'{C4_NAME}：风涡命中恢复 {C4_ENERGY_SINGLE} 点能量', energy=C4_ENERGY_SINGLE)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key == 'aimed_shot':
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[aimed_shot(level=level, level_mode='final')])
    if key == 'charged_attack':
        return cast_charged(request)
    if key == 'skill':
        return cast_skill(request)
    if key == 'pressurized_collapse':
        return cast_pressurized_collapse(request)
    if key == 'burst':
        return cast_burst(request)
    raise ValueError(f'Unsupported faruzan action: {key}')
