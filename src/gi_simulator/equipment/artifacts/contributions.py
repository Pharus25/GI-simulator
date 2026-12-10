"""Convert artifact panel contributions for a fixed character/weapon setup."""
import math

from enka.enums.gi import FightPropType
from enka.models.gi import Character

from gi_simulator.models.artifacts import (
    ArtifactBuild, SUBSTATS, TOTAL_STATS, validate_artifact_target, validate_stat_values,
)
from gi_simulator.models.weapons import WeaponBuild
from .builds import artifacts_from_stats


CONTRIBUTION_STATS = (TOTAL_STATS - {
    'flat_hp', 'flat_attack', 'flat_defense', 'hp_percent', 'attack_percent', 'defense_percent',
}) | {'hp', 'attack', 'defense'}


def artifacts_from_contributions(*, character: Character, main_stats: dict[str, str],
                                 contributions: dict[str, float], weapon: WeaponBuild | None = None,
                                 sets: dict[str | int, int] | None = None) -> ArtifactBuild:
    """Import artifact-only panel increases, including mains but excluding set effects.

    HP/ATK/DEF already include percentage conversion. Preserve the selected mains
    and represent the unknown substat split as equivalent flat values. The result
    applies only to this character's base stats and weapon; it cannot reconstruct
    the original substat rolls or predict a different character/weapon setup.
    """
    from gi_simulator.engine.stats import fight_value
    from gi_simulator.equipment.weapons.builds import weapon_stats

    validate_stat_values(contributions, CONTRIBUTION_STATS)
    mains = artifacts_from_stats(main_stats=main_stats, substats={})
    validate_artifact_target(character, mains)
    final_props = {FightPropType.FIGHT_PROP_MAX_HP, FightPropType.FIGHT_PROP_CUR_ATTACK,
                   FightPropType.FIGHT_PROP_CUR_DEFENSE}
    if getattr(character, 'weapon', None) is not None or final_props & character.stats.keys():
        raise ValueError('Panel contributions require a base character from load_character(), with weapon supplied separately')
    bases = {
        'hp': fight_value(character, FightPropType.FIGHT_PROP_BASE_HP),
        'attack': fight_value(character, FightPropType.FIGHT_PROP_BASE_ATTACK)
                  + weapon_stats(character, weapon).get('base_attack', 0),
        'defense': fight_value(character, FightPropType.FIGHT_PROP_BASE_DEFENSE),
    }
    if any(not math.isfinite(value) or value <= 0 for value in bases.values()):
        raise ValueError('Panel contributions require finite positive base HP, attack and defense')
    main_values = mains.main_stat_totals
    required = {key: value for key, value in main_values.items() if key in CONTRIBUTION_STATS}
    required.update({key: main_values.get(f'flat_{key}', 0) + base * (main_values.get(f'{key}_percent', 0) / 100)
                     for key, base in bases.items()})
    missing = {key for key, value in required.items() if value and key not in contributions}
    if missing:
        raise ValueError(f'Contributions must include the selected main stats: {sorted(missing)}')
    substats = {}
    for key, value in contributions.items():
        remainder = value - required.get(key, 0)
        if math.isclose(remainder, 0, abs_tol=1e-9):
            remainder = 0
        if remainder < 0:
            raise ValueError(f'{key} contribution is smaller than the selected main stats')
        stat = f'flat_{key}' if key in bases else key
        if stat in SUBSTATS:
            substats[stat] = remainder
        elif remainder:
            raise ValueError(f'{key} contribution cannot be supplied by the selected main stats')
    return artifacts_from_stats(main_stats=main_stats, substats=substats, sets=sets)
