"""艾尔海森：琢光镜、草元素转化、光幕攻击、殊境·显象缚结与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/alhaitham.json、constellations/alhaitham.json；未写明的细节
（产生与消失的计时、光幕命中帧、爆发后产生琢光镜的时机）参考 gcsim。单目标。

显式接口：施放战技即产生琢光镜；光幕攻击用 ``projection_<n>`` 动作结算（n 为触发时的琢光镜数量），爆发后由调用方
执行 ``burst_mirrors`` 产生琢光镜；琢光镜消失用 ``expire_alhaitham(request, 'mirror')`` 推进。突破一、一命、
退场清空和光幕触发限频只在按帧战斗中自动处理。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (CHARACTER_ID, DEFINITION, MAX_MIRRORS, SKILL_MIRRORS, SKILL_EXTRA_MIRRORS, BURST_MIRRORS,
                         INFUSION_DAMAGE_TYPES, A4_NAME, A4_BONUS_PER_MASTERY, A4_BONUS_MAX, C2_NAME, C2_MASTERY,
                         C2_DURATION, C2_STACKS, C4_NAME, C4_MASTERY, C4_DENDRO_BONUS, C4_DURATION, C6_NAME,
                         C6_CRIT_RATE, C6_CRIT_DAMAGE, C6_DURATION, MIRROR_NAME, PROJECTION_NAME, BURST_NAME)
from .models import AlhaithamState

ID = CHARACTER_ID
SOURCE = 'character:alhaitham'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    'normal_attack_4': ('normal_attack_4',),
    'normal_attack_5': ('normal_attack_5',),
    'charged_attack': ('charged_attack_1', 'charged_attack_2'),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
PROJECTIONS = {f'projection_{n}': n for n in range(1, MAX_MIRRORS + 1)}
# 附加元素精通基础伤害的分量 -> 参数名（命中时按该段的最终天赋等级读取）。
MASTERY_PARAMETERS = {'skill': 'skill_mastery', 'burst': 'burst_mastery',
                      **{key: f'{key}_mastery' for key in PROJECTIONS}}
A4_COMPONENTS = frozenset(('burst', *PROJECTIONS))


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'alhaitham.{key}', operation=operation,
                                           duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, AlhaithamState())
    if not isinstance(state, AlhaithamState):
        raise ValueError('Invalid Alhaitham state')
    if state.c6 and cons_of(member) < 6:
        raise ValueError('Alhaitham C6 crit bonus requires constellation 6')


def own_key(request, skill):
    if skill.source is None or skill.source.character_id != ID:
        return None
    return skill.source.key


# ---- 琢光镜 -------------------------------------------------------------------------------

def mirror_decay(level=10):
    return DEFINITION.named_parameter('mirror_decay', level)


def gain_mirrors(request, effects, count, reason):
    """产生 ``count`` 枚琢光镜：至多 3 枚；从 0 枚开始或溢出时重新开始消失计时。二命每枚叠一层精通，
    六命溢出时获得暴击加成（持续期间再次触发则延长）。"""
    if count <= 0:
        return 0
    index, member = owner(request)
    state = request.character_states[ID]
    cons = cons_of(member)
    before = state.mirrors
    overflow = max(0, before + count - MAX_MIRRORS)
    state.mirrors = min(MAX_MIRRORS, before + count)
    record_rule('mirror', True, f'产生{MIRROR_NAME}', reason=reason, gained=count, mirrors=state.mirrors,
                overflow=overflow)
    if before == 0 or overflow:
        state_event(effects, 'mirror', 'refresh', mirror_decay())
    if cons >= 2:
        for _ in range(count):
            slot = state.c2_slot
            state.c2_slot = (slot + 1) % C2_STACKS
            effects.applied_effects.append(AppliedEffect(
                effect_id=f'alhaitham.c2_{slot}', source_id=ID, target='member', target_index=index,
                duration=C2_DURATION, origin=origin('c2'),
                buff=_buff('c2', name=C2_NAME, elemental_mastery=C2_MASTERY)))
        record_rule('c2', True, '产生琢光镜：元素精通提升', stacks=count)
    if cons >= 6 and overflow:
        for _ in range(overflow):
            state_event(effects, 'c6', 'extend' if state.c6 else 'refresh', C6_DURATION)
            state.c6 = True
        record_rule('c6', True, '琢光镜已达上限：暴击率与暴击伤害提升', overflow=overflow)
    return count


def lose_mirror(request):
    """琢光镜消失一枚；返回剩余数量。"""
    state = request.character_states[ID]
    if state.mirrors:
        state.mirrors -= 1
        record_rule('mirror_decay', True, f'{MIRROR_NAME}消失一枚', mirrors=state.mirrors)
    return state.mirrors


def clear_mirrors(request, reason):
    state = request.character_states.get(ID)
    if state is None or not state.mirrors:
        return
    state.mirrors = 0
    record_rule('mirror_decay', True, f'{MIRROR_NAME}全部消失', reason=reason)


def infuse(request, resolution):
    """持有琢光镜时，艾尔海森的普通攻击、重击与下落攻击转为无法被附魔覆盖的草元素伤害。"""
    skill = resolution.skill
    state = request.character_states.get(ID)
    if (state is None or not state.mirrors or own_key(request, skill) is None
            or skill.damage_type not in INFUSION_DAMAGE_TYPES or skill.reaction_damage is not None):
        return
    if skill.element != Element.DENDRO:
        resolution.skill = skill.model_copy(update={'element': Element.DENDRO})
        record_rule('infusion', True, '持有琢光镜：转为草元素伤害', mirrors=state.mirrors)


def apply_hit_modifiers(request, resolution, context, effects):
    """草元素转化；突进、光幕与爆发追加元素精通基础伤害；突破四按元素精通提高光幕与爆发伤害。"""
    infuse(request, resolution)
    key = own_key(request, resolution.skill)
    parameter = MASTERY_PARAMETERS.get(key)
    if parameter is None:
        return
    index, member = owner(request)
    mastery = resolve_member_stats(request, index)['elemental_mastery']
    ratio = DEFINITION.named_parameter(parameter, resolution.skill.source.level)
    resolution.additive_base_damage += ratio * mastery
    resolution.modifier_usages.append(BuffUsage(
        name=f'{resolution.skill.name}·元素精通', origin=origin('projection' if key in PROJECTIONS else key),
        recipient_id=ID, values={'additive_base_damage': ratio * mastery}, category='modifier'))
    if key in A4_COMPONENTS and member.character.ascension >= 4 and mastery > 0:
        bonus = min(A4_BONUS_MAX, mastery * A4_BONUS_PER_MASTERY)
        resolution.buffs.append(_buff('a4', name=A4_NAME, damage_bonus=bonus))


# ---- Buff ---------------------------------------------------------------------------------

def collect_buffs(request, index):
    """六命暴击加成（持续期间）。只读查询。"""
    state = request.character_states.get(ID)
    own, member = owner(request)
    if state is None or member is None or index != own or not state.c6:
        return []
    return [_buff('c6', name=C6_NAME, crit_rate=C6_CRIT_RATE, crit_damage=C6_CRIT_DAMAGE)]


# ---- 元素爆发 -----------------------------------------------------------------------------

def cast_burst(request, effects, member, cons):
    """消耗全部琢光镜并决定 2 秒后产生的数量；四命按消耗数提升其他角色的元素精通。"""
    state = request.character_states[ID]
    consumed = state.mirrors
    level = DEFINITION.action_level(request, 'combat3')
    hits = int(DEFINITION.named_parameter(f'burst_hits_{consumed}', level))
    effects.damages = [DEFINITION.damage('burst', level, 'final') for _ in range(hits)]
    state.mirrors = 0
    state.burst_mirrors = BURST_MIRRORS if cons >= 6 else BURST_MIRRORS - consumed
    record_rule('burst', True, f'施放{BURST_NAME}：消耗琢光镜', consumed=consumed, hits=hits,
                pending=state.burst_mirrors)
    if consumed:
        state_event(effects, 'mirror', 'clear')
    if cons >= 4 and consumed:
        own, _ = owner(request)
        for i, _member in enumerate(request.party):
            if i == own:
                continue
            effects.applied_effects.append(AppliedEffect(
                effect_id='alhaitham.c4_mastery', source_id=ID, target='member', target_index=i,
                duration=C4_DURATION, origin=origin('c4'),
                buff=_buff('c4', name=C4_NAME, elemental_mastery=C4_MASTERY * consumed)))
        record_rule('c4', True, '消耗琢光镜：其他角色元素精通提升', consumed=consumed)


def burst_mirrors(request, effects, cons):
    """爆发施放 2 秒后：产生施放时确定的琢光镜数量；四命按产生数获得草元素伤害加成。"""
    state = request.character_states[ID]
    count, state.burst_mirrors = state.burst_mirrors, 0
    gain_mirrors(request, effects, count, 'burst')
    if cons >= 4 and count:
        index, _ = owner(request)
        effects.applied_effects.append(AppliedEffect(
            effect_id='alhaitham.c4_dendro', source_id=ID, target='member', target_index=index,
            duration=C4_DURATION, origin=origin('c4'),
            buff=_buff('c4', name=C4_NAME, elemental_damage_bonus={Element.DENDRO: C4_DENDRO_BONUS * count})))
        record_rule('c4', True, '产生琢光镜：草元素伤害加成', generated=count)


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Alhaitham actions require Alhaitham as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key in ('skill', 'skill_hold'):
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('skill', level, 'final')]
        gain_mirrors(request, effects, SKILL_MIRRORS + (SKILL_EXTRA_MIRRORS if not state.mirrors else 0), key)
    elif key in PROJECTIONS:
        count = PROJECTIONS[key]
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage(key, level, 'final') for _ in range(count)]
        record_rule('projection', True, f'{PROJECTION_NAME}', mirrors=count)
    elif key == 'burst':
        cast_burst(request, effects, member, cons)
    elif key == 'burst_mirrors':
        burst_mirrors(request, effects, cons)
    else:
        raise ValueError(f'Unsupported Alhaitham action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

def expire_alhaitham(request, key):
    """推进指定状态并返回新请求：``mirror``（琢光镜消失一枚）或 ``c6``（六命暴击加成结束）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return 0
    if key == 'mirror':
        return lose_mirror(request)
    if key == 'c6':
        state.c6 = False
        record_rule('c6', True, '六命暴击加成结束')
        return 0
    raise ValueError(f'Unknown Alhaitham effect: {key}')
