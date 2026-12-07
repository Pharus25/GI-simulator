"""凯亚：单步显式规则与按帧战斗最小示例。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    Wait,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.models.actions import SkillAction
from gi_simulator.skills.kaeya import CHARACTER_ID, cast_burst, cast_skill


def main():
    kaeya_c6 = PartyMember(character=load_character('kaeya', level=90, ascension=6), constellation=6)

    # 1. 单步显式：一命普攻命中冰附着敌人（+15% 暴击率）与战技（突破一治疗）
    n1_cryo = calculate_action(
        ActionRequest(
            party=[kaeya_c6],
            caster_index=0,
            active_index=0,
            action=SkillAction(character_key='kaeya', character_id=CHARACTER_ID, key='normal_attack_1'),
            hit_contexts=[HitContext(enemy_auras=['cryo'])],
        )
    )
    skill_res = calculate_action(
        ActionRequest(party=[kaeya_c6], caster_index=0, active_index=0, action=cast_skill())
    )
    print(
        f'一命普攻一段（冰附着）：{n1_cryo.damages[0].expected:.1f}，'
        f'霜袭：{skill_res.damages[0].expected:.1f}（治疗段数={len(skill_res.healings)}）'
    )

    # 2. 按帧战斗：战技 + 6 命爆发（17 跳寒冰之棱 + 返还 15 能量）
    battle = simulate_battle(
        BattleRequest(
            party=[PartyMember(character=load_character('kaeya', level=90, ascension=6), constellation=6)],
            equipment_states={'kaeya': {'energy': 60}},
            rotations=[
                Rotation(
                    steps=[
                        ActionCommand(actor='kaeya', action=cast_skill()),
                        ActionCommand(actor='kaeya', action=cast_burst()),
                        Wait(frames=600),
                    ]
                )
            ],
        )
    )
    eq = battle.final_state['equipment']
    kaeya_energy = (eq.get(CHARACTER_ID) or eq[str(CHARACTER_ID)])['energy']
    print(f'按帧战斗总伤：{battle.total_damage:.1f}，帧数：{battle.duration_frames}，结束能量：{kaeya_energy:.1f}')


if __name__ == '__main__':
    main()
