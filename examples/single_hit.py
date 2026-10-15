"""Load a bundled local character and calculate one damage instance."""

from gi_simulator import (
    Buff,
    Enemy,
    Reaction,
    SimulationRequest,
    Team,
    Element,
    calculate_damage,
    load_character,
    load_skill,
)

from enka.enums.gi import Element


def main() -> None:
    character = load_character("sample_pyro")
    skill = load_skill("sample_pyro_skill")
    request = SimulationRequest(
        character=character,
        skill=skill,
        team=Team(buffs=[Buff(name="队伍攻击力/冰元素伤害加成", attack_percent=20, elemental_damage_bonus={Element.CRYO: 20})]),
        enemy=Enemy(level=100, resistance=10),
        reaction=Reaction.VAPORIZE,
    )

    result = calculate_damage(request)
    print(f"角色：{character.name}({character.element.value})")
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
