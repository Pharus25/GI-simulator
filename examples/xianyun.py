"""闲云：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.xianyun import CHARACTER_ID, cast_burst, cast_high_plunge, cast_skill
from gi_simulator.skills.xiao import cast_high_plunge as xiao_high_plunge


def main():
    xianyun = PartyMember(character=load_character('xianyun', level=90, ascension=6), constellation=0)
    xiao = PartyMember(character=load_character('xiao', level=90, ascension=6), constellation=0)

    # 1. 单步显式：闲云 E -> 下落（闲云冲击波）-> Q（开启仙力助推）-> 魈高空下落吃仙力助推与突破四
    req = ActionRequest(
        party=[xianyun, xiao],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        health_states={
            CHARACTER_ID: HealthState(current=15000, maximum=18000),
            xiao.character.id: HealthState(current=16000, maximum=20000),
        },
    )
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_wave = calculate_action(req.model_copy(update={'action': cast_high_plunge()}))
    req = apply_action_result(req, res_wave)

    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_q)

    res_xiao = calculate_action(
        req.model_copy(update={'caster_index': 1, 'active_index': 1, 'action': xiao_high_plunge()})
    )
    print(
        f'步天梯：{res_e.damages[0].expected:.1f}，'
        f'闲云冲击波：{res_wave.damages[0].expected:.1f}，'
        f'暮集竹星：{res_q.damages[0].expected:.1f}（治疗 {res_q.healings[0].healing.amount:.1f}），'
        f'魈高空下落（含仙力助推）：{res_xiao.damages[0].expected:.1f}（触发竹星 {len(res_xiao.followups)} 次）'
    )

    # 2. 按帧战斗：闲云 + 芙宁娜 + 班尼特 + 魈
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('xianyun'), constellation=0),
            PartyMember(character=load_character('furina'), constellation=0),
            PartyMember(character=load_character('bennett'), constellation=6),
            PartyMember(character=load_character('xiao'), constellation=0),
        ],
        equipment_states={
            'xianyun': {'energy': 70},
            'furina': {'energy': 60},
            'bennett': {'energy': 60},
            'xiao': {'energy': 70},
        },
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='high_plunge'),
            ActionCommand(action='burst'),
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
            ActionCommand(action='high_plunge'),
            ActionCommand(action='jump'),
            ActionCommand(action='high_plunge'),
            Swap(actor='xianyun'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            ActionCommand(action='high_plunge'),
            Wait(frames=60),
        ])],
        damage_mode='expected',
        log_mode='full',
        seed=1,
    ))
    print(
        f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，'
        f'闲云伤害：{battle.damage_by_character[CHARACTER_ID]:.1f}，'
        f'总帧数：{battle.duration_frames}'
    )


if __name__ == '__main__':
    main()
