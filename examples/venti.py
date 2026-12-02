"""温迪：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
    calculate_action, load_character, simulate_battle,
)
from gi_simulator.skills.venti import DEFINITION, skill


def main():
    venti = PartyMember(character=load_character('venti', level=90, ascension=6), constellation=2)
    # 1. 单步显式：点按与长按高天之歌
    tap = calculate_action(ActionRequest(party=[venti], caster_index=0, active_index=0, action=skill(10)))
    hold = calculate_action(ActionRequest(party=[venti], caster_index=0, active_index=0, action=skill(10, hold=True)))
    print(f'高天之歌 点按（期望）：{tap.damages[0].expected:.1f}，长按（期望）：{hold.damages[0].expected:.1f}')

    # 2. 单步显式：一命满蓄力瞄准射击（1 主箭 + 2 分裂箭）
    aim = calculate_action(ActionRequest(
        party=[venti], caster_index=0, active_index=0, action=DEFINITION.action('charged_attack', 10)))
    print(f'一命满蓄力瞄准（3 箭合计期望）：{sum(d.expected for d in aim.damages):.1f}')

    # 3. 按帧战斗：班尼特挂火 + 温迪战技与风神之诗（20 跳风伤 + 15 跳火转化 + 突破四回能）
    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('bennett'), constellation=5),
               PartyMember(character=load_character('venti'), constellation=6)],
        equipment_states={'venti': {'energy': 60}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            Swap(actor='venti'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Wait(frames=620),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
