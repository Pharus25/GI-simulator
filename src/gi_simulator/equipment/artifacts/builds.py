"""Artifact construction, validation, and summaries."""
from decimal import Decimal
from fractions import Fraction

from gi_simulator.data.artifacts import FIVE_STAR_MAIN_STATS, SUBSTAT_AVERAGES, set_effects
from gi_simulator.models.artifacts import (
    ArtifactBuild, ArtifactPiece, MAIN_STATS, SUBSTATS, sum_stat_values, validate_stat_values,
)


def build_artifacts(config: ArtifactBuild | dict) -> ArtifactBuild:
    """Shared Python/JSON entry point; return a validated, independent build."""
    return ArtifactBuild.model_validate(config.model_dump() if isinstance(config, ArtifactBuild) else config)


def artifacts_from_pieces(*, pieces: list[ArtifactPiece | dict],
                          sets: dict[str | int, int] | None = None) -> ArtifactBuild:
    """Enter each equipped piece's actual main value and up to four substats."""
    return build_artifacts(dict(mode='pieces', pieces=pieces, sets={} if sets is None else sets))


def artifacts_from_totals(*, total_stats: dict[str, float],
                          sets: dict[str | int, int] | None = None) -> ArtifactBuild:
    """Combined artifact main/substats, excluding character, weapon and set bonuses."""
    return build_artifacts(dict(mode='totals', total_stats=total_stats, sets={} if sets is None else sets))


def artifacts_from_stats(*, main_stats: dict[str, str], substats: dict[str, float],
                         sets: dict[str | int, int] | None = None) -> ArtifactBuild:
    """Five +20 five-star mains and aggregate substats; 20 means 20 percent."""
    return build_artifacts(dict(mode='manual', main_stats=main_stats, substats=substats,
                                sets={} if sets is None else sets))


def artifacts_from_rolls(*, main_stats: dict[str, str], effective_stats: list[str] | tuple[str, ...],
                         total_rolls: int, weights: dict[str, float] | None = None,
                         sets: dict[str | int, int] | None = None) -> ArtifactBuild:
    """Allocate integer rolls by weight and construct the same shared build."""
    return build_artifacts(dict(mode='rolls', main_stats=main_stats, effective_stats=effective_stats,
                                total_rolls=total_rolls, weights=weights, sets={} if sets is None else sets))


def normalize_artifact_input(data):
    """Expand authoring inputs once; never construct an ArtifactBuild recursively."""
    if not isinstance(data, dict):
        return data
    if {'main_stats', 'effective_stats', 'total_rolls', 'weights'} & data.keys():
        mode = data.get('mode', 'manual')
        if mode not in ('manual', 'rolls'):
            raise ValueError('main_stats requires manual or rolls mode')
        required = {'main_stats', 'effective_stats', 'total_rolls'} if mode == 'rolls' else {'main_stats', 'substats'}
        allowed = required | {'mode', 'sets'} | ({'weights'} if mode == 'rolls' else set())
        if data.keys() - allowed:
            raise ValueError(f'Unexpected {mode} artifact fields: {sorted(data.keys() - allowed)}')
        if required - data.keys():
            raise ValueError(f'Missing {mode} artifact fields: {sorted(required - data.keys())}')
        expanded = dict(mode=mode, pieces=_main_pieces(data['main_stats']), sets=data.get('sets', {}))
        if mode == 'rolls':
            expanded['substats'], expanded['roll_counts'] = _allocate_rolls(
                data['effective_stats'], data['total_rolls'], data.get('weights'))
        else:
            expanded['substats'] = data['substats']
        return expanded
    if data.get('mode') in ('pieces', 'enka') and 'substats' not in data:
        raw_pieces = data.get('pieces', [])
        if isinstance(raw_pieces, (list, tuple)):
            pieces = [ArtifactPiece.model_validate(piece.model_dump() if isinstance(piece, ArtifactPiece) else piece)
                      for piece in raw_pieces]
            return {**data, 'pieces': pieces, 'substats': sum_stat_values(piece.substats for piece in pieces)}
    return data


def _main_pieces(main_stats):
    if not isinstance(main_stats, dict) or set(main_stats) != {'sands', 'goblet', 'circlet'}:
        raise ValueError('main_stats must explicitly specify sands, goblet and circlet')
    selected = {'flower': 'flat_hp', 'feather': 'flat_attack', **main_stats}
    pieces = []
    for slot, stat in selected.items():
        if not isinstance(stat, str) or stat not in MAIN_STATS[slot]:
            raise ValueError(f'Invalid {slot} main stat: {stat}')
        pieces.append(ArtifactPiece(slot=slot, main_stat=stat, main_value=FIVE_STAR_MAIN_STATS[stat]))
    return pieces


def _allocate_rolls(effective_stats, total_rolls, weights):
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
    return substats, counts


def validated_artifact_build(build: ArtifactBuild) -> ArtifactBuild:
    """Return a validated copy with canonical set keys and piece counts."""
    # Lists and dictionaries can be mutated without triggering assignment validation.
    return build_artifacts(build)


def artifact_summary(build: ArtifactBuild) -> dict:
    build = validated_artifact_build(build)
    return {**build.model_dump(), 'units': '百分比以百分数表示，其余为固定值',
            'main_stat_totals': build.main_stat_totals,
            'stat_totals': build.stat_totals,
            'set_effects': [set_effects(key, count) for key, count in build.sets.items()]}
