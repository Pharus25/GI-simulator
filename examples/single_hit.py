"""Load a bundled local character and calculate one damage instance."""

from gi_simulator import (
    Buff,
    Enemy,
    Reaction,
    SimulationRequest,
    Team,
    calculate_damage,
    load_character,
    load_skill,
)


def main() -> None:
    character = load_character("sample_pyro")
    skill = load_skill("sample_pyro_skill")
    request = SimulationRequest(
        character=character,
        skill=skill,
        team=Team(buffs=[Buff(name="队伍攻击力加成", attack_percent=0.2)]),
        enemy=Enemy(level=90, resistance=0.1),
        reaction=Reaction.VAPORIZE,
    )

    result = calculate_damage(request)
    print(f"角色：{character.name}({character.element.value})")
    print(result.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
