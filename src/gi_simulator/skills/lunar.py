"""Shared helpers for characters with a "月兆祝赐" passive (Ineffa, Flins, Lauma, Columbina, Aino ...).

The passive turns one of the party's reactions into its Lunar variant, makes its owner a Moonsign
member (raising the party's Moonsign level) and often raises the Base DMG of that Lunar reaction
from one of the owner's stats. No concrete character package is imported here.
"""
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContext

LUNAR = frozenset({Reaction.LUNAR_CHARGED, Reaction.LUNAR_BLOOM, Reaction.LUNAR_CRYSTALLIZE})


def capabilities(owner_id, enabled=()):
    """Moonsign membership for ``owner_id`` plus the Lunar variants its passive enables."""
    return [ReactionContext(enabled_variants=set(enabled), moonsign_members={owner_id})]


def base_bonus(value: float, per: float, rate: float, cap: float) -> float:
    """Base DMG bonus in percentage points: ``rate`` points for each ``per`` of ``value``, at most ``cap``."""
    return min(cap, value / per * rate)
