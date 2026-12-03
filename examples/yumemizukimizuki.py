"""梦见月瑞希：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.yumemizukimizuki import CHARACTER_ID, cast_burst, cast_cloud, cast_skill, cast_snack


def main():
    mizuki = PartyMember(character=load_character('yumemizukimizuki', level=90, ascension=6), constellation=2)
    xiangling = PartyMember(character=load_character('xiangling', level=90, ascension=6), constellation=6)

    # 1. 单步显式：秋沙歌枕巡礼进入梦浮 -> 一次持续攻击 -> 安乐秘汤疗法 -> 拾取一枚点心
    req = ActionRequest(party=[mizuki, xiangling], caster_index=0, active_index=0, action=cast_skill())
    res = calculate_action(req)
    req = apply_action_result(req, res)
    state = req.character_states[CHARACTER_ID]
    res_cloud = calculate_action(req.model_copy(update={'action': cast_cloud()}))
    req = apply_action_result(req, res_cloud)
    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_q)
    res_snack = calculate_action(req.model_copy(update={'action': cast_snack(), 'active_index': 1}))
    print(
        f'战技：{res.damages[0].expected:.1f}，梦浮：{state.dreamdrifter_active}'
        f'（二命队友元素伤害 +{state.c2_bonus:.2f}%），'
        f'持续攻击：{res_cloud.damages[0].expected:.1f}，'
        f'爆发：{res_q.damages[0].expected:.1f}，点心冲击波：{res_snack.damages[0].expected:.1f}'
    )

    # 2. 按帧战斗：梦见月瑞希 + 香菱 + 班尼特 + 行秋（梦浮扩散）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('yumemizukimizuki'), constellation=0),
            PartyMember(character=load_character('xiangling'), constellation=6),
            PartyMember(character=load_character('bennett'), constellation=6),
            PartyMember(character=load_character('xingqiu'), constellation=6),
        ],
        equipment_states={'yumemizukimizuki': {'energy': 60}, 'xiangling': {'energy': 80},
                          'bennett': {'energy': 60}, 'xingqiu': {'energy': 80}},
        rotations=[Rotation(steps=[
            Swap(actor='bennett'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Swap(actor='xingqiu'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='xiangling'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Swap(actor='yumemizukimizuki'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Wait(frames=600),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    swirls = sum(e.details['amount'] for e in battle.logs
                 if e.kind == 'damage' and e.details.get('reaction') == 'swirl')
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，'
          f'扩散：{swirls:.1f}，总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
