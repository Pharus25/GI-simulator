"""Load bundled JSON records into validated domain models."""

import json
from importlib.resources import files
from typing import Type, TypeVar

from pydantic import BaseModel

from gi_simulator.models import CharacterBuild, Skill

ModelT = TypeVar("ModelT", bound=BaseModel)


def _load_record(filename: str, key: str, model: Type[ModelT]) -> ModelT:
    path = files("gi_simulator").joinpath("data", filename)
    try:
        records = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Unable to load bundled data file: {}".format(filename)) from exc
    try:
        record = records[key]
    except KeyError as exc:
        raise KeyError("Unknown {} record: {}".format(filename, key)) from exc
    return model.model_validate(record)


def load_character(key: str) -> CharacterBuild:
    return _load_record("characters.json", key, CharacterBuild)


def load_skill(key: str) -> Skill:
    return _load_record("skills.json", key, Skill)
