"""Explicit Escoffier C6 configuration and individual constellation triggers.

Run: python -m examples.constellations
Each follow-up below is assumed to occur inside its effect's active window.
"""
from gi_simulator import (
    ActionRequest, PartyMember, Skill, apply_action_result, calculate_action,
    load_character, load_constellations, get_character_state, get_character_report,
)
from gi_simulator.skills.escoffier import actions as escoffier


def main():
    descriptions = load_constellations('escoffier')
    print('六命配置：', descriptions['name'], descriptions['c6']['name'])
    request = ActionRequest(
        party=[
            PartyMember(character=load_character('escoffier'), constellation=6),
            PartyMember(character=load_character('kaeya')),
            PartyMember(character=load_character('barbara')),
            PartyMember(character=load_character('xingqiu')),
        ],
        action=escoffier.cast_skill(level=10),  # 基础10级，三命自动变为13级
    )
    skill = calculate_action(request)
    print('战技伤害：', skill.damages[0].expected)
    print('新触发窗口（秒）：', get_character_report(skill, 'escoffier').activated_durations)
    request = apply_action_result(request, skill)

    # 二命：由前台队友造成一次冰伤；手工 Skill 不要求该角色已有专属动作模块。
    request.action = Skill(name='队友的一次冰元素普通攻击', multiplier=100,
                           element='ice', damage_type='normal')
    request.caster_index = request.active_index = 1
    hit = calculate_action(request)
    print('二命基础附加伤害：', hit.damages[0].breakdown.additive_base_damage)
    print('二命剩余层数：', get_character_state(hit, 'escoffier').c2_stacks)
    request = apply_action_result(request, hit)

    # 爆发初始化四命次数；五命自动提升爆发伤害及初始治疗的技能等级。
    request.caster_index = 0
    request.action = escoffier.cast_burst(level=10)
    burst = calculate_action(request)
    request = apply_action_result(request, burst)
    request.action = escoffier.recovery_tick()
    expected = calculate_action(request)
    print('四命单次期望治疗：', expected.healings[0].healing.amount)
    print('四命期望回能：', sum(e.amount for e in expected.energy_events if e.kind == 'expected_energy'))
    # 期望结果没有消耗实际次数。下面明确选择一次成功触发的实际分支。
    get_character_state(request, 'escoffier').c4_mode = 'triggered'
    triggered = calculate_action(request)
    print('四命实际触发回能：', sum(e.amount for e in triggered.energy_events if e.kind == 'direct_energy'))
    request = apply_action_result(request, triggered)

    # 调用方确认：机关仍有效、前台普攻/重击/下落已命中、距离上次触发至少0.5秒。
    get_character_state(request, 'escoffier').c6_ready = True
    request.action = escoffier.cast_c6_followup()
    followup = calculate_action(request)
    print('六命追加伤害：', followup.damages[0].expected)
    print('六命剩余次数：', get_character_state(followup, 'escoffier').c6_remaining)


if __name__ == '__main__':
    main()
