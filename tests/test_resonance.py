"""元素共鸣：满四人、同元素两名生效；常驻属性、粉碎之冰按敌人状态、迅捷之风缩短冷却与开关。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Skill, Swap, Wait,
                          calculate_action, load_character, simulate_battle)
from gi_simulator.engine import resonance
from gi_simulator.engine.member_stats import collect_member_buffs, resolve_member_stats
from gi_simulator.models.actions import HitContext
from gi_simulator.models.battle_config import TeamConfig
from gi_simulator.skills.shenhe import actions as shenhe

HYDRO_TEAM = ('furina', 'xingqiu', 'yelan', 'kaedeharakazuha')
CRYO_TEAM = ('shenhe', 'citlali', 'furina', 'kaedeharakazuha')
ANEMO_TEAM = ('kaedeharakazuha', 'sucrose', 'furina', 'shenhe')


def party(keys):
    return [PartyMember(character=load_character(key)) for key in keys]


def request(keys, *, enabled=True, action=None, **kwargs):
    action = action or Skill(name='查询', multiplier=0, element='none')
    return ActionRequest(party=party(keys), action=action, elemental_resonance=enabled, **kwargs)


@pytest.mark.parametrize('keys,expected', [
    (HYDRO_TEAM, {'hydro'}),
    (CRYO_TEAM, {'cryo'}),
    (('shenhe', 'citlali', 'kaedeharakazuha', 'sucrose'), {'cryo', 'anemo'}),
    (('shenhe', 'furina', 'kaedeharakazuha', 'xingqiu'), {'hydro'}),
    (('shenhe', 'citlali', 'furina'), set()),  # 不满四人
])
def test_active_resonances(keys, expected):
    assert resonance.active_resonances(party(keys)) == expected
    assert resonance.active_resonances(party(keys), enabled=False) == frozenset()


def test_hydro_resonance_raises_every_members_hp():
    on, off = request(HYDRO_TEAM), request(HYDRO_TEAM, enabled=False)
    for index, member in enumerate(on.party):
        base_hp = resolve_member_stats(off, index)['hp']
        assert resolve_member_stats(on, index)['hp'] > base_hp
        names = [buff.name for buff in collect_member_buffs(on, index)]
        assert names.count('愈疗之水') == 1
        assert '愈疗之水' not in [buff.name for buff in collect_member_buffs(off, index)]


def test_static_buffs_are_absent_below_four_members():
    req = request(('furina', 'xingqiu', 'yelan'))
    assert not resonance.party_buffs(req)


def test_cryo_resonance_needs_cryo_or_frozen_enemy():
    def hit(auras, enabled=True):
        req = request(CRYO_TEAM, enabled=enabled, action=shenhe.cast_skill(),
                      hit_contexts=[HitContext(enemy_auras=auras)])
        return calculate_action(req).damages[0]

    plain = hit([])
    for auras in (['cryo'], ['frozen'], ['hydro', 'cryo']):
        boosted = hit(auras)
        assert boosted.effective_crit_rate == pytest.approx(plain.effective_crit_rate + .15)
        assert boosted.expected > plain.expected
        usage = next(u for u in boosted.buff_usages if u.name == '粉碎之冰')
        assert usage.origin.source == 'resonance' and usage.values == {'crit_rate': pytest.approx(.15)}
    assert hit(['hydro']).effective_crit_rate == pytest.approx(plain.effective_crit_rate)
    assert hit(['cryo'], enabled=False).effective_crit_rate == pytest.approx(plain.effective_crit_rate)
    # 敌人状态未知（显式动作未提供）时不生效。
    unknown = calculate_action(request(CRYO_TEAM, action=shenhe.cast_skill())).damages[0]
    assert unknown.effective_crit_rate == pytest.approx(plain.effective_crit_rate)


def test_cryo_resonance_label_in_attack_log():
    out = simulate_battle(BattleRequest(party=party(CRYO_TEAM), log_mode='attacks', rotations=[Rotation(steps=[
        ActionCommand(action='skill'), ActionCommand(action='normal_attack_1'), Wait(frames=120)])]))
    assert out.completed, out.error
    text = out.format_attacks()
    assert '元素共鸣 / 粉碎之冰：暴击率 +15%' in text
    assert any('粉碎之冰 (cryo)' in a for a in out.assumptions)


def ready_frame(out, actor):
    return next(e.details['ready_frame'] for e in out.logs if e.kind == 'cooldown' and e.actor == actor)


def test_anemo_resonance_shortens_cooldowns():
    def run(enabled):
        return simulate_battle(BattleRequest(party=party(ANEMO_TEAM), log_mode='full', elemental_resonance=enabled,
                                             rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=60)])]))
    on, off = run(True), run(False)
    assert on.completed and off.completed
    kazuha = load_character('kaedeharakazuha').id
    cooldown_off = ready_frame(off, kazuha)
    cooldown_on = ready_frame(on, kazuha)
    assert cooldown_on < cooldown_off
    # 冷却起点相同，缩短 5%（按帧向上取整）。
    start = next(e.frame for e in off.logs if e.kind == 'action_start' and e.actor == kazuha)
    assert cooldown_on - start == pytest.approx((cooldown_off - start) * .95, abs=1)


def test_team_config_switch():
    assert TeamConfig.model_validate({'party': [{'character': 'furina'}], 'elemental_resonance': False}).elemental_resonance is False


DENDRO_TEAM = ('nahida', 'baizhu', 'xingqiu', 'raidenshogun')
ELECTRO_TEAM = ('raidenshogun', 'kukishinobu', 'nahida', 'xingqiu')


@pytest.mark.parametrize('reaction,mastery', [('bloom', 30), ('hyperbloom', 20), ('swirl', 0)])
def test_dendro_resonance_mastery_after_reactions(reaction, mastery):
    from gi_simulator import apply_action_result, record_combat_events
    from gi_simulator.models.events import ReactionEvent
    elements = {'bloom': ['hydro', 'dendro'], 'hyperbloom': ['electro', 'hydro', 'dendro'], 'swirl': ['anemo', 'hydro']}
    r = request(DENDRO_TEAM)
    before = resolve_member_stats(r, 2)['elemental_mastery']
    event = ReactionEvent(source_id='xingqiu', reaction=reaction, elements=elements[reaction])
    after = apply_action_result(r, record_combat_events(r, [event, event]))
    assert resolve_member_stats(after, 2)['elemental_mastery'] - before == pytest.approx(mastery)
    off = request(DENDRO_TEAM, enabled=False)
    off = apply_action_result(off, record_combat_events(off, [event]))
    assert resolve_member_stats(off, 2)['elemental_mastery'] == resolve_member_stats(request(DENDRO_TEAM, enabled=False),
                                                                                     2)['elemental_mastery']


@pytest.mark.parametrize('ongoing,mastery', [(False, 30), (True, 0)])
def test_dendro_resonance_ignores_ongoing_burning(ongoing, mastery):
    """gcsim 只在燃烧开始时发出 OnBurning：燃烧进行中的再次附着不触发蔓生之草。"""
    from gi_simulator import apply_action_result, record_combat_events
    from gi_simulator.models.events import ReactionEvent
    r = request(DENDRO_TEAM)
    before = resolve_member_stats(r, 2)['elemental_mastery']
    event = ReactionEvent(source_id='nahida', reaction='burning', elements=['pyro', 'dendro'], ongoing=ongoing)
    after = apply_action_result(r, record_combat_events(r, [event]))
    assert resolve_member_stats(after, 2)['elemental_mastery'] - before == pytest.approx(mastery)


def test_electro_resonance_particles_every_five_seconds():
    from gi_simulator import Swap
    steps = [ActionCommand(action='skill'), Swap(actor='kukishinobu'), ActionCommand(action='skill'),
             Swap(actor='raidenshogun'), *[ActionCommand(action='normal') for _ in range(15)], Wait(frames=300)]

    def run(enabled):
        return simulate_battle(BattleRequest(party=[PartyMember(character=load_character(k)) for k in (
            'nahida', 'raidenshogun', 'kukishinobu', 'xingqiu')], log_mode='full', elemental_resonance=enabled,
            rotations=[Rotation(steps=steps)]))
    on, off = run(True), run(False)
    assert on.completed and off.completed, on.error
    count = lambda out: [e.frame for e in out.logs if e.kind == 'particles_spawn' and e.details['count'] == 1
                         and e.details['element'] == 'electro' and e.details['pickup_frame'] == e.frame]
    frames = count(on)
    assert frames and not count(off) and all(b - a >= 300 for a, b in zip(frames, frames[1:]))


GEO_TEAM = ('zhongli', 'xilonen', 'kaedeharakazuha', 'furina')


def test_geo_resonance_shielded_bonus_for_active_member():
    r = request(GEO_TEAM, shielded=True)
    assert any(b.shield_strength == pytest.approx(.15) for b in collect_member_buffs(r, 0) if b.name == '坚定之岩')
    # 护盾增伤是命中级增益，不在队员属性里（不会被锁面板冻结）。
    assert not any(b.damage_bonus for b in collect_member_buffs(r, 0) if b.name == '坚定之岩')
    hit = Skill(name='岩击', multiplier=1, element='geo')

    def damage(caster_index=0, **kwargs):
        return calculate_action(request(GEO_TEAM, action=hit, caster_index=caster_index, **kwargs)).damages[0]

    plain, shielded = damage(), damage(shielded=True)
    bonus = plain.breakdown.damage_bonus_multiplier
    assert shielded.breakdown.damage_bonus_multiplier == pytest.approx(bonus + .15)
    assert shielded.non_critical == pytest.approx(plain.non_critical * (bonus + .15) / bonus)
    # 施法者不是当前场上角色时不享受。
    assert damage(caster_index=1, shielded=True).non_critical == pytest.approx(damage(caster_index=1).non_critical)
    shred = resonance.geo_shred(r, r.party[0].character.id)
    assert shred.buff.elemental_resistance_shred and shred.duration == 15
    assert resonance.geo_shred(r, r.party[1].character.id) is None



def test_geo_resonance_moondrift_counts_like_a_shield():
    """附近存在月结晶反应形成的月笼时，坚定之岩的增伤与减抗同样生效（gcsim updateGeoResonance）。"""
    hit = Skill(name='岩击', multiplier=1, element='geo')
    plain = calculate_action(request(GEO_TEAM, action=hit)).damages[0]
    drift = calculate_action(request(GEO_TEAM, action=hit, moondrift=True)).damages[0]
    assert drift.breakdown.damage_bonus_multiplier == pytest.approx(plain.breakdown.damage_bonus_multiplier + .15)
    r = request(GEO_TEAM, moondrift=True)
    assert resonance.geo_shred(r, r.party[0].character.id) is not None
    assert resonance.geo_shred(request(GEO_TEAM), r.party[0].character.id) is None


def test_battle_moondrift_tracks_lunar_crystallize_lifecycle():
    """月笼随月结晶生成、到期时消失；期间当前场上角色的命中触发坚定之岩减抗。"""
    steps = [Swap(actor='furina'), ActionCommand(action='skill'), Swap(actor='zibai'), ActionCommand(action='skill'),
             *[ActionCommand(action='normal') for _ in range(4)], Wait(frames=900)]
    out = simulate_battle(BattleRequest(party=party(('zibai', 'illuga', 'columbina', 'furina')), log_mode='full',
                                        rotations=[Rotation(steps=steps)]))
    assert out.completed, out.error
    drift = [e for e in out.logs if e.kind == 'reaction_construct' and e.details.get('construct') == 'moondrift']
    assert drift and drift[-1].details['operation'] == 'expire'
    created = min(e.frame for e in out.logs if e.kind == 'reaction' and e.details['reaction'] == 'lunar_crystallize')
    shreds = [e.frame for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'resonance.geo_shred']
    assert shreds and min(shreds) >= created
    assert not out.final_state.get('moondrift', False)

def test_battle_geo_resonance_from_zhongli_shield():
    out = simulate_battle(BattleRequest(party=party(GEO_TEAM), log_mode='full', rotations=[Rotation(steps=[
        ActionCommand(action='skill_hold'), ActionCommand(action='normal'), Wait(frames=1300)])]))
    assert out.completed, out.error
    assert [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'resonance.geo_shred']
    assert not out.final_state.get('shielded', False)


def test_geo_resonance_follows_crystallize_shield_after_swap():
    """结晶护盾保护当前场上角色（gcsim 的 Target=-1）：娜维娅拾取后切到行秋，行秋的普攻享受坚定之岩并减岩抗。
    与 gcsim 逐段一致（行秋普攻 1447、第二次玫瑰晶弹 71853，见 scripts/compare_gcsim.py）。"""
    from gi_simulator import PickUpCrystallize, Swap
    out = simulate_battle(BattleRequest(party=party(('navia', 'xingqiu', 'zhongli', 'bennett')), log_mode='full',
                                        rotations=[Rotation(steps=[
                                            Swap(actor='xingqiu'), ActionCommand(action='skill'),
                                            Swap(actor='navia'), ActionCommand(action='skill'), Wait(frames=80),
                                            PickUpCrystallize(element='hydro'),
                                            Swap(actor='xingqiu'), ActionCommand(action='normal'),
                                            Wait(frames=20)])]))
    assert out.completed, out.error
    xingqiu = load_character('xingqiu').id
    pickup = next(e.frame for e in out.logs if e.kind == 'reaction_output'
                  and e.details.get('output_kind') == 'crystallize_pickup')
    normal = [e for e in out.logs if e.kind == 'damage' and e.actor == xingqiu and e.frame > pickup]
    assert normal
    assert all(any(u['origin'].get('mechanism_id') == 'resonance:geo.shielded' for u in e.details['buff_usages'])
               for e in normal)
    assert any(e.kind == 'buff' and e.details.get('effect') == 'resonance.geo_shred' and e.frame == normal[0].frame
               for e in out.logs)


def test_geo_resonance_bonus_is_read_when_each_hit_lands():
    """gcsim 的坚定之岩增伤是攻击修正，命中时须为场上角色：娜维娅普攻三段锁面板后切到行秋，
    切人前命中的两枚晶弹享受增伤，切人后命中的最后一枚不享受（与 gcsim 逐段一致）。"""
    from gi_simulator import PickUpCrystallize, Swap
    out = simulate_battle(BattleRequest(party=party(('navia', 'xingqiu', 'zhongli', 'bennett')), log_mode='full',
                                        rotations=[Rotation(steps=[
                                            Swap(actor='xingqiu'), ActionCommand(action='skill'),
                                            Swap(actor='navia'), ActionCommand(action='skill'), Wait(frames=80),
                                            PickUpCrystallize(element='hydro'), *[ActionCommand(action='normal')] * 3,
                                            Swap(actor='xingqiu'), ActionCommand(action='normal'),
                                            Wait(frames=60)])]))
    assert out.completed, out.error
    navia = load_character('navia').id
    swap = [e.frame for e in out.logs if e.kind == 'swap'][-1]
    third = [e for e in out.logs if e.kind == 'damage' and e.actor == navia and e.details['skill'].endswith('三段伤害')]

    def shielded(e):
        return any(u['origin'].get('mechanism_id') == 'resonance:geo.shielded' for u in e.details['buff_usages'])

    before, after = [e for e in third if e.frame < swap], [e for e in third if e.frame > swap]
    assert len(before) == 2 and len(after) == 1
    assert all(map(shielded, before)) and not shielded(after[0])
    assert after[0].details['breakdown']['damage_bonus_multiplier'] == pytest.approx(
        before[0].details['breakdown']['damage_bonus_multiplier'] - .15)


def test_compare_gcsim_keeps_pickup_in_script_order():
    """gcsim 在 wait 结束时才执行下一句，拾取写在原位置即与本项目同帧；挪到下一动作之后会晚于那个动作的命中。"""
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / 'scripts' / 'compare_gcsim.py'
    spec = importlib.util.spec_from_file_location('compare_gcsim', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    main = {'sands': 'attack_percent', 'goblet': 'geo_damage_bonus', 'circlet': 'crit_damage'}
    config = module.gcsim_config({'party': [{'key': k, 'weapon': ['favoniussword', 1], 'main': main}
                                            for k in ('navia', 'xingqiu')],
                                  'rotation': [['navia', 'skill'], ['wait', 80], ['pick_up_crystallize', 'hydro'],
                                               ['xingqiu', 'normal'], ['pick_up_crystallize', 'any'],
                                               ['navia', 'normal', 'normal']]}, 10, 1)
    assert config.endswith('navia skill;\nwait(80);\npick_up_crystallize("hydro");\nxingqiu attack;\n'
                           'pick_up_crystallize("any");\nnavia attack, attack;\n')
