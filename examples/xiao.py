"""魈：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
    apply_action_result, calculate_action, initialize_health, load_character, simulate_battle,
)
from gi_simulator.skills.xiao import advance_a1, cast_burst, cast_high_plunge, cast_skill


def main():
    xiao = PartyMember(character=load_character('xiao', level=90, ascension=6), constellation=1)
    # 1. 单步显式：连续施放风轮两立叠突破四，再开靖妖傩舞推进突破一并打出高空下落（含碰撞）
    req_e1 = initialize_health(ActionRequest(party=[xiao], caster_index=0, active_index=0, action=cast_skill()))
    res_e1 = calculate_action(req_e1)
    req_e2 = apply_action_result(req_e1, res_e1).model_copy(update={'action': cast_skill()})
    res_e2 = calculate_action(req_e2)
    print(f'风轮两立 首次/二次（期望）：{res_e1.damages[0].expected:.1f} / {res_e2.damages[0].expected:.1f}')

    req_q = apply_action_result(req_e2, res_e2).model_copy(update={'action': cast_burst()})
    res_q = calculate_action(req_q)
    req_p = advance_a1(apply_action_result(req_q, res_q), steps=2).model_copy(
        update={'action': cast_high_plunge(collision=1)})
    res_p = calculate_action(req_p)
    print(f'靖妖傩舞 3 层突破一 高空下落（碰撞+坠地期望）：'
          f'{res_p.damages[0].expected:.1f} + {res_p.damages[1].expected:.1f}')

    # 2. 按帧战斗：钟离 + 芙宁娜 + 班尼特 + 魈（EEQ 预充能 + 持续下落与生命流失）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('zhongli'), constellation=0),
            PartyMember(character=load_character('furina'), constellation=0),
            PartyMember(character=load_character('bennett'), constellation=6),
            PartyMember(character=load_character('xiao'), constellation=0),
        ],
        equipment_states={'furina': {'energy': 60}, 'bennett': {'energy': 60}, 'xiao': {'energy': 70}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill_hold[nostele=1]'),
            Swap(actor='furina'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='bennett'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='xiao'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            ActionCommand(action='jump'),
            ActionCommand(action='high_plunge[collision=1]'),
            ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='jump'),
            ActionCommand(action='high_plunge[collision=1]'),
            ActionCommand(action='jump'),
            ActionCommand(action='high_plunge'),
            Wait(frames=120),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
