"""提纳里：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.tighnari import CHARACTER_ID, cast_burst, cast_charged_attack, cast_skill


def main():
    tighnari = PartyMember(character=load_character('tighnari', level=90, ascension=6), constellation=6)
    yae = PartyMember(character=load_character('yaemiko', level=90, ascension=6), constellation=0)

    # 1. 单步显式：识果种雷开启通塞识与二命 -> 发射花筥箭（含 4+1 枚藏蕴花矢、突破一）-> 造生缠藤箭（12 段、四命）
    req = ActionRequest(party=[tighnari, yae], caster_index=0, active_index=0, action=cast_skill())
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)
    state_e = req.character_states[CHARACTER_ID]

    res_ca = calculate_action(req.model_copy(update={'action': cast_charged_attack()}))
    req = apply_action_result(req, res_ca)
    state_ca = req.character_states[CHARACTER_ID]

    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_q)

    print(
        f'战技：{res_e.damages[0].expected:.1f}（通塞识 {state_e.wreath_arrows} 箭，二命：{state_e.c2}），'
        f'花筥箭+藏蕴花矢（{len(res_ca.damages)} 段）：{sum(d.expected for d in res_ca.damages):.1f}'
        f'（剩余 {state_ca.wreath_arrows} 箭，突破一：{state_ca.a1}），'
        f'爆发（{len(res_q.damages)} 段）：{sum(d.expected for d in res_q.damages):.1f}'
    )

    # 2. 按帧战斗：钟离 + 八重神子 + 纳西妲 + 提纳里（激化队）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('zhongli'), constellation=0),
            PartyMember(character=load_character('yaemiko'), constellation=0),
            PartyMember(character=load_character('nahida'), constellation=0),
            PartyMember(character=load_character('tighnari'), constellation=0),
        ],
        equipment_states={'zhongli': {'energy': 40}, 'yaemiko': {'energy': 90},
                          'nahida': {'energy': 50}, 'tighnari': {'energy': 40}},
        rotations=[Rotation(steps=[
            Swap(actor='zhongli'),
            ActionCommand(action='skill_hold[nostele=1]'),
            Swap(actor='yaemiko'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            Swap(actor='nahida'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='tighnari'),
            ActionCommand(action='skill'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='burst'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
            Wait(frames=120),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    spreads = sum(1 for e in battle.logs
                  if e.kind == 'reaction' and e.actor == CHARACTER_ID and e.details.get('reaction') == 'spread')
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，'
          f'提纳里伤害：{battle.damage_by_character[CHARACTER_ID]:.1f}（蔓激化 {spreads} 次），'
          f'总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
