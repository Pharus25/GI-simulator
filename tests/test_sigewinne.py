"""希格雯：数据校验、单段/动作计算、突破与命座机制、按帧战斗验收测试。"""
from gi_simulator import (
    ActionCommand,
    ActionRequest,
    ArtifactBuild,
    BattleRequest,
    HealthState,
    PartyMember,
    Rotation,
    Swap,
    SimulationRequest,
    Wait,
    WeaponBuild,
    apply_action_result,
    calculate_action,
    calculate_damage,
    load_character,
    simulate_battle,
)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.furina.actions import cast_skill as furina_skill
from gi_simulator.skills.sigewinne.actions import (
    aimed_shot,
    bubblebalm,
    burst,
    cast_burst,
    cast_skill,
    charged_attack_1,
    mini_stration_bubble,
    surging_blade,
)
from gi_simulator.skills.sigewinne.definition import CHARACTER_ID, DEFINITION


def _sigewinne(ascension: int = 6):
    return load_character('sigewinne', level=90, ascension=ascension)


def _hp_build():
    weapon = WeaponBuild(key='aquasimulacra', level=90, ascension=6, refinement=1)
    artifacts = ArtifactBuild(
        mode='manual',
        main_stats={'sands': 'hp_percent', 'goblet': 'hp_percent', 'circlet': 'hp_percent'},
        substats={'hp_percent': 30, 'flat_hp': 1000, 'crit_damage': 30},
        sets={'emblemofseveredfate': 4},
    )
    return weapon, artifacts


def test_registration_and_upstream_data():
    registration = character_registration('sigewinne')
    resolve(registration.validate_data)(None)
    assert DEFINITION.talent_upgrades == {'combat2': 3, 'combat3': 5}


def test_single_damage_and_aimed_variants():
    char = _sigewinne()
    weapon, artifacts = _hp_build()
    res_bubble = calculate_damage(SimulationRequest(character=char, skill=bubblebalm(level=10), weapon=weapon, artifacts=artifacts))
    res_blade = calculate_damage(SimulationRequest(character=char, skill=surging_blade(level=10), weapon=weapon, artifacts=artifacts))
    res_burst = calculate_damage(SimulationRequest(character=char, skill=burst(level=10), weapon=weapon, artifacts=artifacts))
    assert res_bubble.expected > 0
    assert res_blade.expected > 0
    assert res_burst.expected > res_bubble.expected

    assert aimed_shot(level=10).element.value == 'None'
    assert charged_attack_1(level=10).element.value == 'Water'
    assert mini_stration_bubble(level=10).element.value == 'Water'


def test_skill_bounces_droplets_bond_and_a1_a4():
    char = _sigewinne(ascension=6)
    furina = load_character('furina', level=90, ascension=6)
    weapon, artifacts = _hp_build()

    req = ActionRequest(
        party=[
            PartyMember(character=char, weapon=weapon, artifacts=artifacts),
            PartyMember(character=furina),
        ],
        caster_index=0,
        active_index=0,
        action=cast_skill(hold=2),
        health_states={
            CHARACTER_ID: HealthState(current=40000, maximum=50000),
            furina.id: HealthState(current=30000, maximum=40000),
        },
    )
    res_skill = calculate_action(req)
    # 5 bounces + 1 surging_blade
    assert len(res_skill.damages) == 6
    # 5 heals for furina + 1 final self heal
    assert len(res_skill.healings) == 6
    state = res_skill.character_states[CHARACTER_ID]
    assert state.droplets == 2
    assert state.a1_active is True
    assert state.convalescence_stacks == 10

    # Burst consumes the 2 droplets -> grants 20% Max HP Bond of Life
    req_burst = apply_action_result(req, res_skill).model_copy(update={'action': cast_burst()})
    res_burst = calculate_action(req_burst)
    assert len(res_burst.damages) == 6
    assert res_burst.character_states[CHARACTER_ID].droplets == 0
    assert res_burst.health_states[CHARACTER_ID].bond > 0

    # Off-field teammate skill consumes 1 A1 stack and increases damage
    req_furina = apply_action_result(req, res_skill).model_copy(
        update={'action': furina_skill(), 'caster_index': 1, 'active_index': 0}
    )
    res_furina = calculate_action(req_furina)
    assert res_furina.character_states[CHARACTER_ID].convalescence_stacks == 9


def test_constellations_c1_c2_c4_c6():
    char_c0 = _sigewinne()
    char_c6 = _sigewinne()
    furina = load_character('furina', level=90, ascension=6)
    weapon, artifacts = _hp_build()

    req_c0 = ActionRequest(
        party=[
            PartyMember(character=char_c0, constellation=0, weapon=weapon, artifacts=artifacts),
            PartyMember(character=furina, constellation=0),
        ],
        caster_index=0,
        active_index=0,
        action=cast_skill(hold=2),
    )
    req_c6 = ActionRequest(
        party=[
            PartyMember(character=char_c6, constellation=6, weapon=weapon, artifacts=artifacts),
            PartyMember(character=furina, constellation=0),
        ],
        caster_index=0,
        active_index=0,
        action=cast_skill(hold=2),
    )
    res_c0 = calculate_action(req_c0)
    res_c6 = calculate_action(req_c6)

    # C1: 8 bounces + 1 surging blade = 9 damages; stacks = 10 + 8 = 18
    assert len(res_c6.damages) == 9
    assert res_c6.character_states[CHARACTER_ID].convalescence_stacks == 18
    # C2: Hydro shred & shield trace
    assert any(e.effect_id == 'sigewinne.c2_shred' for e in res_c6.applied_effects)
    assert any(t.mechanism_id == 'character:sigewinne.c2' for t in res_c6.trace)
    # C6: healing triggers c6_active
    assert res_c6.character_states[CHARACTER_ID].c6_active is True

    # C4: 14 burst waves vs 6 at C0; C5 +3 burst level; C6 crit buff
    req_b0 = apply_action_result(req_c0, res_c0).model_copy(update={'action': cast_burst()})
    req_b6 = apply_action_result(req_c6, res_c6).model_copy(update={'action': cast_burst()})
    res_b0 = calculate_action(req_b0)
    res_b6 = calculate_action(req_b6)
    assert len(res_b0.damages) == 6
    assert len(res_b6.damages) == 14
    assert res_b6.damages[0].expected > res_b0.damages[0].expected


def test_battle_skill_burst_and_charged_params():
    char = _sigewinne()
    furina = load_character('furina', level=90, ascension=6)
    weapon, artifacts = _hp_build()

    req = BattleRequest(
        party=[
            PartyMember(character=char, weapon=weapon, artifacts=artifacts),
            PartyMember(character=furina),
        ],
        rotations=[
            Rotation(steps=[
                ActionCommand(action='normal'),
                ActionCommand(action='charged_attack[hold=2]'),
                ActionCommand(action='skill[hold=2]'),
                ActionCommand(action='burst[ticks=3]'),
                ActionCommand(action='dash[pickup_droplets=1]'),
                Wait(frames=600),
            ])
        ],
        damage_mode='expected',
    )
    res = simulate_battle(req)
    assert res.completed is True
    assert res.error is None
    assert res.total_damage > 0

    # Early-cancelled burst cannot be followed by normal attack directly
    bad_req = BattleRequest(
        party=[PartyMember(character=char, weapon=weapon, artifacts=artifacts)],
        rotations=[
            Rotation(steps=[
                ActionCommand(action='burst[ticks=3]'),
                ActionCommand(action='normal'),
            ])
        ],
    )
    bad_res = simulate_battle(bad_req)
    assert bad_res.completed is False
    assert 'early cancel' in (bad_res.error or '')


def test_battle_droplets_shared_with_neuvillette():
    """源水之滴与那维莱特共用（gcsim 两者拾取同一种场上物件）。"""
    from gi_simulator.catalog.characters import NEUVILLETTE
    from gi_simulator.skills.neuvillette.definition import EVAL_FRAMES, JUDGMENT_TICKS, PICKUP_FRAME, WINDUP

    def run(steps):
        return simulate_battle(BattleRequest(
            party=[PartyMember(character=_sigewinne()), PartyMember(character=load_character('neuvillette'))],
            rotations=[Rotation(steps=steps)], log_mode='full', seed=1))

    # 希格雯战技的 2 枚源水之滴被那维莱特的衡平推裁吸收：治疗 2 次，蓄力按 2 枚缩短
    out = run([ActionCommand(action='skill'), Swap(actor='neuvillette'), ActionCommand(action='charged_attack'),
               Wait(frames=30)])
    assert out.completed, out.error
    cast = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'charged_attack')
    first = next(e.frame for e in out.logs if e.kind == 'damage' and '衡平推裁' in e.details['skill'])
    assert first - cast == WINDUP + PICKUP_FRAME + EVAL_FRAMES[2] + JUDGMENT_TICKS[0]
    assert sum(e.kind == 'action_start' and e.details['action'] == 'droplet_heal' for e in out.logs) == 2
    assert out.final_state['characters'][str(CHARACTER_ID)]['droplets'] == 0

    # 那维莱特战技的 3 枚源水之滴被希格雯的爆发吸收：获得 30% 生命值上限的生命之契
    out = run([Swap(actor='neuvillette'), ActionCommand(action='skill'), Swap(actor='sigewinne'),
               ActionCommand(action='burst'), Wait(frames=30)])
    assert out.completed, out.error
    assert out.final_state['characters'][str(NEUVILLETTE.character_id)]['droplets'] == 0
    health = out.final_state['health'][str(CHARACTER_ID)]
    assert abs(health['bond'] - 0.3 * health['maximum']) < 1e-6
