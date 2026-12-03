"""埃洛伊：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.aloy import (
    CHARACTER_ID,
    advance_a4_stack,
    cast_burst,
    cast_normal_attack,
    cast_skill,
    expire,
)


def main():
    aloy = PartyMember(character=load_character('aloy', level=90, ascension=6), constellation=0)
    shenhe = PartyMember(character=load_character('shenhe', level=90, ascension=6), constellation=0)

    # 1. 单步显式：叠加 4 层线圈触发突破一并进入冰驰 -> 叠满突破四 -> 四段冰驰普攻与曙光预言
    req = ActionRequest(party=[aloy, shenhe], caster_index=0, active_index=0, action=cast_skill(bomblets=0))
    for _ in range(4):
        res = calculate_action(req)
        req = expire(apply_action_result(req, res), 'coil_icd').model_copy(update={'action': cast_skill(bomblets=0)})
    state = req.character_states[CHARACTER_ID]
    while advance_a4_stack(state):
        pass
    total_na = 0.0
    for step in range(1, 5):
        req = req.model_copy(update={'action': cast_normal_attack(step)})
        res = calculate_action(req)
        total_na += sum(d.expected for d in res.damages)
        req = apply_action_result(req, res)
    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    print(
        f'冰驰四段普攻总伤（期望）：{total_na:.1f}，'
        f'强力攻击：{state.a4_stacks} 层（+{state.a4_stacks * 3.5:.1f}% 冰伤），'
        f'曙光预言（期望）：{res_q.damages[0].expected:.1f}'
    )

    # 2. 按帧战斗：钟离 + 申鹤 + 班尼特 + 埃洛伊（融化爆发队）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('zhongli'), constellation=0),
            PartyMember(character=load_character('shenhe'), constellation=0),
            PartyMember(character=load_character('bennett'), constellation=5),
            PartyMember(character=load_character('aloy'), constellation=0),
        ],
        equipment_states={'shenhe': {'energy': 80}, 'bennett': {'energy': 60}, 'aloy': {'energy': 40}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill_hold[nostele=1]'),
            Swap(actor='shenhe'),
            ActionCommand(action='skill'),
            Swap(actor='bennett'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='aloy'),
            ActionCommand(action='skill[bomblets=3]'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='burst'),
            Wait(frames=60),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
