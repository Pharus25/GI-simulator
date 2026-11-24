"""夏沃蕾：近迫式急促拦射与超量装药弹头、持续治疗、圆阵掷弹爆轰术、协同战法、突破与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/chevreuse.json、constellations/chevreuse.json。
流涌之刃与二命殉爆的限频、延迟由按帧战斗处理；显式接口可直接执行 ``arkhe`` / ``c2_explosion`` 动作。长按只模拟最短
瞄准（第 19 帧命中）。冲刺体力消耗降低不模拟。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (ActionEffects, ActionRequest, AppliedEffect, HealingEffect, PeriodicEffect)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin
from .definition import (CHARACTER_ID, DEFINITION, SKILL_NAME, BALL_NAME, TACTICS_NAME, A4_NAME, C1_NAME, C6_NAME,
                         A1_SHRED, A1_DURATION, A4_PER_1000_HP, A4_CAP, A4_DURATION, C1_ENERGY, C1_INTERVAL, C4_SHOTS,
                         C4_DURATION, C6_HEAL_RATIO, C6_BONUS, C6_DURATION, C6_STACKS, SKILL_COOLDOWN_START, HEAL_FIRST)
from .models import ChevreuseState

ID = CHARACTER_ID
SOURCE = 'character:chevreuse'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    'normal_attack_4': ('normal_attack_4',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
BURST_SHELLS = 8
TACTICS_ELEMENTS = {'pyro', 'electro'}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def element_of(member):
    return member.character.element.name.lower()


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, duration=None, operation='refresh'):
    effects.state_events.append(StateEvent(source_id=ID, key=f'chevreuse.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, ChevreuseState())
    if not isinstance(state, ChevreuseState):
        raise ValueError('Invalid Chevreuse state')


def tactics(request):
    """协同战法：解锁突破一，队伍只有火、雷元素角色，且两者都至少一名。"""
    _, member = owner(request)
    if member is None or member.character.ascension < 1:
        return False
    elements = {element_of(m) for m in request.party}
    return elements == TACTICS_ELEMENTS


# ---- 反应 ------------------------------------------------------------------------------------

def on_event(request, event, effects):
    """队伍触发超载：获得超量装药弹头；一命：当前场上的其他角色触发时恢复 6 点能量（10 秒一次）。"""
    if not isinstance(event, ReactionEvent) or event.reaction.value != 'overloaded':
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    if not state.ball:
        state.ball = True
        record_rule('ball', True, f'超载：获得{BALL_NAME}')
    active = request.party[request.active_index].character.id
    if cons_of(member) < 1 or event.source_id == ID or event.source_id != active or not tactics(request):
        return
    if not state.c1_ready:
        record_rule('c1', False, '一命限频中')
        return
    state.c1_ready = False
    state_event(effects, 'c1_icd', C1_INTERVAL)
    effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=active, amount=C1_ENERGY,
                                             reason=C1_NAME))
    record_rule('c1', True, '场上角色触发超载，恢复元素能量', target=active, energy=C1_ENERGY)


def on_reaction_damage(request, event, effects):
    """突破一（协同战法）：超载伤害使敌人火、雷元素抗性降低 40%，持续 6 秒。"""
    if event.result.breakdown.reaction.value != 'overloaded' or not tactics(request):
        return
    record_rule('a1', True, f'{TACTICS_NAME}：超载降低火、雷元素抗性', shred=A1_SHRED)
    for element in (Element.PYRO, Element.ELECTRO):
        name = element.name.lower()
        effects.applied_effects.append(AppliedEffect(
            effect_id=f'chevreuse.a1_{name}', source_id=ID, target='enemy', duration=A1_DURATION, origin=origin('a1'),
            buff=_buff('a1', name=f'{TACTICS_NAME}·{name}', elemental_resistance_shred={element: A1_SHRED})))


# ---- 战技 ------------------------------------------------------------------------------------

def a4_effects(request, member):
    """突破四：发射超量装药弹头后，队伍中的火、雷元素角色攻击力提升（按夏沃蕾当前生命值上限），持续 30 秒。"""
    index, _ = owner(request)
    hp = resolve_member_stats(request, index)['hp']
    bonus = min(A4_CAP, hp / 1000 * A4_PER_1000_HP)
    record_rule('a4', True, f'{A4_NAME}：火、雷元素角色攻击力提升', attack_percent=bonus, hp=hp)
    return [AppliedEffect(effect_id='chevreuse.a4', source_id=ID, target='member', target_index=i, duration=A4_DURATION,
                          origin=origin('a4'), buff=_buff('a4', name=A4_NAME, attack_percent=bonus))
            for i, m in enumerate(request.party) if element_of(m) in TACTICS_ELEMENTS]


def heal_period(request, key, level):
    """战技治疗：自冷却开始起 12 秒，首次在其后 2 秒，之后每 2 秒治疗当前场上角色。"""
    start = SKILL_COOLDOWN_START[key]
    duration = DEFINITION.named_parameter('heal_duration', level)
    return PeriodicEffect(effect_id='chevreuse.heal', source_id=ID, name=f'{SKILL_NAME}·治疗', target='active',
                          duration=(start + duration * 60 + 1) / 60, interval=(HEAL_FIRST / 60),
                          action=DEFINITION.action('heal_tick', request.action.level, request.action.level_mode))


def c6_stack(request, effects, state, index):
    """六命：受到战技治疗的角色获得一层 20% 火、雷元素伤害加成（8 秒，至多 3 层，各层独立计时）。"""
    slot = state.c6_slots[index]
    state.c6_slots[index] = (slot + 1) % C6_STACKS
    effects.applied_effects.append(AppliedEffect(
        effect_id=f'chevreuse.c6_{slot}', source_id=ID, target='member', target_index=index, duration=C6_DURATION,
        origin=origin('c6'), buff=_buff('c6', name=C6_NAME, elemental_damage_bonus={
            Element.PYRO: C6_BONUS, Element.ELECTRO: C6_BONUS})))


def heal_tick(request, effects, state, member):
    level = state.heal_level
    effects.healings.append(HealingEffect(target='active', healing=Healing(
        name=f'{SKILL_NAME}·治疗', scaling_stat=ScalingStat.HP,
        multiplier=DEFINITION.named_parameter('heal_hp_ratio', level) * 100,
        flat=DEFINITION.named_parameter('heal_flat', level))))
    if cons_of(member) >= 6:
        c6_stack(request, effects, state, request.active_index)
        record_rule('c6', True, '受到战技治疗：火、雷元素伤害加成', target=request.party[request.active_index].character.id)


def c6_heal(request, effects, state):
    """六命：战技治疗持续 12 秒后，全队恢复夏沃蕾生命值上限 10% 的生命值，并各获得一层增伤。"""
    effects.healings.append(HealingEffect(target='party', healing=Healing(
        name=C6_NAME, scaling_stat=ScalingStat.HP, multiplier=C6_HEAL_RATIO)))
    for index in range(len(request.party)):
        c6_stack(request, effects, state, index)
    record_rule('c6_heal', True, '治疗持续 12 秒：全队恢复生命值')


def skill_effects(request, effects, state, member, key):
    level = DEFINITION.action_level(request, 'combat2')
    state.heal_level = level
    if key == 'skill':
        effects.damages = [DEFINITION.damage('skill_press', level, 'final')]
    else:
        if state.ball:
            state.ball = False
            effects.damages = [DEFINITION.damage('skill_overcharged', level, 'final')]
            record_rule('ball_shot', True, f'发射{BALL_NAME}')
            if member.character.ascension >= 4:
                # 弹头发射时生效（gcsim 在冷却开始的第 13 帧施加，早于第 19 帧的命中）。
                a4 = a4_effects(request, member)
                effects.immediate_effects.extend(a4)
                effects.applied_effects.extend(a4)
        else:
            effects.damages = [DEFINITION.damage('skill_hold', level, 'final')]
        if state.c4_shots:
            state.c4_shots -= 1
            record_rule('c4', True, '长按施放不进入冷却', remaining=state.c4_shots)
            if not state.c4_shots:
                state_event(effects, 'c4', operation='clear')
    effects.periodic_effects.append(heal_period(request, key, level))


# ---- 动作 ------------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Chevreuse actions require Chevreuse as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key in ('skill', 'skill_hold'):
        skill_effects(request, effects, state, member, key)
    elif key == 'arkhe':
        effects.damages = [DEFINITION.damage('arkhe', DEFINITION.action_level(request, 'combat2'), 'final')]
    elif key == 'c2_explosion':
        if cons_of(member) < 2:
            raise ValueError('Chevreuse c2_explosion requires constellation 2')
        effects.damages = [DEFINITION.damage('c2_explosion', 10, 'final')]
    elif key == 'heal_tick':
        heal_tick(request, effects, state, member)
    elif key == 'c6_heal':
        if cons_of(member) < 6:
            raise ValueError('Chevreuse c6_heal requires constellation 6')
        c6_heal(request, effects, state)
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst', level, 'final'),
                           *(DEFINITION.damage('burst_shell', level, 'final') for _ in range(BURST_SHELLS))]
        if cons_of(member) >= 4:
            state.c4_shots = C4_SHOTS
            state_event(effects, 'c4', C4_DURATION)
            record_rule('c4_window', True, '施放元素爆发：长按施放暂不进入冷却', shots=C4_SHOTS)
    else:
        raise ValueError(f'Unsupported Chevreuse action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('c1_icd', 'c4')


def expire_chevreuse(request, key):
    """推进指定状态的到期并返回新请求：``c1_icd``（一命限频结束）、``c4``（四命效果结束）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'c1_icd':
        state.c1_ready = True
    elif key == 'c4':
        state.c4_shots = 0
    else:
        raise ValueError(f'Unknown Chevreuse effect: {key}')
