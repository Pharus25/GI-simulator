"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    CONSTELLATION_NAMES,
    DEFINITION,
    MANIFEST_GALE_DURATION_SECONDS,
    PARTICLE_ICD_SECONDS,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'faruzan',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    if DEFINITION.named_parameter('manifest_gale_duration', 1, directory=directory) != MANIFEST_GALE_DURATION_SECONDS:
        raise ValueError('faruzan manifest_gale_duration mismatch')
    if DEFINITION.named_parameter('particle_cooldown', 1, directory=directory) != PARTICLE_ICD_SECONDS:
        raise ValueError('faruzan particle_cooldown mismatch')
    if DEFINITION.named_parameter('anemo_damage_bonus', 10, directory=directory) <= 0:
        raise ValueError('faruzan anemo_damage_bonus must be positive')
    if DEFINITION.named_parameter('anemo_res_shred', 10, directory=directory) != 0.3:
        raise ValueError('faruzan anemo_res_shred mismatch')
    if DEFINITION.named_parameter('burst_energy', 1, directory=directory) != 80:
        raise ValueError('faruzan burst_energy mismatch')
