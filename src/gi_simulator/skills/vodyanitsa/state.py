from .models import VodyanitsaReport
"""Vodyanitsa state transitions. Only engine-owned copies are mutated here."""
from enka.enums.gi import Element
from gi_simulator.models import Buff, AppliedEffect, SkillAction
from gi_simulator.models.actions import ActionEffects, HealingEffect, PeriodicEffect
from gi_simulator.models.healing import Healing
from gi_simulator.models.events import StateEvent
from gi_simulator.models.events import ReactionEvent, CombatStatus
from gi_simulator.models.enums import Reaction
from gi_simulator.models.constellations import constellation_level
from .models import (
    VodyanitsaState, StellarDamageEvent, StellarModifier, LEAD_CHARGES, CHORUS_CHARGES,
)
from . import actions as a

ID = a.CHARACTER_ID
HP_THRESHOLD = 40_000
HP_CAP = 65_000
ELEMENTAL_PER_HP = 0.14
STELLAR_PER_HP = 0.26
CHARGE_DURATION = 30
VORTEX_AFTERGLOW_DURATION = 5


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def initialize(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, VodyanitsaState())
    if not isinstance(state, VodyanitsaState):
        raise ValueError('Invalid Vodyanitsa state')
    cons = constellation_level(member.character, member.constellation)
    if (state.c2_active and cons < 2) or (state.c4_layers and cons < 4):
        raise ValueError('Vodyanitsa state requires its constellation')
    if (state.lead_remaining or state.chorus_remaining) and member.character.ascension < 4:
        raise ValueError('Lead/chorus requires ascension 4')


def stellar_mode(state):
    return state.vortex_present or state.vortex_afterglow


def buffs(request, index):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return []
    cons = constellation_level(member.character, member.constellation)
    result = []
    if request.party[index].character.id == ID and state.c4_layers:
        result.append(Buff(name='沃雅妮莎四命', hp_percent=20 * len(state.c4_layers)))
    if state.c2_active and not stellar_mode(state) and (cons >= 6 or index == request.active_index):
        result.append(Buff(name='黑与白的双音', elemental_crit_damage={'hydro': 50, 'cryo': 50}))
    if cons >= 6 and state.song_active:
        result.append(Buff(name='永不落幕的盛歌', elemental_damage_bonus={'hydro': 60, 'cryo': 60}))
    return result


def state_event(effects, key, operation, *, duration=None, amount=None, target_id=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'vodyanitsa.{key}',
        operation=operation, duration=duration, amount=amount, target_id=target_id))


def shred(effects, elements, amount, duration, key):
    effects.applied_effects.append(AppliedEffect(effect_id=f'vodyanitsa.{key}', source_id=ID,
        target='enemy', duration=duration,
        buff=Buff(name=f'沃雅妮莎·{key}', elemental_resistance_shred={e: amount for e in elements})))


def build_effects(request):
    state = request.character_states[ID]
    _, member = owner(request)
    cons = constellation_level(member.character, member.constellation)
    action = request.action
    key = action.key
    effects = ActionEffects()
    if key in ('horn_tick', 'healing_tick'):
        if not state.song_active:
            raise ValueError('Vodyanitsa periodic actions require active song')
        level = state.skill_level
    else:
        combat = 'combat2' if key == 'skill' else a.DEFINITION.components[key].combat
        level = a.DEFINITION.action_level(request, combat)
    if key == 'skill':
        state.song_active = True
        state.skill_level = level
        duration = a.parameter('combat2', 'param2', level) + (9 if cons >= 2 else 0)
        state_event(effects, 'song', 'refresh', duration=duration)
        if member.character.ascension >= 4:
            state.lead_remaining, state.chorus_remaining = LEAD_CHARGES, CHORUS_CHARGES
            state_event(effects, 'lead', 'refresh', duration=CHARGE_DURATION, amount=LEAD_CHARGES)
            state_event(effects, 'chorus', 'refresh', duration=CHARGE_DURATION, amount=CHORUS_CHARGES)
        if member.character.ascension >= 1 and state.starlight_present:
            state.starlight_present = False
            create_vortex(request, effects)
            effects.immediate_effects.extend(effects.applied_effects)
        for tick, interval, target in (('horn_tick', 'param3', 'enemy'), ('healing_tick', 'param7', 'active')):
            effects.periodic_effects.append(PeriodicEffect(effect_id=f'vodyanitsa.{tick}', source_id=ID,
                name=tick, target=target, duration=duration, interval=a.parameter('combat2', interval, level),
                action=a.action(tick, level, 'final')))
        effects.damages.append(a.damage('skill_initial', level, 'final'))
    elif key == 'healing_tick':
        effects.healings.append(HealingEffect(target='active', healing=Healing(name='遥久之歌', scaling_stat='hp',
            multiplier=a.DEFINITION.named_parameter('heal_percent', level) * 100,
            flat=a.DEFINITION.named_parameter('heal_flat', level))))
    else:
        effects.damages.append(a.damage(key, level, 'final'))
    return effects


def consume(request, index, effects, *, stellar=False):
    state = request.character_states.get(ID)
    source_index, member = owner(request)
    if state is None or member is None or member.character.ascension < 4 or stellar_mode(state) != stellar:
        return 0
    field = 'lead_remaining' if index == request.active_index else 'chorus_remaining'
    count = getattr(state, field)
    if not count:
        return 0
    from gi_simulator.engine.member_stats import resolve_member_stats
    hp = resolve_member_stats(request, source_index)['hp']
    excess = min(HP_CAP - HP_THRESHOLD, max(0, hp - HP_THRESHOLD))
    addition = excess * (STELLAR_PER_HP if stellar else ELEMENTAL_PER_HP)
    setattr(state, field, count - 1)
    state_event(effects, 'lead' if field == 'lead_remaining' else 'chorus', 'consume',
                amount=1, target_id=request.party[index].character.id)
    return addition


def before_hit(request, resolution, context, effects):
    skill = resolution.skill
    state = request.character_states.get(ID)
    if state is None:
        return
    bonuses = []
    if skill.source and skill.source.character_id == ID and skill.source.key == 'burst' and state.song_active:
        from gi_simulator.skills import effective_talent_level
        m = request.party[request.caster_index]
        level = effective_talent_level(skill, m.character, m.constellation)
        bonuses.append(Buff(name='遥久之歌·爆发增伤', damage_bonus=a.parameter('combat3', 'param2', level) * 100,
                            damage_types=['burst']))
    addition = 0
    if skill.element in (Element.HYDRO, Element.CRYO) and skill.damage_type in ('normal', 'charged', 'plunge', 'skill', 'burst'):
        addition = consume(request, request.caster_index, effects)
    resolution.buffs.extend(bonuses)
    resolution.additive_base_damage += addition


def after_hit(request, resolution, context, effects, health_events):
    skill = resolution.skill
    state = request.character_states.get(ID)
    if state is None or not skill.source or skill.source.character_id != ID:
        return
    if skill.source.key not in ('skill_initial', 'horn_tick'):
        return
    _, member = owner(request)
    from gi_simulator.skills import effective_talent_level
    level = effective_talent_level(skill, member.character, member.constellation)
    shred(effects, ('hydro', 'cryo'), a.parameter('combat2', 'param8', level) * 100,
          a.parameter('combat2', 'param9', level), 'water_ice_shred')
    if skill.source.key == 'horn_tick' and constellation_level(member.character, member.constellation) >= 2:
        state.c2_active = True
        state_event(effects, 'c2', 'refresh', duration=5)


def healing_snapshot(request):
    """Capture all pre-heal inputs before settlement and C4 max-HP changes."""
    if not isinstance(request.action, SkillAction) or request.action.character_id != ID or request.action.key != 'healing_tick':
        return None
    index, member = owner(request)
    from gi_simulator.engine.member_stats import resolve_member_stats
    cons = constellation_level(member.character, member.constellation)
    hp = resolve_member_stats(request, index)['hp']
    ratio = None
    if cons >= 4:
        h = request.health_states.get(request.party[request.active_index].character.id)
        if h is None:
            raise ValueError('Vodyanitsa C4 requires target health before healing')
        ratio = h.current / h.maximum
    return hp, ratio, cons


def after_healing(request, phase, effects):
    snapshot = phase.snapshots.get(ID)
    if snapshot is None:
        return
    hp, ratio, cons = snapshot
    if cons >= 1:
        effects.applied_effects.extend(AppliedEffect(effect_id='vodyanitsa.c1', source_id=ID,
            target='member', target_index=i, duration=5,
            buff=Buff(name='聚光灯下的水华', flat_attack=hp * .008)) for i in range(len(request.party)))
    if cons >= 4 and ratio >= .4:
        state = request.character_states[ID]
        layer = state.next_layer_id
        state.next_layer_id += 1
        if len(state.c4_layers) == 3:
            expired = state.c4_layers.pop(0)
            state_event(effects, f'c4.{expired}', 'clear')
        state.c4_layers.append(layer)
        state_event(effects, f'c4.{layer}', 'activate', duration=6, amount=20)


def create_vortex(request, effects):
    state = request.character_states[ID]
    state.vortex_present = True
    state.starlight_present = False
    state_event(effects, 'vortex', 'activate')
    shred(effects, ('anemo',), 35, 6, 'anemo_shred')


def on_event(request, event, effects):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    cons = constellation_level(member.character, member.constellation)
    if isinstance(event, StellarDamageEvent):
        index = next(i for i, m in enumerate(request.party) if m.character.id == event.source_id)
        from gi_simulator.engine.effects import active_buffs
        anemo_shred = sum(b.elemental_resistance_shred.get(Element.ANEMO, 0) for b in active_buffs(request.enemy_buffs))
        effects.character_reports.setdefault(ID, VodyanitsaReport()).stellar_modifiers.append(StellarModifier(source_id=event.source_id, base_damage=event.base_damage,
            additive_base_damage=consume(request, index, effects, stellar=True),
            crit_damage_bonus=.6 if state.c2_active and stellar_mode(state) and (cons >= 6 or index == request.active_index) else 0,
            elevation=.25 if cons >= 6 and state.song_active else 0,
            anemo_resistance_shred=anemo_shred))
        modifier = effects.character_reports[ID].stellar_modifiers[-1]
        effects.report_log.append(f'星扩散[{modifier.source_id}] 外部基础={modifier.base_damage:g} 附加基础={modifier.additive_base_damage:g}'
            f' 暴伤增量={modifier.crit_damage_bonus:.0%} 擢升={modifier.elevation:.0%}')
    elif event.kind == 'starlight_created':
        if state.song_active and member.character.ascension >= 1:
            create_vortex(request, effects)
        else:
            state.starlight_present = True
    elif isinstance(event, ReactionEvent) and event.reaction == Reaction.STELLAR_SWIRL:
        if state.song_active and member.character.ascension >= 1:
            create_vortex(request, effects)
    elif event.kind == 'vortex_created':
        if member.character.ascension < 1 or not state.song_active:
            raise ValueError('Creating a drifting vortex requires active song and ascension 1')
        create_vortex(request, effects)
    elif event.kind == 'vortex_detonated':
        if not state.vortex_present:
            raise ValueError('No drifting vortex to detonate')
        state.vortex_present = False
        state.vortex_afterglow = True
        state_event(effects, 'vortex', 'clear')
        state_event(effects, 'vortex_afterglow', 'refresh', duration=VORTEX_AFTERGLOW_DURATION)
        shred(effects, ('anemo',), 35, 6, 'anemo_shred')
    elif event.kind == 'radiance_entered' and state.song_active and member.character.ascension >= 1:
        state_event(effects, 'radiance_extension', 'activate', duration=4, amount=4, target_id=event.source_id)


def statuses(request):
    state = request.character_states.get(ID)
    return [CombatStatus(source_id=ID, target_id=request.party[request.active_index].character.id,
                         key='interruption_resistance')] if state and state.song_active else []


def expire_vodyanitsa(request, effect, *, layer_id=None):
    """Caller confirms elapsed time; expiring song does not expire 30s charges."""
    updated = request.model_copy(deep=True)
    from gi_simulator.models.registered import normalize_extensions
    normalize_extensions(updated)
    updated.validate_context()
    initialize(updated)
    state = updated.character_states.get(ID)
    if state is None:
        raise ValueError('Vodyanitsa must belong to the party')
    if effect in ('song', 'c2', 'vortex', 'vortex_afterglow', 'starlight'):
        field = {'song': 'song_active', 'c2': 'c2_active', 'vortex': 'vortex_present',
                 'vortex_afterglow': 'vortex_afterglow', 'starlight': 'starlight_present'}[effect]
        setattr(state, field, False)
    elif effect in ('lead', 'chorus'):
        setattr(state, f'{effect}_remaining', 0)
    elif effect == 'c4':
        if type(layer_id) is not int or layer_id < 1:
            raise ValueError('Expire one C4 layer using its positive layer_id')
        state.c4_layers = [i for i in state.c4_layers if i != layer_id]
    elif effect in ('c1', 'water_ice_shred', 'anemo_shred'):
        for entries in [updated.enemy_buffs, *(m.buffs for m in updated.party)]:
            entries[:] = [b for b in entries if not (isinstance(b, AppliedEffect) and b.source_id == ID and b.effect_id == f'vodyanitsa.{effect}')]
    else:
        raise ValueError(f'Unknown Vodyanitsa effect: {effect}')
    from gi_simulator.engine.health import sync_health
    sync_health(updated)
    updated.validate_context()
    return updated


HOOK_ORDER = {'before_hit': 30, 'after_hit': 10}


def prepare_healing(request, phase, effects):
    phase.snapshots[ID] = healing_snapshot(request)


def modify_healing(request, phase, healing, target_index, effects):
    snapshot = phase.snapshots.get(ID)
    if snapshot is not None and snapshot[1] is not None and snapshot[1] < .4:
        healing.amount *= 1.5
        state_event(effects, 'c4.healing', 'activate', amount=50,
                    target_id=request.party[target_index].character.id)
