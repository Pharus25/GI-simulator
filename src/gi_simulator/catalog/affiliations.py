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


# 上游角色记录的 ``associationType``。兹白的记录不属于挪德卡莱，gcsim 的千岩系列武器把它计为璃月角色。
LIYUE, NATLAN, FONTAINE = 'ASSOC_LIYUE', 'ASSOC_NATLAN', 'ASSOC_FONTAINE'
NODKRAI_ZIBAI = 'ASSOC_NODKRAI_ZIBAI'


@lru_cache(maxsize=None)
def _association(character_id: int, directory) -> str | None:
    from gi_simulator.data.upstream import read_json
    from gi_simulator.extensions.registry import character_registration
    from .travelers import record_key
    try:
        key = record_key(character_registration(character_id).key)
        return read_json(f'ChineseSimplified/characters/{key}.json', directory, keys=('associationType',))
    except (ValueError, FileNotFoundError):
        return None  # 仅有基础数据的队员与无上游记录的扩展角色


def association(character) -> str | None:
    """Upstream ``associationType`` (home region) of a loaded Character or character ID, None when unknown."""
    from gi_simulator.data.paths import genshindb_directory
    return _association(getattr(character, 'id', character), genshindb_directory())


def is_liyue(character) -> bool:
    """Counts for the Lithic weapons, as gcsim ``ZoneLiyue`` / ``ZoneNodKraiZibai``."""
    return association(character) in (LIYUE, NODKRAI_ZIBAI)


def is_natlan(character) -> bool:
    """Upstream ``associationType`` is Natlan, as gcsim ``ZoneNatlan``."""
    return association(character) == NATLAN
