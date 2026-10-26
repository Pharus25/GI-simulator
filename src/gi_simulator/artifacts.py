"""Artifact builders, Enka imports and non-mutating calculation adapters."""
from collections import Counter
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path

from enka.enums.gi import Element
from enka.models.gi import Character

from gi_simulator.data.artifacts import (
    FIVE_STAR_MAIN_STATS, SUBSTAT_AVERAGES, normalize_sets, set_effects,
)
from gi_simulator.models.artifacts import (
    ArtifactBuild, ArtifactPiece, MAIN_STATS, SUBSTATS, validate_artifact_target, validate_stat_values,
)
from gi_simulator.models.buffs import Buff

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
ELEMENTS = dict(zip(('pyro', 'hydro', 'anemo', 'electro', 'dendro', 'cryo', 'geo', 'physical'),
                    (Element.PYRO, Element.HYDRO, Element.ANEMO, Element.ELECTRO,
                     Element.DENDRO, Element.CRYO, Element.GEO, Element.NONE)))


def artifacts_from_stats(*, main_stats: dict[str, str], substats: dict[str, float],
                         sets: dict[str | int, int] | None = None) -> ArtifactBuild:
    """Five +20 five-star mains and aggregate substats; 20 means 20 percent."""
    validate_stat_values(substats, SUBSTATS)
    if not isinstance(main_stats, dict) or set(main_stats) != {'sands', 'goblet', 'circlet'}:
        raise ValueError('main_stats must explicitly specify sands, goblet and circlet')
    selected = {'flower': 'flat_hp', 'feather': 'flat_attack', **main_stats}
    pieces = []
    for slot, stat in selected.items():
        if not isinstance(stat, str) or stat not in MAIN_STATS[slot]:
            raise ValueError(f'Invalid {slot} main stat: {stat}')
        pieces.append(ArtifactPiece(slot=slot, main_stat=stat, main_value=FIVE_STAR_MAIN_STATS[stat]))
    return ArtifactBuild(pieces=pieces, substats=substats,
                         sets=normalize_sets({} if sets is None else sets))


def artifacts_from_rolls(*, main_stats: dict[str, str], effective_stats: list[str] | tuple[str, ...],
                         total_rolls: int, weights: dict[str, float] | None = None,
                         sets: dict[str | int, int] | None = None) -> ArtifactBuild:
    """Largest-remainder integer allocation; ties follow SUBSTATS order."""
    if type(total_rolls) is not int or total_rolls < 0:
        raise ValueError('total_rolls must be a non-negative integer')
    if not isinstance(effective_stats, (list, tuple)) or not effective_stats:
        raise ValueError('effective_stats must be a non-empty list of unique stat keys')
    if any(not isinstance(stat, str) or stat not in SUBSTATS for stat in effective_stats):
        raise ValueError('Unknown effective substat')
    if len(set(effective_stats)) != len(effective_stats):
        raise ValueError('Duplicate effective stats')
    weights = {} if weights is None else weights
    validate_stat_values(weights, effective_stats)
    if any(weight <= 0 for weight in weights.values()):
        raise ValueError('Weights must be positive')
    selected = [stat for stat in SUBSTATS if stat in effective_stats]
    fractions = {stat: Fraction(str(weights.get(stat, 1))) for stat in selected}
    total_weight = sum(fractions.values())
    exact = {stat: total_rolls * weight / total_weight for stat, weight in fractions.items()}
    counts = {stat: int(value) for stat, value in exact.items()}
    remainder = total_rolls - sum(counts.values())
    ranked = sorted(selected, key=lambda stat: -(exact[stat] - counts[stat]))
    for stat in ranked[:remainder]:
        counts[stat] += 1
    substats = {stat: float(Decimal(str(SUBSTAT_AVERAGES[stat])) * count) for stat, count in counts.items()}
    build = artifacts_from_stats(main_stats=main_stats, substats=substats, sets=sets)
    build.mode = 'rolls'
    build.roll_counts = counts
    return build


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
    pieces, totals, original_sets = [], {}, Counter()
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
            totals[key] = totals.get(key, 0) + amount
        pieces.append(ArtifactPiece(slot=slot, main_stat=stat, main_value=value,
                                    rarity=artifact.rarity, level=artifact.level,
                                    original_set_id=set_id, substats=subs))
        if set_id:
            original_sets[str(set_id)] += 1
    return ArtifactBuild(pieces=pieces, substats=totals, mode='enka',
                         sets=normalize_sets(dict(original_sets) if sets is None else sets,
                                             max_pieces=len(pieces)))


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


def _validated(build):
    # Lists and dictionaries can be mutated without triggering assignment validation.
    checked = ArtifactBuild.model_validate(build.model_dump())
    checked.sets = normalize_sets(checked.sets, max_pieces=len(checked.pieces))
    return checked


def artifact_buffs(build: ArtifactBuild | None, character: Character) -> list[Buff]:
    """Return independent modifiers; the normal buff resolver applies hit filters."""
    if build is None:
        return []
    validate_artifact_target(character, build)
    build = _validated(build)
    totals = dict(build.substats)
    for piece in build.pieces:
        totals[piece.main_stat] = totals.get(piece.main_stat, 0) + piece.main_value
    values, elements = {}, {}
    for key, value in totals.items():
        if key.endswith('_damage_bonus'):
            elements[ELEMENTS[key.removesuffix('_damage_bonus')]] = value
        else:
            values[key] = value
    buffs = [Buff(name='圣遗物主副词条', elemental_damage_bonus=elements, **values)]
    for key, count in build.sets.items():
        for rule in set_effects(key, count)['automatic']:
            buffs.append(Buff(name=f"{key} {rule['pieces']}件套",
                              damage_types=rule['damage_types'], **rule['stats']))
    return buffs


def artifact_summary(build: ArtifactBuild) -> dict:
    build = _validated(build)
    mains = {}
    for piece in build.pieces:
        mains[piece.main_stat] = mains.get(piece.main_stat, 0) + piece.main_value
    return {**build.model_dump(), 'units': '百分比以百分数表示，其余为固定值',
            'main_stat_totals': mains,
            'set_effects': [set_effects(key, count) for key, count in build.sets.items()]}
