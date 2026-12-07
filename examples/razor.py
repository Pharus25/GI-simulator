"""雷泽：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.models.actions import SkillAction
from gi_simulator.skills.razor import CHARACTER_ID, cast_burst, cast_skill, cast_skill_hold


def main():
    razor = PartyMember(character=load_character('razor', level=90, ascension=6), constellation=6)
    fischl = PartyMember(character=load_character('fischl', level=90, ascension=6), constellation=6)

    # 1. 单步显式：点按积攒雷之印 -> 爆发消耗雷之印 -> 普攻触发狼魂与六命落雷
    req = ActionRequest(
        party=[razor, fischl],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
        hit_contexts=[HitContext(hit=True)],
    )
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_q)

    res_n1 = calculate_action(req.model_copy(update={
        'action': SkillAction(character_key='razor', character_id=CHARACTER_ID, key='normal_attack_1'),
        'hit_contexts': [HitContext(hit=True)],
    }))
    print(
        f'点按战技：{res_e.damages[0].expected:.1f}，雷牙爆发：{res_q.damages[0].expected:.1f}，'
        f'雷牙下 N1：{res_n1.damages[0].expected:.1f}（追击数={len(res_n1.followups)}）'
    )

    # 2. 按帧战斗：E -> Q -> E -> 普攻四段 -> 长按 E
    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character('razor'), constellation=6),
                PartyMember(character=load_character('fischl'), constellation=6),
            ],
            equipment_states={
                'razor': {'energy': 80},
                'fischl': {'energy': 60},
            },
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='razor', action=cast_skill()),
                        ActionCommand(actor='razor', action=cast_burst()),
                        ActionCommand(actor='razor', action=cast_skill()),
                        ActionCommand(actor='razor', action='normal'),
                        ActionCommand(actor='razor', action='normal'),
                        ActionCommand(actor='razor', action='normal'),
                        ActionCommand(actor='razor', action='normal'),
                        ActionCommand(actor='razor', action=cast_skill_hold()),
                        Wait(frames=60),
                    ]
                )
            ],
        )
    )
    print(f'按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
