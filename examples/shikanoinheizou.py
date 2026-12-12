"""Run with PYTHONPATH=src /Users/zhuze/miniconda3/envs/py312/bin/python -m examples.shikanoinheizou."""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.shikanoinheizou import actions as heizou
from gi_simulator.skills.shikanoinheizou.models import ShikanoinheizouInputs


def step(request, action):
    request.action = action
    result = calculate_action(request, print_buffs=True)
    return apply_action_result(request, result)


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='anemo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 20, 'crit_rate': 25, 'crit_damage': 50, 'elemental_mastery': 60},
        sets={'viridescentvenerer': 4},
    )
    party = [
        PartyMember(character=load_character('shikanoinheizou'), constellation=6, artifacts=artifacts),
        PartyMember(character=load_character('xingqiu'), constellation=6),
        PartyMember(character=load_character('fischl'), constellation=6),
    ]
    request = ActionRequest(action=heizou.cast_skill(), party=party)
    request.character_inputs[heizou.DEFINITION.character_id] = ShikanoinheizouInputs(declension_stacks=4)
    request = step(request, heizou.cast_skill())  # 4 层正论 + 六命双暴 + 突破二全队精通 +80

    battle = simulate_battle(
        BattleRequest(
            party=party,
            rotations=[
                Rotation(
                    steps=[
                        Swap(actor='xingqiu'),
                        ActionCommand(action='skill'),
                        Swap(actor='shikanoinheizou'),  # 一命：登场攻速 +15% 并获得 1 层变格
                        ActionCommand(action='burst'),  # 聚风蹴 + 聚风真眼（水）+ 四命回能 9 点
                        ActionCommand(action='skill_hold'),  # 长按蓄力至 4 层正论
                        ActionCommand(action='normal'),
                        ActionCommand(action='normal'),
                        ActionCommand(action='charged_attack'),
                        Wait(frames=60),
                    ]
                )
            ],
        )
    )
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
