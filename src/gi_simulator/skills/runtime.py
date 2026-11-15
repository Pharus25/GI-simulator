"""Optional party hooks from the existing character registry.

Handlers receive only engine-owned requests. Health notifications stay batched
after settlement and before equipment notifications; external events stay ordered.
"""
from dataclasses import dataclass, field
from typing import Any
from .hooks import CharacterHooks

from gi_simulator.models.skill import Skill
from gi_simulator.models.buffs import Buff
from gi_simulator.models.enums import HitReaction
from gi_simulator.models.trace import BuffUsage


@dataclass
class HitResolution:
    """Engine-owned hit modifiers composed in explicit hook order."""
    skill: Skill
    buffs: list[Buff] = field(default_factory=list)
    talent_multiplier: float = 1.0
    additive_base_damage: float = 0.0
    reaction: HitReaction | None = None
    reaction_coefficient: float | None = None
    modifier_usages: list[BuffUsage] = field(default_factory=list)


@dataclass
class HealingPhase:
    """Pre-settlement role snapshots shared across an action's healing targets."""
    snapshots: dict[int, Any] = field(default_factory=dict)


def party_handlers(request, hook=None, *, with_owner=False):
    from gi_simulator.extensions.registry import characters
    identities = {member.character.id for member in request.party}
    handlers = [(r.hooks(), r.character_id) for r in characters().values() if r.character_id in identities]
    for handler, owner in sorted(handlers, key=lambda item: (item[0].order.get(hook, 100), item[1])):
        yield (handler, owner) if with_owner else handler


def dispatch_party_hook(request, hook, *args):
    if hook not in CharacterHooks.__dataclass_fields__ or hook == 'order':
        raise ValueError(f'Unknown character hook: {hook}')
    for handler in party_handlers(request, hook):
        callback = handler.__dict__[hook]
        if callback is not None:
            callback(request, *args)


def initialize_party(request):
    from gi_simulator.models.registered import normalize_extensions
    normalize_extensions(request)
    dispatch_party_hook(request, 'initialize')


def collect_party_values(request, hook, *args):
    if hook not in CharacterHooks.__dataclass_fields__ or hook == 'order':
        raise ValueError(f'Unknown character hook: {hook}')
    return [value for handler in party_handlers(request, hook)
            if (callback := handler.__dict__[hook]) is not None
            for value in callback(request, *args)]


def observe_party(request, hook, event, effects):
    for handler in party_handlers(request, hook):
        callback = handler.__dict__[hook]
        if callback is not None:
            callback(request, event.model_copy(deep=True), effects)
