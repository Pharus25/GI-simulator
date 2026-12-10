"""Run with python -m examples.mona. 演示莫娜显式动作（水中幻愿、虚实流动、星命定轨泡影与星异、命座）与按帧战斗。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    HitContext, load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.mona import actions as mona
from gi_simulator.skills.mona.mechanics import expire_mona


def step(request, action, **kwargs):
    request.action = action
    for key, value in kwargs.items():
        setattr(request, key, value)
    result = calculate_action(request, print_buffs=True)
    return apply_action_result(request, result)


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='energy_recharge', goblet='hydro_damage_bonus', circlet='crit_damage'),
        substats={'energy_recharge': 50, 'attack_percent': 20, 'crit_rate': 15, 'crit_damage': 40},
        sets={'emblemofseveredfate': 4})
    party = [
        PartyMember(character=load_character('mona'), constellation=6, artifacts=artifacts),
        PartyMember(character=load_character('xiangling'), constellation=6),
        PartyMember(character=load_character('bennett'), constellation=5),
        PartyMember(character=load_character('kaedeharakazuha')),
    ]
    request = ActionRequest(action=mona.cast_skill(), party=party)
    request = step(request, mona.cast_skill())                          # 水中幻愿 4 段持续 + 爆裂
    request = step(request, mona.cast_burst())                          # 星命定轨施加泡影
    request = step(request, mona.cast_normal_attack(1), hit_contexts=[HitContext(hit=True)])  # 打破泡影 -> 星异 + 一命
    request = step(request, mona.cast_burst_explosion())                # 泡影破裂伤害
    request = expire_mona(request, 'omen')

    battle = simulate_battle(BattleRequest(
        party=party, equipment_states={'mona': {'energy': 60}, 'xiangling': {'energy': 80}, 'bennett': {'energy': 60}},
        rotations=[Rotation(steps=[
            Swap(actor='bennett'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor='mona'), ActionCommand(action='burst'), ActionCommand(action='skill'),
            Swap(actor='xiangling'), ActionCommand(action='burst'), ActionCommand(action='skill'),
            Swap(actor='mona'), ActionCommand(action='dash[f=180]'), ActionCommand(action='charged_attack'),
            ActionCommand(action='normal'), ActionCommand(action='normal'), Wait(frames=150),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
