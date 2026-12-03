"""神里绫人：单步显式规则与按帧战斗最小示例。"""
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
    make_followup_request,
    simulate_battle,
)
from gi_simulator.skills.kamisatoayato import (
    CHARACTER_ID,
    cast_burst,
    cast_shunsuiken,
    cast_skill,
)


def main():
    ayato = PartyMember(character=load_character('kamisatoayato', level=90, ascension=6), constellation=0)
    kazuha = PartyMember(character=load_character('kaedeharakazuha', level=90, ascension=6), constellation=0)

    # 1. 单步显式：神里流·镜花 -> 一段瞬水剑 -> 水影破裂（浪闪叠满 4 层）-> 二/三段瞬水剑 -> 神里流·水囿
    req = ActionRequest(party=[ayato, kazuha], caster_index=0, active_index=0, action=cast_skill())
    res = calculate_action(req)
    req = apply_action_result(req, res)
    res_s1 = calculate_action(req.model_copy(update={'action': cast_shunsuiken(1)}))
    req = apply_action_result(req, res_s1)
    res_ill = calculate_action(make_followup_request(req, res.followups[0]))
    req = apply_action_result(req, res_ill)
    res_s2 = calculate_action(req.model_copy(update={'action': cast_shunsuiken(2)}))
    req = apply_action_result(req, res_s2)
    res_q = calculate_action(req.model_copy(update={'action': cast_burst()}))
    print(
        f'一段瞬水剑（2 层浪闪）：{res_s1.damages[0].expected:.1f}，'
        f'水影破裂：{res_ill.damages[0].expected:.1f}（浪闪 {req.character_states[CHARACTER_ID].namisen_stacks} 层），'
        f'二段瞬水剑（4 层浪闪）：{res_s2.damages[0].expected:.1f}，'
        f'水囿周期效果：{res_q.periodic_effects[0].name}'
    )

    # 2. 按帧战斗：神里绫人 + 枫原万叶 + 班尼特 + 香菱（蒸发队）
    battle = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('kamisatoayato'), constellation=0),
            PartyMember(character=load_character('kaedeharakazuha'), constellation=0),
            PartyMember(character=load_character('bennett'), constellation=6),
            PartyMember(character=load_character('xiangling'), constellation=6),
        ],
        equipment_states={'kamisatoayato': {'energy': 80}, 'kaedeharakazuha': {'energy': 60},
                          'bennett': {'energy': 60}, 'xiangling': {'energy': 80}},
        rotations=[Rotation(steps=[
            ActionCommand(action='burst'),
            Swap(actor='kaedeharakazuha'),
            ActionCommand(action='skill'),
            ActionCommand(action='high_plunge'),
            Swap(actor='bennett'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Swap(actor='xiangling'),
            ActionCommand(action='burst'),
            ActionCommand(action='skill'),
            Swap(actor='kamisatoayato'),
            ActionCommand(action='skill'),
            *[ActionCommand(action='normal') for _ in range(15)],
            Wait(frames=60),
        ])],
        damage_mode='expected', log_mode='full', seed=1,
    ))
    print(f'按帧战斗完成：{battle.completed}，总伤害（期望）：{battle.total_damage:.1f}，总帧数：{battle.duration_frames}')


if __name__ == '__main__':
    main()
