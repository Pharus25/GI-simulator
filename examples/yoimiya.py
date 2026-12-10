"""宵宫：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.yoimiya import (
    CHARACTER_ID,
    cast_burst,
    cast_normal_attack,
    cast_skill,
)


def main():
    yoi = PartyMember(character=load_character('yoimiya', level=90, ascension=6), constellation=0)
    zl = PartyMember(character=load_character('zhongli', level=90, ascension=6), constellation=0)

    # 1. 单步显式：施放焰硝庭火舞 -> 一段至五段炽焰箭（叠加袖火百景图）-> 施放琉金云间草（突破四给队友攻击力）
    req = ActionRequest(party=[yoi, zl], caster_index=0, active_index=0, action=cast_skill())
    res = calculate_action(req)
    req = apply_action_result(req, res)
    total_na = 0.0
    for step in range(1, 6):
        req = req.model_copy(update={'action': cast_normal_attack(step)})
        res = calculate_action(req)
        total_na += sum(d.expected for d in res.damages)
        req = apply_action_result(req, res)
    req_q = req.model_copy(update={'action': cast_burst()})
    res_q = calculate_action(req_q)
    a4 = next(e for e in res_q.applied_effects if e.effect_id == 'yoimiya.a4')
    print(
        f'五段炽焰箭总伤（期望）：{total_na:.1f}，'
        f'袖火百景图：{req.character_states[CHARACTER_ID].a1_stacks} 层，'
        f'琉金云间草（期望）：{res_q.damages[0].expected:.1f}，'
        f'炎昼风物诗队友攻击力：+{a4.buff.attack_percent * 100:.0f}%'
    )

    # 2. 按帧战斗：钟离 + 夜兰 + 班尼特 + 宵宫（蒸发队）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('zhongli'), constellation=0),
            PartyMember(character=load_character('yelan'), constellation=0),
            PartyMember(character=load_character('bennett'), constellation=5),
            PartyMember(character=load_character('yoimiya'), constellation=0),
        ],
        equipment_states={'yelan': {'energy': 70}, 'bennett': {'energy': 60}, 'yoimiya': {'energy': 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill_hold[nostele=1]'),
            Swap(actor='yelan'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='bennett'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='yoimiya'),
            ActionCommand(action='skill'),
            *[ActionCommand(action='normal') for _ in range(15)],
            ActionCommand(action='burst'),
            Swap(actor='yelan'),
            ActionCommand(action='skill'),
            Wait(frames=60),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
