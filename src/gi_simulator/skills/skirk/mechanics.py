"""Explicit Skirk state transitions and per-hit modifiers; no scheduling or random rolls."""
from .definition import parameter as semantic_parameter
from .buffs import extinction_attack_bonus, crossing_attack_bonus, wither_normal_bonus
from .models import SkirkInputs
from gi_simulator.extensions.registry import character_input
from enka.enums.gi import Element
from gi_simulator.models.actions import ActionEffects, FollowupAction, SkillAction
from gi_simulator.skills.skirk.models import SkirkState
from gi_simulator.models.events import StateEvent
from gi_simulator.models.constellations import constellation_level
from . import actions as skirk
from .definition import CHARACTER_ID, DEFINITION, action_combat, DEATH_CROSSING_NAME, RUIN_NAME, SUBTLETY_NAME
from .definition import (
    SKILL_SUBTLETY, SUBTLETY_CAP, RUIN_MIN_SUBTLETY, RUIN_EXTRA_CAP, RIFT_SUBTLETY, RIFT_LIMIT,
    WITHER_CHARGES, CROSSING_DURATION, CROSSING_NORMAL_MULTIPLIERS, CROSSING_BURST_MULTIPLIERS,
    C2_SKILL_SUBTLETY, C2_RUIN_EXTRA_CAP, C2_DURATION, C6_STACK_LIMIT, C6_DURATION,
    C6_DAMAGE_REDUCTION, FLASH_DURATION_FRAMES,
)
from gi_simulator.catalog.characters import SKIRK

ID = CHARACTER_ID


def member(request):
    return next((m for m in request.party if m.character.id == ID), None)


def event(effects, key, operation, *, duration=None, amount=None, target_id=None):
    effects.state_events.append(StateEvent(source_id=ID, key=key, operation=operation,
                                          duration=duration, amount=amount, target_id=target_id))


def initialize_state(request):
    source = member(request)
    if source is None:
        return
    state = request.character_states.setdefault(ID, SkirkState())
    cons = constellation_level(source.character, source.constellation)
    validate_state(state, cons)
    if source.character.ascension < 1 and (state.void_rifts or state.c6_stacks or state.wither_rifts):
        raise ValueError('Void Rift state requires ascension 1')
    if source.character.ascension < 4 and state.crossing_sources:
        raise ValueError('Death crossing requires ascension 4')
    if state.stance == 'flash' and request.party[request.active_index].character.id != ID:
        raise ValueError('End Skirk flash stance explicitly before switching off field')


def create_rift(request, effects):
    source = member(request)
    if source is None or source.character.ascension < 1:
        raise ValueError('Void Rift creation requires Skirk ascension 1')
    if not character_input(request, ID).rift_created:
        raise ValueError('Confirm qualifying reaction and 2.5s gate with rift_created=True')
    state = request.character_states[ID]
    state.void_rifts = min(RIFT_LIMIT, state.void_rifts + 1)
    record_rule('rift_create', True, '符合条件的反应生成虚境裂隙', rifts=state.void_rifts)
    event(effects, 'void_rifts', 'refresh', amount=1)


def enqueue(effects, key, count, reason, *, c2_override=None, phase='after_hit'):
    for _ in range(count):
        effects.followups.append(FollowupAction(
            source_id=ID, skill=DEFINITION.damage(key, level_mode='final'), reason=reason,
            phase='before_new_effects' if c2_override is not None else phase,
            character_inputs={ID: SkirkInputs(c2_active_override=c2_override)},
        ))


def absorb(request, effects, *, c2_override=None):
    source = member(request)
    state = request.character_states[ID]
    if source.character.ascension < 1:
        record_rule('rift_absorb', False, '未解锁突破一天赋')
        return 0
    count = state.void_rifts
    if not count:
        record_rule('rift_absorb', False, '没有可吸收的虚境裂隙')
        return 0
    record_rule('rift_absorb', True, '吸收虚境裂隙并恢复蛇之狡谋', absorbed=count)
    state.void_rifts = 0
    state.subtlety = min(SUBTLETY_CAP, state.subtlety + RIFT_SUBTLETY * count)
    event(effects, 'void_rifts', 'consume', amount=count)
    event(effects, 'subtlety', 'activate', amount=RIFT_SUBTLETY * count)
    cons = constellation_level(source.character, source.constellation)
    c1_on_absorb(request, effects, cons, count, enqueue=enqueue, c2_override=c2_override)
    c6_on_absorb(state, effects, cons, count, event=event)
    return count


def clear_stance_in_place(state):
    """Clear stance-owned resources without scheduling or emitting events."""
    if state.stance == 'flash':
        for key, value in dict(subtlety=0, wither_remaining=0, wither_rifts=0, c2_active=False).items():
            object.__setattr__(state, key, value)
    state.stance = 'normal'


def build_effects(request):
    source = member(request)
    if source is None or request.party[request.caster_index].character.id != ID:
        raise ValueError('Skirk actions require Skirk as caster')
    action = request.action
    state = request.character_states[ID]
    key = action.key
    cons = constellation_level(source.character, source.constellation)
    combat = action_combat(key)
    level = DEFINITION.action_level(request, combat)
    effects = ActionEffects()
    if key == 'record_rift':
        create_rift(request, effects)
        return effects
    if key == 'end_stance':
        if state.stance == 'flash':
            for field in ('subtlety', 'wither_remaining', 'c2_active'):
                if getattr(state, field):
                    event(effects, field, 'clear')
        clear_stance_in_place(state)
        record_rule('stance_exit', True, '结束七相一闪或长按姿态，清除对应资源与强化窗口')
        event(effects, 'stance', 'clear')
        return effects
    if key == 'absorb_rifts':
        if state.stance != 'hold':
            raise ValueError(
                'Explicit Rift absorption requires hold stance; flash absorbs on charged hits/burst'
            )
        absorb(request, effects)
        return effects
    if key in ('skill', 'skill_hold'):
        return enter_seven_phase_stance(request, effects, state, cons, level, key)
    if key == 'receive_hit':
        if state.stance != 'flash' or request.incoming_damage is None:
            raise ValueError('receive_hit requires flash stance and incoming_damage')
        c6_on_incoming_hit(
            state,
            effects,
            cons,
            request.incoming_damage,
            event=event,
            enqueue=enqueue
        )
        return effects
    if key == 'burst':
        key = 'burst_extinction' if state.stance == 'flash' else 'burst_ruin'
    if key == 'burst_extinction':
        return activate_wither_window(request, effects, state, cons, level)
    if key == 'burst_ruin':
        return release_havoc_ruin(request, effects, state, cons, level)
    flash = key.startswith('flash_')
    if flash and (state.stance != 'flash' or state.subtlety <= 0):
        raise ValueError('Enhanced attacks require active flash stance and subtlety')
    if not flash and state.stance != 'normal':
        raise ValueError('Use flash attack actions in flash stance, or end hold stance first')
    components = {
        'normal_attack_3': ['normal_attack_3_hit_1', 'normal_attack_3_hit_2'],
        'flash_normal_attack_3': ['flash_normal_attack_3_hit_1', 'flash_normal_attack_3_hit_2'],
        'flash_normal_attack_4': ['flash_normal_attack_4_hit_1', 'flash_normal_attack_4_hit_2'],
        'charged_attack': ['charged_attack_hit'] * 2,
        'flash_charged_attack': ['flash_charged_attack_hit'] * 3,
    }.get(key, [key])
    if any(component not in DEFINITION.components for component in components):
        raise ValueError(f'Unsupported Skirk action: {key}')
    effects.damages = [DEFINITION.damage(component, level, 'final') for component in components]
    return effects


def apply_death_crossing_bonus(request, resolution, context, effects):
    """死河渡断：根据不同水冰队友的命中来源提升指定攻击倍率。"""
    if request.party[request.caster_index].character.id != ID:
        return
    source = member(request)
    state = request.character_states[ID]
    count = len(state.crossing_sources)
    skill = resolution.skill
    key = skill.source.key if skill.source and skill.source.character_key == 'skirk' else ''
    multiplier = 1.0
    if source.character.ascension >= 4:
        if key.startswith('flash_normal_') or key == 'c6_normal':
            multiplier = CROSSING_NORMAL_MULTIPLIERS[count]
        elif key in ('burst_slash', 'burst_final', 'c6_burst'):
            multiplier = CROSSING_BURST_MULTIPLIERS[count]
        resolution.buffs.extend(
            c4_attack_buffs(constellation_level(source.character, source.constellation), count)
        )
    resolution.talent_multiplier *= multiplier
    if multiplier != 1:
        from gi_simulator.models.trace import BuffUsage, BuffOrigin
        resolution.modifier_usages.append(BuffUsage(name=DEATH_CROSSING_NAME, recipient_id=ID,
            origin=BuffOrigin(source='character:skirk', mechanism_id='character:skirk.death_crossing', owner_id=ID),
            values={'talent_multiplier': multiplier}, category='modifier'))
    record_rule(
        'death_crossing',
        multiplier != 1,
        '死河渡断提升指定攻击的天赋倍率',
        sources=count,
        multiplier=multiplier
    )


def apply_extinction_attack_bonus(request, resolution, context, effects):
    """尽的二命攻击力窗口与追击快照。"""
    if request.party[request.caster_index].character.id != ID:
        return
    resolution.buffs.extend(
        c2_attack_buffs(request.character_states[ID], character_input(request, ID))
    )


def consume_wither_charge(request, resolution, context, effects):
    """凋尽：七相一闪普攻命中按裂隙数增伤并消耗一次。"""
    if request.party[request.caster_index].character.id != ID:
        return
    state = request.character_states[ID]
    skill = resolution.skill
    if state.stance != 'flash' or not state.wither_remaining or skill.damage_type != 'normal':
        record_rule('wither_consume', False, '没有凋尽次数或不是七相一闪普攻')
        return
    ready = character_input(context, ID, hit=True).wither_ready
    if ready is None:
        raise ValueError(
            'Supply HitContext.wither_ready to confirm the 0.1s gate for each normal hit'
        )
    if not ready:
        record_rule('wither_consume', False, '本段未通过凋尽触发间隔确认')
        return
    value = semantic_parameter(
        (
            'wither_zero_rifts',
            'wither_one_rift',
            'wither_two_rifts',
            'wither_three_rifts'
        )[state.wither_rifts],
        state.wither_level
    )
    resolution.buffs.append(wither_normal_bonus(value))
    state.wither_remaining -= 1
    event(effects, 'wither_remaining', 'consume', amount=1)
    record_rule('wither_consume', True, '消耗凋尽次数并添加普攻增伤', remaining=state.wither_remaining)


def resolve_hit_triggers(request, resolution, context, effects, health_events):
    skill = resolution.skill
    source = member(request)
    if source is None:
        return
    state = request.character_states[ID]
    caster = request.party[request.caster_index].character
    if (caster.id != ID and source.character.ascension >= 4 and
            caster.element in (Element.HYDRO, Element.CRYO) and skill.element == caster.element):
        if caster.id not in state.crossing_sources:
            state.crossing_sources.append(caster.id)
        event(effects, 'crossing_sources', 'refresh', duration=CROSSING_DURATION, target_id=caster.id)
        record_rule('crossing_source', True, '其他水冰队友对应元素命中，刷新二十秒死河渡断来源', source_id=caster.id)
    if caster.id != ID or not isinstance(request.action, SkillAction):
        return
    key = request.action.key
    if key in ('flash_charged_attack', 'flash_charged_attack_hit'):
        absorb(request, effects)
    c6_after_normal_hit(state, effects, key, context, event=event, enqueue=enqueue)


def validate_action(request, contexts):
    state = request.character_states.get(ID)
    if (isinstance(request.action, SkillAction) and request.action.character_key == 'skirk'
            and request.action.key == 'flash_normal_attack_3' and state is not None
            and state.wither_remaining and state.c6_stacks
            and any(c.hit and character_input(c, ID, hit=True).c6_ready for c in contexts[:-1])):
        raise ValueError(
            'Use single-hit actions to interleave C6 follow-ups and Wither consumption'
        )


def resolve_reaction_rift(request, effects):
    if character_input(request, ID).rift_created and not (
        isinstance(request.action, SkillAction) and request.action.key == 'record_rift'
    ):
        create_rift(request, effects)


def validate_switch(request, active_index):
    state = request.character_states.get(ID)
    if state is not None and state.stance == 'flash' and request.party[active_index].character.id != ID:
        raise ValueError('End Skirk flash stance explicitly before switching off field')


def skill_level_bonuses(request):
    eligible = {m.character.element.name for m in request.party} == {"CRYO", "HYDRO"}
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('talent_bonus_read', 'character:skirk', '诸武相授：读取全队水冰元素条件',
               mechanism_id='character:skirk.team_talent',
               status='info' if eligible else 'skipped', skill_level_bonus=1 if eligible else 0)
    return [1] if eligible else []


def validate_request(request):
    state = request.character_states.get(ID)
    if state is None:
        return
    for source in state.crossing_sources:
        teammate = next((m for m in request.party if m.character.id == source), None)
        if teammate is None or teammate.character.element.name not in ('HYDRO', 'CRYO'):
            raise ValueError('Death crossing requires a Hydro/Cryo teammate source')


def validate_state(state, cons):
    if (state.c2_active and cons < 2) or (state.c6_stacks and cons < 6):
        raise ValueError('Skirk state requires its source constellation')


# C1: follow-ups from absorbed rifts.
def c1_on_absorb(request, effects, cons, count, *, enqueue, c2_override=None):
    if cons >= 1:
        phase = 'after_hit' if isinstance(request.action, SkillAction) and 'charged_attack' in request.action.key else 'after_cast'
        enqueue(effects, 'c1_blade', count, '吸收虚境裂隙', c2_override=c2_override, phase=phase)
        record_rule('c1_blades', count > 0, '一命按吸收裂隙数发射晶刃', count=count)


# C2: resource rules and the Extinction attack window.
def c2_skill_resource_bonus(cons):
    return C2_SKILL_SUBTLETY if cons >= 2 else 0


def c2_burst_resource_cap(cons):
    return RUIN_EXTRA_CAP + (C2_RUIN_EXTRA_CAP if cons >= 2 else 0)


def c2_on_extinction(state, effects, cons, *, event):
    if cons < 2:
        record_rule('c2_extinction', False, '未解锁二命')
        return
    if cons >= 2:
        state.c2_active = True
        record_rule('c2_extinction', True, '施放尽刷新二命攻击力窗口')
        event(effects, 'c2_active', 'refresh', duration=C2_DURATION)


def c2_attack_buffs(state, inputs):
    active = state.c2_active
    if inputs and inputs.c2_active_override is not None:
        active = inputs.c2_active_override
    return [extinction_attack_bonus()] if active else []


# C3/C5 share the same talent-level rule.


# C4: the caller checks the ascension passive prerequisite.
def c4_attack_buffs(cons, count):
    if cons >= 4 and count:
        return [crossing_attack_bonus(count)]
    return []


# C6: stack acquisition and three independent consumption triggers.
def c6_on_absorb(state, effects, cons, count, *, event):
    if cons >= 6:
        state.c6_stacks = min(C6_STACK_LIMIT, state.c6_stacks + count)
        record_rule('c6_grant', count > 0, '吸收裂隙获得极恶技·斩层数', stacks=state.c6_stacks)
        event(effects, 'c6_stacks', 'refresh', duration=C6_DURATION, amount=count)


def c6_after_normal_hit(state, effects, key, context, *, event, enqueue):
    # initialize_state() has already validated that stacks require C6.
    if key in (
        'flash_normal_attack_3',
        'flash_normal_attack_3_hit_1',
        'flash_normal_attack_3_hit_2',
        'flash_normal_attack_5'
    ) and state.c6_stacks:
        if character_input(context, SKIRK.character_id, hit=True).c6_ready is None:
            raise ValueError(
                'Supply HitContext.c6_ready to confirm coordinated attack trigger eligibility'
            )
        if character_input(context, SKIRK.character_id, hit=True).c6_ready:
            state.c6_stacks -= 1
            event(effects, 'c6_stacks', 'consume', amount=1)
            enqueue(effects, 'c6_normal', 3, key)
            record_rule('c6_normal', True, '指定普攻消耗层数并发射三段追击')
        else:
            record_rule('c6_normal', False, '未通过协同攻击的触发间隔确认')
    else:
        record_rule('c6_normal', False, '本段不是适用普攻' if key not in (
            'flash_normal_attack_3', 'flash_normal_attack_3_hit_1',
            'flash_normal_attack_3_hit_2', 'flash_normal_attack_5') else '没有极恶技·斩层数')


def c6_on_burst(state, effects, cons, *, event, enqueue):
    if cons >= 6:
        record_rule('c6_burst', state.c6_stacks > 0, '施放灭消耗全部层数生成追击', stacks=state.c6_stacks)
        enqueue(effects, 'c6_burst', state.c6_stacks, '施放' + RUIN_NAME, phase='after_cast')
        event(effects, 'c6_stacks', 'consume', amount=state.c6_stacks)
        state.c6_stacks = 0


def c6_on_incoming_hit(state, effects, cons, incoming_damage, *, event, enqueue):
    if cons >= 6 and state.c6_stacks and incoming_damage > 0:
        state.c6_stacks -= 1
        event(effects, 'c6_stacks', 'consume', amount=1)
        effects.incoming_damage_multiplier = (100 - C6_DAMAGE_REDUCTION) / 100
        record_rule('c6_counter', True, '受击消耗层数减伤并发动反击')
        enqueue(effects, 'c6_counter', 3, '七相一闪受击')
    else:
        record_rule('c6_counter', False, '未解锁六命' if cons < 6 else
                    '没有极恶技·斩层数' if not state.c6_stacks else '没有正数受击伤害')


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', 'character:skirk', message,
               mechanism_id='character:skirk.' + key,
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def enter_seven_phase_stance(request, effects, state, cons, level, key):
    """施放战技：获得蛇之狡谋，进入七相一闪或长按吸收姿态。"""
    if state.stance != 'normal':
        raise ValueError('End current stance before recasting Skill')
    state.subtlety = min(SUBTLETY_CAP, state.subtlety + SKILL_SUBTLETY + c2_skill_resource_bonus(cons))
    record_rule(
        'stance_enter',
        True,
        '施放战技获得蛇之狡谋，二命额外获得十点并进入对应姿态',
        subtlety=state.subtlety,
        stance=key
    )
    state.stance = 'flash' if key == 'skill' else 'hold'
    event(effects, 'subtlety', 'activate', amount=SKILL_SUBTLETY + c2_skill_resource_bonus(cons))
    if key == 'skill':
        event(effects, 'stance', 'activate', duration=FLASH_DURATION_FRAMES / 60)
    else:
        absorb(request, effects)
    return effects


def activate_wither_window(request, effects, state, cons, level):
    """施放尽：吸收裂隙，获得十次凋尽强化普攻并开启二命窗口。"""
    if state.stance != 'flash' or state.subtlety <= 0:
        raise ValueError('Havoc Extinction requires active flash stance')
    previous_c2 = state.c2_active
    count = absorb(request, effects, c2_override=previous_c2)
    state.wither_rifts = count
    state.wither_level = level
    state.wither_remaining = WITHER_CHARGES
    record_rule('wither_window', True, '施放尽吸收裂隙并获得十次凋尽强化普攻', absorbed_rifts=count)
    event(effects, 'wither_remaining', 'refresh', amount=WITHER_CHARGES)
    c2_on_extinction(state, effects, cons, event=event)
    return effects


def release_havoc_ruin(request, effects, state, cons, level):
    """施放灭：消耗蛇之狡谋，按额外资源提高爆发伤害。"""
    if state.stance == 'flash' or state.subtlety < RUIN_MIN_SUBTLETY:
        raise ValueError('Havoc Ruin requires non-flash stance and at least 50 subtlety')
    effects.resource_multiplier = min(state.subtlety - RUIN_MIN_SUBTLETY, c2_burst_resource_cap(cons)) * semantic_parameter('ruin_resource_multiplier', level)
    if effects.resource_multiplier:
        from gi_simulator.models.trace import BuffUsage, BuffOrigin
        effects.damage_modifier_usages.append(BuffUsage(name=f'灭·额外{SUBTLETY_NAME}', recipient_id=ID,
            origin=BuffOrigin(source='character:skirk', mechanism_id='character:skirk.ruin_resource', owner_id=ID),
            values={'resource_multiplier': effects.resource_multiplier}, category='modifier'))
    record_rule(
        'ruin_resource',
        True,
        '消耗蛇之狡谋，超出五十点的部分按上限提高灭的伤害',
        resource_multiplier=effects.resource_multiplier,
        consumed=state.subtlety
    )
    effects.damages = [skirk.burst_slash(level=level, level_mode='final') for _ in range(5)]
    effects.damages.append(skirk.burst_final(level=level, level_mode='final'))
    event(effects, 'subtlety', 'consume', amount=state.subtlety)
    state.subtlety = 0
    c6_on_burst(state, effects, cons, event=event, enqueue=enqueue)
    return effects
