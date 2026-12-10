"""Run with python -m examples.chasca. 显式动作由调用方给出弹匣（不给时按队伍顺序确定性装填）；最后一段用按帧战斗自动调度。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.chasca import actions as chasca
from gi_simulator.skills.chasca.mechanics import load_magazine
from gi_simulator.skills.chasca.models import ChascaInputs

CHASCA_ID = 10000104
TEAM = ('bennett', 'furina', 'citlali')


def party(artifacts):
    return [PartyMember(character=load_character('chasca'), artifacts=artifacts),
            *(PartyMember(character=load_character(key)) for key in TEAM)]


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='anemo_damage_bonus', circlet='crit_rate'),
        substats={'attack_percent': 20, 'crit_rate': 30, 'crit_damage': 80}, sets={'obsidiancodex': 4})
    request = ActionRequest(action=chasca.cast_skill(), party=party(artifacts))
    request = apply_action_result(request, calculate_action(request))
    print('确定性弹匣（装填顺序）:', load_magazine(request))
    # 指定本次多重瞄准的弹匣：后装填的先发射。
    inputs = ChascaInputs(magazine=['anemo', 'anemo', 'cryo', 'hydro', 'cryo', 'pyro'])
    request = request.model_copy(update={'action': chasca.cast_volley(), 'character_inputs': {CHASCA_ID: inputs}})
    result = calculate_action(request)
    for i, damage in enumerate(result.damages, 1):
        print(f'  第 {i} 发: {damage.expected:.0f}')

    # 按帧战斗：弹匣随机装填，夜魂值耗尽时最后一次长按只发射已装填的子弹，之后下坠落地。
    battle = simulate_battle(BattleRequest(
        party=party(artifacts), damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'), *[ActionCommand(action='charged_attack') for _ in range(5)],
            ActionCommand(action='burst'), Wait(frames=60),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
