"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names("mika", directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    # 校验 extra_parameters 与能量/持续时间/冷却等关键数值存在且合法
    for name in (
        "skill_atk_spd", "skill_duration", "skill_cooldown",
        "burst_heal_flat", "burst_heal_percent",
        "eagleplume_heal_flat", "eagleplume_heal_percent",
        "eagleplume_interval", "eagleplume_duration",
        "burst_cooldown", "burst_energy",
    ):
        value = DEFINITION.named_parameter(name, 10, directory=directory)
        if value <= 0:
            raise ValueError(f"mika.{name} must be positive, got {value!r}")
