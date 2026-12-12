"""秘星典谕：精炼参数、战技开启 / 重置窗口、全队反应叠层（含后台）、星超导暴伤、到期与按帧战斗。"""
import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    PartyMember,
    Rotation,
    SimulationRequest,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    load_weapon,
    simulate_battle,
)
from gi_simulator.catalog.characters import MITYA
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.runtime import _member_context
from gi_simulator.equipment.weapons.star_sealed_edict.mechanics import StarSealedEdict, expire_star_sealed_edict
from gi_simulator.equipment.weapons.star_sealed_edict.models import StarSealedEdictState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.mitya import actions as mitya

MID = MITYA.character_id
KAEYA = 10000015
SOURCE = 'weapon:starsealededict'
WINDOW = 'starsealededict.window'


def _request(refinement=1, *, active=0, weapon=True):
    return ActionRequest(
        action=mitya.cast_skill(),
        caster_index=0,
        active_index=active,
        party=[
            PartyMember(character=load_character('mitya'),
                        weapon=load_weapon('starsealededict', refinement=refinement) if weapon else None),
            PartyMember(character=load_character('kaeya')),
        ],
    )


def _cast(req, action=None):
    req = req.model_copy(deep=True, update={'action': action or mitya.cast_skill()})
    return apply_action_result(req, calculate_action(req))


def _state(req):
    return req.equipment_states.get(MID, EquipmentState()).effect(SOURCE)


def _react(req, source=KAEYA, reaction=Reaction.SUPERCONDUCT, elements=('cryo', 'electro'), **fields):
    """按装备 Hook 结算一次反应事件，返回提交状态后的新请求与效果描述。"""
    event = ReactionEvent(source_id=source, reaction=reaction, elements=elements, **fields)
    effects = StarSealedEdict().on_event(_member_context(req, 0), req, event)
    req = req.model_copy(deep=True)
    for change in effects.state_changes:
        req.equipment_states[change.source_id].effects[change.key] = change.state
    return req, effects


def _em(req):
    return resolve_member_stats(req, 0)['elemental_mastery']


def _crit_damage(req, reaction):
    return calculate_damage(SimulationRequest(
        character=req.party[0].character, weapon=req.party[0].weapon,
        equipment_state=req.equipment_states.get(MID, EquipmentState()),
        skill=Skill(name='测试', element='anemo' if reaction == Reaction.STELLAR_SWIRL else 'electro', damage_type='skill', scaling_stat='attack', multiplier=100,
                    reaction_damage=reaction),
    )).effective_crit_damage


def test_registration_and_upstream_data():
    registration = equipment_registration(SOURCE)
    assert registration.key == 'starsealededict'
    assert registration.identity == 14525
    assert registration.metadata.weapon_type == 'WEAPON_CATALYST'
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_window_and_stacks(refinement):
    crit, em, em_stack, stellar = 0.18 + 0.06 * refinement, 36 + 12 * refinement, 18 + 6 * refinement, 0.09 + 0.03 * refinement
    req = _request(refinement)
    base_em = _em(_request(weapon=False))
    # 90 级副属性 88.2% + 常驻暴伤
    assert (resolve_member_stats(req, 0)['crit_damage'] - resolve_member_stats(_request(weapon=False), 0)['crit_damage']
            == pytest.approx(0.882 + crit, abs=1e-3))
    assert _em(req) == pytest.approx(base_em)
    base_crit = _crit_damage(req, None)

    # 未施放战技时反应不叠层
    idle, effects = _react(req)
    assert not effects.state_changes and _em(idle) == pytest.approx(base_em)

    req = _cast(req)
    assert _state(req).active and _state(req).stacks == 0
    assert _em(req) == pytest.approx(base_em + em)
    for stacks in (1, 2, 3, 3):
        req, effects = _react(req)
        assert not effects.state_events  # 叠层不刷新持续时间
        assert _state(req).stacks == stacks
        assert _em(req) == pytest.approx(base_em + em + em_stack * stacks)
        # 只提升星超导反应伤害的暴伤
        assert _crit_damage(req, Reaction.STELLAR_CONDUCT) == pytest.approx(base_crit + stellar * stacks)
        assert _crit_damage(req, Reaction.STELLAR_SWIRL) == pytest.approx(base_crit)
        assert _crit_damage(req, None) == pytest.approx(base_crit)

    expired = expire_star_sealed_edict(req, 'mitya')
    assert _state(expired) == StarSealedEdictState()
    assert _em(expired) == pytest.approx(base_em)
    assert _state(req).stacks == 3  # 输入请求不被修改


def test_recast_clears_stacks_and_restarts_window():
    req = _cast(_request())
    req, _ = _react(req)
    req, _ = _react(req)
    result = calculate_action(req.model_copy(update={'action': mitya.cast_skill(hold=True)}))
    assert [(e.operation, e.duration) for e in result.state_events if e.key == WINDOW] == [('refresh', 20)]
    req = apply_action_result(req, result)
    assert _state(req).active and _state(req).stacks == 0


def test_triggers_and_non_triggers():
    # 爆发、普攻不开启窗口
    for action in (mitya.cast_burst(), mitya.cast_normal(1)):
        assert not _state(_cast(_request(), action)).active
    # 后台施放战技同样开启，任意队员（含装备者）的任意反应均叠层
    req = _cast(_request(active=1))
    assert _state(req).active
    req, _ = _react(req, source=MID, reaction=Reaction.STELLAR_CONDUCT)
    req, _ = _react(req, source=KAEYA, reaction=Reaction.FREEZE, elements=('cryo', 'hydro'))
    assert _state(req).stacks == 2
    # 燃烧持续中的再次附着、队伍外来源不叠层
    for fields in ({'source': MID, 'reaction': Reaction.BURNING, 'elements': ('pyro', 'dendro'), 'ongoing': True},
                   {'source': 10000025}):
        _, effects = _react(req, **fields)
        assert not effects.state_changes


def test_state_requires_window():
    with pytest.raises(ValueError):
        StarSealedEdictState(stacks=1)


def test_battle_stacks_off_field_and_expires():
    out = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('mitya'), weapon=load_weapon('starsealededict')),
            PartyMember(character=load_character('kaeya')),
        ],
        active_index=0,
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(actor='mitya', action='skill'),
            Swap(actor='kaeya'),
            ActionCommand(actor='kaeya', action='skill'),
            Wait(frames=1300),
        ])],
        log_mode='full',
    ))
    assert out.completed, out.error
    starts = [e.frame for e in out.logs if e.kind == 'state' and e.details.get('key') == WINDOW]
    ends = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == WINDOW]
    assert len(starts) == 1 and ends == [starts[0] + 1200]
    reactions = [e.frame for e in out.logs if e.kind == 'reaction']
    traces = [(e.frame, e.details['trace']) for e in out.logs if e.kind == 'mechanism']
    gained = [(frame, t['details']['stacks']) for frame, t in traces
              if t['mechanism_id'] == f'{SOURCE}.stack' and t['kind'] == 'equipment_trigger' and t['status'] == 'triggered']
    # 米提亚在后台，凯亚等触发的每次反应当帧叠一层，至多 3 层
    assert gained == [(frame, i + 1) for i, frame in enumerate(reactions[:3])]
    assert gained


def test_battle_stellar_conduct_damage_reads_stacks():
    out = simulate_battle(BattleRequest(
        party=[
            PartyMember(character=load_character('mitya'), weapon=load_weapon('starsealededict')),
            PartyMember(character=load_character('kaeya')),
        ],
        active_index=1,
        damage_mode='expected',
        rotations=[Rotation(steps=[
            ActionCommand(actor='kaeya', action='skill'),
            Swap(actor='mitya'),
            ActionCommand(actor='mitya', action='skill_hold'),
            ActionCommand(actor='mitya', action='burst'),
            ActionCommand(actor='mitya', action='charged_attack[beacons=3]'),
        ])],
        log_mode='full',
    ))
    assert out.completed, out.error
    # 战技与爆发各触发一次星超导：递变聚爆的三段直接星超导均按 2 层计算
    assert sum(e.kind == 'reaction' for e in out.logs) == 2
    hits = [e.details for e in out.logs if e.kind == 'damage' and e.details.get('reaction') == 'stellar_conduct']
    assert len(hits) == 3
    for hit in hits:
        values = {u['origin']['mechanism_id']: u['values'] for u in hit['buff_usages']}
        assert values[f'{SOURCE}.window'] == {'elemental_mastery': pytest.approx(48)}
        assert values[f'{SOURCE}.stack'] == {'elemental_mastery': pytest.approx(48)}
        assert values[f'{SOURCE}.stellar_crit_damage'] == {'reaction.crit_damage': pytest.approx(0.24)}
