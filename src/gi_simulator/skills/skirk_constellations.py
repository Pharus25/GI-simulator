"""Skirk constellation rules grouped by constellation and trigger.

The state flow owns ordering and supplies event/follow-up writers. These helpers
operate on its working state; they do not schedule time or calculate damage.
"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.buffs import Buff


def validate_state(state, cons):
    if (state.c2_active and cons < 2) or (state.c6_stacks and cons < 6):
        raise ValueError('Skirk state requires its source constellation')


# C1: follow-ups from absorbed rifts.
def c1_on_absorb(request, effects, cons, count, *, enqueue, c2_override=None):
    if cons >= 1:
        phase = 'after_hit' if isinstance(request.action, SkillAction) and 'charged_attack' in request.action.key else 'after_cast'
        enqueue(effects, 'c1_blade', count, '吸收虚境裂隙', c2_override=c2_override, phase=phase)


# C2: resource rules and the Extinction attack window.
def c2_skill_resource_bonus(cons):
    return 10 if cons >= 2 else 0


def c2_burst_resource_cap(cons):
    return 22 if cons >= 2 else 12


def c2_on_extinction(state, effects, cons, *, event):
    if cons >= 2:
        state.c2_active = True
        event(effects, 'c2_active', 'refresh', duration=12.5)


def c2_attack_buffs(state, followup):
    active = state.c2_active
    if followup and followup.c2_active_override is not None:
        active = followup.c2_active_override
    return [Buff(name='坠渊·攻击力', attack_percent=70)] if active else []


# C3/C5 share the same talent-level rule.
def talent_level(combat, level, constellation, mode):
    thresholds = {'combat2': 5, 'combat3': 3}
    threshold = thresholds.get(combat)
    if mode == 'base' and threshold is not None and constellation >= threshold:
        return min(15, level + 3)
    return level


# C4: the caller checks the ascension passive prerequisite.
def c4_attack_buffs(cons, count):
    if cons >= 4 and count:
        return [Buff(name='流断·死河渡断', attack_percent=(0, 10, 20, 40)[count])]
    return []


# C6: stack acquisition and three independent consumption triggers.
def c6_on_absorb(state, effects, cons, count, *, event):
    if cons >= 6:
        state.c6_stacks = min(3, state.c6_stacks + count)
        event(effects, 'c6_stacks', 'refresh', duration=15, amount=count)


def c6_after_normal_hit(state, effects, key, context, *, event, enqueue):
    # initialize() has already validated that stacks require C6.
    if key in ('flash_normal_attack_3', 'flash_normal_attack_3_hit_1', 'flash_normal_attack_3_hit_2', 'flash_normal_attack_5') and state.c6_stacks:
        if context.c6_ready is None:
            raise ValueError('Supply HitContext.c6_ready to confirm coordinated attack trigger eligibility')
        if context.c6_ready:
            state.c6_stacks -= 1
            event(effects, 'c6_stacks', 'consume', amount=1)
            enqueue(effects, 'c6_normal', 3, key)


def c6_on_burst(state, effects, cons, *, event, enqueue):
    if cons >= 6:
        enqueue(effects, 'c6_burst', state.c6_stacks, '施放极恶技·灭', phase='after_cast')
        event(effects, 'c6_stacks', 'consume', amount=state.c6_stacks)
        state.c6_stacks = 0


def c6_on_incoming_hit(state, effects, cons, incoming_damage, *, event, enqueue):
    if cons >= 6 and state.c6_stacks and incoming_damage > 0:
        state.c6_stacks -= 1
        event(effects, 'c6_stacks', 'consume', amount=1)
        effects.incoming_damage_multiplier = .2
        enqueue(effects, 'c6_counter', 3, '七相一闪受击')
