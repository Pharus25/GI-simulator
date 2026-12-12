"""伊法：动作效果、夜魂加持、全队治疗、反应增益、突破与命座规则。"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction, ScalingStat
from gi_simulator.models.events import CombatStatus, NightsoulBurstEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.skills.nightsoul import consumed
from .actions import (burst_skill, c6_tonic_shot, charged_attack, high_plunge, low_plunge, normal_attack_1,
                      normal_attack_2, normal_attack_3, plunge_collision, sedation_mark, tonic_shot)
from .definition import (A1_CAP, A1_LUNAR_STELLAR_PER_POINT, A1_NAME, A1_SWIRL_EC_PER_POINT, A4_DURATION, A4_EM,
                         A4_NAME, C2_CAP_BONUS, C2_EXTRA_MULTIPLIER, C2_THRESHOLD, C4_DURATION, C4_EM, C4_NAME,
                         CHARACTER_ID, DASH_NIGHTSOUL, DEFINITION, EXIT_EPSILON, NIGHTSOUL_MAX, RESCUE_TERM,
                         SKILL_NAME)
from .models import IfaInputs, IfaState

ID = CHARACTER_ID
SOURCE = 'character:ifa'

BASIC_ATTACKS = {
    'normal_attack_1': normal_attack_1,
    'normal_attack_2': normal_attack_2,
    'normal_attack_3': normal_attack_3,
    'charged_attack': charged_attack,
    'plunge_collision': plunge_collision,
    'low_plunge': low_plunge,
    'high_plunge': high_plunge,
}
EXPIRY_KEYS = ('a4_em', 'c4_em')
PRIMARY_REACTIONS = {Reaction.SWIRL, Reaction.ELECTRO_CHARGED}
VARIANT_REACTIONS = {Reaction.LUNAR_CHARGED, Reaction.STELLAR_SWIRL}
A1_REACTIONS = PRIMARY_REACTIONS | VARIANT_REACTIONS


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def state_of(request) -> IfaState | None:
    return request.character_states.get(ID)


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def origin(key: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{key}')


def record_rule(key: str, triggered: bool, summary: str, **details) -> None:
    emit_trace('character_mechanism', source=SOURCE, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if triggered else 'skipped', message=summary, **details)


def state_event(effects: ActionEffects, key: str, duration: float | None = None,
                operation: str = 'refresh') -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f'ifa.{key}', operation=operation, duration=duration))


def expire_in_place(request, name: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if name == 'a4_em':
        state.a4_em = False
    elif name == 'c4_em':
        state.c4_em = False


def initialize_state(request) -> None:
    request.character_states.setdefault(ID, IfaState())


def statuses(request) -> list[CombatStatus]:
    state = state_of(request)
    if state is not None and state.blessing:
        return [CombatStatus(key='nightsoul_blessing', target_id=ID, source_id=ID)]
    return []


def tonic_shot_healing(request) -> HealingEffect:
    state = state_of(request)
    skill_level = state.skill_level if state is not None else DEFINITION.action_level(request, 'combat2')
    em_ratio = DEFINITION.named_parameter('tonic_shot_heal_em', skill_level)
    flat = DEFINITION.named_parameter('tonic_shot_heal_flat', skill_level)
    return HealingEffect(
        healing=Healing(
            name=f'{SKILL_NAME} · 秘药弹治疗',
            scaling_stat=ScalingStat.ELEMENTAL_MASTERY,
            multiplier=em_ratio * 100,
            flat=flat,
        ),
        target='party',
    )


def enter_blessing(state: IfaState, skill_level: int) -> None:
    state.blessing = True
    state.nightsoul = NIGHTSOUL_MAX
    state.skill_level = skill_level
    state.skill_particles_done = False
    record_rule('skill_blessing', True, '进入夜魂加持', nightsoul=NIGHTSOUL_MAX)


def exit_blessing(request) -> bool:
    state = state_of(request)
    if state is None or not state.blessing:
        return False
    state.blessing = False
    state.nightsoul = 0.0
    record_rule('skill_blessing', True, '夜魂加持结束')
    return True


def consume_nightsoul(request, effects: ActionEffects, amount: float) -> float:
    state = state_of(request)
    if state is None or not state.blessing or amount <= 0:
        return 0.0
    before = state.nightsoul
    state.nightsoul = max(0.0, before - amount)
    used = before - state.nightsoul
    consumed(effects, ID, used)
    if state.nightsoul < EXIT_EPSILON:
        exit_blessing(request)
    return used


def team_nightsoul_total(request) -> float:
    """汇总全队所有角色当前夜魂值（读取各自状态对象的 nightsoul 字段）。"""
    total = 0.0
    for st in request.character_states.values():
        val = getattr(st, 'nightsoul', 0.0)
        if isinstance(val, (int, float)) and val > 0:
            total += float(val)
    return total


def rescue_essentials_points(request, member, state: IfaState) -> float:
    if member.character.ascension < 1 or not state.blessing:
        return 0.0
    total = team_nightsoul_total(request)
    points = total
    cons = cons_of(member)
    if cons >= 2:
        points += max(total - C2_THRESHOLD, 0.0) * C2_EXTRA_MULTIPLIER
    cap = A1_CAP + (C2_CAP_BONUS if cons >= 2 else 0.0)
    return min(points, cap)


def buffs(request, target_index: int) -> list[Buff]:
    if request.party[target_index].character.id != ID:
        return []
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return []
    result: list[Buff] = []
    if state.a4_em and member.character.ascension >= 4:
        result.append(register_buff_source(Buff(name=A4_NAME, elemental_mastery=A4_EM), SOURCE,
                                           f'{SOURCE}.a4', owner_id=ID))
    if state.c4_em and cons_of(member) >= 4:
        result.append(register_buff_source(Buff(name=C4_NAME, elemental_mastery=C4_EM), SOURCE,
                                           f'{SOURCE}.c4', owner_id=ID))
    return result


def prepare_reaction_damage(request, damage, effects) -> None:
    """突破一「场中医者视野」与二命：命中时按全队当前夜魂值之和提高扩散、感电、月感电与星扩散伤害。"""
    if damage.reaction not in A1_REACTIONS:
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return
    points = rescue_essentials_points(request, member, state)
    if points <= 0:
        return
    per_point = A1_SWIRL_EC_PER_POINT if damage.reaction in PRIMARY_REACTIONS else A1_LUNAR_STELLAR_PER_POINT
    bonus = per_point * points
    modifier = ReactionModifier(
        name=f'{A1_NAME}·{RESCUE_TERM}',
        origin=origin('a1'),
        reactions={damage.reaction},
        damage_bonus=bonus,
    )
    record_rule('a1', True, f'{A1_NAME}：提升反应伤害', reaction=damage.reaction.value,
                points=points, bonus=bonus)
    for contribution in damage.contributors:
        contribution.modifiers.append(modifier.model_copy(deep=True))


def on_event(request, event, effects) -> None:
    """突破四「互助救援协议」：队伍触发夜魂迸发时伊法元素精通 +80，持续 10 秒。"""
    if not isinstance(event, NightsoulBurstEvent):
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or member.character.ascension < 4:
        return
    state.a4_em = True
    state_event(effects, 'a4_em', A4_DURATION)
    record_rule('a4', True, f'{A4_NAME}：夜魂迸发提升元素精通', elemental_mastery=A4_EM)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    _, member = owner(request)
    state = state_of(request)
    if state is None:
        state = IfaState()
        request.character_states[ID] = state
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [BASIC_ATTACKS[key](level=level, level_mode='final')]
        return effects

    if key == 'skill':
        if state.blessing:
            raise ValueError('Ifa is already in Nightsoul\'s Blessing: use skill_exit or skill_low_plunge')
        skill_level = DEFINITION.action_level(request, 'combat2')
        enter_blessing(state, skill_level)
        return effects

    if key == 'skill_exit':
        exit_blessing(request)
        return effects

    if key == 'skill_low_plunge':
        if not state.blessing:
            raise ValueError('skill_low_plunge requires Nightsoul\'s Blessing')
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage('blessing_low_plunge', level, 'final')]
        return effects

    if key == 'skill_plunge_collision':
        if not state.blessing:
            raise ValueError('skill_plunge_collision requires Nightsoul\'s Blessing')
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage('blessing_plunge_collision', level, 'final')]
        return effects

    if key in ('tonic_normal_tap', 'tonic_normal_hold'):
        if not state.blessing:
            raise ValueError(f'{key} requires Nightsoul\'s Blessing')
        effects.damages = [tonic_shot(level=state.skill_level, level_mode='final')]
        return effects

    if key == 'c6_tonic_shot':
        if member is None or cons_of(member) < 6:
            raise ValueError('c6_tonic_shot requires C6')
        effects.damages = [c6_tonic_shot(level=1, level_mode='final')]
        return effects

    if key == 'blessing_dash':
        consume_nightsoul(request, effects, DASH_NIGHTSOUL)
        return effects

    if key in ('burst', 'burst_blessing'):
        burst_level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [burst_skill(level=burst_level, level_mode='final')]
        if member is not None and cons_of(member) >= 4:
            state.c4_em = True
            state_event(effects, 'c4_em', C4_DURATION)
            record_rule('c4', True, f'{C4_NAME}：施放爆发提升元素精通', elemental_mastery=C4_EM)
        return effects

    if key == 'sedation_mark':
        action_input = request.character_inputs.get(ID)
        elem = action_input.sedation_element if isinstance(action_input, IfaInputs) else None
        if elem is None:
            raise ValueError('sedation_mark requires IfaInputs(sedation_element=...)')
        burst_level = DEFINITION.action_level(request, 'combat3')
        skill = sedation_mark(level=burst_level, level_mode='final').model_copy(update={'element': elem})
        effects.damages = [skill]
        return effects

    raise ValueError(f'Unsupported ifa action: {key}')
