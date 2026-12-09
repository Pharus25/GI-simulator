"""嘉明：单步显式规则与按帧战斗最小示例。"""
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
    load_weapon,
    simulate_battle,
)
from gi_simulator.models.health import HealthState
from gi_simulator.skills.gaming import CHARACTER_ID, cast_burst, cast_skill
from gi_simulator.skills.gaming.actions import DEFINITION


def main():
    gaming = PartyMember(
        character=load_character('gaming', level=90, ascension=6),
        constellation=6,
        weapon=load_weapon('wolfsgravestone'),
    )
    xianyun = PartyMember(character=load_character('xianyun', level=90, ascension=6), constellation=0)

    # 1. 单步显式：施放瑞兽登高楼 -> 下落攻击转化为踏云献瑞（扣血 + 突破四 + 六命）
    req = ActionRequest(
        party=[gaming, xianyun],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        health_states={
            CHARACTER_ID: HealthState(current=15000.0, maximum=15000.0),
            xianyun.character.id: HealthState(current=15000.0, maximum=15000.0),
        },
    )
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_p = calculate_action(req.model_copy(update={'action': DEFINITION.action('high_plunge', 10, 'base')}))
    req = apply_action_result(req, res_p)

    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    print(
        f'踏云献瑞：{res_p.damages[0].expected:.1f}（剩余 HP {req.health_states[CHARACTER_ID].current:.1f}），'
        f'璨焰金猊舞：{res_q.damages[0].expected:.1f}'
    )

    # 2. 按帧战斗：闲云爆发仙力助推 + 嘉明战技下落与爆发循环
    battle = simulate_battle(
        BattleRequest(
            party=[xianyun, gaming],
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='xianyun', action='skill'),
                        ActionCommand(actor='xianyun', action='high_plunge'),
                        ActionCommand(actor='xianyun', action='burst'),
                        Swap(actor='gaming'),
                        ActionCommand(actor='gaming', action='skill'),
                        ActionCommand(actor='gaming', action='high_plunge'),
                        ActionCommand(actor='gaming', action='burst'),
                        ActionCommand(actor='gaming', action='normal'),
                        ActionCommand(actor='gaming', action='normal'),
                        ActionCommand(actor='gaming', action='normal'),
                        ActionCommand(actor='gaming', action='normal'),
                        ActionCommand(actor='gaming', action='skill'),
                        ActionCommand(actor='gaming', action='high_plunge'),
                        Wait(frames=120),
                    ]
                )
            ],
        )
    )
    assert battle.error is None, battle.error
    print(f'按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
