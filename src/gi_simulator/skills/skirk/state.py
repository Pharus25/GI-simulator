from .models import SkirkInputs
from gi_simulator.extensions.registry import character_input
"""Explicit Skirk state transitions and per-hit modifiers; no scheduling or random rolls."""
from enka.enums.gi import Element
from gi_simulator.models.actions import ActionEffects, FollowupAction, SkillAction
from gi_simulator.models.buffs import Buff
from gi_simulator.skills.skirk.models import SkirkState
from gi_simulator.models.events import StateEvent
from gi_simulator.models.constellations import constellation_level
from gi_simulator.data.upstream import read_json
from . import actions as skirk, constellations

ID = skirk.CHARACTER_ID


def member(request):
    return next((m for m in request.party if m.character.id == ID), None)


def event(effects, key, operation, *, duration=None, amount=None, target_id=None):
    effects.state_events.append(StateEvent(source_id=ID, key=key, operation=operation,
                                          duration=duration, amount=amount, target_id=target_id))


def initialize(request):
    source = member(request)
    if source is None:
        return
    state = request.character_states.setdefault(ID, SkirkState())
    cons = constellation_level(source.character, source.constellation)
    constellations.validate_state(state, cons)
    if source.character.ascension < 1 and (state.void_rifts or state.c6_stacks or state.wither_rifts):
        raise ValueError('Void Rift state requires ascension 1')
    if source.character.ascension < 4 and state.crossing_sources:
        raise ValueError('Death crossing requires ascension 4')
    if state.stance == 'flash' and request.party[request.active_index].character.id != ID:
        raise ValueError('End Skirk flash stance explicitly before switching off field')


def parameter(combat, param, level):
    return skirk.DEFINITION.parameter(combat, param, level)


def create_rift(request, effects):
    source = member(request)
    if source is None or source.character.ascension < 1:
        raise ValueError('Void Rift creation requires Skirk ascension 1')
    if not character_input(request, ID).rift_created:
        raise ValueError('Confirm qualifying reaction and 2.5s gate with rift_created=True')
    state = request.character_states[ID]
    state.void_rifts = min(3, state.void_rifts + 1)
    event(effects, 'void_rifts', 'refresh', amount=1)


def enqueue(effects, key, count, reason, *, c2_override=None, phase='after_hit'):
    for _ in range(count):
        effects.followups.append(FollowupAction(
            source_id=ID, skill=skirk._damage(key, level_mode='final'), reason=reason,
            phase='before_new_effects' if c2_override is not None else phase,
            character_inputs={ID: SkirkInputs(c2_active_override=c2_override)},
        ))


def absorb(request, effects, *, c2_override=None):
    source = member(request)
    state = request.character_states[ID]
    if source.character.ascension < 1:
        return 0
    count = state.void_rifts
    if not count:
        return 0
    state.void_rifts = 0
    state.subtlety = min(100, state.subtlety + 8 * count)
    event(effects, 'void_rifts', 'consume', amount=count)
    event(effects, 'subtlety', 'activate', amount=8 * count)
    cons = constellation_level(source.character, source.constellation)
    constellations.c1_on_absorb(request, effects, cons, count, enqueue=enqueue, c2_override=c2_override)
    constellations.c6_on_absorb(state, effects, cons, count, event=event)
    return count


def build_effects(request):
    source = member(request)
    if source is None or request.party[request.caster_index].character.id != ID:
        raise ValueError('Skirk actions require Skirk as caster')
    action = request.action
    state = request.character_states[ID]
    key = action.key
    cons = constellation_level(source.character, source.constellation)
    combat = skirk.action_combat(key)
    level = skirk.DEFINITION.action_level(request, combat)
    effects = ActionEffects()
    if key == 'record_rift':
        create_rift(request, effects)
        return effects
    if key == 'end_stance':
        if state.stance == 'flash':
            for field in ('subtlety', 'wither_remaining', 'c2_active'):
                if getattr(state, field):
                    event(effects, field, 'clear')
            state.subtlety = 0
            state.wither_remaining = 0
            state.wither_rifts = 0
            state.c2_active = False
        state.stance = 'normal'
        event(effects, 'stance', 'clear')
        return effects
    if key == 'absorb_rifts':
        if state.stance != 'hold':
            raise ValueError('Explicit Rift absorption requires hold stance; flash absorbs on charged hits/burst')
        absorb(request, effects)
        return effects
    if key in ('skill', 'skill_hold'):
        if state.stance != 'normal':
            raise ValueError('End current stance before recasting Skill')
        state.subtlety = min(100, state.subtlety + 45 + constellations.c2_skill_resource_bonus(cons))
        state.stance = 'flash' if key == 'skill' else 'hold'
        event(effects, 'subtlety', 'activate', amount=45 + constellations.c2_skill_resource_bonus(cons))
        if key == 'skill':
            event(effects, 'stance', 'activate', duration=parameter('combat2', 'param13', level))
        else:
            absorb(request, effects)
        return effects
    if key == 'receive_hit':
        if state.stance != 'flash' or request.incoming_damage is None:
            raise ValueError('receive_hit requires flash stance and incoming_damage')
        constellations.c6_on_incoming_hit(state, effects, cons, request.incoming_damage, event=event, enqueue=enqueue)
        return effects
    if key == 'burst':
        key = 'burst_extinction' if state.stance == 'flash' else 'burst_ruin'
    if key == 'burst_extinction':
        if state.stance != 'flash' or state.subtlety <= 0:
            raise ValueError('Havoc Extinction requires active flash stance')
        previous_c2 = state.c2_active
        count = absorb(request, effects, c2_override=previous_c2)
        state.wither_rifts = count
        state.wither_level = level
        state.wither_remaining = 10
        event(effects, 'wither_remaining', 'refresh', amount=10)
        constellations.c2_on_extinction(state, effects, cons, event=event)
        return effects
    if key == 'burst_ruin':
        if state.stance == 'flash' or state.subtlety < 50:
            raise ValueError('Havoc Ruin requires non-flash stance and at least 50 subtlety')
        effects.resource_multiplier = min(state.subtlety - 50, constellations.c2_burst_resource_cap(cons)) * skirk.DEFINITION.named_parameter('burst_param3', level)
        effects.damages = [skirk.burst_slash(level=level, level_mode='final') for _ in range(5)]
        effects.damages.append(skirk.burst_final(level=level, level_mode='final'))
        event(effects, 'subtlety', 'consume', amount=state.subtlety)
        state.subtlety = 0
        constellations.c6_on_burst(state, effects, cons, event=event, enqueue=enqueue)
        return effects
    flash = key.startswith('flash_')
    if flash and (state.stance != 'flash' or state.subtlety <= 0):
        raise ValueError('Enhanced attacks require active flash stance and subtlety')
    if not flash and state.stance != 'normal':
        raise ValueError('Use flash attack actions in flash stance, or end hold stance first')
    components = {
        'normal_attack_3': ['normal_attack_3_hit_1', 'normal_attack_3_hit_2'],
        'flash_normal_attack_3': ['flash_normal_attack_3_hit_1', 'flash_normal_attack_3_hit_2'],
        'flash_normal_attack_4': ['flash_normal_attack_4_hit_1', 'flash_normal_attack_4_hit_2'],
        'charged_attack': ['charged_attack_hit'] * 2,
        'flash_charged_attack': ['flash_charged_attack_hit'] * 3,
    }.get(key, [key])
    if any(component not in skirk._DAMAGE_COMPONENTS for component in components):
        raise ValueError(f'Unsupported Skirk action: {key}')
    effects.damages = [skirk._damage(component, level, 'final') for component in components]
    return effects


def before_hit(request, resolution, context, effects):
    skill = resolution.skill
    """Return attack-specific bonuses. Trigger gates never consume on a missed hit."""
    if request.party[request.caster_index].character.id != ID:
        return
    source = member(request)
    state = request.character_states[ID]
    cons = constellation_level(source.character, source.constellation)
    buffs = []
    count = len(state.crossing_sources)
    key = skill.source.key if skill.source and skill.source.character_key == 'skirk' else ''
    multiplier = 1.0
    if source.character.ascension >= 4:
        if key.startswith('flash_normal_') or key == 'c6_normal':
            multiplier = (1, 1.1, 1.2, 1.7)[count]
        elif key in ('burst_slash', 'burst_final', 'c6_burst'):
            multiplier = (1, 1.05, 1.15, 1.6)[count]
        buffs.extend(constellations.c4_attack_buffs(cons, count))
    buffs.extend(constellations.c2_attack_buffs(state, character_input(request, ID)))
    if state.stance == 'flash' and state.wither_remaining and skill.damage_type == 'normal':
        if character_input(context, ID, hit=True).wither_ready is None:
            raise ValueError('Supply HitContext.wither_ready to confirm the 0.1s gate for each normal hit')
        if character_input(context, ID, hit=True).wither_ready:
            value = skirk.DEFINITION.named_parameter(f'burst_param{4 + state.wither_rifts}', state.wither_level)
            buffs.append(Buff(name='凋尽', damage_bonus=value * 100, damage_types=['normal']))
            state.wither_remaining -= 1
            event(effects, 'wither_remaining', 'consume', amount=1)
    resolution.buffs.extend(buffs)
    resolution.talent_multiplier *= multiplier


def after_hit(request, resolution, context, effects, health_events):
    skill = resolution.skill
    source = member(request)
    if source is None:
        return
    state = request.character_states[ID]
    caster = request.party[request.caster_index].character
    if (caster.id != ID and source.character.ascension >= 4 and
            caster.element in (Element.HYDRO, Element.CRYO) and skill.element == caster.element):
        if caster.id not in state.crossing_sources:
            state.crossing_sources.append(caster.id)
        event(effects, 'crossing_sources', 'refresh', duration=20, target_id=caster.id)
    if caster.id != ID or not isinstance(request.action, SkillAction):
        return
    key = request.action.key
    if key in ('flash_charged_attack', 'flash_charged_attack_hit'):
        absorb(request, effects)
    constellations.c6_after_normal_hit(state, effects, key, context, event=event, enqueue=enqueue)


HOOK_ORDER = {'before_hit': 10, 'after_hit': 20}


def validate_action(request, contexts):
    state = request.character_states.get(ID)
    if (isinstance(request.action, SkillAction) and request.action.character_key == 'skirk'
            and request.action.key == 'flash_normal_attack_3' and state is not None
            and state.wither_remaining and state.c6_stacks
            and any(c.hit and character_input(c, ID, hit=True).c6_ready for c in contexts[:-1])):
        raise ValueError('Use single-hit actions to interleave C6 follow-ups and Wither consumption')


def after_damage_phase(request, effects):
    if character_input(request, ID).rift_created and not (isinstance(request.action, SkillAction) and request.action.key == 'record_rift'):
        create_rift(request, effects)


def validate_switch(request, active_index):
    state = request.character_states.get(ID)
    if state is not None and state.stance == 'flash' and request.party[active_index].character.id != ID:
        raise ValueError('End Skirk flash stance explicitly before switching off field')


def skill_level_bonuses(request):
    return [1] if {m.character.element.name for m in request.party} == {"CRYO", "HYDRO"} else []


def validate_request(request):
    state = request.character_states.get(ID)
    if state is None:
        return
    for source in state.crossing_sources:
        teammate = next((m for m in request.party if m.character.id == source), None)
        if teammate is None or teammate.character.element.name not in ('HYDRO', 'CRYO'):
            raise ValueError('Death crossing requires a Hydro/Cryo teammate source')
