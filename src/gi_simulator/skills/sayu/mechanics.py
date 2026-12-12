"""早柚：普攻、战技（点按/长按/元素转化）、爆发、不倒貉貉、天赋与命座规则。"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (burst, charged_attack, daruma, high_plunge, low_plunge,
                      normal_attack_1, normal_attack_2, normal_attack_3_hit_1,
                      normal_attack_3_hit_2, normal_attack_4, plunge_collision,
                      skill_kick_elemental, skill_kick_hold, skill_kick_press,
                      skill_windwheel, skill_windwheel_elemental)
from .definition import (A1_EM_RATIO, A1_FLAT_HEAL, A1_ICD_SECONDS, A1_NAME,
                         ABSORB_ELEMENTS, BURST_DURATION_SECONDS, BURST_NAME,
                         C2_MAX_STACKS, C2_NAME, C2_STACK_BONUS, C4_ENERGY,
                         C4_ICD_SECONDS, C4_NAME, C6_ATK_RATIO_PER_EM,
                         C6_HEAL_PER_EM, C6_MAX_ATK_RATIO, C6_MAX_HEAL,
                         C6_NAME, CHARACTER_ID, DARUMA_COUNT,
                         DARUMA_HP_THRESHOLD, DARUMA_NAME, DEFINITION,
                         SKILL_MAX_HOLD_FRAMES, SKILL_PARAMS,
                         SKILL_TICK_INTERVAL, SWIRL_REACTIONS)
from .models import SayuInputs, SayuState

ID = CHARACTER_ID
SOURCE = 'character:sayu'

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

KICK_NAMES = frozenset({
    '呜呼流·风隐急进 · 风风轮舞踢点按伤害',
    '呜呼流·风隐急进 · 风风轮舞踢长按伤害',
    '呜呼流·风隐急进 · 风风轮舞踢长按附带元素伤害',
})
WINDWHEEL_ANEMO_NAME = '呜呼流·风隐急进 · 风风轮伤害'
EXPIRY_KEYS = ('a1_icd', 'c4_icd', 'daruma')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'sayu.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, SayuState())


def parse_skill_params(params: dict[str, int]) -> tuple[int, bool]:
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Sayu skill does not accept parameters: {", ".join(sorted(unknown))}')
    raw_hold = params.get('hold', 0)
    if raw_hold < 0:
        raise ValueError('Sayu skill hold must be at least 0 frames')
    short_hold = bool(params.get('short_hold', 0))
    hold = min(raw_hold, SKILL_MAX_HOLD_FRAMES)
    return hold, short_hold


def absorb_element(state: SayuState, present: set[str] | frozenset[str]) -> str | None:
    if state.absorbed is not None:
        return state.absorbed
    for element in ABSORB_ELEMENTS:
        if element in present:
            state.absorbed = element
            record_rule('skill_absorb', True, f'风风轮发生元素转化：{element}', element=element)
            return element
    return None


def _elemental_damage(component_key: str, element_name: str, level: int):
    factory = skill_windwheel_elemental if component_key == 'skill_windwheel_elemental' else skill_kick_elemental
    return factory(level=level, level_mode='final').model_copy(update={'element': Element[element_name.upper()]})


def daruma_actions(request: ActionRequest) -> tuple[bool, bool]:
    """判定不倒貉貉本次行动是否攻击与是否治疗（单目标且玩家在范围内）。"""
    _, member = owner(request)
    if member is None:
        return False, False
    has_c1 = cons_of(member) >= 1
    if 0 <= request.active_index < len(request.party):
        active_id = request.party[request.active_index].character.id
        health = request.health_states.get(active_id)
        hp_ratio = 1.0 if health is None or health.maximum <= 0 else health.current / health.maximum
    else:
        hp_ratio = 1.0
    need_heal = hp_ratio <= DARUMA_HP_THRESHOLD or has_c1
    need_attack = (not need_heal) or has_c1
    return need_attack, need_heal


def a1_healing() -> HealingEffect:
    return HealingEffect(
        target='party',
        healing=Healing(
            name=A1_NAME,
            scaling_stat=ScalingStat.ELEMENTAL_MASTERY,
            multiplier=A1_EM_RATIO,
            flat=A1_FLAT_HEAL,
        ),
    )


def burst_init_healing(level: int) -> HealingEffect:
    return HealingEffect(
        target='party',
        healing=Healing(
            name=f'{BURST_NAME}·发动治疗',
            scaling_stat=ScalingStat.ATTACK,
            multiplier=DEFINITION.named_parameter('burst_heal_percent', level) * 100,
            flat=DEFINITION.named_parameter('burst_heal_flat', level),
        ),
    )


def daruma_tick(request: ActionRequest, effects: ActionEffects, state: SayuState, member) -> None:
    if not state.daruma_active:
        raise ValueError('Sayu daruma tick requires an active Muji-Muji Daruma')
    need_attack, need_heal = daruma_actions(request)
    if need_attack:
        effects.damages = [daruma(level=state.daruma_level, level_mode='final')]
    if need_heal:
        index, _ = owner(request)
        flat_bonus = 0.0
        if cons_of(member) >= 6 and index is not None:
            # 爆发开启时已通过 PeriodicEffect(snapshot=True) 冻结面板，此处读取锁定后的精通。
            stats = resolve_member_stats(request, index)
            flat_bonus = min(stats['elemental_mastery'] * C6_HEAL_PER_EM, C6_MAX_HEAL)
        effects.healings = [HealingEffect(
            target='active',
            healing=Healing(
                name=DARUMA_NAME,
                scaling_stat=ScalingStat.ATTACK,
                multiplier=DEFINITION.named_parameter('daruma_heal_percent', state.daruma_level) * 100,
                flat=DEFINITION.named_parameter('daruma_heal_flat', state.daruma_level) + flat_bonus,
            ),
        )]
    record_rule('daruma', True, '不倒貉貉行动', attack=need_attack, heal=need_heal)


def expire_sayu(request: ActionRequest, key: str) -> ActionRequest:
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request: ActionRequest, key: str) -> None:
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Sayu effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'a1_icd':
        state.a1_ready = True
    elif key == 'c4_icd':
        state.c4_ready = True
    elif key == 'daruma':
        state.daruma_active = False
        record_rule('expire', True, '不倒貉貉持续时间结束')


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    cons = cons_of(member)
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]]
        return effects

    if key == 'skill':
        hold, short_hold = parse_skill_params(request.action.params)
        level = DEFINITION.action_level(request, 'combat2')
        state.absorbed = None
        state.c2_stacks = 0
        inputs = request.character_inputs.get(ID)
        explicit_absorb = inputs.absorbed if isinstance(inputs, SayuInputs) else None

        if short_hold:
            state.skill_active = True
            effects.damages = [
                skill_windwheel(level=level, level_mode='final'),
                skill_kick_hold(level=level, level_mode='final'),
            ]
            if explicit_absorb is not None:
                state.absorbed = explicit_absorb
                effects.damages.append(_elemental_damage('skill_kick_elemental', explicit_absorb, level))
        elif hold > 0:
            state.skill_active = True
            n_dots = hold // SKILL_TICK_INTERVAL + 1
            effects.damages = [skill_windwheel(level=level, level_mode='final') for _ in range(n_dots)]
            effects.damages.append(skill_kick_hold(level=level, level_mode='final'))
            if explicit_absorb is not None:
                state.absorbed = explicit_absorb
                effects.damages.extend(
                    _elemental_damage('skill_windwheel_elemental', explicit_absorb, level) for _ in range(n_dots)
                )
                effects.damages.append(_elemental_damage('skill_kick_elemental', explicit_absorb, level))
        else:
            state.skill_active = False
            if cons >= 2:
                state.c2_stacks = 1
            effects.damages = [
                skill_windwheel(level=level, level_mode='final'),
                skill_kick_press(level=level, level_mode='final'),
            ]
        return effects

    if key in ('skill_windwheel_elemental', 'skill_kick_elemental'):
        if state.absorbed is None:
            raise ValueError(f'Sayu {key} requires an absorbed element')
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [_elemental_damage(key, state.absorbed, level)]
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [burst(level=level, level_mode='final')]
        if not state.battle_managed:
            effects.healings = [burst_init_healing(level)]
        state.daruma_active = True
        state.daruma_level = level
        effects.periodic_effects = [PeriodicEffect(
            effect_id='sayu.daruma',
            source_id=ID,
            name=DARUMA_NAME,
            target='party',
            duration=BURST_DURATION_SECONDS,
            interval=None,
            snapshot=True,
            action=DEFINITION.action('daruma', level, 'final'),
        )]
        record_rule('burst', True, f'施放{BURST_NAME}并召唤{DARUMA_NAME}')
        return effects

    if key == 'daruma':
        daruma_tick(request, effects, state, member)
        return effects

    raise ValueError(f'Unsupported sayu action: {key}')


def before_own_hit(request, resolution, context, effects):
    skill = resolution.skill
    source = skill.source
    if source is None or source.character_id != ID:
        return
    index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return
    cons = cons_of(member)

    if cons >= 2 and skill.name in KICK_NAMES and state.c2_stacks > 0:
        bonus = min(state.c2_stacks * C2_STACK_BONUS, C2_STACK_BONUS * C2_MAX_STACKS)
        resolution.buffs.append(buff('c2', name=C2_NAME, damage_bonus=bonus))
        record_rule('c2', True, '风风轮舞踢伤害提高', stacks=state.c2_stacks, bonus=bonus)

    if cons >= 6 and source.key == 'daruma' and index is not None:
        stats = resolve_member_stats(request, index)
        addition = stats['attack'] * min(stats['elemental_mastery'] * C6_ATK_RATIO_PER_EM, C6_MAX_ATK_RATIO)
        if addition > 0:
            resolution.additive_base_damage += addition
            resolution.modifier_usages.append(BuffUsage(
                name=C6_NAME, origin=origin('c6'), recipient_id=ID,
                values={'additive_base_damage': addition}, category='modifier',
            ))
            record_rule('c6', True, '不倒貉貉攻击附加伤害', addition=addition)


def on_event(request, event, effects):
    """突破一与四命：早柚在场上触发扩散或星扩散反应时回复全队生命值并恢复自身能量（各 2 秒冷却）。"""
    if not isinstance(event, ReactionEvent) or event.source_id != ID or event.reaction not in SWIRL_REACTIONS:
        return
    index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or state.battle_managed or request.active_index != index:
        return
    if member.character.ascension >= 1 and state.a1_ready:
        state.a1_ready = False
        state_event(effects, 'a1_icd', 'refresh', A1_ICD_SECONDS)
        effects.healings.append(a1_healing())
        record_rule('a1', True, '触发扩散反应，为全队恢复生命值')
    if cons_of(member) >= 4 and state.c4_ready:
        state.c4_ready = False
        state_event(effects, 'c4_icd', 'refresh', C4_ICD_SECONDS)
        effects.energy_events.append(EnergyEvent(
            kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY, reason=C4_NAME,
        ))
        record_rule('c4', True, '触发扩散反应，恢复元素能量', energy=C4_ENERGY)
