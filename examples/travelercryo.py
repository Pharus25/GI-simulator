"""旅行者（冰）示例：显式动作与星超导按帧战斗。"""
from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
    apply_action_result, calculate_action, load_character, simulate_battle,
)
from gi_simulator.catalog.characters import TRAVELERCRYO
from gi_simulator.skills.traveler_cryo.actions import cast_burst, cast_crystal_tick, cast_skill


def run_explicit():
    traveler = load_character('travelercryo')
    party = [PartyMember(character=traveler, constellation=6)]
    req = ActionRequest(party=party, action=cast_skill())
    res = calculate_action(req)
    req = apply_action_result(req, res)
    for _ in range(8):
        tick = calculate_action(req.model_copy(update={'action': cast_crystal_tick()}))
        req = apply_action_result(req, tick)
    burst = calculate_action(req.model_copy(update={'action': cast_burst()}))
    print(f'显式爆发（8 层寒辉）期望总伤害: {sum(d.expected for d in burst.damages):.1f}')


def run_battle():
    traveler = load_character('travelercryo')
    raiden = load_character('raidenshogun')
    party = [PartyMember(character=traveler, constellation=0), PartyMember(character=raiden, constellation=0)]
    result = simulate_battle(BattleRequest(
        party=party,
        rotations=[Rotation(steps=[
            Swap(actor=raiden.id),
            ActionCommand(actor=raiden.id, action='skill'),
            Swap(actor=TRAVELERCRYO.character_id),
            ActionCommand(actor=TRAVELERCRYO.character_id, action='skill'),
            ActionCommand(actor=TRAVELERCRYO.character_id, action='normal_attack_1'),
            ActionCommand(actor=TRAVELERCRYO.character_id, action='normal_attack_2'),
            Wait(frames=120),
        ])],
    ))
    if not result.completed:
        raise RuntimeError(result.error)
    print(f'按帧战斗总伤害: {result.total_damage:.1f}, 耗时 {result.duration_frames} 帧')


if __name__ == '__main__':
    run_explicit()
    run_battle()
