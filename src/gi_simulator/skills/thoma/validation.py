"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    A1_DURATION_SECONDS, A1_MAX_STACKS, A1_SHIELD_STRENGTH_PER_STACK, A4_HP_BONUS, C1_CD_REDUCTION_SECONDS,
    C2_EXTRA_DURATION_SECONDS, C4_ENERGY_RESTORE, C6_DAMAGE_BONUS, C6_DURATION_SECONDS, CONSTELLATION_NAMES,
    DEFINITION, TALENT_NAMES, TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names('thoma', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    assert DEFINITION.named_parameter('skill_shield_duration', 1, directory=directory) == 8
    assert DEFINITION.named_parameter('skill_cooldown', 1, directory=directory) == 15
    assert DEFINITION.named_parameter('burst_shield_duration', 1, directory=directory) == 8
    assert DEFINITION.named_parameter('collapse_interval', 1, directory=directory) == 1
    assert DEFINITION.named_parameter('burst_duration', 1, directory=directory) == 15
    assert DEFINITION.named_parameter('burst_cooldown', 1, directory=directory) == 20
    assert DEFINITION.named_parameter('burst_energy', 1, directory=directory) == 80
    assert DEFINITION.named_parameter('skill_shield_hp', 10, directory=directory) > 0
    assert DEFINITION.named_parameter('shield_cap_hp', 10, directory=directory) > 0
    assert DEFINITION.named_parameter('burst_shield_hp', 10, directory=directory) > 0
    assert A1_SHIELD_STRENGTH_PER_STACK == 5.0
    assert A1_MAX_STACKS == 5
    assert A1_DURATION_SECONDS == 6.0
    assert A4_HP_BONUS == 0.022
    assert C1_CD_REDUCTION_SECONDS == 3.0
    assert C2_EXTRA_DURATION_SECONDS == 3.0
    assert C4_ENERGY_RESTORE == 15.0
    assert C6_DAMAGE_BONUS == 15.0
    assert C6_DURATION_SECONDS == 6.0
