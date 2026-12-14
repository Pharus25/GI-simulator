"""Enka showcase access and conversion of equipped artifacts."""
from collections import Counter
import json
from pathlib import Path

from enka.enums.gi import Element
from enka.models.gi import Character

from gi_simulator.equipment.artifacts.builds import build_artifacts
from gi_simulator.models.artifacts import ArtifactBuild, MAIN_STATS
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.catalog.travelers import FORM_IDS, FORMS, is_traveler


ENKA_STATS = {
    'FIGHT_PROP_HP': 'flat_hp', 'FIGHT_PROP_ATTACK': 'flat_attack', 'FIGHT_PROP_DEFENSE': 'flat_defense',
    'FIGHT_PROP_HP_PERCENT': 'hp_percent', 'FIGHT_PROP_ATTACK_PERCENT': 'attack_percent',
    'FIGHT_PROP_DEFENSE_PERCENT': 'defense_percent', 'FIGHT_PROP_CRITICAL': 'crit_rate',
    'FIGHT_PROP_CRITICAL_HURT': 'crit_damage', 'FIGHT_PROP_ELEMENT_MASTERY': 'elemental_mastery',
    'FIGHT_PROP_CHARGE_EFFICIENCY': 'energy_recharge', 'FIGHT_PROP_HEAL_ADD': 'healing_bonus',
    **{f'FIGHT_PROP_{prop}_ADD_HURT': f'{key}_damage_bonus' for prop, key in
       [('FIRE', 'pyro'), ('WATER', 'hydro'), ('WIND', 'anemo'), ('ELEC', 'electro'),
        ('GRASS', 'dendro'), ('ICE', 'cryo'), ('ROCK', 'geo'), ('PHYSICAL', 'physical')]},
}


def _enka_items():
    path = Path('.enka_py/assets/artifacts.json')
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        return data['Items']
    except FileNotFoundError as exc:
        raise FileNotFoundError(f'Missing Enka resource {path}; run python scripts/update_game_data.py') from exc
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f'Invalid Enka resource {path}; update game data again') from exc


def _enka_stat(stat):
    try:
        key = ENKA_STATS[stat.type.name]
    except (KeyError, AttributeError) as exc:
        raise ValueError(f'Unsupported Enka artifact stat: {stat.type}') from exc
    return key, stat.value  # Artifact Stat uses percent points; FightProp uses ratios.


def artifacts_from_enka(character: Character, *, sets: dict[str | int, int] | None = None) -> ArtifactBuild:
    """Copy actual equipment stats, never donor weapon or fight properties."""
    artifacts = getattr(character, 'artifacts', [])
    if not artifacts:
        raise ValueError('Selected Enka character has no artifacts')
    items = _enka_items()
    pieces, original_sets = [], Counter()
    for artifact in artifacts:
        try:
            set_id = items[str(artifact.id)]['SetId']
        except (KeyError, TypeError) as exc:
            raise ValueError(f'Unknown Enka artifact item {artifact.id}; update Enka assets') from exc
        slot = artifact.equip_type.name.lower()
        if slot not in MAIN_STATS:
            raise ValueError(f'Unknown artifact slot: {slot}')
        stat, value = _enka_stat(artifact.main_stat)
        subs = {}
        for sub in artifact.sub_stats:
            key, amount = _enka_stat(sub)
            if key in subs:
                raise ValueError(f'Duplicate Enka substat: {key}')
            subs[key] = amount
        pieces.append(dict(slot=slot, main_stat=stat, main_value=value,
                           rarity=artifact.rarity, level=artifact.level,
                           original_set_id=set_id, substats=subs))
        if set_id:
            original_sets[str(set_id)] += 1
    return build_artifacts(dict(mode='enka', pieces=pieces, sets=dict(original_sets) if sets is None else sets))


def select_enka_character(characters: list[Character], character: str | int) -> Character:
    """Select a showcased character by English key/ID, independently of its UI language."""
    identity = resolve_character_id(character)
    if identity in FORM_IDS:  # 展柜里旅行者的 ID 不含元素，另按元素匹配。
        element = Element[FORMS[FORM_IDS[identity]][0].upper()]
        matches = [entry for entry in characters if is_traveler(entry) and entry.element == element]
    else:
        matches = [entry for entry in characters if entry.id == identity]
    if not matches:
        raise ValueError(f'Character {character} is not visible in the Enka showcase')
    if len(matches) > 1:
        raise ValueError(f'Multiple Enka showcase characters match {character}')
    return matches[0]


async def fetch_enka_characters(uid: str | int) -> list[Character]:
    """Fetch publicly displayed characters, preserving error causes and cleanup."""
    from enka import GenshinClient
    if type(uid) not in (str, int) or not str(uid).isascii() or not str(uid).isdigit() or int(uid) <= 0:
        raise ValueError('uid must be a positive numeric UID')
    try:
        async with GenshinClient(lang='zh-cn', timeout=30) as client:
            response = await client.fetch_showcase(uid)
            characters = response.characters
    except Exception as exc:
        raise RuntimeError(f'Cannot fetch Enka showcase for UID {uid} ({type(exc).__name__}): {exc}') from exc
    if not characters:
        raise ValueError(f'UID {uid} has no visible showcase characters; enable character details in game')
    return characters
