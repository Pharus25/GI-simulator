"""七七：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, HitContext, PartyMember, Rotation, Wait,
    calculate_action, load_character, simulate_battle,
)
from gi_simulator.skills.qiqi import CHARACTER_ID, DEFINITION, QiqiHitInputs, QiqiState, skill


def main():
    qiqi = PartyMember(character=load_character('qiqi', level=90, ascension=6), constellation=2)
    # 1. 单步显式：施放寒病鬼差（初始伤害 + 首跳持续治疗）
    skill_res = calculate_action(ActionRequest(party=[qiqi], caster_index=0, active_index=0, action=skill(10)))
    print(f'战技初始伤害（期望）：{skill_res.damages[0].expected:.1f}，首跳治疗：{skill_res.healings[0].healing.amount:.1f}')

    # 2. 单步显式：二命命中受冰元素影响敌人
    c2_res = calculate_action(ActionRequest(
        party=[qiqi], caster_index=0, active_index=0,
        action=DEFINITION.action('normal_attack_1', 10),
        character_states={CHARACTER_ID: QiqiState(herald_active=True)},
        hit_contexts=[HitContext(enemy_auras=('cryo',), character_inputs={CHARACTER_ID: QiqiHitInputs(a4_trigger=True)})],
    ))
    print(f'二命普攻一段（期望）：{c2_res.damages[0].expected:.1f}，全队治疗：{c2_res.healings[0].healing.amount:.1f}')

    # 3. 按帧战斗：爆发 + 寒病鬼差 + 普攻
    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('qiqi'), constellation=1)],
        equipment_states={'qiqi': {'energy': 80}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Wait(frames=900),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
