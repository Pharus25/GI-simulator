"""Automatic reactions use the final hit, atomic hooks, and per-component inputs."""
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from gi_simulator import (
    ActionCommand, ActionTiming, AttachmentConfig, BattleRequest, Buff, Element,
    Reaction, Rotation, Skill, Swap, Wait, artifacts_from_stats, simulate_battle,
)
from gi_simulator.battle.aura import Aura
from gi_simulator.battle.runtime import Battle
from gi_simulator.battle.timing import merge_timings, resolve_timing
from gi_simulator.extensions.registry import characters


def elemental_hit(element, *, name=None, **timing):
    return ActionCommand(action=Skill(name=name or element, multiplier=100, element=element),
                         timing=ActionTiming(**{'duration_frames': 0, 'hit_frames': [0], **timing}))


@pytest.fixture
def install_hooks(monkeypatch):
    def install(**overrides):
        registration = characters()['escoffier']
        hooks = replace(registration.hooks(), **overrides)
        monkeypatch.setitem(characters(), 'escoffier', replace(registration, hooks_loader=lambda: hooks))
    return install


def test_attachment_merging_and_input_json_roundtrip():
    builtin = ActionTiming(duration_frames=1, hit_frames=[0, 0], aura_units=1,
                           hit_applications={0: dict(aura_units=2, icd_group='shared')})
    profile = ActionTiming(hit_applications={0: dict(icd_frames=0), 1: dict(aura_units=0)})
    template = ActionTiming(hit_applications={0: dict(icd_hits=2)})
    instance = ActionTiming(aura_units=4, hit_applications={0: dict(aura_units=None, blunt=False)})
    before = deepcopy([builtin, profile, template, instance])
    merged, origins = merge_timings(('builtin', builtin), ('profile', profile),
                                    ('template', template), ('instance', instance))
    assert merged.aura_units == 4
    assert merged.hit_applications[0] == AttachmentConfig(
        aura_units=2, icd_group='shared', icd_frames=0, icd_hits=2, blunt=False)
    assert merged.hit_applications[1].aura_units == 0
    assert origins['hit_applications.0.aura_units'] == 'builtin'
    assert origins['hit_applications.0.blunt'] == 'instance'
    assert [builtin, profile, template, instance] == before
    request = BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=[
        ActionCommand(action='normal_attack_3', timing=merged)])])
    restored = BattleRequest.model_validate_json(request.model_dump_json())
    assert restored.rotations == request.rotations
    assert restored.model_dump() == request.model_dump()


@pytest.mark.parametrize('index', [-1, 'bad', 1.5])
def test_invalid_attachment_index(index):
    with pytest.raises(ValidationError):
        ActionTiming(hit_applications={index: dict(aura_units=1)})


def test_attachment_bounds_checked_after_layers_merge():
    profile = {'escoffier.normal_attack_1': ActionTiming(hit_applications={1: dict(aura_units=2)})}
    with pytest.raises(ValueError, match='hit_applications index'):
        resolve_timing('escoffier', 'normal_attack_1', profile)
    timing, _ = resolve_timing('escoffier', 'normal_attack_1', profile,
                               instance=ActionTiming(hit_frames=[0, 1]))
    assert timing.hit_applications[1].aura_units == 2


@pytest.mark.parametrize('aura,trigger,reaction,multiplier,consumed', [
    ('hydro', 'pyro', 'vaporize', 1.5, .5),
    ('pyro', 'hydro', 'vaporize', 2., 1.6),
    ('cryo', 'pyro', 'melt', 2., 1.6),
    ('pyro', 'cryo', 'melt', 1.5, .5),
])
@pytest.mark.parametrize('mastery,bonus', [(0, 0), (200, 20)])
def test_automatic_amplification_and_consumption(aura, trigger, reaction, multiplier, consumed, mastery, bonus):
    steps = [elemental_hit(aura, aura_units=2), elemental_hit(trigger)]
    request = BattleRequest(party=[dict(character='escoffier', buffs=[
        Buff(name='reaction stats', elemental_mastery=mastery, reaction_bonus=bonus)])],
        rotations=[Rotation(steps=steps)])
    out = simulate_battle(request)
    assert out.completed, out.error
    events = [e for e in out.logs if e.kind == 'reaction']
    assert len(events) == 1
    event = events[0]
    expected = multiplier * (1 + 2.78 * mastery / (1400 + mastery) + bonus / 100)
    assert event.details['reaction'] == reaction
    assert event.details['reaction_multiplier'] == pytest.approx(expected)
    assert event.details['consumed'] == pytest.approx(consumed)
    assert event.details['element'] == trigger and event.details['hit'] == 0
    assert trigger not in out.final_state['aura']
    if consumed < 1.6:
        assert out.final_state['aura'][aura]['units'] == pytest.approx(1.6 - consumed)
    else:
        assert out.final_state['aura'] == {}
    baseline = request.model_copy(deep=True)
    baseline.rotations[0].steps[0].timing.aura_units = 0
    plain = simulate_battle(baseline)
    a = next(e.details['expected'] for e in out.logs if e.kind == 'damage' and e.details['skill'] == trigger)
    b = next(e.details['expected'] for e in plain.logs if e.kind == 'damage' and e.details['skill'] == trigger)
    assert a == pytest.approx(b * expected)


def test_pyro_refresh_updates_decay_only_when_amount_changes():
    aura = Aura()
    aura.apply('pyro', 2, False)
    initial = deepcopy(aura.values['pyro'])
    aura.apply('pyro', 1, False)
    assert aura.values['pyro'] == initial  # Weaker input cannot replace a stronger aura.
    aura.advance(500)
    aura.apply('pyro', 1, False)
    assert aura.values['pyro']['units'] == pytest.approx(.8)
    assert aura.values['pyro']['decay'] == pytest.approx(.8 / 570)
    assert aura.values['pyro']['expires'] == 1070
    aura.advance(1070)
    assert not aura.values
    # Cryo/Hydro retain their original decay rate on stronger refreshes.
    aura.apply('cryo', 1, False)
    aura.apply('cryo', 2, False)
    assert aura.values['cryo']['decay'] == pytest.approx(.8 / 570)


def test_no_excess_trigger_aura_or_reaction_after_aura_expires():
    steps = [elemental_hit('hydro'), elemental_hit('pyro', aura_units=4),
             elemental_hit('cryo'), Wait(frames=570), elemental_hit('pyro', name='late')]
    out = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)]))
    assert out.completed, out.error
    assert [e.details['reaction'] for e in out.logs if e.kind == 'reaction'] == ['vaporize']
    assert out.final_state['aura']['pyro']['units'] == pytest.approx(.8)


def test_same_frame_final_elements_and_per_hit_overrides(install_hooks):
    def infuse(request, resolution, context, effects):
        if resolution.skill.source is not None:
            resolution.skill = resolution.skill.model_copy(update={'element': Element.HYDRO})
    install_hooks(before_hit=infuse)
    steps = [elemental_hit('pyro'), ActionCommand(action='normal_attack_3', timing=ActionTiming(
        duration_frames=0, hit_frames=[0, 0], icd_group='normal',
        hit_applications={0: dict(aura_units=0), 1: dict(aura_units=1)}))]
    battle = Battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)]))
    out = battle.run()
    assert out.completed, out.error
    damage = [e for e in out.logs if e.kind == 'damage']
    assert [e.details['reaction_multiplier'] for e in damage] == [1, 1, 2]
    assert [(e.details['element'], e.details['hit']) for e in out.logs if e.kind == 'aura'] == [('pyro', 0), ('hydro', 1)]
    assert battle.elements.icd[battle.ids[0], 'normal'] == (0, 1)
    assert battle.world.reaction is None


def test_gcsim_frame_order_hides_unreacted_aura_from_the_same_frame(install_hooks):
    def infuse(request, resolution, context, effects):
        element = Element.PYRO if infuse.seen == 0 else Element.ANEMO
        infuse.seen += 1
        resolution.skill = resolution.skill.model_copy(update={'element': element})
    infuse.seen = 0
    install_hooks(before_hit=infuse)
    steps = [ActionCommand(action='normal_attack_3', timing=ActionTiming(
        duration_frames=0, hit_frames=[0, 0], icd_frames=0))]

    def reactions(order):
        infuse.seen = 0
        out = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)],
                                             gcsim_frame_order=order))
        assert out.completed, out.error
        return out, [e.details['reaction'] for e in out.logs if e.kind == 'reaction']

    immediate, immediate_reactions = reactions(False)
    assert immediate_reactions == ['swirl']
    ordered, ordered_reactions = reactions(True)
    assert ordered_reactions == []
    assert set(ordered.final_state['aura']) == {'pyro'}
    assert immediate.final_state['aura']


def test_gcsim_frame_order_still_reacts_immediately(install_hooks):
    def infuse(request, resolution, context, effects):
        if resolution.skill.source is None:
            return
        element = Element.PYRO if infuse.seen == 0 else Element.ANEMO
        infuse.seen += 1
        resolution.skill = resolution.skill.model_copy(update={'element': element})
    infuse.seen = 0
    install_hooks(before_hit=infuse)
    steps = [elemental_hit('hydro'), ActionCommand(action='normal_attack_3', timing=ActionTiming(
        duration_frames=0, hit_frames=[0, 0], icd_frames=0))]
    def reactions(order):
        infuse.seen = 0
        out = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)],
                                             gcsim_frame_order=order))
        assert out.completed, out.error
        return [e.details['reaction'] for e in out.logs if e.kind == 'reaction']

    # Hydro is already on the enemy. Pyro vaporizes it on contact, in both modes.
    assert reactions(False)[0] == 'vaporize'
    assert reactions(True)[0] == 'vaporize'


def test_gcsim_wait_counts_from_the_earliest_cancel_frame():
    action = ActionCommand(action=Skill(name='swing', multiplier=100, element='none'),
                           timing=ActionTiming(duration_frames=30, hit_frames=[12], transition_frames={'normal': 10}))

    def run(wait, **flags):
        out = simulate_battle(BattleRequest(party=[dict(character='escoffier')],
                                             rotations=[Rotation(steps=[action, Wait(frames=wait)])], **flags))
        assert out.completed, out.error
        return out.duration_frames

    assert run(5) == 35
    assert run(5, gcsim_wait=True) == 30
    assert run(25, gcsim_wait=True) == 35


def test_same_frame_hits_consume_sequentially(install_hooks):
    def infuse(request, resolution, context, effects):
        if resolution.skill.source is not None:
            resolution.skill = resolution.skill.model_copy(update={'element': Element.HYDRO})
    install_hooks(before_hit=infuse)
    steps = [elemental_hit('pyro'), ActionCommand(action='normal_attack_3', timing=ActionTiming(
        duration_frames=0, hit_frames=[0, 0], icd_frames=0))]
    out = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)]))
    assert out.completed, out.error
    assert [e.details['reaction_multiplier'] for e in out.logs if e.kind == 'damage'] == [1, 2, 1]
    assert out.final_state['aura']['hydro']['units'] == pytest.approx(.8)
    assert len([e for e in out.logs if e.kind == 'reaction_event']) == 1


def test_missed_component_keeps_original_index(monkeypatch, install_hooks):
    from gi_simulator.battle.context import BattleBindings
    original = BattleBindings.party
    def party(self, hook, *args):
        original(self, hook, *args)
        if hook == 'prepare_hit' and args[0].remaining == 2:
            args[1].hit = False
    monkeypatch.setattr(BattleBindings, 'party', party)
    def infuse(request, resolution, context, effects):
        resolution.skill = resolution.skill.model_copy(update={'element': Element.HYDRO})
    install_hooks(before_hit=infuse)
    steps = [ActionCommand(action='normal_attack_3', timing=ActionTiming(
        duration_frames=0, hit_frames=[0, 0], hit_applications={1: dict(aura_units=2)}))]
    out = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)]))
    assert out.completed, out.error
    assert [e.details['hit'] for e in out.logs if e.kind == 'damage'] == [1]
    assert out.final_state['aura']['hydro']['units'] == pytest.approx(1.6)


def test_shared_icd_skips_zero_and_misses_and_respects_count():
    steps = [elemental_hit('pyro', name=str(i), icd_group='shared', aura_units=0 if i == 1 else 1)
             for i in range(7)]
    steps[2].hit = False
    battle = Battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)]))
    out = battle.run()
    assert out.completed, out.error
    assert len([e for e in out.logs if e.kind == 'aura']) == 2
    assert battle.elements.icd[battle.ids[0], 'shared'] == (0, 5)


def test_icd_group_isolated_by_actor():
    steps = [elemental_hit('pyro', icd_group='shared'), Swap(actor='furina', frames=0),
             elemental_hit('pyro', icd_group='shared')]
    out = simulate_battle(BattleRequest(party=[dict(character='escoffier'), dict(character='furina')],
                                       rotations=[Rotation(steps=steps)]))
    assert out.completed, out.error
    assert len({e.actor for e in out.logs if e.kind == 'aura'}) == 2


@pytest.mark.parametrize('blunt', [False, True])
def test_frozen_pyro_resolves_shatter_before_melt(blunt):
    # 冰附着上施加较少的水：冻结之下保留原冰附着的剩余量，钝击火先碎冰再与剩余冰融化。
    steps = [elemental_hit('cryo'), elemental_hit('hydro', aura_units=.5), elemental_hit('pyro', blunt=blunt)]
    battle = Battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)]))
    out = battle.run()
    assert out.completed, out.error
    reactions = [e.details['reaction'] for e in out.logs if e.kind == 'reaction']
    assert reactions == (['freeze', 'shatter', 'melt'] if blunt else ['freeze', 'melt'])
    assert (battle.ids[0], 'pyro') in battle.elements.icd
    assert out.final_state['frozen_until'] == 0


def test_freeze_discards_trigger_excess_but_keeps_origin_aura():
    # KQM Evidence「Simultaneous Hydro/Frozen Application」：1U 冰 → 2U 水只冻结；2U 水 → 1U 冰冻结并保留水。
    def auras(first, second):
        out = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=[
            elemental_hit(first[0], aura_units=first[1]), elemental_hit(second[0], aura_units=second[1])])]))
        assert out.completed, out.error
        return set(out.final_state['aura']), out.final_state['frozen_until'] > 0
    assert auras(('cryo', 1), ('hydro', 2)) == (set(), True)
    assert auras(('hydro', 2), ('cryo', 1)) == ({'hydro'}, True)


@pytest.mark.parametrize('mode', ['zero', 'icd', 'miss', 'immune'])
def test_frozen_pyro_guard_only_for_applying_hits(mode):
    steps = []
    if mode == 'icd':
        steps.append(elemental_hit('pyro', name='prime'))
        steps.append(elemental_hit('hydro', name='clear'))
    steps += [elemental_hit('hydro'), elemental_hit('cryo'),
              elemental_hit('pyro', name='prime' if mode == 'icd' else 'last', aura_units=0 if mode == 'zero' else 1)]
    if mode == 'miss':steps[-1].hit = False
    out = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)],
                                       freeze_immune=mode == 'immune'))
    assert out.completed, out.error


@pytest.mark.parametrize('element', ['electro', 'anemo', 'geo', 'dendro'])
def test_all_element_inputs_and_transient_anemo_geo(element):
    out = simulate_battle(BattleRequest(party=[dict(character='escoffier')],
        rotations=[Rotation(steps=[elemental_hit(element)])]))
    assert out.completed, out.error
    assert out.total_damage > 0
    assert (element in out.final_state['aura']) == (element in ('electro', 'dendro'))


def test_prepare_and_failed_damage_do_not_commit_state(monkeypatch):
    import gi_simulator.equipment.runtime as equipment_runtime
    battle = Battle(BattleRequest(party=[dict(character='escoffier')],
                                  rotations=[Rotation(steps=[elemental_hit('pyro')])]))
    battle.elements.gauge.apply('hydro', 1, False)
    before = deepcopy(battle.elements.gauge.__dict__)
    execution = SimpleNamespace(actor=battle.ids[0], action=Skill(name='pyro', element='pyro', multiplier=100),
                                timing=ActionTiming())
    prepared = battle.elements.prepare(execution, 0, execution.action)
    assert prepared.reaction == Reaction.VAPORIZE
    assert battle.elements.gauge.__dict__ == before and not battle.elements.icd
    def fail(*args, **kwargs):
        raise ValueError('damage failed')
    # 施法者侧输入取定之前失败：附着与反应事件尚未提交（之后的失败发生在反应事件发布之后）。
    monkeypatch.setattr(equipment_runtime, 'collect_hit_buffs', fail)
    out = battle.run()
    assert not out.completed and out.total_damage == 0
    assert battle.elements.gauge.__dict__ == before and not battle.elements.icd
    assert not any(e.kind == 'reaction_event' for e in out.logs)


def test_reaction_equipment_buff_affects_next_same_frame_hit_only():
    artifacts = artifacts_from_stats(main_stats=dict(sands='attack_percent', goblet='attack_percent',
        circlet='crit_rate'), substats={}, sets={'scrolloftheheroofcindercity': 4})
    steps = [elemental_hit('pyro', aura_units=4), elemental_hit('cryo', name='first'),
             elemental_hit('cryo', name='second')]
    request = BattleRequest(party=[dict(character='escoffier', artifacts=artifacts)],
                            rotations=[Rotation(steps=steps)])
    out = simulate_battle(request)
    assert out.completed, out.error
    damage = [e for e in out.logs if e.kind == 'damage']
    assert damage[2].details['expected'] > damage[1].details['expected']
    first_event = next(e for e in out.logs if e.kind == 'reaction_event')
    # gcsim：反应事件在触发命中的伤害计算之前发布，但这一击的攻击属性已在事件前取定。
    assert first_event.sequence < damage[1].sequence
    buffs = [e for e in out.logs if e.kind == 'buff' and 'scroll.' in str(e.details)]
    assert buffs and buffs[0].sequence < damage[1].sequence
    assert not damage[1].details['buff_usages'] and damage[2].details['buff_usages']
    quiet = request.model_copy(deep=True)
    quiet.detailed_log = False
    other = simulate_battle(quiet)
    assert other.total_damage == out.total_damage and other.final_state == out.final_state


def test_reaction_event_shred_applies_to_triggering_hit(install_hooks):
    """gcsim enemy.attack：React 发出的反应事件先于 calc，减抗作用于触发反应的这一击；进攻属性增益从下一击起。"""
    from gi_simulator.models import AppliedEffect
    from gi_simulator.models.events import ReactionEvent

    def on_event(request, event, effects):
        if not isinstance(event, ReactionEvent):
            return
        effects.applied_effects.append(AppliedEffect(effect_id='test.shred', source_id=event.source_id,
            target='enemy', duration=10, buff=Buff(name='test shred', elemental_resistance_shred={'cryo': 50})))
        effects.applied_effects.append(AppliedEffect(effect_id='test.attack', source_id=event.source_id,
            target='member', target_index=0, duration=10, buff=Buff(name='test attack', flat_attack=1000)))
    install_hooks(on_event=on_event)
    steps = [elemental_hit('pyro', aura_units=4), elemental_hit('cryo', name='first'),
             elemental_hit('cryo', name='second')]
    out = simulate_battle(BattleRequest(party=[dict(character='escoffier')], rotations=[Rotation(steps=steps)]))
    assert out.completed, out.error
    damage = [e for e in out.logs if e.kind == 'damage']
    first, second = damage[1].details, damage[2].details
    assert first['reaction'] == 'melt'
    # 10% 抗性减 50% → −40%，抗性区按半值计为 1.2。
    assert first['breakdown']['resistance_multiplier'] == pytest.approx(1.2)
    assert 'test attack' not in str(first['buff_usages']) and 'test attack' in str(second['buff_usages'])
