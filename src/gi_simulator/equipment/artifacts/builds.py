"""Artifact construction, validation, and summaries."""

from gi_simulator.data.artifacts import FIVE_STAR_MAIN_STATS, set_effects
from gi_simulator.models.artifacts import ArtifactBuild, ArtifactPiece, MAIN_STATS, sum_stat_values


def build_artifacts(config: ArtifactBuild | dict) -> ArtifactBuild:
    """Shared Python/JSON entry point; return a validated, independent build."""
    return ArtifactBuild.model_validate(config.model_dump() if isinstance(config, ArtifactBuild) else config)


def artifacts_from_totals(*, total_stats: dict[str, float],
                          sets: dict[str | int, int] | None = None) -> ArtifactBuild:
    """Combined artifact main/substats, excluding character, weapon and set bonuses."""
    return build_artifacts(dict(mode='totals', total_stats=total_stats, sets={} if sets is None else sets))


def artifacts_from_stats(*, main_stats: dict[str, str], substats: dict[str, float],
                         sets: dict[str | int, int] | None = None) -> ArtifactBuild:
    """Five +20 five-star mains and aggregate substats; 20 means 20 percent."""
    return build_artifacts(dict(mode='manual', main_stats=main_stats, substats=substats,
                                sets={} if sets is None else sets))


def normalize_artifact_input(data):
    """Expand authoring inputs once; never construct an ArtifactBuild recursively."""
    if not isinstance(data, dict):
        return data
    if 'main_stats' in data:
        mode = data.get('mode', 'manual')
        if mode != 'manual':
            raise ValueError('main_stats requires manual mode')
        required = {'main_stats', 'substats'}
        allowed = required | {'mode', 'sets'}
        if data.keys() - allowed:
            raise ValueError(f'Unexpected manual artifact fields: {sorted(data.keys() - allowed)}')
        if required - data.keys():
            raise ValueError(f'Missing manual artifact fields: {sorted(required - data.keys())}')
        return dict(mode=mode, pieces=_main_pieces(data['main_stats']), sets=data.get('sets', {}),
                    substats=data['substats'])
    if data.get('mode') == 'enka' and 'substats' not in data:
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


def artifact_summary(build: ArtifactBuild) -> dict:
    return {**build.model_dump(), 'units': '百分比以百分数表示，其余为固定值',
            'main_stat_totals': build.main_stat_totals,
            'stat_totals': build.stat_totals,
            'set_effects': [set_effects(key, count) for key, count in build.sets.items()]}
