"""Faction membership that game rules read (no combat logic here).

Hexerei (魔女会): characters who "have completed the Witch's Homework". genshin-db does not mark it; the list
follows gcsim, where these characters default to ``hexerei=1``. A party with at least two members has the
"Hexerei: Secret Rite" (魔导·秘仪) effect.
"""
from functools import lru_cache

HEXEREI = ('durin', 'fischl', 'mona', 'nicole', 'prune', 'razor', 'sucrose', 'varka')
SECRET_RITE_MEMBERS = 2


@lru_cache(maxsize=1)
def hexerei_ids() -> frozenset[int]:
    from .references import resolve_character_id
    return frozenset(resolve_character_id(key) for key in HEXEREI)


def is_hexerei(character) -> bool:
    """``character`` is a loaded Character, a character ID or an English key."""
    from .references import resolve_character_id
    identity = getattr(character, 'id', character)
    return resolve_character_id(identity) in hexerei_ids()


def hexerei_count(party) -> int:
    return sum(is_hexerei(member.character) for member in party)


def secret_rite(party) -> bool:
    return hexerei_count(party) >= SECRET_RITE_MEMBERS
