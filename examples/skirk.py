"""Run: python -m examples.skirk

Set constellation, weapon refinement and logging in the constants below.

Independent scenarios, not a timed rotation. Teammate hits, active Rifts and
per-hit timing gates below are explicit assumptions made by this caller.
"""
from gi_simulator import (
    ActionRequest, HitContext, PartyMember, SkirkHitInputs, SkirkState, apply_action_result,
    artifacts_from_stats, calculate_action, load_character, load_weapon, make_followup_request,
)
from gi_simulator.skills.skirk import actions as skirk
from gi_simulator.catalog.characters import SKIRK

ID = SKIRK.character_id
# 示例配置：直接在这里修改，无需命令行参数。
CONSTELLATION = 0
REFINEMENT = 1
PRINT_BUFFS = True


def setup():
    build = artifacts_from_stats(
        main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_damage'),
        substats={}, sets={'深廊终曲': 4},
    )
    return ActionRequest(action=skirk.cast_skill(), party=[
        PartyMember(character=load_character('skirk'), constellation=CONSTELLATION,
                    weapon=load_weapon('苍耀', refinement=REFINEMENT), artifacts=build),
        *[PartyMember(character=load_character(key)) for key in ('escoffier', 'kaeya', 'barbara')],
    ], character_states={ID: SkirkState(
        # Assume these three teammates already landed qualifying hits within 20s.
        crossing_sources=['escoffier', 'kaeya', 'barbara'], void_rifts=3,
    )})


def evaluate(request, action, *, contexts=None):
    request = request.model_copy(deep=True, update={'action': action, 'hit_contexts': contexts, 'followup': None})
    result = calculate_action(request, print_buffs=PRINT_BUFFS)
    print(f'{action.key}: 主体 {len(result.damages)} 段，期望伤害 {sum(d.expected for d in result.damages):.2f}')
    request = apply_action_result(request, result)
    # Follow-ups are explicitly evaluated and carried one by one by the caller.
    for index, followup in enumerate(result.followups):
        # Illustrative 0.1s gate: only the first normal follow-up is eligible.
        context = HitContext(character_inputs={'skirk': SkirkHitInputs(wither_ready=index == 0)})
        next_request = make_followup_request(request, followup, hit_context=context)
        hit = calculate_action(next_request, print_buffs=PRINT_BUFFS)
        print(f'  {followup.skill.name}: {hit.damages[0].expected:.2f}')
        request = apply_action_result(request, hit)
    return request, result


def main():
    print(f'90级丝柯克 / {CONSTELLATION}命 / 精{REFINEMENT}苍耀 / 深廊终曲4件；天赋基础10级；圣遗物仅含主词条。')
    print('假设三名水冰队友已命中，已有三枚裂隙，所有声明的触发间隔均满足。')
    print('\n强化普攻路线（独立场景）')
    req = setup()
    req, _ = evaluate(req, skirk.cast_skill())
    req, _ = evaluate(req, skirk.cast_burst_extinction())
    req, _ = evaluate(req, skirk.cast_flash_normal_attack_1(), contexts=[HitContext(character_inputs={'skirk': SkirkHitInputs(wither_ready=True)})])
    # Split N3 to allow C6 follow-ups between its two primary hits.
    req, _ = evaluate(req, skirk.cast_flash_normal_attack_3_hit_1(), contexts=[HitContext(character_inputs={'skirk': SkirkHitInputs(wither_ready=True, c6_ready=True)})])
    req, _ = evaluate(req, skirk.cast_flash_normal_attack_3_hit_2(), contexts=[HitContext(character_inputs={'skirk': SkirkHitInputs(wither_ready=False, c6_ready=False)})])
    print('剩余凋尽次数：', req.character_states[ID].wither_remaining)
    print('\n普通爆发路线（重新初始化）')
    req = setup()
    req, _ = evaluate(req, skirk.cast_hold_skill())
    req, _ = evaluate(req, skirk.end_stance())
    req, _ = evaluate(req, skirk.cast_burst_ruin())
    print('剩余蛇之狡谋：', req.character_states[ID].subtlety)
    print('本例不推进时间；实际资源流失、效果到期及技能冷却由调用者处理。')


if __name__ == '__main__':
    main()
