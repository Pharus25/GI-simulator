"""米卡：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.models.actions import HitContext
from gi_simulator.skills.eula import normal_attack_1 as eula_n1
from gi_simulator.skills.mika import CHARACTER_ID, MikaInputs, cast_burst, cast_skill, cast_skill_hold


def main():
    mika = PartyMember(character=load_character('mika', level=90, ascension=6), constellation=6)
    eula = PartyMember(character=load_character('eula', level=90, ascension=6), constellation=0)

    # 1. 单步显式：长按战技（信标+3破片）叠加侦明 + 爆发开启鹰翎 + 优菈暴击触发突破四
    req = ActionRequest(
        party=[mika, eula],
        caster_index=0,
        active_index=0,
        action=cast_skill_hold(),
        character_inputs={CHARACTER_ID: MikaInputs(rimestar_shard_count=3)},
    )
    res_skill = calculate_action(req)
    req = apply_action_result(req, res_skill)
    res_burst = calculate_action(req.model_copy(update={'action': cast_burst()}))
    req = apply_action_result(req, res_burst)
    res_eula = calculate_action(
        req.model_copy(update={
            'caster_index': 1,
            'active_index': 1,
            'action': eula_n1(),
            'hit_contexts': [HitContext(hit=True, critical=True)],
        }),
    )
    req = apply_action_result(req, res_eula)
    state = req.character_states[CHARACTER_ID]
    print(
        f'战技 4 段总伤：{sum(d.expected for d in res_skill.damages):.1f}，'
        f'侦明层数：{state.detector_stacks}，优菈暴击期望：{res_eula.damages[0].expected:.1f}'
    )

    # 2. 按帧战斗：米卡战技+爆发辅助优菈普攻
    battle = simulate_battle(
        BattleRequest(
            party=[
                PartyMember(character=load_character('mika'), constellation=6),
                PartyMember(character=load_character('eula'), constellation=0),
            ],
            equipment_states={'mika': {'energy': 70}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='mika', action=cast_skill()),
                        ActionCommand(actor='mika', action=cast_burst()),
                        Swap(actor='eula'),
                        ActionCommand(actor='eula', action='normal'),
                        ActionCommand(actor='eula', action='normal'),
                        ActionCommand(actor='eula', action='normal'),
                        ActionCommand(actor='eula', action='normal'),
                        Wait(frames=120),
                    ]
                )
            ],
        )
    )
    print(f'按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
