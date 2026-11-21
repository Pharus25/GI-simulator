"""爱诺：妙思捕手、冷静一下鸭、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/aino.json、constellations/aino.json；水弹间隔、次数与附着计时
参考 gcsim。单目标：水弹每次都命中。二命判定水冷域从施放爆发起持续到最后一发水弹（gcsim 自第 123 帧起 14 秒）。
"""
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from gi_simulator.skills import lunar
from .definition import (
    CHARACTER_ID, DEFINITION, A4_MASTERY_RATIO, C1_MASTERY, C1_DURATION, C2_MASTERY_RATIO, C2_INTERVAL, C4_ENERGY,
    C4_INTERVAL, C6_DURATION, C6_BONUS, C6_GLEAM_BONUS, C6_REACTIONS, A4_NAME, C1_NAME, C2_NAME, C4_NAME, C6_NAME, DUCK_NAME,
    BURST_START_FRAME, BULLET_TRAVEL_FRAMES, BULLET_INTERVAL, GLEAM_BULLET_INTERVAL, bullet_count,
)
from .models import AinoState

ID = CHARACTER_ID
SOURCE = 'character:aino'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',) * 2,
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
C6_REACTION_SET = frozenset(Reaction(r) for r in C6_REACTIONS)


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'aino.{key}', operation=operation, duration=duration))


def mastery(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['elemental_mastery']


def gleam_duck(request, member):
    """突破一：满辉时冷静一下鸭以更短间隔发射水弹。"""
    return member.character.ascension >= 1 and lunar.moonsign_level(request) >= 2


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, AinoState())
    if not isinstance(state, AinoState):
        raise ValueError('Invalid Aino state')
    if state.c1_active and cons_of(member) < 1:
        raise ValueError('Aino C1 window requires constellation 1')
    if state.c6_active and cons_of(member) < 6:
        raise ValueError('Aino C6 window requires constellation 6')


def reaction_capabilities(request):
    """月兆祝赐：爱诺计为月兆角色（不开启任何月反应）。"""
    return lunar.capabilities(ID)


# ---- 元素爆发 ---------------------------------------------------------------------------

def open_duck(request, effects, state, member, level):
    gleam = gleam_duck(request, member)
    interval = GLEAM_BULLET_INTERVAL if gleam else BULLET_INTERVAL
    count = bullet_count(interval)
    state.duck_active, state.burst_level = True, level
    record_rule('a1' if gleam else 'burst', True, f'{DUCK_NAME}展开对点水冷域', interval_frames=interval, bullets=count)
    last = BURST_START_FRAME + BULLET_TRAVEL_FRAMES + (count - 1) * interval
    effects.periodic_effects.append(PeriodicEffect(
        effect_id='aino.duck', source_id=ID, name=DUCK_NAME, target='enemy', duration=(last + 1) / 60,
        action=DEFINITION.action('gleam_bullet_tick' if gleam else 'bullet_tick', level, 'final')))


def start_window(effects, state, key, duration, message):
    setattr(state, f'{key}_active', True)
    record_rule(key, True, message, duration=duration)
    state_event(effects, key, 'refresh', duration)


# ---- 命中 ---------------------------------------------------------------------------------

def own_key(request, skill):
    if request.party[request.caster_index].character.id != ID or skill.source is None:
        return None
    return skill.source.key if skill.source.character_id == ID else None


def apply_hit_modifiers(request, resolution, context, effects):
    """突破四：爱诺的元素爆发伤害追加精通 50%；二命额外水弹再追加精通 100%。"""
    skill = resolution.skill
    key = own_key(request, skill)
    if key is None or skill.damage_type != 'burst':
        return
    _, member = owner(request)
    em = mastery(request)
    ratio = (C2_MASTERY_RATIO if key == 'c2_bullet' else 0) + (A4_MASTERY_RATIO if member.character.ascension >= 4 else 0)
    if not ratio:
        return
    addition = em * ratio / 100
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=f'{A4_NAME}·附加伤害', origin=origin('a4'),
        recipient_id=ID, values={'additive_base_damage': addition}, category='modifier'))
    record_rule('a4', True, '按元素精通提高元素爆发伤害', addition=addition, skill=key)


def after_hit(request, resolution, context, effects, health_events):
    """四命：战技命中回能；二命：爱诺在后台时当前场上角色命中，冷静一下鸭追加水弹。"""
    if not context.hit:
        return
    index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return
    cons = cons_of(member)
    skill = resolution.skill
    key = own_key(request, skill)
    if key in ('skill_throw', 'skill_slam') and cons >= 4:
        if state.c4_ready:
            state.c4_ready = False
            state_event(effects, 'c4_icd', 'refresh', C4_INTERVAL)
            record_rule('c4', True, '战技命中，恢复元素能量', energy=C4_ENERGY)
            effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                     amount=C4_ENERGY, reason=C4_NAME))
        else:
            record_rule('c4', False, '四命回能限频中')
    caster = request.caster_index
    if (cons < 2 or not state.duck_active or caster == index or caster != request.active_index
            or index == request.active_index):
        return
    if not state.c2_ready:
        record_rule('c2', False, '二命水弹限频中')
        return
    state.c2_ready = False
    state_event(effects, 'c2_icd', 'refresh', C2_INTERVAL)
    record_rule('c2', True, '当前场上角色命中，冷静一下鸭发射额外水弹')
    effects.followups.append(FollowupAction(source_id=ID, reason=C2_NAME, phase='after_hit',
                                            skill=DEFINITION.damage('c2_bullet', level_mode='final')))


# ---- 反应与 Buff ----------------------------------------------------------------------------

def prepare_reaction_damage(request, damage, effects):
    """六命：爆发后十五秒内，当前场上角色触发的感电、绽放与月反应伤害提升（满辉再提升）。"""
    if damage.reaction not in C6_REACTION_SET:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or not state.c6_active or cons_of(member) < 6:
        return
    active = request.party[request.active_index].character.id
    bonus = C6_BONUS + (C6_GLEAM_BONUS if lunar.moonsign_level(request) >= 2 else 0)
    for contribution in damage.contributors:
        if contribution.source_id == active:
            contribution.modifiers.append(ReactionModifier(name=C6_NAME, reactions=set(C6_REACTION_SET),
                                                           damage_bonus=bonus))
            record_rule('c6', True, '当前场上角色的反应伤害提升', contributor=active, bonus=bonus)



def collect_buffs(request, index):
    """一命：爱诺与当前场上的其他角色元素精通提升。只读。"""
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if state is None or member is None or not state.c1_active or cons_of(member) < 1:
        return []
    if index != own_index and index != request.active_index:
        return []
    return [register_buff_source(Buff(name=C1_NAME, elemental_mastery=C1_MASTERY), SOURCE, f'{SOURCE}.c1', owner_id=ID)]


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('c1', 'c6', 'c2_icd', 'c4_icd')


def expire_aino(request, key):
    """结束指定状态并返回新请求：duck、c1、c6，或 c2_icd / c4_icd（恢复就绪）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'duck':
        state.duck_active = False
    elif key in ('c1', 'c6'):
        setattr(state, f'{key}_active', False)
    elif key in ('c2_icd', 'c4_icd'):
        setattr(state, key.replace('_icd', '_ready'), True)
    else:
        raise ValueError(f'Unknown Aino effect: {key}')
    record_rule('expire', True, f'爱诺状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Aino actions require Aino as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    cons = cons_of(member)
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('skill_throw', level, 'final'), DEFINITION.damage('skill_slam', level, 'final')]
        if cons >= 1:
            start_window(effects, state, 'c1', C1_DURATION, '施放战技，元素精通提升')
    elif key in ('bullet_tick', 'gleam_bullet_tick'):
        if not state.duck_active:
            raise ValueError('Water bullets require the Cool Your Jets Ducky field')
        effects.damages.append(DEFINITION.damage('water_bullet', state.burst_level, 'final'))
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        open_duck(request, effects, state, member, level)
        if cons >= 1:
            start_window(effects, state, 'c1', C1_DURATION, '施放爆发，元素精通提升')
        if cons >= 6:
            start_window(effects, state, 'c6', C6_DURATION, '施放爆发，当前场上角色的反应伤害提升')
    else:
        raise ValueError(f'Unsupported Aino action: {key}')
    return effects
