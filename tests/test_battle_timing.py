"""Packaged timing data and state-dependent selection."""
import json
from importlib.resources import files

import pytest

from gi_simulator.battle.timing import BUILTINS, resolve_timing
from gi_simulator.data import battle_timings
from gi_simulator.models.battle import ActionTiming, Swap
from gi_simulator.skills.furina.models import FurinaState


def test_packaged_timings_load_outside_repository(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    battle_timings.load_battle_timings.cache_clear()
    data = battle_timings.load_battle_timings()
    assert data.fps == 60
    assert Swap(actor='furina').frames == data.default_swap_frames == 12
    assert data.periods['escoffier.cold_storage'] == (148, 58.5)
    assert data.actions['skirk.burst_ruin'].hit_frames == [109, 111, 114, 125, 135, 158]
    assert data.actions['vodyanitsa.skill'].provisional
    assert data.actions['vodyanitsa.skill'].source


@pytest.mark.parametrize('field,value', [
    ('hit_frames', [20, 10]),
    ('duration_frames', -1),
    ('periodic_interval_frames', 0),
])
def test_invalid_timing_json_identifies_record(tmp_path, monkeypatch, field, value):
    raw = json.loads(files('gi_simulator.data').joinpath('battle_timings.json').read_text(encoding='utf-8'))
    raw['actions']['escoffier.skill'][field] = value
    (tmp_path / 'battle_timings.json').write_text(json.dumps(raw), encoding='utf-8')
    monkeypatch.setattr(battle_timings, 'files', lambda package: tmp_path)
    battle_timings.load_battle_timings.cache_clear()
    try:
        with pytest.raises(ValueError, match='battle_timings.json') as error:
            battle_timings.load_battle_timings()
        assert 'escoffier.skill' in str(error.value)
    finally:
        battle_timings.load_battle_timings.cache_clear()


def test_movement_variants_and_overrides_are_isolated():
    assert resolve_timing('furina', 'dash', {})[0].duration_frames == 30
    assert resolve_timing('skirk', 'dash', {})[0].duration_frames == 11
    assert resolve_timing('skirk', 'jump', {})[0].duration_frames == 30
    state = FurinaState(alignment='pneuma')
    original = BUILTINS['furina.skill_pneuma'].model_dump()
    selected, origins = resolve_timing('furina', 'skill', {}, state=state,
                                       instance=ActionTiming(duration_frames=65))
    assert selected.duration_frames == 65
    assert origins['duration_frames'] == 'instance'
    assert selected.hit_frames == [] and selected.cooldown_start_frame == 10
    selected.hit_frames.append(12)
    assert BUILTINS['furina.skill_pneuma'].model_dump() == original
    assert resolve_timing('furina', 'skill', {}, state=state)[0].duration_frames == 57
    assert resolve_timing('furina', 'skill', {})[0].hit_frames == [18]
