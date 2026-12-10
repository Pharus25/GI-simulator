"""优菈：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.eula import (
    CHARACTER_ID,
    cast_burst,
    cast_lightfall_sword,
    cast_skill,
    cast_skill_hold,
)


def main():
    eula = PartyMember(character=load_character('eula', level=90, ascension=6), constellation=1)
    # 1. 单步显式：点按战技 + 施放爆发（突破四再得 1 层冷酷之心）+ 长按战技（2 柄冰涡之剑 + 残缺光降之剑 + 一命物伤）
    req_e = ActionRequest(party=[eula], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req_e)
    req_q = apply_action_result(req_e, res_e).model_copy(update={'action': cast_burst()})
    res_q = calculate_action(req_q)
    req_hold = apply_action_result(req_q, res_q).model_copy(update={'action': cast_skill_hold()})
    res_hold = calculate_action(req_hold)
    print(
        f'冰潮的涡旋点按（期望）：{res_e.damages[0].expected:.1f}，'
        f'爆发后冷酷之心：{res_q.character_states[CHARACTER_ID].grimheart_stacks} 层，'
        f'长按追击：{len(res_hold.followups)} 段'
    )

    # 2. 单步显式：引爆 14 层光降之剑
    req_lf = apply_action_result(req_hold, res_hold).model_copy(update={'action': cast_lightfall_sword(stacks=14)})
    res_lf = calculate_action(req_lf)
    print(f'光降之剑 14 层引爆（期望）：{res_lf.damages[0].expected:.1f}')

    # 3. 按帧战斗：雷电将军 + 申鹤 + 钟离 + 优菈（超导物理队）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('raidenshogun'), constellation=0),
            PartyMember(character=load_character('shenhe'), constellation=0),
            PartyMember(character=load_character('zhongli'), constellation=0),
            PartyMember(character=load_character('eula'), constellation=0),
        ],
        equipment_states={'raidenshogun': {'energy': 90}, 'shenhe': {'energy': 80}, 'eula': {'energy': 80}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='zhongli'),
            ActionCommand(action='skill_hold[nostele=1]'),
            Swap(actor='shenhe'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='eula'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='skill_hold'),
            ActionCommand(action='dash'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Wait(frames=60),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
