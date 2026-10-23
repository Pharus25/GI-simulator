"""Load a bundled local character and calculate one damage instance."""

from gi_simulator import (
    Buff,
    Enemy,
    SimulationRequest,
    Team,
    calculate_damage,
    load_character,
)
from gi_simulator.skills import escoffier


def main() -> None:
    character = load_character("escoffier", level=90, ascension=6)
    skill = escoffier.normal_attack_1(level=10)
    request = SimulationRequest(
        character=character,
        skill=skill,
        team=Team(buffs=[Buff(
            name="固定属性加成",
            flat_hp=4780,
            flat_attack=1444,
            flat_defense=16,
        )]),
        enemy=Enemy(level=110, resistance=10),
    )

    result = calculate_damage(request)
    print(f"角色：{character.name}({character.element.value})")
    print(result.to_display_json())


if __name__ == "__main__":
    main()
