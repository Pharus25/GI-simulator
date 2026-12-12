"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS

# 帧表里写成常量的数值（冷却、能量）与水波次数随上游变化时在此报错。
EXPECTED = {"skill_tap_cooldown": 6, "skill_hold_cooldown": 9, "burst_cooldown": 15, "burst_energy": 60, "wave_count": 3}


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names("candace", directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    for level in range(1, 16):
        for name, expected in EXPECTED.items():
            value = DEFINITION.named_parameter(name, level, directory=directory)
            if value != expected:
                raise ValueError(f"candace.{name} must be {expected}, got {value!r}")
        for name in ("shield_hp_ratio", "shield_flat", "burst_duration", "crown_damage_bonus"):
            if DEFINITION.named_parameter(name, level, directory=directory) <= 0:
                raise ValueError(f"candace.{name} must be positive")
