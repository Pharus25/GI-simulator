"""兹白：月转时隙、时隙浮光与灵驹飞踏、三垣威仪法、月结晶修正与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/zibai.json、constellations/zibai.json；时隙浮光的数值、帧数与本地
描述未给出的时机参考 gcsim。单目标：月笼谐奏与月结晶始终在附近。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.skills import lunar
from .definition import (
    CHARACTER_ID, DEFINITION, A1_DURATION, A1_DEFENSE_RATIO, A4_GEO_DEFENSE, A4_HYDRO_MASTERY, BURST_EXTENSION,
    LUNAR_BASE_PER_100, LUNAR_BASE_MAX, C1_RADIANCE, C1_STRIDES, C1_BONUS, C2_BONUS, C2_DEFENSE_RATIO, C4_RATIO,
    C4_DURATION, C6_RATE, C6_ELEVATION_PER_POINT, C6_DURATION, MAX_RADIANCE, STRIDE_COST, STRIDES,
    A1_NAME, A4_NAME, C1_NAME, C2_NAME, C4_NAME, C6_NAME, DESCENT_NAME, PHASE_NAME, RADIANCE_NAME, SPLENDOR_NAME,
    STRIDE_NAME,
)
from .models import ZibaiState

ID = CHARACTER_ID
SOURCE = 'character:zibai'
LCR = Reaction.LUNAR_CRYSTALLIZE
# gcsim 天地忽然身的一命增伤状态持续 15 秒（与模式本身的延长无关）。
C1_WINDOW = 15
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    'normal_attack_4': ('normal_attack_4',),
    'charged_attack': ('charged_attack_hit_1', 'charged_attack_hit_2'),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
PHASE_ATTACKS = {
    'phase_normal_attack_1': ('phase_normal_attack_1',),
    'phase_normal_attack_2': ('phase_normal_attack_2',),
    'phase_normal_attack_3': ('phase_normal_attack_3_hit_1', 'phase_normal_attack_3_hit_2'),
    'phase_normal_attack_4': ('phase_normal_attack_4',),
    'phase_charged_attack': ('phase_charged_attack_hit_1', 'phase_charged_attack_hit_2'),
}
# 模式普攻与第四段额外伤害（不含模式重击）命中积攒时隙浮光并可能产球；灵驹飞踏两段命中可能产球。
RADIANCE_HIT_KEYS = frozenset({'phase_normal_attack_1', 'phase_normal_attack_2', 'phase_normal_attack_3_hit_1',
                               'phase_normal_attack_3_hit_2', 'phase_normal_attack_4', 'phase_extra'})
STRIDE_KEYS = frozenset({'stride_1', 'stride_2'})
PARTICLE_KEYS = RADIANCE_HIT_KEYS | STRIDE_KEYS


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'zibai.{key}', operation=operation, duration=duration))


def lunar_skill(key, level):
    return DEFINITION.damage(key, level, 'final').model_copy(update={'reaction_damage': LCR})


def gleam(request):
    """队伍月兆为「月兆·满辉」。"""
    return lunar.moonsign_level(request) >= 2


def own_defense(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['defense']


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, ZibaiState())
    if state.strides > max_strides(member):
        raise ValueError(f'Zibai can use Spirit Steed\'s Stride at most {max_strides(member)} times per Phase Shift')
    if state.c1_pending and cons_of(member) < 1:
        raise ValueError("Zibai's first-Stride bonus requires constellation 1")
    if state.splendor and cons_of(member) < 4:
        raise ValueError("Zibai's Scattermoon Splendor requires constellation 4")
    if state.c6_elevation and cons_of(member) < 6:
        raise ValueError("Zibai's Stride elevation requires constellation 6")


def reaction_capabilities(request):
    """月兆祝赐：队伍的水元素结晶转为月结晶；兹白计为月兆角色。"""
    return lunar.capabilities(ID, {LCR})


# ---- 时隙浮光与月转时隙 -------------------------------------------------------------------

def max_strides(member):
    return C1_STRIDES if cons_of(member) >= 1 else STRIDES


def add_radiance(state, member, amount, reason):
    """获得时隙浮光（六命效率提升 50%），至多 100 点；返回实际增加量。"""
    if cons_of(member) >= 6:
        amount *= 1 + C6_RATE / 100
    before = state.radiance
    state.radiance = min(MAX_RADIANCE, before + amount)
    gained = state.radiance - before
    record_rule('radiance', True, f'获得{RADIANCE_NAME}', reason=reason, amount=amount, radiance=state.radiance)
    return gained


def enter_phase(effects, state, member, duration):
    """天地忽然身：进入月转时隙；突破一获得太阴降；一命获得 100 点时隙浮光并标记首次灵驹飞踏。"""
    state.phase_shift, state.strides = True, 0
    state.keep_combo = cons_of(member) >= 4
    record_rule('phase_shift', True, f'进入{PHASE_NAME}', duration=duration)
    state_event(effects, 'phase', 'refresh', duration)
    if member.character.ascension >= 1:
        grant_descent(effects, state, '施放天地忽然身')
    if cons_of(member) >= 1:
        add_radiance(state, member, C1_RADIANCE, C1_NAME)
        state.c1_pending = True
        state_event(effects, 'c1', 'refresh', C1_WINDOW)


def end_phase(state, reason):
    if not state.phase_shift:
        return
    state.phase_shift = state.keep_combo = False
    record_rule('expire', True, f'{PHASE_NAME}结束', reason=reason)


def grant_descent(effects, state, reason):
    state.descent = True
    record_rule('a1', True, f'获得{DESCENT_NAME}', reason=reason, duration=A1_DURATION)
    state_event(effects, 'descent', 'refresh', A1_DURATION)


def stride(request, effects, state, member):
    """灵驹飞踏：消耗时隙浮光（六命消耗全部并按超出 70 点的部分擢升），次数达到上限时模式结束。"""
    if not state.phase_shift:
        raise ValueError(f"Spirit Steed's Stride requires the {PHASE_NAME} mode")
    if state.radiance < STRIDE_COST:
        raise ValueError(f"Spirit Steed's Stride requires {STRIDE_COST} Phase Shift Radiance "
                         f'(current {state.radiance:g})')
    if cons_of(member) >= 6:
        state.c6_elevation = max(0., state.radiance - STRIDE_COST) * C6_ELEVATION_PER_POINT
        record_rule('c6', True, '消耗全部时隙浮光，月结晶伤害擢升', consumed=state.radiance,
                    elevation=state.c6_elevation)
        state.radiance = 0
        state_event(effects, 'c6', 'refresh', C6_DURATION)
    else:
        state.radiance -= STRIDE_COST
    state.strides += 1
    record_rule('stride', True, STRIDE_NAME, strides=state.strides, radiance=state.radiance)
    level = DEFINITION.action_level(request, 'combat2')
    effects.damages = [DEFINITION.damage('stride_1', level, 'final'), lunar_skill('stride_2', level)]
    if state.strides >= max_strides(member):
        end_phase(state, f'{STRIDE_NAME}次数用尽')
        state_event(effects, 'phase', 'clear')


def leave_field_in_place(request):
    """兹白离场：月转时隙结束，四命月涣华清除（gcsim）。"""
    state = request.character_states.get(ID)
    if state is None:
        return
    end_phase(state, '兹白离场')
    if state.splendor:
        state.splendor = False
        record_rule('c4', True, f'兹白离场，{SPLENDOR_NAME}清除')


# ---- 命中 --------------------------------------------------------------------------------

def _own_skill(request, skill):
    return (request.party[request.caster_index].character.id == ID and skill.source is not None
            and skill.source.character_id == ID)


def apply_hit_modifiers(request, resolution, context, effects):
    """灵驹飞踏第二段：突破一附加伤害与一命增伤；第四段额外伤害：四命月涣华变为原本的 250%。"""
    skill = resolution.skill
    if not _own_skill(request, skill) or not context.hit:
        return
    _, member = owner(request)
    state = request.character_states[ID]
    key = skill.source.key
    cons = cons_of(member)
    if key == 'stride_2':
        modifiers = []
        if member.character.ascension >= 1 and state.descent:
            ratio = C2_DEFENSE_RATIO if cons >= 2 and gleam(request) else A1_DEFENSE_RATIO
            addition = ratio / 100 * own_defense(request)
            modifiers.append(ReactionModifier(name=f'{A1_NAME}·{DESCENT_NAME}', reactions={LCR},
                                              additive_base_damage=addition))
            record_rule('a1', True, f'{DESCENT_NAME}：灵驹飞踏第二段伤害提升', defense_ratio=ratio,
                        additive_base_damage=addition)
        if cons >= 1 and state.c1_pending:
            state.c1_pending = False
            state_event(effects, 'c1', 'clear')
            modifiers.append(ReactionModifier(name=C1_NAME, reactions={LCR}, damage_bonus=C1_BONUS))
            record_rule('c1', True, '本次模式首次灵驹飞踏，第二段月结晶伤害提升', damage_bonus=C1_BONUS)
        if modifiers:
            resolution.buffs.append(_buff('a1', name=STRIDE_NAME, reaction_modifiers=modifiers))
    elif key == 'phase_extra' and cons >= 4 and state.splendor:
        state.splendor = False
        state_event(effects, 'splendor', 'clear')
        resolution.talent_multiplier *= C4_RATIO / 100
        record_rule('c4', True, f'{SPLENDOR_NAME}：第四段额外伤害变为原本的 250%', ratio=C4_RATIO)


def after_own_hit(request, resolution, context, effects, health_events):
    """四命：灵驹飞踏命中后获得月涣华。"""
    skill = resolution.skill
    if not _own_skill(request, skill) or not context.hit or skill.source.key not in STRIDE_KEYS:
        return
    _, member = owner(request)
    if cons_of(member) < 4:
        return
    request.character_states[ID].splendor = True
    state_event(effects, 'splendor', 'refresh', C4_DURATION)
    record_rule('c4', True, f'灵驹飞踏命中，获得{SPLENDOR_NAME}', duration=C4_DURATION)


def reaction_state(request, event, effects):
    """突破一：队伍触发月笼谐奏时获得太阴降。"""
    if event.kind != 'moondrift_harmony':
        return
    _, member = owner(request)
    if member is None or member.character.ascension < 1:
        return
    grant_descent(effects, request.character_states[ID], '月笼谐奏')


# ---- 月结晶修正与常驻属性 -----------------------------------------------------------------

def prepare_reaction_damage(request, damage, effects):
    """月结晶（含直接月结晶）：月兆祝赐基础伤害、二命模式中增伤、六命兹白自身擢升，按贡献者修正。"""
    if damage.reaction != LCR:
        return
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.get(ID)
    cons = cons_of(member)
    base = lunar.base_bonus(own_defense(request), 100, LUNAR_BASE_PER_100, LUNAR_BASE_MAX)
    bonus = C2_BONUS if cons >= 2 and state is not None and state.phase_shift else 0
    for contribution in damage.contributors:
        own = contribution.source_id == ID
        elevation = state.c6_elevation if own and cons >= 6 and state is not None else 0
        contribution.modifiers.append(ReactionModifier(name='兹白·月结晶修正', reactions={LCR},
                                                       base_damage_bonus=base, damage_bonus=bonus,
                                                       elevation=elevation))
        record_rule('lunar_base', True, '月结晶反应修正', contributor=contribution.source_id,
                    base_damage_bonus=base, damage_bonus=bonus, elevation=elevation)


def collect_buffs(request, index):
    """突破四：其他岩元素角色提升防御力，其他水元素角色提升元素精通。只读，只作用于兹白自身。"""
    own_index, member = owner(request)
    if member is None or index != own_index or member.character.ascension < 4:
        return []
    others = [m.character.element for i, m in enumerate(request.party) if i != own_index]
    geo, hydro = others.count(Element.GEO), others.count(Element.HYDRO)
    if not geo and not hydro:
        return []
    return [_buff('a4', name=A4_NAME, defense_percent=A4_GEO_DEFENSE * geo, elemental_mastery=A4_HYDRO_MASTERY * hydro)]


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('phase', 'descent', 'c1', 'splendor', 'c6')


def expire_zibai(request, key):
    """结束指定状态并返回新请求：phase、descent、c1、splendor 或 c6。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'phase':
        end_phase(state, '持续时间结束')
        return
    if key == 'descent':
        state.descent = False
    elif key == 'c1':
        state.c1_pending = False
    elif key == 'splendor':
        state.splendor = False
    elif key == 'c6':
        state.c6_elevation = 0
    else:
        raise ValueError(f'Unknown Zibai effect: {key}')
    record_rule('expire', True, f'兹白状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        if state.phase_shift and key in ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4',
                                         'charged_attack'):
            raise ValueError(f'Zibai cannot use {key} during {PHASE_NAME}; use phase_* attacks')
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key in PHASE_ATTACKS:
        if not state.phase_shift:
            raise ValueError(f'{key} requires the {PHASE_NAME} mode')
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in PHASE_ATTACKS[key]]
        if key == 'phase_normal_attack_4' and gleam(request):
            effects.damages.append(lunar_skill('phase_extra', level))
            record_rule('gleam_extra', True, '满辉：第四段额外造成直接月结晶伤害')
    elif key == 'skill':
        if state.phase_shift:
            raise ValueError(f"During {PHASE_NAME} the Elemental Skill is Spirit Steed's Stride (skill_stride)")
        level = DEFINITION.action_level(request, 'combat2')
        enter_phase(effects, state, member, DEFINITION.named_parameter('phase_duration', level))
    elif key == 'skill_stride':
        stride(request, effects, state, member)
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst_1', level, 'final'), lunar_skill('burst_2', level)]
        if state.phase_shift:
            state_event(effects, 'phase', 'extend', BURST_EXTENSION)
            record_rule('burst', True, f'{PHASE_NAME}延长', extension=BURST_EXTENSION)
    else:
        raise ValueError(f'Unsupported Zibai action: {key}')
    return effects
