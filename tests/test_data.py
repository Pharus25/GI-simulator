import pytest
from pydantic import ValidationError

from gi_simulator import CharacterBuild, load_character, load_skill


def test_bundled_json_records_load_as_models():
    assert isinstance(load_character("amber"), CharacterBuild)
    assert load_skill("amber_charged_shot").multiplier == pytest.approx(1.24)


def test_model_validation_reports_invalid_values():
    with pytest.raises(ValidationError):
        CharacterBuild.model_validate({
            "element": "unknown", "base_attack": -1, "base_hp": 100, "base_defense": 100,
        })
