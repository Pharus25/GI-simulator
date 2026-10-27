"""Explicit Skirk state transitions and per-hit modifiers; no scheduling or random rolls."""
from enka.enums.gi import Element
from gi_simulator.models.actions import ActionEffects, FollowupAction, SkillAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.combat_state import SkirkState, StateEvent
from gi_simulator.models.constellations import constellation_level
from gi_simulator.data.upstream import read_json
from . import skirk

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
    if (state.c2_active and cons < 2) or (state.c6_stacks and cons < 6):
        raise ValueError('Skirk state requires its source constellation')
    if source.character.ascension < 1 and (state.void_rifts or state.c6_stacks or state.wither_rifts):
        raise ValueError('Void Rift state requires ascension 1')
    if source.character.ascension < 4 and state.crossing_sources:
        raise ValueError('Death crossing requires ascension 4')
    if state.stance == 'flash' and request.party[request.active_index].character.id != ID:
        raise ValueError('End Skirk flash stance explicitly before switching off field')


def parameter(combat, param, level):
    return read_json('stats/talents.json')['skirk'][combat][param][level - 1]


def create_rift(request, effects):
    source = member(request)
    if source is None or source.character.ascension < 1:
        raise ValueError('Void Rift creation requires Skirk ascension 1')
    if not request.rift_created:
        raise ValueError('Confirm qualifying reaction and 2.5s gate with rift_created=True')
    state = request.character_states[ID]
    state.void_rifts = min(3, state.void_rifts + 1)
    event(effects, 'void_rifts', 'refresh', amount=1)


def enqueue(effects, key, count, reason, *, c2_override=None, phase='after_hit'):
    for _ in range(count):
        effects.followups.append(FollowupAction(
            source_id=ID, skill=skirk._damage(key, level_mode='final'), reason=reason,
            phase='before_new_effects' if c2_override is not None else phase,
            c2_active_override=c2_override,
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
    if cons >= 1:
        phase = 'after_hit' if isinstance(request.action, SkillAction) and 'charged_attack' in request.action.key else 'after_cast'
        enqueue(effects, 'c1_blade', count, '吸收虚境裂隙', c2_override=c2_override, phase=phase)
    if cons >= 6:
        state.c6_stacks = min(3, state.c6_stacks + count)
        event(effects, 'c6_stacks', 'refresh', duration=15, amount=count)
    return count


def build_effects(request):
    source = member(request)
    if source is None or request.party[request.caster_index].character.id != ID:
        raise ValueError('Skirk actions require Skirk as caster')
    action = request.action
    state = request.character_states[ID]
    key = action.key
    cons = constellation_level(source.character, source.constellation)
    from . import team_skill_bonus
    combat = skirk.action_combat(key)
    bonus = team_skill_bonus(request) if combat == 'combat2' and action.level_mode == 'base' else 0
    level = skirk.talent_level(combat, min(15, action.level + bonus), cons, action.level_mode)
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
        state.subtlety = min(100, state.subtlety + 45 + (10 if cons >= 2 else 0))
        state.stance = 'flash' if key == 'skill' else 'hold'
        event(effects, 'subtlety', 'activate', amount=45 + (10 if cons >= 2 else 0))
        if key == 'skill':
            event(effects, 'stance', 'activate', duration=parameter('combat2', 'param13', level))
        else:
            absorb(request, effects)
        return effects
    if key == 'receive_hit':
        if state.stance != 'flash' or request.incoming_damage is None:
            raise ValueError('receive_hit requires flash stance and incoming_damage')
        if cons >= 6 and state.c6_stacks and request.incoming_damage > 0:
            state.c6_stacks -= 1
            event(effects, 'c6_stacks', 'consume', amount=1)
            effects.incoming_damage_multiplier = .2
            enqueue(effects, 'c6_counter', 3, '七相一闪受击')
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
        if cons >= 2:
            state.c2_active = True
            event(effects, 'c2_active', 'refresh', duration=12.5)
        return effects
    if key == 'burst_ruin':
        if state.stance == 'flash' or state.subtlety < 50:
            raise ValueError('Havoc Ruin requires non-flash stance and at least 50 subtlety')
        effects.resource_multiplier = min(state.subtlety - 50, 22 if cons >= 2 else 12) * parameter('combat3', 'param3', level)
        effects.damages = [skirk.burst_slash(level=level, level_mode='final') for _ in range(5)]
        effects.damages.append(skirk.burst_final(level=level, level_mode='final'))
        event(effects, 'subtlety', 'consume', amount=state.subtlety)
        state.subtlety = 0
        if cons >= 6:
            enqueue(effects, 'c6_burst', state.c6_stacks, '施放极恶技·灭', phase='after_cast')
            event(effects, 'c6_stacks', 'consume', amount=state.c6_stacks)
            state.c6_stacks = 0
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


def before_hit(request, skill, context, effects):
    """Return attack-specific bonuses. Trigger gates never consume on a missed hit."""
    if request.party[request.caster_index].character.id != ID:
        return [], 1.0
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
        if cons >= 4 and count:
            buffs.append(Buff(name='流断·死河渡断', attack_percent=(0, 10, 20, 40)[count]))
    c2_active = state.c2_active
    if request.followup and request.followup.c2_active_override is not None:
        c2_active = request.followup.c2_active_override
    if c2_active:
        buffs.append(Buff(name='坠渊·攻击力', attack_percent=70))
    if state.stance == 'flash' and state.wither_remaining and skill.damage_type == 'normal':
        if context.wither_ready is None:
            raise ValueError('Supply HitContext.wither_ready to confirm the 0.1s gate for each normal hit')
        if context.wither_ready:
            value = parameter('combat3', f'param{4 + state.wither_rifts}', state.wither_level)
            buffs.append(Buff(name='凋尽', damage_bonus=value * 100, damage_types=['normal']))
            state.wither_remaining -= 1
            event(effects, 'wither_remaining', 'consume', amount=1)
    return buffs, multiplier


def after_hit(request, skill, context, effects):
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
    if key in ('flash_normal_attack_3', 'flash_normal_attack_3_hit_1', 'flash_normal_attack_3_hit_2', 'flash_normal_attack_5') and state.c6_stacks:
        if context.c6_ready is None:
            raise ValueError('Supply HitContext.c6_ready to confirm coordinated attack trigger eligibility')
        if context.c6_ready:
            state.c6_stacks -= 1
            event(effects, 'c6_stacks', 'consume', amount=1)
            enqueue(effects, 'c6_normal', 3, key)
