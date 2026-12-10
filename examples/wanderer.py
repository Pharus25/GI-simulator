"""流浪者：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.wanderer import (
    CHARACTER_ID,
    WandererInputs,
    cast_burst,
    cast_skill,
    cast_skill_exit,
    cast_low_plunge,
)


def main():
    wanderer = PartyMember(character=load_character('wanderer', level=90, ascension=6), constellation=0)
    bennett = PartyMember(character=load_character('bennett', level=90, ascension=6), constellation=1)

    # 1. 单步显式：战技吸收火元素进入优风倾姿 -> 空居·不生断 -> 主动退出 -> 低空下落
    req = ActionRequest(
        party=[wanderer, bennett],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        character_inputs={CHARACTER_ID: WandererInputs(absorb_elements=('pyro',))},
    )
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_n1 = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='wanderer', character_id=CHARACTER_ID, key='windfavored_normal_1'),
    }))
    req = apply_action_result(req, res_n1)

    res_exit = calculate_action(req.model_copy(update={'action': cast_skill_exit()}))
    req = apply_action_result(req, res_exit)

    res_plunge = calculate_action(req.model_copy(update={'action': cast_low_plunge(collision=1)}))
    req = apply_action_result(req, res_plunge)

    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_q)

    print(
        f'战技：{res_e.damages[0].expected:.1f}，'
        f'空居·不生断 N1（火+30%攻）：{res_n1.damages[0].expected:.1f}，'
        f'低空下落（含碰撞）：{sum(d.expected for d in res_plunge.damages):.1f}，'
        f'爆发 5 段：{sum(d.expected for d in res_q.damages):.1f}'
    )

    # 2. 按帧战斗：流浪者 + 班尼特 + 行秋 + 菲谢尔
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('wanderer'), constellation=0),
            PartyMember(character=load_character('bennett'), constellation=1),
            PartyMember(character=load_character('xingqiu'), constellation=0),
            PartyMember(character=load_character('fischl'), constellation=0),
        ],
        equipment_states={'wanderer': {'energy': 60}, 'bennett': {'energy': 60},
                          'xingqiu': {'energy': 80}, 'fischl': {'energy': 60}},
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='fischl'),
            ActionCommand(action='skill'),
            Swap(actor='bennett'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='wanderer'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='burst'),
            Wait(frames=60),
        ])],
    ))
    print(f'按帧战斗：总伤害 {battle.total_damage:.1f}，用时 {battle.duration_frames / 60:.2f} 秒')


if __name__ == '__main__':
    main()
