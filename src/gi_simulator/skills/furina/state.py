from gi_simulator.extensions.registry import character_input
"""Furina action ordering and dynamic team modifiers."""

from gi_simulator.skills.furina.models import FurinaState
from gi_simulator.models.health import HealthChange
from gi_simulator.models.actions import ActionEffects, HealingEffect, PeriodicEffect
from gi_simulator.models.healing import Healing
from gi_simulator.models.buffs import Buff
from gi_simulator.models.events import StateEvent
from gi_simulator.models.constellations import constellation_level
from enka.enums.gi import Element
from . import actions as furina
from . import constellations as c

ID = furina.CHARACTER_ID
SALON = {"usher": "param6", "chevalmarin": "param7", "crabaletta": "param8"}


def member(request):
    return next((m for m in request.party if m.character.id == ID), None)


def initialize(request):
    m = member(request)
    if m is None:
        return
    state = request.character_states.setdefault(ID, FurinaState())
    cons = constellation_level(m.character, m.constellation)
    if (
        (state.overflow and cons < 2)
        or (state.c6_remaining and cons < 6)
        or (state.c6_healing_duration and cons < 6)
    ):
        raise ValueError("Furina state requires corresponding constellation")
    if not state.burst_active and (state.fanfare or state.overflow):
        raise ValueError("Fanfare requires active burst")
    if state.fanfare > (400 if cons >= 1 else 300):
        raise ValueError("Fanfare exceeds constellation cap")


def buffs(request, index):
    state = request.character_states.get(ID)
    if not isinstance(state, FurinaState):
        return []
    result = []
    if state.burst_active:
        result.append(
            Buff(
                name="普世欢腾",
                damage_bonus=state.fanfare * furina.parameter("combat3", "param5", state.burst_level) * 100,
                incoming_healing_bonus=state.fanfare
                * furina.parameter("combat3", "param6", state.burst_level)
                * 100,
            )
        )
        if request.party[index].character.id == ID and state.overflow:
            result.append(Buff(name="芙宁娜二命", hp_percent=state.overflow * 0.35))
    return result


def periodic(effects, key, duration, target="party", interval=None):
    effects.periodic_effects.append(
        PeriodicEffect(
            effect_id="furina." + key,
            source_id=ID,
            name=key,
            target=target,
            duration=duration,
            interval=interval,
            action=furina.action(key),
        )
    )


def build_effects(request):
    from gi_simulator.engine.health import require_health

    require_health(request)
    m = member(request)
    state = request.character_states[ID]
    a = request.action
    key = a.key
    cons = constellation_level(m.character, m.constellation)
    combat = (
        "combat2" if key in (*SALON, "skill", "singer_tick") else "combat3" if key == "burst" else "combat1"
    )
    level = furina.DEFINITION.action_level(request, combat)
    effects = ActionEffects()
    if key == "skill":
        state.salon_active = True
        state.skill_level = level
        c.c6_on_skill(state, cons)
        if cons >= 6:
            effects.state_events.append(
                StateEvent(source_id=ID, key="c6_remaining", operation="refresh", duration=10, amount=6)
            )
        duration = furina.parameter("combat2", "param2", level)
        for tick in (SALON if state.alignment == "ousia" else ["singer_tick"]):
            periodic(effects, tick, duration, "enemy" if tick in SALON else "active")
            if tick == "singer_tick" and m.character.ascension >= 4:
                from gi_simulator.engine.member_stats import resolve_member_stats

                effects.periodic_effects[-1].interval_multiplier = 1 - min(
                    0.16, resolve_member_stats(request, request.caster_index)["hp"] / 1000 * 0.004
                )
        if state.alignment == "ousia":
            effects.damages = [furina.damage("skill_initial", level, "final")]
    elif key == "burst":
        # Initial hit uses the previous window; the new window starts after it.
        effects.damages = [furina.damage(key, level, "final")]
    elif key in SALON:
        if not state.salon_active or state.alignment != "ousia":
            raise ValueError("Salon attack requires active Ousia salon")
        effects.damages = [furina.damage(key, state.skill_level, "final")]
    elif key in ("singer_tick", "passive_tick", "c6_healing_tick"):
        if key == "singer_tick":
            if not state.salon_active or state.alignment != "pneuma":
                raise ValueError("Singer requires active Pneuma salon")
            healing = Healing(
                name="众水的歌者",
                scaling_stat="hp",
                multiplier=furina.DEFINITION.named_parameter("singer_heal_percent", state.skill_level) * 100,
                flat=furina.DEFINITION.named_parameter("singer_heal_flat", state.skill_level),
            )
            effects.healings = [HealingEffect(healing=healing, target="active")]
        elif key == "c6_healing_tick":
            if state.c6_healing_duration <= 0:
                raise ValueError("No C6 healing window")
            effects.healings = [
                HealingEffect(
                    healing=Healing(name="万众瞩目治疗", scaling_stat="hp",
                                    multiplier=furina.C6_HEAL_PERCENT), target="party"
                )
            ]
        else:
            if not state.passive_healing_active:
                raise ValueError("No passive healing window")
            effects.healings = [
                HealingEffect(
                    healing=Healing(name="止不住的独舞", scaling_stat="hp",
                                    multiplier=furina.PASSIVE_HEAL_PERCENT),
                    target="party",
                    scaling_owner="target",
                )
            ]
    elif key in furina._DAMAGE_COMPONENTS and key != "skill_initial":
        if key == "arkhe" and not c.gate(character_input(request, ID).arkhe_ready, "Arkhe"):
            return effects
        effects.damages = [furina.damage(key, level, "final")]
    else:
        raise ValueError(f"Unsupported Furina action: {key}")
    return effects


def before_hit(request, resolution, context, effects):
    skill = resolution.skill
    from gi_simulator.engine.member_stats import resolve_member_stats

    if request.party[request.caster_index].character.id != ID:
        return
    from gi_simulator.engine.health import require_health
    require_health(request)
    state = request.character_states[ID]
    m = member(request)
    key = skill.source.key if skill.source else ""
    hp = resolve_member_stats(request, request.caster_index)["hp"]
    extra = []
    factor = 1
    addition = 0
    if key in SALON:
        count = sum(h.current / h.maximum > 0.5 for h in request.health_states.values())
        factor = 1 + 0.1 * count
        if m.character.ascension >= 4:
            extra.append(
                Buff(name="无人听的自白", damage_bonus=min(28, hp / 1000 * 0.7), damage_types=["skill"])
            )
    if state.c6_remaining and key != "arkhe" and skill.damage_type in ("normal", "charged", "plunge"):
        skill = skill.model_copy(deep=True, update={"element": Element.HYDRO})
        addition = hp * (0.18 + (0.25 if state.alignment == "pneuma" and key != "plunge_collision" else 0))
    resolution.skill = skill
    resolution.buffs.extend(extra)
    resolution.talent_multiplier *= factor
    resolution.additive_base_damage += addition


def after_hit(request, resolution, context, effects, health_events):
    skill = resolution.skill
    from gi_simulator.engine.health import settle_health

    if request.party[request.caster_index].character.id != ID:
        return
    state = request.character_states[ID]
    cons = constellation_level(member(request).character, member(request).constellation)
    key = skill.source.key if skill.source else ""
    changes = []
    if key in SALON:
        for identity, h in request.health_states.items():
            if h.current / h.maximum > 0.5:
                changes.append(
                    HealthChange(
                        source_id=ID,
                        target_id=identity,
                        amount=-h.maximum * furina.parameter("combat2", SALON[key], state.skill_level),
                        reason="drain",
                    )
                )
        c.c4_on_trigger(request, effects, cons)
    if skill.damage_type in ("normal", "charged", "plunge") and c.c6_after_hit(request, state, key):
        if state.alignment == "pneuma":
            changes = [
                HealthChange(source_id=ID, target_id=i, amount=-h.current * 0.01, reason="drain")
                for i, h in request.health_states.items()
            ]
        else:
            periodic(effects, "c6_healing_tick", state.c6_healing_duration, interval=1)
    if changes:
        health_events.extend(settle_health(request, changes, effects))


def after_action(request, effects):
    if request.party[request.caster_index].character.id != ID:
        return
    state = request.character_states[ID]
    key = getattr(request.action, "key", None)
    cons = constellation_level(member(request).character, member(request).constellation)
    if key == "charged_attack":
        state.alignment = "pneuma" if state.alignment == "ousia" else "ousia"
        effects.state_events.append(StateEvent(source_id=ID, key="alignment", operation="refresh"))
    elif key == "burst":
        state.burst_active = True
        a = request.action
        state.burst_level = furina.DEFINITION.action_level(request, "combat3")
        c.c1_on_burst(state, cons)
        effects.state_events.append(
            StateEvent(
                source_id=ID,
                key="burst_active",
                operation="refresh",
                duration=furina.parameter("combat3", "param2", state.burst_level),
            )
        )
    elif key == "singer_tick":
        c.c4_on_trigger(request, effects, cons)


def on_health_events(request, events, effects):
    state = request.character_states.get(ID)
    m = member(request)
    if not isinstance(state, FurinaState):
        return
    cons = constellation_level(m.character, m.constellation)
    if state.burst_active:
        points = sum(abs(e.after - e.before) / e.maximum * 100 for e in events)
        c.c2_on_health_change(
            state,
            cons,
            points,
            furina.parameter("combat3", "param4", state.burst_level) + (100 if cons >= 1 else 0),
        )
    active = request.party[request.active_index].character.id
    if m.character.ascension >= 1 and any(
        e.reason == "healing" and e.source_id != ID and e.target_id == active and e.overflow > 0
        for e in events
    ):
        state.passive_healing_active = True
        periodic(effects, "passive_tick", 4, interval=2)


def expire_furina(request, window):
    updated = request.model_copy(deep=True)
    from gi_simulator.models.registered import normalize_extensions
    normalize_extensions(updated)
    state = updated.character_states[ID]
    if window == "burst":
        state.fanfare = 0
        state.overflow = 0
        state.burst_active = False
    elif window == "salon":
        state.salon_active = False
    elif window == "c6":
        state.c6_remaining = 0
    elif window == "c6_healing":
        state.c6_healing_duration = 0
    elif window == "passive_healing":
        state.passive_healing_active = False
    else:
        raise ValueError("Unknown Furina window")
    from gi_simulator.engine.health import sync_health

    sync_health(updated)
    return updated


HOOK_ORDER = {'before_hit': 20, 'after_hit': 30}
