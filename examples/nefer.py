"""Run with PYTHONPATH=src python -m examples.nefer."""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    Swap,
    Wait,
    apply_action_result,
    artifacts_from_stats,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.catalog.characters import NEFER
from gi_simulator.skills.nefer import actions as nefer
from gi_simulator.skills.nefer.models import NeferInputs, NeferState

NID = NEFER.character_id


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands='elemental_mastery', goblet='elemental_mastery', circlet='crit_damage'),
        substats={'elemental_mastery': 200, 'crit_rate': 30, 'crit_damage': 60},
    )
    party = [
        PartyMember(character=load_character('nefer'), artifacts=artifacts, constellation=2),
        PartyMember(character=load_character('lauma'), artifacts=artifacts),
        PartyMember(character=load_character('xingqiu')),
        PartyMember(character=load_character('columbina')),
    ]

    # 显式动作：战技（二命立刻获得 2 层伪秘之帷）-> 幻戏（吸收 3 枚诳言之核叠满 5 层）-> 元素爆发
    req = ActionRequest(action=nefer.cast_skill(), party=party, character_states={NID: NeferState()})
    req = apply_action_result(req, calculate_action(req))
    phantasm_req = req.model_copy(update={
        'action': nefer.cast_phantasm(),
        'character_inputs': {NID: NeferInputs(absorbed_seeds=3)},
    })
    phantasm_res = calculate_action(phantasm_req)
    print('显式幻戏各段期望伤害:', [f'{d.expected:.1f}' for d in phantasm_res.damages])
    req = apply_action_result(phantasm_req, phantasm_res)
    burst_res = calculate_action(req.model_copy(update={'action': nefer.cast_burst()}))
    print('显式元素爆发两段期望伤害:', [f'{d.expected:.1f}' for d in burst_res.damages])

    # 按帧战斗：行秋 + 菈乌玛 + 哥伦比娅挂水草与触发月绽放 -> 奈芙尔战技转化诳言之核 -> 幻戏 -> 爆发
    battle = simulate_battle(BattleRequest(
        party=party,
        damage_mode='expected',
        log_mode='full',
        seed=0,
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='columbina'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='lauma'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='nefer'),
            ActionCommand(action='skill'),
            Wait(frames=160),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='charged_attack'),
            ActionCommand(action='burst'),
            Wait(frames=120),
        ])],
    ))
    print('按帧战斗完成:', battle.completed, battle.error or '')
    print('总伤害:', f'{battle.total_damage:.1f}')
    for name, amount in sorted(battle.damage_by_skill.items(), key=lambda item: -item[1]):
        print(f'  {name}: {amount:.1f}')


if __name__ == '__main__':
    main()
