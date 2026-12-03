"""赛诺：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    SkillAction,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.cyno import CHARACTER_ID, cast_burst, cast_mortuary_rite, cast_skill


def main():
    cyno = PartyMember(character=load_character('cyno', level=90, ascension=6), constellation=0)
    fischl = PartyMember(character=load_character('fischl', level=90, ascension=6), constellation=0)

    # 1. 单步显式：战技 -> 元素爆发进入启途誓使 -> 普攻 -> 末途真眼下冥祭（裁定 + 3 道渡荒之雷）
    req = ActionRequest(party=[cyno, fischl], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_q)

    res_n1 = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='cyno', character_id=CHARACTER_ID, key='normal_attack_1'),
    }))
    req = apply_action_result(req, res_n1)

    req.character_states[CHARACTER_ID].endseer = True
    res_mr = calculate_action(req.model_copy(update={'action': cast_mortuary_rite()}))
    req = apply_action_result(req, res_mr)

    print(
        f'战技：{res_e.damages[0].expected:.1f}，'
        f'启途誓使 N1：{res_n1.damages[0].expected:.1f}，'
        f'裁定冥祭（{len(res_mr.damages)} 段）：{sum(d.expected for d in res_mr.damages):.1f}'
    )

    # 2. 按帧战斗：赛诺 + 菲谢尔 + 纳西妲 + 白术（超激化队）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('cyno'), constellation=0),
            PartyMember(character=load_character('fischl'), constellation=0),
            PartyMember(character=load_character('nahida'), constellation=0),
            PartyMember(character=load_character('baizhu'), constellation=0),
        ],
        equipment_states={'cyno': {'energy': 80}, 'fischl': {'energy': 60},
                          'nahida': {'energy': 50}, 'baizhu': {'energy': 80}},
        rotations=[Rotation(steps=[
            Swap(actor='nahida'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='fischl'),
            ActionCommand(action='skill'),
            Swap(actor='baizhu'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='cyno'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Wait(frames=120),
            ActionCommand(action='skill'),
            Wait(frames=60),
        ])],
    ))
    print(f'按帧战斗：总伤害 {battle.total_damage:.1f}，用时 {battle.duration_frames / 60:.2f} 秒')


if __name__ == '__main__':
    main()
