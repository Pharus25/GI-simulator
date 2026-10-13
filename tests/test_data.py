import pytest
from pydantic import ValidationError

from enka.enums.gi import Element
from gi_simulator import Skill, load_skill


def test_bundled_skill_json_loads_as_model():
    skill = load_skill("amber_charged_shot")
    assert isinstance(skill, Skill)
    assert skill.multiplier == pytest.approx(1.24)
    assert skill.element == Element.PYRO


def test_skill_model_validation_reports_invalid_multiplier():
    with pytest.raises(ValidationError):
        Skill(name="Invalid", multiplier=-1, element=Element.PYRO)
