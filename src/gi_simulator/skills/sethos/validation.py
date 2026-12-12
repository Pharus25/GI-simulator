"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS

# 帧表里写成常量的数值随上游变化时在此报错。
EXPECTED = {"skill_energy": 12, "skill_cooldown": 8, "burst_duration": 8, "burst_cooldown": 15, "burst_energy": 60}


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names("sethos", directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    for level in range(1, 16):
        for name, expected in EXPECTED.items():
            value = DEFINITION.named_parameter(name, level, directory=directory)
            if value != expected:
                raise ValueError(f"sethos.{name} must be {expected}, got {value!r}")
        for name in ("shadowpiercing_mastery", "dusk_bolt_mastery"):
            if DEFINITION.named_parameter(name, level, directory=directory) <= 0:
                raise ValueError(f"sethos.{name} must be positive")
