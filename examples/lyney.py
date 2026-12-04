"""林尼：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HealthState,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.skills.lyney import CHARACTER_ID, cast_burst, cast_charged_attack, cast_skill


def main():
    lyney = PartyMember(character=load_character('lyney', level=90, ascension=6), constellation=0)
    bennett = PartyMember(character=load_character('bennett', level=90, ascension=6), constellation=5)

    # 1. 单步显式：隐具魔术箭扣血叠层并召唤帽子 -> 眩惑光戏法清层增伤、治疗并引爆帽子
    req = ActionRequest(
        party=[lyney, bennett],
        caster_index=0,
        active_index=0,
        action=cast_charged_attack(hold=2),
        health_states={
            CHARACTER_ID: HealthState(current=16000, maximum=16000),
            bennett.character.id: HealthState(current=20000, maximum=20000),
        },
    )
    res_ca = calculate_action(req)
    req = apply_action_result(req, res_ca)
    state_ca = req.character_states[CHARACTER_ID]

    res_e = calculate_action(req.model_copy(update={'action': cast_skill()}))
    req = apply_action_result(req, res_e)

    print(
        f'隐具魔术箭：{res_ca.damages[0].expected:.1f}（余数 {state_ca.prop_surplus_stacks} 层，'
        f'帽子 {len(state_ca.hats)} 顶），'
        f'眩惑光戏法：{res_e.damages[0].expected:.1f}（治疗 {res_e.healings[0].healing.amount:.1f}，'
        f'追加礼花 {len(res_e.followups)} 枚）'
    )

    # 2. 按帧战斗：林尼 + 班尼特 + 枫原万叶 + 香菱（纯火）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('bennett'), constellation=5),
            PartyMember(character=load_character('kaedeharakazuha'), constellation=0),
            PartyMember(character=load_character('xiangling'), constellation=6),
            PartyMember(character=load_character('lyney'), constellation=0),
        ],
        equipment_states={
            'bennett': {'energy': 60},
            'kaedeharakazuha': {'energy': 60},
            'xiangling': {'energy': 80},
            'lyney': {'energy': 60},
        },
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='kaedeharakazuha'),
            ActionCommand(action='skill'),
            ActionCommand(action='high_plunge'),
            ActionCommand(action='burst'),
            Swap(actor='xiangling'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Swap(actor='lyney'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            Wait(frames=60),
        ])],
        damage_mode='expected',
        log_mode='full',
        seed=1,
    ))
    print(
        f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，'
        f'林尼伤害：{battle.damage_by_character[CHARACTER_ID]:.1f}，'
        f'总帧数：{battle.duration_frames}'
    )


if __name__ == '__main__':
    main()
