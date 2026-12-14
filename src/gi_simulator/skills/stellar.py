"""Shared Stellar Glimmer helpers for characters with the "星耀祝礼" passive (Odette, Sandrone, Cryo Traveler).

The passive turns the party's Superconduct / Cryo Swirl into Stellar-Conduct / Stellar Swirl and
raises the Base DMG of those reactions by 0.7% per 100 ATK of its owner (at most 14%); the Traveler's
version gives half of that, passed to ``base_bonus`` explicitly.
No concrete character package is imported here.
"""
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContext

STELLAR = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})
BASE_BONUS_PER_100_ATK = .7
BASE_BONUS_MAX = 14


def capabilities():
    return [ReactionContext(enabled_variants=set(STELLAR))]


def base_bonus(attack: float, per_100: float = BASE_BONUS_PER_100_ATK, maximum: float = BASE_BONUS_MAX) -> float:
    """Base DMG bonus in percentage points."""
    return min(maximum, attack / 100 * per_100)


def radiance_reaction(radiance: str):
    """Reaction for a Radiance state name; None when not in Radiance."""
    return {'stellar_conduct': Reaction.STELLAR_CONDUCT, 'stellar_swirl': Reaction.STELLAR_SWIRL}.get(radiance)


def current_radiance(ctx) -> str:
    """Battle-time Radiance of the adapter owner as a state name ('none' when absent)."""
    current = ctx.radiance
    return current['reaction'].value if current else 'none'
