"""Run with python -m examples.keqing. 演示刻晴显式动作（星斗归位两段、雷暴连斩、天街巡游、命座）与按帧战斗。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    Reaction, ReactionEvent, Element,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.skills.keqing import actions as keqing
from gi_simulator.skills.keqing.mechanics import expire_keqing


def step(request, action, **kwargs):
    request.action = action
    for key, value in kwargs.items():
        setattr(request, key, value)
    result = calculate_action(request, print_buffs=True)
    return apply_action_result(request, result)


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='electro_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 20, 'elemental_mastery': 80, 'crit_rate': 15, 'crit_damage': 40},
        sets={'thundersoother': 4})
    party = [
        PartyMember(character=load_character('keqing'), constellation=6, artifacts=artifacts),
        PartyMember(character=load_character('fischl'), constellation=6),
        PartyMember(character=load_character('nahida')),
        PartyMember(character=load_character('kaedeharakazuha')),
    ]
    request = ActionRequest(action=keqing.cast_skill(), party=party)
    request = step(request, keqing.cast_skill())              # 投出雷楔
    request = step(request, keqing.cast_skill())              # 再次施放斩击 + 一命 + 突破一附魔
    request = step(request, keqing.cast_normal_attack(1), combat_events=[
        ReactionEvent(source_id=10000042, reaction=Reaction.AGGRAVATE, elements=[Element.ELECTRO, Element.DENDRO])])
    request = step(request, keqing.cast_burst())              # 天街巡游 10 段 + 突破四
    request = expire_keqing(request, 'infusion')              # 附魔结束

    battle = simulate_battle(BattleRequest(
        party=party, equipment_states={'keqing': {'energy': 40}, 'nahida': {'energy': 50}},
        rotations=[Rotation(steps=[
            Swap(actor='nahida'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            Swap(actor='fischl'), ActionCommand(action='skill'),
            Swap(actor='kaedeharakazuha'), ActionCommand(action='skill'), ActionCommand(action='high_plunge'),
            Swap(actor='keqing'), ActionCommand(action='skill'), ActionCommand(action='burst'),
            ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='charged_attack'),
            ActionCommand(action='normal'), ActionCommand(action='charged_attack'), Wait(frames=120),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
