"""阿贝多：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, PickUpCrystallize, Rotation, Swap, Wait,
    apply_action_result, calculate_action, load_character, simulate_battle,
)
from gi_simulator.skills.albedo import DEFINITION, burst, skill


def main():
    albedo = PartyMember(character=load_character('albedo', level=90, ascension=6), constellation=2)
    # 1. 单步显式：施放战技炼成阳华，再普攻触发刹那之花与二命生灭计数
    req_e = ActionRequest(party=[albedo], caster_index=0, active_index=0, action=skill(10))
    res_e = calculate_action(req_e)
    req_na = apply_action_result(req_e, res_e).model_copy(update={'action': DEFINITION.action('normal_attack_1', 10)})
    res_na = calculate_action(req_na)
    print(f'创生法·拟造阳华 初始（期望）：{res_e.damages[0].expected:.1f}，触发追击：{len(res_na.followups)} 朵刹那之花')

    # 2. 单步显式：施放诞生式·大地之潮（消耗二命生灭计数 + 7 朵生灭之花 + 突破四全队精通 +125）
    req_q = apply_action_result(req_na, res_na).model_copy(update={'action': burst(10)})
    res_q = calculate_action(req_q)
    print(f'诞生式·大地之潮 爆发（期望）：{res_q.damages[0].expected:.1f}，生成生灭之花：{len(res_q.followups)} 朵')

    # 3. 按帧战斗：钟离 + 行秋 + 胡桃 + 阿贝多（双岩蒸发）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('zhongli'), constellation=0),
            PartyMember(character=load_character('xingqiu'), constellation=6),
            PartyMember(character=load_character('albedo'), constellation=2),
            PartyMember(character=load_character('hutao'), constellation=0),
        ],
        equipment_states={'xingqiu': {'energy': 80}, 'albedo': {'energy': 40}, 'hutao': {'energy': 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill_hold'),
            Swap(actor='xingqiu'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='albedo'),
            ActionCommand(action='skill'),
            Swap(actor='hutao'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='jump'),
            ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='jump'),
            ActionCommand(action='burst'),
            Swap(actor='albedo'),
            ActionCommand(action='burst'),
            Wait(frames=200),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
