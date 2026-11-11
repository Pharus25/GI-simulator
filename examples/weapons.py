"""香韵奏者：单段伤害、全队治疗、增益刷新与后台攻击。"""
from gi_simulator import (
    ActionRequest, PartyMember, SimulationRequest, apply_effects,
    calculate_action, calculate_damage, load_character, load_weapon,
)
from gi_simulator.skills.escoffier import actions as escoffier


def main():
    character = load_character('escoffier')
    weapon = load_weapon('香韵奏者', level=90, ascension=6, refinement=1)
    print(weapon.to_display_json())
    damage = calculate_damage(SimulationRequest(
        character=character, weapon=weapon, skill=escoffier.skill_tick(),
    ))
    print('战技单段伤害：', damage.to_display_json())

    request = ActionRequest(
        action=escoffier.cast_burst(),
        party=[PartyMember(character=character, weapon=weapon),
               PartyMember(character=load_character('kaeya'))],
    )
    burst = calculate_action(request)
    print('爆发治疗：', [item.healing.amount for item in burst.healings])
    print('新效果：', [(effect.buff.name, effect.target_index, effect.duration)
                      for effect in burst.applied_effects])
    # 新增益不影响触发它的这次爆发；显式应用后再计算后续动作。
    updated = apply_effects(request, burst.applied_effects)
    updated.active_index = 1
    updated.action = escoffier.cast_skill_tick()
    print('增益生效后的后台战技：', calculate_action(updated).damages[0].to_display_json())
    updated.action = escoffier.recovery_tick()
    recovery = calculate_action(updated)
    print('后台持续治疗：', recovery.healings[0].healing.amount)
    refreshed = apply_effects(updated, recovery.applied_effects)
    print('刷新后的成员效果数：', [len(member.buffs) for member in refreshed.party])
    # duration 仅为说明；超过 3 秒后，调用者自行移除甘美回奏效果。


if __name__ == '__main__':
    main()
