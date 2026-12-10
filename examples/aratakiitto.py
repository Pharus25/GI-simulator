"""荒泷一斗：单步显式规则与按帧战斗最小示例。"""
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
from gi_simulator.skills.aratakiitto import (
    CHARACTER_ID,
    cast_burst,
    cast_charged_attack,
    cast_normal_attack,
    cast_skill,
    end_burst,
)


def main():
    itto = PartyMember(character=load_character('aratakiitto', level=90, ascension=6), constellation=4)
    zl = PartyMember(character=load_character('zhongli', level=90, ascension=6), constellation=0)
    alb = PartyMember(character=load_character('albedo', level=90, ascension=6), constellation=0)

    # 1. 单步显式：施放爆发（锁定防御转攻击 + 岩附魔 + 一命 2 层 + 二命三岩回 18 能量）-> 阿丑命中 -> 普攻 -> 荒泷逆袈裟连斩与终结 -> 结束爆发触发四命
    req = ActionRequest(party=[itto, zl, alb], caster_index=0, active_index=0, action=cast_burst())
    res_q = calculate_action(req)
    req = apply_action_result(req, res_q)
    c2_energy = sum(e.amount for e in res_q.energy_events)

    req = req.model_copy(update={'action': cast_skill()})
    res_e = calculate_action(req)
    req = apply_action_result(req, res_e)

    req = req.model_copy(update={'action': cast_normal_attack(1)})
    req = apply_action_result(req, calculate_action(req))

    ca_damages = []
    while req.character_states[CHARACTER_ID].stacks > 0:
        req = req.model_copy(update={'action': cast_charged_attack()})
        res_ca = calculate_action(req)
        ca_damages.append((res_ca.character_states[CHARACTER_ID].slash_state, res_ca.damages[0].expected))
        req = apply_action_result(req, res_ca)

    req_after = end_burst(req)
    c4_buff = next(e for e in req_after.party[1].buffs if getattr(e, 'effect_id', '') == 'aratakiitto.c4')
    print(
        f'爆发锁面板攻击力：+{res_q.character_states[CHARACTER_ID].burst_flat_attack:.1f}，'
        f'二命三岩回能：{c2_energy:.0f}，'
        f'阿丑（期望）：{res_e.damages[0].expected:.1f}，'
        f'逆袈裟共 {len(ca_damages)} 刀（末刀 {ca_damages[-1][0]} {ca_damages[-1][1]:.1f}），'
        f'四命全队攻防：+{c4_buff.buff.attack_percent * 100:.0f}%/+{c4_buff.buff.defense_percent * 100:.0f}%'
    )

    # 2. 按帧战斗：钟离 + 阿贝多 + 班尼特 + 荒泷一斗（三岩队）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('zhongli'), constellation=0),
            PartyMember(character=load_character('bennett'), constellation=6),
            PartyMember(character=load_character('albedo'), constellation=0),
            PartyMember(character=load_character('aratakiitto'), constellation=0),
        ],
        equipment_states={'zhongli': {'energy': 40}, 'bennett': {'energy': 60}, 'albedo': {'energy': 40}, 'aratakiitto': {'energy': 70}},
        rotations=[Rotation(steps=[
            ActionCommand(action='skill_hold[nostele=1]'),
            Swap(actor='bennett'),
            ActionCommand(action='skill'),
            ActionCommand(action='burst'),
            Swap(actor='albedo'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            Swap(actor='aratakiitto'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            *[ActionCommand(action='charged_attack') for _ in range(4)],
            *[ActionCommand(action='normal') for _ in range(4)],
            *[ActionCommand(action='charged_attack') for _ in range(5)],
            ActionCommand(action='normal'),
            ActionCommand(action='normal'),
            ActionCommand(action='skill'),
            ActionCommand(action='dash'),
            ActionCommand(action='normal'),
            Wait(frames=60),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
