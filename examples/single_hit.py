from gi_simulator import (
    Buff, Enemy, Reaction, SimulationRequest, Team, calculate_damage,
    load_character, load_skill,
)

request = SimulationRequest(
    character=load_character("amber"),
    skill=load_skill("amber_charged_shot"),
    team=Team(buffs=[Buff(name="攻击力加成", attack_percent=0.2, damage_bonus=0.15)]),
    enemy=Enemy(level=90, resistance=0.1),
    reaction=Reaction.VAPORIZE,
)
result = calculate_damage(request)
print("Non-critical: {:.1f}".format(result.non_critical))
print("Critical: {:.1f}".format(result.critical))
print("Expected: {:.1f}".format(result.expected))
print(result.breakdown.model_dump())
