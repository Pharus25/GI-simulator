"""Run with python -m examples.jean. 显式动作由调用方推进领域判定；最后一段用按帧战斗自动调度（含领域的自身扩散）。"""
from gi_simulator import (
    ActionRequest, PartyMember, BattleRequest, Rotation, ActionCommand, Swap, Wait,
    load_character, artifacts_from_stats, calculate_action, apply_action_result, simulate_battle,
)
from gi_simulator.models.actions import HitContext
from gi_simulator.skills.jean import actions as jean
from gi_simulator.skills.jean.models import JeanHitInputs

JEAN_ID = 10000003


def step(request, action, **kwargs):
    request.action = action
    for key, value in kwargs.items():
        setattr(request, key, value)
    result = calculate_action(request, print_buffs=True)
    request = apply_action_result(request, result)
    request.hit_contexts = None
    return request


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='anemo_damage_bonus', circlet='crit_damage'),
        substats={'attack_percent': 20, 'energy_recharge': 30, 'crit_damage': 40}, sets={'viridescentvenerer': 4})
    party = [PartyMember(character=load_character('jean'), constellation=4, artifacts=artifacts),
             PartyMember(character=load_character('xiangling')), PartyMember(character=load_character('bennett')),
             PartyMember(character=load_character('xingqiu'))]
    request = ActionRequest(action=jean.cast_skill(), party=party)
    request = step(request, jean.cast_skill(hold=60))   # 一命需长按至少 60 帧（本例 4 命）
    request = step(request, jean.cast_burst(enter=2))   # 四命：领域内敌人风元素抗性 -40%；突破四恢复 16 点能量
    request = step(request, jean.cast_field_tick())      # 领域展开：全队治疗
    request = step(request, jean.cast_field_tick())      # 持续治疗当前场上角色
    # 突破一：普攻命中的 50% 几率治疗由调用方确认。
    request = step(request, jean.cast_normal_attack(1),
                   hit_contexts=[HitContext(character_inputs={JEAN_ID: JeanHitInputs(a1_heal=True)})])

    battle = simulate_battle(BattleRequest(
        party=party, equipment_states={'jean': {'energy': 80}},
        rotations=[Rotation(steps=[
            # 班尼特领域给场上角色附着火元素，琴领域每秒扩散它（gcsim 的自身扩散），翠绿之影降低火元素抗性。
            Swap(actor='bennett'), ActionCommand(action='burst'), Swap(actor='xiangling'), ActionCommand(action='burst'),
            Swap(actor='jean'), ActionCommand(action='skill[hold=60]'), ActionCommand(action='burst[enter=2]'),
            ActionCommand(action='normal'), ActionCommand(action='normal'), Wait(frames=600),
        ])]))
    print('按帧战斗:', battle.completed, battle.error or '')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.0f}')


if __name__ == '__main__':
    main()
