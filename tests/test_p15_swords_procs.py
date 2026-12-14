"""五把四星单手剑（附加伤害与命中类）单元测试与按帧战斗验证。"""
import copy

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Buff,
    Enemy,
    PartyMember,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    simulate_battle,
)
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
from gi_simulator.equipment.weapons.cinnabar_spindle.definition import passive_summary as cinnabar_summary
from gi_simulator.equipment.weapons.cinnabar_spindle.mechanics import expire_cinnabar
from gi_simulator.equipment.weapons.cinnabar_spindle.validation import validate_passive as validate_cinnabar
from gi_simulator.equipment.weapons.kagotsurube_isshin.definition import passive_summary as kagotsurube_summary
from gi_simulator.equipment.weapons.kagotsurube_isshin.mechanics import expire_kagotsurube_isshin
from gi_simulator.equipment.weapons.kagotsurube_isshin.validation import validate_passive as validate_kagotsurube
from gi_simulator.equipment.weapons.prized_isshin_blade.definition import (
    passive_summary_no_heal,
    passive_summary_with_heal,
)
from gi_simulator.equipment.weapons.prized_isshin_blade.mechanics import expire_prized_isshin_blade
from gi_simulator.equipment.weapons.prized_isshin_blade.validation import (
    validate_passive_no_heal,
    validate_passive_with_heal,
)
from gi_simulator.equipment.weapons.sword_of_narzissenkreuz.definition import passive_summary as narzissen_summary
from gi_simulator.equipment.weapons.sword_of_narzissenkreuz.mechanics import expire_sword_of_narzissenkreuz
from gi_simulator.equipment.weapons.sword_of_narzissenkreuz.validation import validate_passive as validate_narzissen
from gi_simulator.equipment.weapons.toukabou_shigure.definition import passive_summary as toukabou_summary
from gi_simulator.equipment.weapons.toukabou_shigure.mechanics import expire_toukabou_shigure
from gi_simulator.equipment.weapons.toukabou_shigure.models import ToukabouShigureInputs
from gi_simulator.equipment.weapons.toukabou_shigure.validation import validate_passive as validate_toukabou
from gi_simulator.engine.reaction_runtime import observe_reaction_damage
from gi_simulator.extensions.registry import equipment
from gi_simulator.models.actions import ActionEffects, ActionResult
from gi_simulator.models.reactions import Reaction, ReactionDamageBreakdown, ReactionDamageResult
from gi_simulator.models.weapons import WeaponBuild


def _member(char_key, weapon_key, refinement=1, *, buffs=()):
    return PartyMember(
        character=load_character(char_key),
        weapon=WeaponBuild(key=weapon_key, level=90, ascension=6, refinement=refinement),
        buffs=list(buffs),
    )


def _action_request(party, *, action, caster_index=0, active_index=0, hit=True, equipment_inputs=None):
    return ActionRequest(
        party=party,
        caster_index=caster_index,
        active_index=active_index,
        action=action,
        hit=hit,
        enemy=Enemy(level=90),
        equipment_inputs=equipment_inputs or {},
    )


def _damage_math(base_dmg, dmg_bonus_pct, *, enemy_level=90, char_level=90, res=0.10):
    def_mult = (char_level + 100) / ((char_level + 100) + (enemy_level + 100))
    return base_dmg * (1 + dmg_bonus_pct / 100) * def_mult * (1 - res)


# --- 1. 参数、描述校验与身份解析 ---


def test_r1_to_r5_parameters_and_validation_errors():
    cinnabar = [resolve_weapon_properties(WeaponBuild(key='cinnabarspindle', refinement=r))[3] for r in range(1, 6)]
    assert cinnabar == [[40.0], [50.0], [60.0], [70.0], [80.0]]
    assert cinnabar_summary(cinnabar[0]) == {'skill_additive_def_ratio': 40.0}

    toukabou = [resolve_weapon_properties(WeaponBuild(key='toukaboushigure', refinement=r))[3] for r in range(1, 6)]
    assert toukabou == [[16.0], [20.0], [24.0], [28.0], [32.0]]
    assert toukabou_summary(toukabou[0]) == {'damage_bonus': 16.0}

    narzissen = [resolve_weapon_properties(WeaponBuild(key='swordofnarzissenkreuz', refinement=r))[3] for r in range(1, 6)]
    assert narzissen == [[160.0], [200.0], [240.0], [280.0], [320.0]]
    assert narzissen_summary(narzissen[0]) == {'proc_attack_ratio': 160.0}

    assert kagotsurube_summary(()) == {
        'proc_attack_ratio': 180.0, 'attack_percent': 15.0, 'duration': 8.0, 'cooldown': 8.0,
    }
    assert passive_summary_with_heal(()) == {
        'proc_attack_ratio': 180.0, 'heal_attack_ratio': 100.0, 'damage_bonus': -50.0, 'cooldown': 8.0,
    }
    assert passive_summary_no_heal(()) == {
        'proc_attack_ratio': 180.0, 'damage_bonus': -50.0, 'cooldown': 8.0,
    }

    for key, fn in (
        ('cinnabarspindle', validate_cinnabar),
        ('kagotsurubeisshin', validate_kagotsurube),
        ('prizedisshinblade', validate_passive_with_heal),
        ('prizedisshinblade-01', validate_passive_no_heal),
        ('prizedisshinblade-02', validate_passive_with_heal),
        ('toukaboushigure', validate_toukabou),
        ('swordofnarzissenkreuz', validate_narzissen),
    ):
        record = read_weapon_data(key)[0]['r1']
        with pytest.raises(ValueError):
            fn({**record, 'description': '被篡改的描述'}, 1)


def test_prized_isshin_blade_registration_order_and_substats():
    assert WeaponBuild(key='「一心传」名刀').key == 'prizedisshinblade'
    assert equipment()['weapon:prizedisshinblade'].metadata.label == '攻击力 41.3%'
    assert equipment()['weapon:prizedisshinblade-01'].metadata.label == '无副属性'
    assert equipment()['weapon:prizedisshinblade-02'].metadata.label == '攻击力 20.7%'

    s0 = resolve_member_stats(ActionRequest(party=[_member('kaedeharakazuha', 'prizedisshinblade')], action=Skill(name='t', multiplier=100, element=Element.NONE)), 0)
    s1 = resolve_member_stats(ActionRequest(party=[_member('kaedeharakazuha', 'prizedisshinblade-01')], action=Skill(name='t', multiplier=100, element=Element.NONE)), 0)
    s2 = resolve_member_stats(ActionRequest(party=[_member('kaedeharakazuha', 'prizedisshinblade-02')], action=Skill(name='t', multiplier=100, element=Element.NONE)), 0)
    assert s0['attack'] > s2['attack'] > s1['attack']


# --- 2. 辰砂之纺锤 ---


def test_cinnabar_spindle_explicit_window_icd_off_field_and_immutability():
    albedo = _member('albedo', 'cinnabarspindle', refinement=5)
    skill = Skill(name='e', multiplier=100, element=Element.GEO, damage_type='skill')
    normal = Skill(name='na', multiplier=100, element=Element.NONE, damage_type='normal')
    req = _action_request([albedo], action=skill, caster_index=0, active_index=0)
    snapshot = copy.deepcopy(req)

    # 首次命中（本身吃加成，并开启 0.1s 窗口）
    res1 = calculate_action(req)
    assert req == snapshot
    stats = resolve_member_stats(req, 0)
    defense = stats['defense']
    geo_bonus = 28.8  # 阿贝多 90 级突破自带 28.8% 岩元素伤害加成
    expected_with_proc = _damage_math(stats['attack'] + 0.8 * defense, geo_bonus)
    expected_no_proc = _damage_math(stats['attack'], geo_bonus)
    assert res1.damages[0].non_critical == pytest.approx(expected_with_proc)

    # 窗口内后台第二次战技命中（仍吃加成）
    req2 = apply_action_result(req, res1)
    req2 = req2.model_copy(update={'active_index': 0})  # 模拟后台也触发：设另一个队员在前台
    party2 = [req2.party[0], _member('zhongli', 'favoniuslance')]
    req2_off = _action_request(party2, action=skill, caster_index=0, active_index=1)
    res2 = calculate_action(req2_off)
    assert res2.damages[0].non_critical == pytest.approx(expected_with_proc)

    # 非战技伤害不吃加成
    req_na = _action_request(party2, action=normal, caster_index=0, active_index=0)
    assert calculate_action(req_na).damages[0].non_critical == pytest.approx(_damage_math(stats['attack'], 0.0))

    # 未命中不触发
    req_miss = _action_request([albedo], action=skill, hit=False)
    res_miss = calculate_action(req_miss)
    assert res_miss.damages == []
    assert albedo.character.id not in res_miss.equipment_states

    # 窗口到期进入限频后不触发，限频到期后恢复
    req_icd = expire_cinnabar(req2_off, albedo.character.id, 'window')
    assert calculate_action(req_icd).damages[0].non_critical == pytest.approx(expected_no_proc)
    req_ready = expire_cinnabar(req_icd, albedo.character.id, 'icd')
    assert calculate_action(req_ready).damages[0].non_critical == pytest.approx(expected_with_proc)


def test_cinnabar_spindle_battle_window_and_icd():
    """阳华命中开启 6 帧窗口并接 90 帧限频：限频内的刹那之花没有加成，限频后的有；两名装备者互不影响。"""
    albedo = _member('albedo', 'cinnabarspindle', refinement=5)
    kazuha = _member('kaedeharakazuha', 'cinnabarspindle', refinement=5)
    out = simulate_battle(BattleRequest(
        party=[albedo, kazuha],
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='skill'),
            ActionCommand(action='normal'),
            Swap(actor='kaedeharakazuha'),
            ActionCommand(action='skill'),
            Wait(frames=100),
            ActionCommand(action='normal'),
            Wait(frames=30),
        ])],
    ))
    assert out.completed, out.error

    def skill_hits(member):
        """该角色每段战技伤害：（帧，辰砂之纺锤附加的基础伤害，没有则为 None）。"""
        hits = []
        for e in out.logs:
            if e.kind == 'damage' and e.actor == member.character.id and any(
                    name in e.details['skill'] for name in ('拟造阳华', '千早振')):
                values = [u['values']['additive_base_damage'] for u in e.details['buff_usages']
                          if (u.get('origin') or {}).get('source') == 'weapon:cinnabarspindle']
                hits.append((e.frame, values[0] if values else None))
        return hits

    first, *blossoms = skill_hits(albedo)
    probe = ActionRequest(party=[albedo, kazuha], action=Skill(name='probe', multiplier=0, element=Element.NONE))
    assert first[1] == pytest.approx(0.8 * resolve_member_stats(probe, 0)['defense'])
    assert [extra is not None for _, extra in blossoms] == [False, True]
    assert blossoms[0][0] < first[0] + 96 <= blossoms[1][0]
    assert skill_hits(kazuha)[0][1] == pytest.approx(0.8 * resolve_member_stats(probe, 1)['defense'])


# --- 3. 笼钓瓶一心 ---


def test_kagotsurube_isshin_explicit_and_battle_snapshot_timing():
    keqing = _member('keqing', 'kagotsurubeisshin')
    fischl = _member('fischl', 'thestringless')
    na = Skill(name='na', multiplier=100, element=Element.NONE, damage_type='normal')
    sk = Skill(name='sk', multiplier=100, element=Element.ELECTRO, damage_type='skill')

    # 未命中 / 后台 / 非普攻重击下落均不触发
    for r in (
        _action_request([keqing, fischl], action=na, hit=False),
        _action_request([keqing, fischl], action=na, caster_index=0, active_index=1),
        _action_request([keqing, fischl], action=sk, caster_index=0, active_index=0),
    ):
        res = calculate_action(r)
        assert keqing.character.id not in res.equipment_states

    # 命中触发：本段不吃刚获得的 15% 攻击力，之后吃到，8s 限频内不重复触发，到期后恢复
    req = _action_request([keqing, fischl], action=na)
    res = calculate_action(req)
    atk_before = resolve_member_stats(req, 0)['attack']
    assert res.damages[0].non_critical == pytest.approx(_damage_math(atk_before, 0.0))

    req2 = apply_action_result(req, res)
    atk_after = resolve_member_stats(req2, 0)['attack']
    base_atk = req.party[0].character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value + resolve_weapon_properties(req.party[0].weapon)[1]
    assert atk_after == pytest.approx(atk_before + 0.15 * base_atk)

    req_icd = expire_kagotsurube_isshin(req2, keqing.character.id, 'buff')
    assert resolve_member_stats(req_icd, 0)['attack'] == pytest.approx(atk_before)
    req_ready = expire_kagotsurube_isshin(req_icd, keqing.character.id, 'icd')
    res_again = calculate_action(req_ready)
    assert res_again.equipment_states[keqing.character.id].effects['weapon:kagotsurubeisshin'].active is True

    # 按帧战斗：触发帧快照包含刚获得的 +15% 攻击力，1 帧后造成 180% 物理伤害，480 帧限频边界
    battle_req = BattleRequest(
        party=[_member('keqing', 'kagotsurubeisshin')],
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Wait(frames=455),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=10),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=10),
        ])],
    )
    out = simulate_battle(battle_req)
    assert out.completed, out.error
    procs = [e for e in out.logs if e.kind == 'damage' and e.details.get('skill') == '笼钓瓶一心·切落风']
    assert len(procs) == 2
    na_hits = [e for e in out.logs if e.kind == 'damage' and e.details.get('skill') == '云来剑法 · 一段伤害']
    assert procs[0].frame == na_hits[0].frame + 1
    assert procs[1].frame == na_hits[2].frame + 1
    assert procs[0].details['breakdown']['scaling_stat_value'] == pytest.approx(atk_after)
    stats_keqing = resolve_member_stats(req2, 0)
    expected_proc = _damage_math(atk_after * 1.8, 0.0) * (1 + stats_keqing['crit_rate'] * stats_keqing['crit_damage'])
    assert procs[0].details['expected'] == pytest.approx(expected_proc)


# --- 4. 「一心传」名刀 ---


def test_prized_isshin_blade_all_three_variants_and_penalty():
    for wkey, has_heal in (
        ('prizedisshinblade', True),
        ('prizedisshinblade-01', False),
        ('prizedisshinblade-02', True),
    ):
        kazuha = _member('kaedeharakazuha', wkey, buffs=[Buff(name='治疗加成', healing_bonus=20.0)])
        req = BattleRequest(
            party=[kazuha],
            enemy=Enemy(level=90),
            log_mode='full',
            rotations=[Rotation(steps=[
                ActionCommand(action='normal_attack_1'),
                Wait(frames=480),
                ActionCommand(action='normal_attack_1'),
                Wait(frames=30),
            ])],
        )
        out = simulate_battle(req)
        assert out.completed, out.error
        stats = resolve_member_stats(req, 0)
        atk = stats['attack']
        procs = [e for e in out.logs if e.kind == 'damage' and e.details.get('skill') == '「一心传」名刀·祟灵']
        heals = [e for e in out.logs if e.kind == 'healing']
        assert len(procs) == 2
        # 附加伤害本身也受 -50% 增伤降低影响
        assert procs[0].details['breakdown']['damage_bonus_multiplier'] == pytest.approx(0.5)
        expected_non_crit = _damage_math(atk * 1.8, -50.0)
        assert procs[0].details['expected'] == pytest.approx(
            expected_non_crit * (1 + stats['crit_rate'] * stats['crit_damage'])
        )
        if has_heal:
            assert len(heals) == 2
            # 治疗吃装备者治疗加成 (+20%)
            assert heals[0].details['amount'] == pytest.approx(atk * 1.0 * 1.2)
        else:
            assert heals == []

    # 显式接口限频恢复
    m = _member('kaedeharakazuha', 'prizedisshinblade')
    r = _action_request([m], action=Skill(name='na', multiplier=100, element=Element.NONE, damage_type='normal'))
    res = calculate_action(r)
    r2 = apply_action_result(r, res)
    assert r2.equipment_states[m.character.id].effects['weapon:prizedisshinblade'].ready is False
    r3 = expire_prized_isshin_blade(r2, m.character.id)
    assert r3.equipment_states[m.character.id].effects['weapon:prizedisshinblade'].ready is True


# --- 5. 东花坊时雨 ---


def test_toukabou_shigure_reaction_off_field_defeat_reset_and_live_snapshot():
    keqing = _member('keqing', 'toukaboushigure', refinement=5)
    fischl = _member('fischl', 'thestringless')
    sk = Skill(name='sk', multiplier=100, element=Element.ELECTRO, damage_type='skill')

    # 后台反应伤害也能触发施加「纸伞作祟」
    req = _action_request([keqing, fischl], action=sk, caster_index=0, active_index=1)
    eff = ActionEffects()
    r_res = ReactionDamageResult(
        non_critical=1000.0,
        critical=2000.0,
        expected=1000.0,
        effective_crit_rate=0.0,
        effective_crit_damage=1.0,
        breakdown=ReactionDamageBreakdown(
            reaction=Reaction.OVERLOADED,
            origin='indirect',
            element=Element.PYRO,
            reaction_multiplier=2.0,
            weights=[1.0],
        ),
        contributions=[],
        amount=1000.0,
        critical_hit=False,
    )
    observe_reaction_damage(req, keqing.character.id, r_res, eff)
    out_evt = req
    state = out_evt.equipment_states[keqing.character.id].effects['weapon:toukaboushigure']
    assert state.active is True and state.ready is False

    # 生效期间伤害提升 32%（后台也吃）
    stats = resolve_member_stats(out_evt, 0)
    atk = stats['attack']
    res_buffed = calculate_action(out_evt)
    assert res_buffed.damages[0].non_critical == pytest.approx(_damage_math(atk, 32.0))

    # 击败敌人清除状态与限频
    defeat_inputs = {keqing.character.id: {'weapon:toukaboushigure': ToukabouShigureInputs(enemy_defeated=True)}}
    req_defeat = out_evt.model_copy(update={'equipment_inputs': defeat_inputs})
    res_defeat = calculate_action(req_defeat)
    req_after_defeat = apply_action_result(req_defeat, res_defeat)
    state_after = req_after_defeat.equipment_states[keqing.character.id].effects['weapon:toukaboushigure']
    assert state_after.active is False and state_after.ready is True
    assert req_after_defeat.equipment_inputs == {}

    # 10 秒结束状态失效、15 秒结束限频恢复
    req_exp_debuff = expire_toukabou_shigure(out_evt, keqing.character.id, 'debuff')
    assert req_exp_debuff.equipment_states[keqing.character.id].effects['weapon:toukaboushigure'].active is False
    req_exp_icd = expire_toukabou_shigure(req_exp_debuff, keqing.character.id, 'icd')
    assert req_exp_icd.equipment_states[keqing.character.id].effects['weapon:toukaboushigure'].ready is True


# --- 6. 水仙十字之剑 ---


def test_sword_of_narzissenkreuz_arkhe_filter_delay_and_swap_persistence():
    # 具有始基力的角色（芙宁娜 / 琳妮特）不触发
    for arkhe_char in ('furina', 'lynette'):
        out_arkhe = simulate_battle(BattleRequest(
            party=[_member(arkhe_char, 'swordofnarzissenkreuz', refinement=5)],
            enemy=Enemy(level=90),
            log_mode='full',
            rotations=[Rotation(steps=[ActionCommand(action='normal_attack_1'), Wait(frames=30)])],
        ))
        assert out_arkhe.completed, out_arkhe.error
        assert not any(
            e.kind == 'damage' and e.details.get('skill') == '水仙十字之剑·勇者之剑'
            for e in out_arkhe.logs
        )

    # 无始基力角色（刻晴）：命中后 6 帧造成 320% 物理伤害，切人后仍会发生，12 秒（720 帧）限频
    keqing = _member('keqing', 'swordofnarzissenkreuz', refinement=5)
    fischl = _member('fischl', 'thestringless')
    out = simulate_battle(BattleRequest(
        party=[keqing, fischl],
        enemy=Enemy(level=90),
        log_mode='full',
        rotations=[Rotation(steps=[
            ActionCommand(action='normal_attack_1'),
            Swap(actor='fischl'),
            Wait(frames=730),
            Swap(actor='keqing'),
            ActionCommand(action='normal_attack_1'),
            Wait(frames=20),
        ])],
    ))
    assert out.completed, out.error
    na_hits = [e for e in out.logs if e.kind == 'damage' and e.details.get('skill') == '云来剑法 · 一段伤害']
    procs = [e for e in out.logs if e.kind == 'damage' and e.details.get('skill') == '水仙十字之剑·勇者之剑']
    assert len(procs) == 2
    assert procs[0].frame == na_hits[0].frame + 6
    assert procs[1].frame == na_hits[1].frame + 6

    # 显式限频恢复
    r = _action_request([keqing], action=Skill(name='na', multiplier=100, element=Element.NONE, damage_type='normal'))
    r2 = apply_action_result(r, calculate_action(r))
    assert r2.equipment_states[keqing.character.id].effects['weapon:swordofnarzissenkreuz'].ready is False
    r3 = expire_sword_of_narzissenkreuz(r2, keqing.character.id)
    assert r3.equipment_states[keqing.character.id].effects['weapon:swordofnarzissenkreuz'].ready is True
