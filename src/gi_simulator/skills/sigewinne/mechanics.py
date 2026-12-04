"""希格雯：动作效果与机制规则。"""
from enka.enums.gi import Element

from gi_simulator.engine.action_log import emit_trace
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, ShieldEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.health import HealthChange
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from gi_simulator.skills.sourcewater import available_droplets, take_droplets
from .actions import (
    aimed_shot,
    bubblebalm,
    burst,
    charged_attack_1,
    high_plunge,
    low_plunge,
    mini_stration_bubble,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    plunge_collision,
    surging_blade,
)
from .definition import (
    A1_DURATION,
    A1_FLAT_CAP,
    A1_FLAT_PER_1000_HP,
    A1_HP_THRESHOLD,
    A1_HYDRO_BONUS,
    A1_INITIAL_STACKS,
    A1_NAME,
    A4_HEAL_CAP,
    A4_HEAL_PER_1000_BOND,
    A4_NAME,
    BASE_BOUNCES,
    BOND_ENERGY_CAP,
    BOND_ENERGY_RATIO,
    BOND_PCT_PER_DROPLET,
    BUBBLE_NAME,
    BUBBLE_TIER_BONUS,
    BUBBLE_TIER_MAX,
    C1_EXTRA_BOUNCES,
    C1_FLAT_CAP,
    C1_FLAT_PER_1000_HP,
    C2_HYDRO_SHRED,
    C2_NAME,
    C2_SHIELD_DURATION,
    C2_SHIELD_HP_RATIO,
    C2_SHIELD_NAME,
    C2_SHRED_DURATION,
    C4_NAME,
    C6_CRIT_DMG_CAP,
    C6_CRIT_DMG_PER_1000_HP,
    C6_CRIT_RATE_CAP,
    C6_CRIT_RATE_PER_1000_HP,
    C6_DURATION,
    C6_NAME,
    CHARACTER_ID as ID,
    CONVALESCENCE_NAME,
    DEFAULT_TRAVEL,
    DEFINITION,
    DROPLET_DURATION,
    DROPLET_NAME,
    DROPLETS_PER_SKILL,
    SKILL_NAME,
    SOURCE,
)
from .models import SigewinneInputs, SigewinneState

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'aimed_shot': (aimed_shot,),
    'charged_attack_1': (charged_attack_1,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}
NORMALS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3')
EXPIRY_KEYS = ('droplets', 'a1', 'c6')
C2_SHIELD_KEY = 'sigewinne.c2_shield'


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace(
        'character_mechanism',
        SOURCE,
        message,
        mechanism_id=f'{SOURCE}.{key}',
        status='triggered' if applied else 'skipped',
        owner_id=ID,
        **details,
    )


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def owner(request: ActionRequest):
    for index, member in enumerate(request.party):
        if member.character.id == ID:
            return index, member
    return None, None


def state_event(effects: ActionEffects, key: str, operation: str, duration: float | None = None) -> None:
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'sigewinne.{key}', operation=operation, duration=duration)
    )


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, SigewinneState())


def parse_travel(params: dict[str, int], default: int = DEFAULT_TRAVEL) -> int:
    travel = params.get('travel', default)
    if travel < 0:
        raise ValueError(f'sigewinne: travel must be >= 0, got {travel}')
    return travel


def parse_aim_params(params: dict[str, int]) -> tuple[int, int, int]:
    hold = params.get('hold', 1)
    if hold not in (0, 1, 2):
        raise ValueError(f'sigewinne: charged_attack hold must be 0, 1 or 2, got {hold}')
    travel = parse_travel(params)
    weakspot = params.get('weakspot', 0)
    if weakspot not in (0, 1):
        raise ValueError(f'sigewinne: weakspot must be 0 or 1, got {weakspot}')
    return hold, travel, weakspot


def parse_skill_hold(key: str, params: dict[str, int]) -> int:
    default = 2 if key == 'skill_hold' else 0
    hold = params.get('hold', default)
    if hold not in (0, 1, 2):
        raise ValueError(f'sigewinne: skill hold must be 0, 1 or 2, got {hold}')
    return hold


def parse_burst_ticks(params: dict[str, int], max_waves: int) -> int | None:
    if 'ticks' not in params:
        return None
    ticks = max(2, params['ticks'])
    return min(ticks, max_waves)


def max_bounces(cons: int) -> int:
    return BASE_BOUNCES + (C1_EXTRA_BOUNCES if cons >= 1 else 0)


def _skill_healing(level: int) -> Healing:
    pct = DEFINITION.named_parameter('bubble_heal_percent', level) * 100
    flat = DEFINITION.named_parameter('bubble_heal_flat', level)
    return Healing(name=BUBBLE_NAME, scaling_stat=ScalingStat.HP, multiplier=pct, flat=flat)


def _final_healing(level: int) -> Healing:
    pct = DEFINITION.named_parameter('final_heal_percent', level) * 100
    return Healing(name=BUBBLE_NAME, scaling_stat=ScalingStat.HP, multiplier=pct, flat=0.0)


def _emit_c2_shield(request: ActionRequest, effects: ActionEffects, cons: int, inputs: SigewinneInputs | None) -> None:
    if cons < 2:
        return
    idx, _ = owner(request)
    if idx is None:
        return
    hp = resolve_member_stats(request, idx)['hp']
    duration = inputs.shield_duration if (inputs is not None and inputs.shield_duration is not None) else C2_SHIELD_DURATION
    effects.emitted_events.append(
        ShieldEvent(
            source_id=ID,
            target_id=ID,
            protects='target',
            element='hydro',
            absorption=hp * C2_SHIELD_HP_RATIO,
            duration=duration,
            key=C2_SHIELD_KEY,
        )
    )
    record_rule('c2', True, f'施放技能生成{C2_SHIELD_NAME}', absorption=hp * C2_SHIELD_HP_RATIO)


def consume_droplets(request: ActionRequest, effects: ActionEffects, count: int) -> int:
    """吸收指定数量的源水之滴（含那维莱特生成的，见 skills/sourcewater.py），每枚赋予希格雯生命值上限 10% 的生命之契。"""
    state: SigewinneState | None = request.character_states.get(ID)
    idx, _ = owner(request)
    if state is None or idx is None or count <= 0 or available_droplets(request.character_states, ID) <= 0:
        return 0
    picked = take_droplets(request.character_states, ID, count)
    if ID in request.health_states:
        hp = resolve_member_stats(request, idx)['hp']
        bond_amt = hp * BOND_PCT_PER_DROPLET * picked
        settle_health(
            request,
            [HealthChange(source_id=ID, target_id=ID, amount=bond_amt, reason='bond')],
            effects,
        )
    record_rule('bond_energy', True, f'吸收{DROPLET_NAME}并赋予生命之契', count=picked)
    return picked


def spawn_skill_droplets(request: ActionRequest, effects: ActionEffects, count: int = DROPLETS_PER_SKILL) -> None:
    state: SigewinneState | None = request.character_states.get(ID)
    if state is None:
        return
    state.droplets = min(20, state.droplets + count)
    state_event(effects, 'droplets', 'refresh', DROPLET_DURATION)
    record_rule('skill', True, f'生成 {count} 枚{DROPLET_NAME}', droplets=state.droplets)


def cast_skill(request: ActionRequest, effects: ActionEffects) -> None:
    """施放元素战技：激活激愈水球、突破一、二命护盾；在显式模式下直接结算全部弹跳与源水之滴。"""
    idx, member = owner(request)
    state: SigewinneState = request.character_states[ID]
    cons = constellation_level(member.character, member.constellation)
    hold = parse_skill_hold(request.action.key, request.action.params)
    inputs: SigewinneInputs | None = request.character_inputs.get(ID)

    state.bubble_active = True
    state.bubble_tier = min(BUBBLE_TIER_MAX, hold)
    state.bubble_tick = 0

    if member.character.ascension >= 1:
        state.a1_active = True
        state.convalescence_stacks = A1_INITIAL_STACKS
        state_event(effects, 'a1', 'refresh', A1_DURATION)
        record_rule('a1', True, f'获得{CONVALESCENCE_NAME}与水伤加成', stacks=A1_INITIAL_STACKS)

    _emit_c2_shield(request, effects, cons, inputs)

    if not state.battle_managed:
        level = DEFINITION.action_level(request, 'combat2')
        bounces = max_bounces(cons)
        effects.damages = [bubblebalm(level=level, level_mode='final') for _ in range(bounces)]
        effects.damages.append(surging_blade(level=level, level_mode='final'))
        heal_other = _skill_healing(level)
        heal_self = _final_healing(level)
        for _ in range(bounces):
            for party_idx in range(len(request.party)):
                if party_idx != idx:
                    effects.healings.append(
                        HealingEffect(target='member', target_index=party_idx, healing=heal_other)
                    )
        effects.healings.append(HealingEffect(target='caster', healing=heal_self))
        if cons >= 1:
            state.convalescence_stacks += bounces
        spawn_skill_droplets(request, effects)
    record_rule('skill', True, f'施放{SKILL_NAME}', hold=hold)


def run_bubble_bounce(request: ActionRequest, effects: ActionEffects) -> None:
    """按帧战斗中单次激愈水球弹跳：1 段水伤、治疗队友（末次治疗自身）、一命加静养计数、降级。"""
    idx, member = owner(request)
    state: SigewinneState = request.character_states[ID]
    cons = constellation_level(member.character, member.constellation)
    level = DEFINITION.action_level(request, 'combat2')
    inputs: SigewinneInputs | None = request.character_inputs.get(ID)
    bounces = max_bounces(cons)
    is_final = inputs.is_final_bounce if inputs is not None else (state.bubble_tick >= bounces - 1)

    effects.damages = [bubblebalm(level=level, level_mode='final')]
    heal_other = _skill_healing(level)
    for party_idx in range(len(request.party)):
        if party_idx != idx:
            effects.healings.append(HealingEffect(target='member', target_index=party_idx, healing=heal_other))
    if is_final:
        effects.healings.append(HealingEffect(target='caster', healing=_final_healing(level)))

    if cons >= 1 and state.a1_active:
        state.convalescence_stacks = min(30, state.convalescence_stacks + 1)
        record_rule('c1', True, f'激愈水球弹跳增加 1 层{CONVALESCENCE_NAME}', stacks=state.convalescence_stacks)


def finish_bubble_bounce(request: ActionRequest) -> None:
    """弹跳结算后推进弹跳计数并降低水球蓄力等级（一命前 3 次不降级）。"""
    _, member = owner(request)
    state: SigewinneState | None = request.character_states.get(ID)
    if member is None or state is None or not state.bubble_active:
        return
    cons = constellation_level(member.character, member.constellation)
    tick = state.bubble_tick
    bounces = max_bounces(cons)
    if tick >= bounces - 1:
        state.bubble_active = False
        state.bubble_tier = 0
        state.bubble_tick = 0
        return
    if cons < 1 or tick > 2:
        state.bubble_tier = max(0, state.bubble_tier - 1)
    state.bubble_tick = tick + 1


def cast_burst(request: ActionRequest, effects: ActionEffects) -> None:
    """施放元素爆发：二命护盾；显式模式直接吸收源水之滴并按命座结算波次。"""
    _, member = owner(request)
    state: SigewinneState = request.character_states[ID]
    cons = constellation_level(member.character, member.constellation)
    inputs: SigewinneInputs | None = request.character_inputs.get(ID)
    _emit_c2_shield(request, effects, cons, inputs)

    if not state.battle_managed:
        consume_droplets(request, effects, 20)
    level = DEFINITION.action_level(request, 'combat3')
    max_waves = 14 if cons >= 4 else 6
    ticks = parse_burst_ticks(request.action.params, max_waves)
    waves = max_waves if ticks is None else ticks
    effects.damages = [burst(level=level, level_mode='final') for _ in range(waves)]
    record_rule('burst', True, f'施放{C4_NAME if cons >= 4 else ""}过饱和心意注射')


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        hold, _, _ = parse_aim_params(request.action.params)
        if hold == 0:
            return ActionEffects(damages=[aimed_shot(level=level, level_mode='final')])
        if hold == 1:
            return ActionEffects(damages=[charged_attack_1(level=level, level_mode='final')])
        return ActionEffects(damages=[
            charged_attack_1(level=level, level_mode='final'),
            mini_stration_bubble(level=level, level_mode='final'),
        ])
    effects = ActionEffects()
    if key in ('skill', 'skill_hold'):
        cast_skill(request, effects)
        return effects
    if key == 'bubble_bounce':
        run_bubble_bounce(request, effects)
        return effects
    if key == 'surging_blade':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [surging_blade(level=level, level_mode='final')]
        return effects
    if key == 'burst':
        cast_burst(request, effects)
        return effects
    raise ValueError(f'Unsupported sigewinne action: {key}')


# ---- 钩子：Buff、命中前后、治疗后、生命之契 ------------------------------------------------

def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    idx, member = owner(request)
    if idx is None or index != idx or member is None:
        return []
    state: SigewinneState | None = request.character_states.get(ID)
    result: list[Buff] = []
    if state is not None and state.a1_active and member.character.ascension >= 1:
        result.append(Buff(name=A1_NAME, elemental_damage_bonus={Element.HYDRO: A1_HYDRO_BONUS}))
    if state is not None and state.bubble_active and state.bubble_tier > 0:
        result.append(Buff(name=BUBBLE_NAME, healing_bonus=state.bubble_tier * BUBBLE_TIER_BONUS))
    if member.character.ascension >= 4:
        total_bond = sum(h.bond for h in request.health_states.values())
        heal_bonus = min(A4_HEAL_CAP, total_bond * A4_HEAL_PER_1000_BOND / 1000.0)
        if heal_bonus > 0:
            result.append(Buff(name=A4_NAME, healing_bonus=heal_bonus))
    return result


def apply_hit_modifiers(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    idx, member = owner(request)
    state: SigewinneState | None = request.character_states.get(ID)
    if idx is None or member is None or state is None:
        return
    cons = constellation_level(member.character, member.constellation)
    caster = request.party[request.caster_index]
    skill = resolution.skill
    src_key = skill.source.key if skill.source else ''

    # 1. 激愈水球蓄力等级增伤（实时读取当前 tier）
    if caster.character.id == ID and src_key == 'bubblebalm' and state.bubble_tier > 0:
        resolution.buffs.append(Buff(name=BUBBLE_NAME, damage_bonus=state.bubble_tier * BUBBLE_TIER_BONUS))

    # 2. 六命：治疗后 15 秒内按生命值上限提高过饱和心意注射双暴
    if caster.character.id == ID and cons >= 6 and state.c6_active and skill.damage_type == 'burst':
        hp = resolve_member_stats(request, idx)['hp']
        cr = min(C6_CRIT_RATE_CAP, hp * C6_CRIT_RATE_PER_1000_HP / 1000.0)
        cd = min(C6_CRIT_DMG_CAP, hp * C6_CRIT_DMG_PER_1000_HP / 1000.0)
        resolution.buffs.append(Buff(name=C6_NAME, crit_rate=cr, crit_damage=cd))

    # 3. 突破一：后台队友元素战技命中消耗 1 层静养计数，增加基础伤害
    if (
        member.character.ascension >= 1
        and state.a1_active
        and state.convalescence_stacks > 0
        and caster.character.id != ID
        and request.caster_index != request.active_index
        and skill.damage_type == 'skill'
        and skill.reaction_damage is None
    ):
        state.convalescence_stacks -= 1
        hp_over = max(resolve_member_stats(request, idx)['hp'] - A1_HP_THRESHOLD, 0.0)
        if cons >= 1:
            addition = min(C1_FLAT_CAP, hp_over * C1_FLAT_PER_1000_HP / 1000.0)
        else:
            addition = min(A1_FLAT_CAP, hp_over * A1_FLAT_PER_1000_HP / 1000.0)
        if addition > 0:
            resolution.additive_base_damage += addition
            resolution.modifier_usages.append(
                BuffUsage(
                    name=f'{CONVALESCENCE_NAME}·附加伤害',
                    origin=origin('a1'),
                    recipient_id=caster.character.id,
                    values={'additive_base_damage': addition},
                    category='modifier',
                )
            )
        record_rule('a1', True, f'消耗 1 层{CONVALESCENCE_NAME}提升后台战技伤害',
                    target_id=caster.character.id, addition=addition, remaining=state.convalescence_stacks)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """二命：激愈水球或过饱和心意注射命中敌人后降低其 35% 水抗 8 秒。"""
    _, member = owner(request)
    if member is None or constellation_level(member.character, member.constellation) < 2:
        return
    if request.party[request.caster_index].character.id != ID:
        return
    src_key = resolution.skill.source.key if resolution.skill.source else ''
    if src_key not in ('bubblebalm', 'burst'):
        return
    effects.applied_effects.append(
        AppliedEffect(
            effect_id='sigewinne.c2_shred',
            source_id=ID,
            target='enemy',
            duration=C2_SHRED_DURATION,
            buff=Buff(name=C2_NAME, elemental_resistance_shred={Element.HYDRO: C2_HYDRO_SHRED}),
            origin=origin('c2'),
        )
    )
    record_rule('c2', True, '二命命中降低敌人水元素抗性', shred=C2_HYDRO_SHRED)


def after_damage_phase(request: ActionRequest, effects: ActionEffects) -> None:
    if request.party[request.caster_index].character.id != ID:
        return
    if getattr(request.action, 'key', '') == 'bubble_bounce':
        finish_bubble_bounce(request)


def after_healing(request: ActionRequest, phase, effects: ActionEffects) -> None:
    """六命：希格雯进行治疗后提升自身爆发双暴 15 秒。"""
    _, member = owner(request)
    state: SigewinneState | None = request.character_states.get(ID)
    if member is None or state is None or constellation_level(member.character, member.constellation) < 6:
        return
    if request.party[request.caster_index].character.id != ID:
        return
    state.c6_active = True
    state_event(effects, 'c6', 'refresh', C6_DURATION)
    record_rule('c6', True, '治疗触发六命爆发双暴加成')


def on_health_events(request: ActionRequest, events, effects: ActionEffects) -> None:
    """生命之契被清除时，每清除 2000 点恢复 1 点能量（至多 5 点）。"""
    state: SigewinneState | None = request.character_states.get(ID)
    if state is None:
        return
    cleared = False
    for ev in events:
        if ev.target_id != ID:
            continue
        diff = ev.bond_after - ev.bond_before
        if diff < 0:
            state.collected_hp_debt += -diff
            cleared = True
    if not cleared:
        return
    health = request.health_states.get(ID)
    if health is not None and health.bond > 0.0001:
        return
    if state.collected_hp_debt < 0.0001:
        return
    energy = min(BOND_ENERGY_CAP, state.collected_hp_debt / BOND_ENERGY_RATIO)
    state.collected_hp_debt = 0.0
    effects.energy_events.append(
        EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=energy, reason='清偿生命之契')
    )
    record_rule('bond_energy', True, '生命之契清零恢复元素能量', energy=energy)


def expire_in_place(request: ActionRequest, key: str) -> None:
    state: SigewinneState | None = request.character_states.get(ID)
    if state is None:
        return
    if key == 'droplets':
        state.droplets = 0
    elif key == 'a1':
        state.a1_active = False
        state.convalescence_stacks = 0
    elif key == 'c6':
        state.c6_active = False
    else:
        raise ValueError(f'Unknown Sigewinne state key: {key}')
