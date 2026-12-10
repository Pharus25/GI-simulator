"""Run with python -m examples.klee. 演示可莉显式动作（砰砰、蹦蹦炸弹、轰轰火花、突破天赋与命座）与按帧战斗。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    HitContext, load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.klee import actions as klee
from gi_simulator.skills.klee.mechanics import expire_klee
from gi_simulator.skills.klee.models import KleeState


def step(request, action, **kwargs):
    request.action = action
    for key, value in kwargs.items():
        setattr(request, key, value)
    result = calculate_action(request, print_buffs=True)
    return apply_action_result(request, result)


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='pyro_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 20, 'crit_rate': 15, 'crit_damage': 40},
        sets={'crimsonwitchofflames': 4})
    party = [
        PartyMember(character=load_character('klee'), constellation=6, artifacts=artifacts),
        PartyMember(character=load_character('xiangling'), constellation=6),
        PartyMember(character=load_character('bennett'), constellation=5),
        PartyMember(character=load_character('kaedeharakazuha')),
    ]
    request = ActionRequest(action=klee.cast_skill(), party=party, character_states={'klee': KleeState(spark=True)})
    request = step(request, klee.cast_skill(bounce=2, mine=2))          # 蹦蹦炸弹 + 二命诡雷减防
    request = step(request, klee.cast_charged_attack(), hit_contexts=[HitContext(hit=True, critical=True)])  # 爆裂火花 + 突破四全队回能
    request = step(request, klee.cast_burst())                          # 轰轰火花 + 六命全队火伤
    request = step(request, klee.cast_burst_wave(hits=4))               # 一波轰轰火花
    request = step(request, klee.cast_c4_explosion())                   # 四命退场爆炸
    request = expire_klee(request, 'a4_icd')

    battle = simulate_battle(BattleRequest(
        party=party, equipment_states={'klee': {'energy': 60}, 'bennett': {'energy': 60}},
        rotations=[Rotation(steps=[
            Swap(actor='bennett'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor='kaedeharakazuha'), ActionCommand(action='skill'), ActionCommand(action='high_plunge'),
            Swap(actor='klee'), ActionCommand(action='skill[release=0]'), ActionCommand(action='burst'),
            ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
            ActionCommand(action='jump'), ActionCommand(action='skill'), Swap(actor='bennett'), Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
