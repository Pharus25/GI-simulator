"""Validated built-in battle timing data shipped with the Python package."""
from functools import cache
from importlib.resources import files

from gi_simulator.models.battle import BattleTimingData


@cache
def load_battle_timings() -> BattleTimingData:
    resource = files('gi_simulator.data').joinpath('battle_timings.json')
    try:
        return BattleTimingData.model_validate_json(resource.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise ValueError(f'Cannot load gi_simulator/data/battle_timings.json: {error}') from error
