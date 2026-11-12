"""Artifact construction, validation, and summaries."""
from decimal import Decimal
from fractions import Fraction

from gi_simulator.data.artifacts import FIVE_STAR_MAIN_STATS, SUBSTAT_AVERAGES, normalize_sets, set_effects
from gi_simulator.models.artifacts import ArtifactBuild, ArtifactPiece, MAIN_STATS, SUBSTATS, validate_stat_values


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


def validated_artifact_build(build: ArtifactBuild) -> ArtifactBuild:
    """Return a validated copy with canonical set keys and piece counts."""
    # Lists and dictionaries can be mutated without triggering assignment validation.
    checked = ArtifactBuild.model_validate(build.model_dump())
    checked.sets = normalize_sets(checked.sets, max_pieces=len(checked.pieces))
    return checked


def artifact_summary(build: ArtifactBuild) -> dict:
    build = validated_artifact_build(build)
    mains = {}
    for piece in build.pieces:
        mains[piece.main_stat] = mains.get(piece.main_stat, 0) + piece.main_value
    return {**build.model_dump(), 'units': '百分比以百分数表示，其余为固定值',
            'main_stat_totals': mains,
            'set_effects': [set_effects(key, count) for key, count in build.sets.items()]}
