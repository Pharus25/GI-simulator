"""薇斯纳：巡风列装、风翎与剑气、翔风剑境界、整肃、灵剑星扩散与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/vesna.json、constellations/vesna.json；gcsim 未实现薇斯纳，
剑气上限、风翎恢复量与每段风翎数取自资料站（见 definition 中的常量注释）。灵剑在每段命中时按当时的辉映判断。
"""
from enka.enums.gi import Element
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionContext, ReactionModifier
from gi_simulator.skills import stellar
from .definition import (
    CHARACTER_ID, DEFINITION, MODE_DURATION, SKILL_ESSENCE, BURST_ESSENCE, MAX_LEVEL, MAX_LEVEL_CASTS, C1_MAX_LEVEL_CASTS,
    BLADE_3_HITS, A1_MAX_STACKS, A1_DURATION, A1_BLADE_PER_STACK, A4_ATTACK_PER_MEMBER, A4_MASTERY_PER_MEMBER,
    C1_STELLAR_BONUS, C2_ATTACK, C4_MULTIPLIER, C6_WINDOW, C6_ELEVATION, MAX_ESSENCE, PINIONS_PER_ESSENCE,
    WINDBORNE_COST, PINIONS, A1_NAME, A4_NAME, DISCIPLINE_NAME,
)
from .models import VesnaState

ID = CHARACTER_ID
SOURCE = 'character:vesna'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',), 'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3', 'normal_attack_3'), 'normal_attack_4': ('normal_attack_4',),
    'normal_attack_5': ('normal_attack_5',), 'normal_attack_6': ('normal_attack_6',),
    'charged_attack': ('charged_attack',), 'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',), 'high_plunge': ('high_plunge',),
}
# 灵剑：整肃提高伤害；辉映·星扩散时命中改为对应的星扩散版本。
BLADES = frozenset({'blade_2', 'blade_3', 'blade_3_final', 'burst_blade', 'transpose_blade'})
SWIRL = Reaction.STELLAR_SWIRL


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'vesna.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, VesnaState())
    if not isinstance(state, VesnaState):
        raise ValueError('Invalid Vesna state')


def reaction_capabilities(request):
    """星耀祝礼·散华序饰：只开启星扩散，薇斯纳只进入辉映·星扩散。"""
    return [ReactionContext(enabled_variants={SWIRL}, radiance={ID: {SWIRL}})]


# ---- 剑气、整肃与巡风列装 --------------------------------------------------------------------

def gain_essence(state, pinions):
    state.essence_progress = min(MAX_ESSENCE * PINIONS_PER_ESSENCE, state.essence_progress + pinions)


def add_discipline(state, member, effects, count=1):
    """突破一：获得整肃层，每层独立计时；满六层时替换最早的一层。"""
    if member.character.ascension < 1:
        return
    for _ in range(count):
        layers = state.discipline[-(A1_MAX_STACKS - 1):] if len(state.discipline) >= A1_MAX_STACKS else state.discipline
        layer = state.next_layer
        state.next_layer = layer + 1
        state.discipline = [*layers, layer]
        state_event(effects, f'discipline.{layer}', 'refresh', A1_DURATION)
    record_rule('a1', True, f'获得{DISCIPLINE_NAME}', stacks=len(state.discipline))


def enter_mode(state, member, effects):
    """操典·制胜有道：进入巡风列装，获得两层剑气；清除整肃（二命随后获得最大层数）。"""
    cons = cons_of(member)
    state.mode = True
    state.level = 1
    state.max_level_casts = 0
    state.free_max_level = cons >= 1
    gain_essence(state, SKILL_ESSENCE * PINIONS_PER_ESSENCE)
    if state.discipline:
        record_rule('a1', True, f'施放元素战技，清除{DISCIPLINE_NAME}', stacks=len(state.discipline))
    state.discipline = []
    state_event(effects, 'mode', 'activate', MODE_DURATION)
    record_rule('mode', True, '进入巡风列装，获得两层剑气', essence=state.essence)
    if cons >= 2 and member.character.ascension >= 1:
        add_discipline(state, member, effects, A1_MAX_STACKS)
        record_rule('c2', True, f'进入巡风列装，获得最大层数{DISCIPLINE_NAME}')


def exit_mode(state, effects=None):
    state.mode = False
    state.ending = False
    state.essence_progress = 0
    state.level = 1
    state.max_level_casts = 0
    state.free_max_level = False
    if effects is not None:
        state_event(effects, 'mode', 'clear')
    record_rule('mode', True, '退出巡风列装，清除剑气')


def max_level_limit(cons):
    return C1_MAX_LEVEL_CASTS if cons >= 1 else MAX_LEVEL_CASTS


def pinions(key, state, effects, level):
    """巡风列装中唤出风翎：每次风翎一段风元素伤害并恢复六分之一层剑气。"""
    count = PINIONS[key] if key in PINIONS else 1
    if not state.mode or not count:
        return
    effects.damages.extend(DEFINITION.damage('pinion', level, 'final') for _ in range(count))
    gain_essence(state, count)
    record_rule('pinion', True, '唤出风翎', component=key, pinions=count, essence=state.essence)


def cast_windborne(request, state, member, effects):
    cons = cons_of(member)
    level = DEFINITION.action_level(request, 'combat2')
    current = state.level
    free = current == MAX_LEVEL and state.free_max_level
    if not free and state.essence_progress < WINDBORNE_COST * PINIONS_PER_ESSENCE:
        raise ValueError('Windborne Sword requires one Sword Essence')
    if free:
        state.free_max_level = False
        record_rule('c1', True, '首次施放最高境界翔风剑不消耗剑气')
    else:
        state.essence_progress -= WINDBORNE_COST * PINIONS_PER_ESSENCE
    if current == 1:
        effects.damages = [DEFINITION.damage('windborne_1', level, 'final')]
    elif current == 2:
        effects.damages = [DEFINITION.damage('windborne_2', level, 'final'), DEFINITION.damage('blade_2', level, 'final')]
    else:
        effects.damages = [*(DEFINITION.damage('blade_3', level, 'final') for _ in range(BLADE_3_HITS)),
                           DEFINITION.damage('blade_3_final', level, 'final')]
        state.max_level_casts += 1
        state.ending = state.max_level_casts >= max_level_limit(cons)
        if cons >= 6:
            state.transpose_ready = True
            state_event(effects, 'transpose', 'refresh', C6_WINDOW)
            record_rule('c6', True, '施放最高境界翔风剑，可施放翔风剑·变移')
    state.level = min(MAX_LEVEL, current + 1)
    record_rule('windborne', True, '施放翔风剑', level=current, essence=state.essence,
                max_level_casts=state.max_level_casts)
    # 突破一：按施放时获得处理，本次灵剑即受益（描述未区分，资料站亦未说明）。
    add_discipline(state, member, effects)


# ---- 命中修正 ----------------------------------------------------------------------------

def apply_hit_modifiers(request, resolution, context, effects):
    skill = resolution.skill
    if request.party[request.caster_index].character.id != ID or skill.source is None or skill.source.character_id != ID:
        return
    key = skill.source.key
    if key not in BLADES:
        return
    state = request.character_states[ID]
    _, member = owner(request)
    if member.character.ascension >= 1 and state.discipline:
        bonus = 1 + A1_BLADE_PER_STACK / 100 * len(state.discipline)
        resolution.talent_multiplier *= bonus
        record_rule('a1', True, f'{DISCIPLINE_NAME}提高灵剑伤害', stacks=len(state.discipline), multiplier=bonus)
    if state.radiance != 'stellar_swirl':
        return
    level = skill.source.level if DEFINITION.components[key].fixed_multiplier is None else None
    resolution.skill = DEFINITION.damage(f'{key}_swirl', level, 'final').model_copy(update={'reaction_damage': SWIRL})
    record_rule('blade_swirl', True, '辉映·星扩散：灵剑转为星扩散伤害', component=key)


def prepare_reaction_damage(request, damage, effects):
    """星扩散：星耀祝礼基础伤害；一命巡风列装中、六命擢升只作用于薇斯纳自身的星扩散。"""
    if damage.reaction != SWIRL:
        return
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None:
        return
    cons = cons_of(member)
    base = stellar.base_bonus(resolve_member_stats(request, index)['attack'])
    for contribution in damage.contributors:
        own = contribution.source_id == ID
        bonus = C1_STELLAR_BONUS if own and cons >= 1 and state.mode else 0
        elevation = C6_ELEVATION if own and cons >= 6 else 0
        contribution.modifiers.append(ReactionModifier(name='薇斯纳·星扩散修正', reactions={SWIRL},
                                                       base_damage_bonus=base, damage_bonus=bonus, elevation=elevation))
        record_rule('stellar_enable', True, '星扩散反应修正', contributor=contribution.source_id,
                    base_damage_bonus=base, damage_bonus=bonus, elevation=elevation)


def collect_buffs(request, index):
    """突破四（辉映·星扩散）与二命（整肃满层）作用于薇斯纳自身。只读。"""
    own_index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or index != own_index or state is None:
        return []
    cons = cons_of(member)
    result = []
    if member.character.ascension >= 4 and state.radiance == 'stellar_swirl':
        scale = C4_MULTIPLIER if cons >= 4 else 1
        matched = sum(m.character.element in (Element.CRYO, Element.ANEMO) for m in request.party)
        others = len(request.party) - matched
        result.append(register_buff_source(Buff(name=A4_NAME, attack_percent=A4_ATTACK_PER_MEMBER * matched * scale,
                                                elemental_mastery=A4_MASTERY_PER_MEMBER * others * scale),
                                           SOURCE, f'{SOURCE}.a4', owner_id=ID))
    if cons >= 2 and member.character.ascension >= 1 and len(state.discipline) >= A1_MAX_STACKS:
        result.append(register_buff_source(Buff(name=f'{A1_NAME}·满层攻击力', attack_percent=C2_ATTACK),
                                           SOURCE, f'{SOURCE}.c2', owner_id=ID))
    return result


def finalize_action(request, effects):
    """施放第三次（一命第四次）最高境界翔风剑后，在该动作结束时退出巡风列装；动作被取消时由下一动作退出。"""
    state = request.character_states.get(ID)
    if state is None or request.party[request.caster_index].character.id != ID:
        return
    if state.mode and state.ending:
        exit_mode(state, effects)


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('mode', 'transpose')


def expires(name):
    return name in EXPIRY_KEYS or (name.startswith('discipline.') and name.removeprefix('discipline.').isdigit())


def expire_vesna(request, key):
    """清除指定状态并返回新请求：mode（巡风列装结束）、transpose（六命窗口结束）或 discipline.N（整肃层）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if not expires(key):
        raise ValueError(f'Unknown Vesna effect: {key}')
    if state is None:
        return
    if key == 'mode':
        if state.mode:
            exit_mode(state)
    elif key == 'transpose':
        state.transpose_ready = False
    else:
        layer = int(key.removeprefix('discipline.'))
        state.discipline = [i for i in state.discipline if i != layer]


def leave_field(request):
    """退场：清除整肃。"""
    state = request.character_states.get(ID)
    if state is not None and state.discipline:
        state.discipline = []
        record_rule('a1', True, f'退场，清除{DISCIPLINE_NAME}')


# ---- 动作入口 -------------------------------------------------------------------------------

def resolve_key(state, key):
    """六命窗口内点按普攻或战技为翔风剑·变移；巡风列装中再次施放战技为翔风剑。"""
    if state is None:
        return key
    if state.transpose_ready and (key == 'skill' or key.startswith('normal_attack_')):
        return 'transpose'
    if key == 'skill' and state.mode and not state.ending:
        return 'windborne'
    return key


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Vesna actions require Vesna as caster')
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    key = resolve_key(state, request.action.key)
    effects = ActionEffects()
    if state.mode and state.ending:
        exit_mode(state, effects)
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
        if state.mode:
            # 巡风列装：转为无法被附魔覆盖的风元素伤害。
            damages = [d.model_copy(update={'element': Element.ANEMO}) for d in damages]
        effects.damages = damages
        pinions(key, state, effects, DEFINITION.action_level(request, 'combat2'))
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('skill', level, 'final')]
        enter_mode(state, member, effects)
    elif key == 'windborne':
        if not state.mode:
            raise ValueError('Windborne Sword requires Wind Patrol mode')
        cast_windborne(request, state, member, effects)
    elif key == 'transpose':
        if cons_of(member) < 6 or not state.transpose_ready:
            raise ValueError('Windborne Sword: Transposition requires C6 after a max-level Windborne Sword')
        level = DEFINITION.action_level(request, 'combat2')
        state.transpose_ready = False
        state_event(effects, 'transpose', 'clear')
        effects.damages = [DEFINITION.damage('transpose', None, 'final'), DEFINITION.damage('transpose_blade', None, 'final')]
        record_rule('c6', True, '施放翔风剑·变移')
        pinions(key, state, effects, level)
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst_blade', level, 'final')]
        gain_essence(state, BURST_ESSENCE * PINIONS_PER_ESSENCE)
        record_rule('burst', True, '施放元素爆发，获得一层剑气', essence=state.essence)
        add_discipline(state, member, effects)
    else:
        raise ValueError(f'Unsupported Vesna action: {key}')
    return effects
