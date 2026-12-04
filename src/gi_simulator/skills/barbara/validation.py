"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (A1_STAMINA_REDUCTION, A4_MAX_EXTENSIONS, C1_ENERGY, C1_INTERVAL_SECONDS,
                         C2_COOLDOWN_REDUCTION, C2_HYDRO_BONUS, C4_ENERGY, C4_MAX_ENERGY_PER_CA,
                         C6_COOLDOWN_MINUTES, CONSTELLATION_NAMES, DEFINITION, ENERGY_MAX, SKILL_HIT_HEAL_CHARGED_MULT,
                         TALENT_NAMES, TERMS)

KEY = "barbara"


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f"{KEY} {name} now varies by talent level; review mechanics")
    if expected is not None and values[0] != expected:
        raise ValueError(f"{KEY} {name} changed upstream: {values[0]!r} (expected {expected!r})")
    return values[0]


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]["description"]]
    if missing:
        raise ValueError(f"{KEY} {part} description no longer mentions {missing}")


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json("stats/talents.json", directory)[KEY]
    skill, burst = values["combat2"], values["combat3"]
    validate_skill_arrays({
        **{f"combat2.{k}": v for k, v in skill.items()},
        **{f"combat3.{k}": v for k, v in burst.items()},
    })
    _constant(skill["param6"], "skill duration", 15)
    _constant(skill["param7"], "skill cooldown", 32)
    _constant(burst["param3"], "burst cooldown", 20)
    _constant(burst["param4"], "burst energy", ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f"ChineseSimplified/talents/{KEY}.json", directory)
    _mentions(talents, "combat2", (f"{SKILL_HIT_HEAL_CHARGED_MULT}倍回复量",))
    _mentions(talents, "passive1", (f"{A1_STAMINA_REDUCTION}%",))
    _mentions(talents, "passive2", ("1秒", f"{A4_MAX_EXTENSIONS}秒"))
    constellations = read_json(f"ChineseSimplified/constellations/{KEY}.json", directory)
    _mentions(constellations, "c1", (f"{C1_INTERVAL_SECONDS}秒", f"{C1_ENERGY}点"))
    _mentions(constellations, "c2", (f"{C2_COOLDOWN_REDUCTION}%", f"{C2_HYDRO_BONUS}%"))
    _mentions(constellations, "c4", (f"{C4_ENERGY}点", f"{C4_MAX_ENERGY_PER_CA}点"))
    _mentions(constellations, "c6", (f"{C6_COOLDOWN_MINUTES}分钟",))
