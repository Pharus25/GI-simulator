"""千织：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.chiori import CHARACTER_ID, cast_burst, cast_skill
from gi_simulator.skills.chiori.models import ChioriInputs


def main():
    chiori = PartyMember(character=load_character('chiori', level=90, ascension=6), constellation=1)
    zhongli = PartyMember(character=load_character('zhongli', level=90, ascension=6), constellation=0)

    # 1. 单步显式：1 命双岩施放战技 -> 触发织锦（当意即妙） -> 普攻触发协同攻击
    req = ActionRequest(
        party=[chiori, zhongli],
        caster_index=0,
        active_index=0,
        action=cast_skill(),
    )
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)
    req_recast = req.model_copy(update={
        'action': cast_skill(),
        'character_inputs': {CHARACTER_ID: ChioriInputs(trigger_a1_tapestry=True)},
    })
    res_recast = calculate_action(req_recast)
    req = apply_action_result(req_recast, res_recast)
    state = req.character_states[CHARACTER_ID]
    print(
        f'上挑攻击：{res_e.damages[0].expected:.1f}，'
        f'1命A4岩伤：{"已触发" if res_e.applied_effects else "未触发"}，'
        f'织锦当意即妙剩余次数：{state.seize_hits_left}'
    )

    # 2. 按帧战斗：千织 + 娜维娅 + 钟离 + 班尼特
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('zhongli'), constellation=0),
            PartyMember(character=load_character('bennett'), constellation=5),
            PartyMember(character=load_character('chiori'), constellation=0),
            PartyMember(character=load_character('navia'), constellation=0),
        ],
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='bennett'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Swap(actor='chiori'),
            ActionCommand(action='skill'),
            ActionCommand(action='skill'),
            Swap(actor='navia'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Wait(frames=180),
        ])],
        damage_mode='expected',
        log_mode='full',
        seed=0,
    ))
    print(
        f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，'
        f'千织伤害：{battle.damage_by_character[CHARACTER_ID]:.1f}，'
        f'总帧数：{battle.duration_frames}'
    )


if __name__ == '__main__':
    main()
