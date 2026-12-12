"""基尼奇：夜魂加持与夜魂值、环绕射击、迴猎贯鳞炮、圣龙阿乔、突破天赋与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/kinich.json、constellations/kinich.json；触发时机、限频与帧数参考 gcsim。
夜魂加持的时间推移产点、死角区与龙息节奏由按帧适配器处理；显式接口由调用方推进（``gain_nightsoul`` /
``expire_kinich``）。空中摆荡、空中普通攻击、下落攻击、燃素与夜魂传递不模拟；一命的移动速度提升不模拟。

突破四的附加伤害按消耗猎人心得时（炮击消耗夜魂值的时刻）的攻击力计算；猎人心得在 15 秒后清除（gcsim 的层数不随
状态到期清零，这里按天赋描述）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import (CombatStatus, EnergyEvent, NightsoulBurstEvent, NightsoulConsumeEvent,
                                        StateEvent)
from .definition import (CHARACTER_ID, DEFINITION, NIGHTSOUL_MAX, BLESSING_FRAMES, LOOP_SHOT_POINTS, BURST_EXTENSION,
                         A1_POINTS, A1_INTERVAL, A4_DURATION, A4_MAX_STACKS, A4_RATIO, C1_CRIT_DAMAGE, C2_SHRED,
                         C2_DURATION, C2_BONUS, C4_ENERGY, C4_INTERVAL, C4_BURST_BONUS, C1_NAME, C2_NAME, C4_NAME,
                         A4_NAME, HUNTER_NAME, DESOLATION_NAME, CANNON_NAME)
from .models import KinichState
from gi_simulator.skills.nightsoul import consumed, generated

ID = CHARACTER_ID
SOURCE = 'character:kinich'
NORMALS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3')
# 夜魂加持外的下落攻击（闲云托举等）；gcsim 未实现，帧数据为暂定默认值。
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
LOOP_SHOTS = ('loop_shot_1', 'loop_shot_2')
CANNONS = ('cannon', 'cannon_hold')
CANNON_KEYS = ('cannon', 'c6_bounce')
SKILL_KEYS = ('loop_shot', 'cannon', 'c6_bounce')
BURST_KEYS = ('burst', 'dragon_breath')
A1_REACTIONS = ('burning', 'burgeon')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation='refresh', duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'kinich.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, KinichState())


def statuses(request):
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return []
    return [CombatStatus(source_id=ID, target_id=ID, key='nightsoul_blessing')]


def _context(request):
    _, member = owner(request)
    return member, request.character_states.get(ID)


# ---- 夜魂加持与夜魂值 -------------------------------------------------------------------------

def gain_nightsoul(state, amount):
    """产生夜魂值（上限 20 点）；返回实际增加量。"""
    before = state.nightsoul
    state.nightsoul = min(float(NIGHTSOUL_MAX), before + amount)
    return state.nightsoul - before


def enter_blessing(state, effects):
    """以 0 点夜魂值进入夜魂加持（10 秒 + 10 帧）；二命的首次炮击增强重新可用。"""
    state.blessing, state.nightsoul, state.desolation = True, 0., False
    state.c2_available = True
    state_event(effects, 'blessing', duration=BLESSING_FRAMES / 60)
    record_rule('blessing', True, '进入夜魂加持')


def exit_blessing(state):
    """结束夜魂加持：清空夜魂值，敌人的噩地随之结束。"""
    state.blessing, state.nightsoul, state.desolation = False, 0., False


def on_event(request, event, effects):
    """突破四：队伍触发夜魂迸发时获得一层猎人心得（15 秒，至多 2 层）。"""
    member, state = _context(request)
    if member is None or state is None or member.character.ascension < 4 or not isinstance(event, NightsoulBurstEvent):
        return
    state.hunter = min(A4_MAX_STACKS, state.hunter + 1)
    state_event(effects, 'hunter', duration=A4_DURATION)
    record_rule('a4', True, f'夜魂迸发：获得{HUNTER_NAME}', stacks=state.hunter)


def on_reaction_damage(request, event, effects):
    """突破一：噩地的敌人受到燃烧或烈绽放伤害时产生 7 点夜魂值（0.8 秒一次）。"""
    member, state = _context(request)
    reaction = event.result.breakdown.reaction
    if (member is None or state is None or member.character.ascension < 1 or not state.desolation
            or reaction is None or reaction.value not in A1_REACTIONS):
        return
    if not state.a1_ready:
        record_rule('a1', False, f'{DESOLATION_NAME}产点限频中', reaction=reaction.value)
        return
    state.a1_ready = False
    state_event(effects, 'a1', duration=A1_INTERVAL)
    gained = gain_nightsoul(state, A1_POINTS)
    generated(effects, ID, gained)
    record_rule('a1', True, f'{DESOLATION_NAME}：{reaction.value}伤害产生夜魂值', amount=gained, nightsoul=state.nightsoul)


# ---- 伤害与增益 --------------------------------------------------------------------------------

def _own_key(resolution):
    source = resolution.skill.source
    return source.key if source is not None and source.character_id == ID else None


def apply_hit_modifiers(request, resolution, context, effects):
    """迴猎贯鳞炮（含弹跳）：突破四附加伤害、一命暴击伤害、二命首次炮击增伤；四命：元素爆发增伤。"""
    key = _own_key(resolution)
    member, state = _context(request)
    if key in CANNON_KEYS:
        if state.cannon_flat:
            resolution.additive_base_damage += state.cannon_flat
        if cons_of(member) >= 1:
            resolution.buffs.append(_buff('c1', name=C1_NAME, crit_damage=C1_CRIT_DAMAGE))
        if state.c2_boost and cons_of(member) >= 2:
            resolution.buffs.append(_buff('c2', name=f'{C2_NAME}·首次{CANNON_NAME}', damage_bonus=C2_BONUS))
    elif key in BURST_KEYS and cons_of(member) >= 4:
        resolution.buffs.append(_buff('c4', name=C4_NAME, damage_bonus=C4_BURST_BONUS))


def after_hit(request, resolution, context, effects, health_events):
    """元素战技命中：夜魂加持中施加噩地（突破一）；二命降低草元素抗性；四命环绕射击 / 炮击回能。"""
    key = _own_key(resolution)
    if not context.hit or key not in SKILL_KEYS:
        return
    member, state = _context(request)
    if state.blessing and member.character.ascension >= 1 and not state.desolation:
        state.desolation = True
        record_rule('a1', True, f'元素战技命中：敌人陷入{DESOLATION_NAME}')
    if cons_of(member) >= 2:
        effects.applied_effects.append(AppliedEffect(
            effect_id='kinich.c2', source_id=ID, target='enemy', duration=C2_DURATION,
            buff=_buff('c2', name=C2_NAME, elemental_resistance_shred={Element.DENDRO: C2_SHRED})))
    if cons_of(member) >= 4 and key != 'c6_bounce' and state.blessing and state.c4_ready:
        state.c4_ready = False
        state_event(effects, 'c4', duration=C4_INTERVAL)
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY,
                                                 reason=C4_NAME))
        record_rule('c4', True, '环绕射击 / 迴猎贯鳞炮：恢复元素能量', energy=C4_ENERGY)


# ---- 动作 ------------------------------------------------------------------------------------

def fire_cannon(request, effects, member, state):
    """迴猎贯鳞炮：需夜魂值满 20 点；消耗全部夜魂值与猎人心得，二命首次炮击增强。"""
    if not state.blessing or state.nightsoul < NIGHTSOUL_MAX:
        raise ValueError(f'Kinich needs {NIGHTSOUL_MAX} Nightsoul points in Nightsoul\'s Blessing to fire '
                         f'Scalespiker Cannon, has {state.nightsoul:g}')
    used, state.nightsoul = state.nightsoul, 0.
    consumed(effects, ID, used)
    index, _ = owner(request)
    stacks, state.hunter = state.hunter, 0
    state.cannon_flat = A4_RATIO / 100 * stacks * resolve_member_stats(request, index)['attack'] if stacks else 0.
    if stacks:
        state_event(effects, 'hunter', 'clear')
        record_rule('a4', True, f'消耗{HUNTER_NAME}', stacks=stacks, flat=state.cannon_flat)
    state.c2_boost = cons_of(member) >= 2 and state.c2_available
    state.c2_available = False
    level = DEFINITION.action_level(request, 'combat2')
    effects.damages = [DEFINITION.damage('cannon', level, 'final')]
    record_rule('cannon', True, f'施放{CANNON_NAME}', consumed=used, c2=state.c2_boost)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in NORMALS or key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final') for _ in range(3 if key == 'charged_attack' else 1)]
    elif key in PLUNGES:
        if state.blessing:
            raise ValueError(f"Kinich cannot use {key} during Nightsoul's Blessing")
        effects.damages = [DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final')]
    elif key in ('skill', 'skill_hold'):
        if state.blessing:
            fire_cannon(request, effects, member, state)
        else:
            enter_blessing(state, effects)
    elif key in CANNONS:
        fire_cannon(request, effects, member, state)
    elif key in LOOP_SHOTS:
        if not state.blessing:
            raise ValueError("Kinich's Loop Shot needs Nightsoul's Blessing")
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('loop_shot', level, 'final') for _ in range(2)]
        gained = gain_nightsoul(state, LOOP_SHOT_POINTS)
        generated(effects, ID, gained)
        record_rule('loop_shot', True, '环绕射击：产生夜魂值', amount=gained, nightsoul=state.nightsoul)
    elif key == 'c6_bounce':
        effects.damages = [DEFINITION.damage('c6_bounce', 10, 'final')]
    elif key in BURST_KEYS:
        effects.damages = [DEFINITION.damage(key, DEFINITION.action_level(request, 'combat3'), 'final')]
        if key == 'burst' and state.blessing:
            state_event(effects, 'blessing', 'extend', BURST_EXTENSION)
            record_rule('burst', True, '夜魂加持持续时间延长', seconds=BURST_EXTENSION)
    else:
        raise ValueError(f'Unsupported Kinich action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('blessing', 'a1', 'hunter', 'c4')


def expire_kinich(request, key):
    """推进指定状态的到期并返回新请求。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'blessing':
        exit_blessing(state)
    elif key == 'a1':
        state.a1_ready = True
    elif key == 'hunter':
        state.hunter = 0
    elif key == 'c4':
        state.c4_ready = True
    else:
        raise ValueError(f'Unknown Kinich effect: {key}')
