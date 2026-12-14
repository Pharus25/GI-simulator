"""叶洛亚：衔莺破晓、鉴照无影的魇夜的莺歌与夜莺之歌、执灯之誓与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/illuga.json、constellations/illuga.json；突破四的人数计法、
夜莺之歌的触发范围（只有直接月结晶，不含月结晶反应伤害）与本地描述未给出的时机参考 gcsim。
单目标：夜莺之歌每次命中消耗 1 层。岩元素创造物：月结晶反应形成的月笼按 gcsim 计为 3 个岩元素创造物（一次生成
3 个、同时消失；``ActionRequest.moondrift``，按帧战斗由反应系统维护）；其他岩造物（如钟离的岩脊）不模拟，由调用方
通过 ``IllugaState.constructs`` 提供。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from gi_simulator.skills import lunar
from .definition import (
    CHARACTER_ID, DEFINITION, A1_DURATION, A1_CRIT_RATE, A1_CRIT_DAMAGE, A1_MASTERY, A4_GEO_RATIOS,
    A4_LUNAR_RATIOS, C2_STACKS, C2_DEFENSE_RATIO, C4_DEFENSE, C6_CRIT_RATE, C6_CRIT_DAMAGE, C6_MASTERY,
    MAX_CONSTRUCT_STACKS, A1_NAME, C2_NAME, C4_NAME, OATH_NAME, SONG_NAME, STACK_NAME,
)
from .models import IllugaState

ID = CHARACTER_ID
SOURCE = 'character:illuga'
LCR = Reaction.LUNAR_CRYSTALLIZE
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
SKILL_KEYS = ('skill_press', 'skill_hold')
SKILL_NAME_OF = {'skill': '衔莺破晓·点按', 'skill_hold': '衔莺破晓·长按'}
# 夜莺之歌只对这些伤害类型的岩元素伤害（gcsim 的普攻、重击、下落攻击、战技、爆发标签）与直接月结晶生效。
SONG_DAMAGE_TYPES = frozenset({'normal', 'charged', 'plunge', 'skill', 'burst'})
# gcsim 每次月结晶在附近月笼不足 3 个时补足 3 个（同时生成、同时到期），因此月笼存在即为 3 个岩元素创造物。
MOONDRIFT_CONSTRUCTS = 3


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


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'illuga.{key}', operation=operation, duration=duration))


def gleam(request):
    """队伍月兆为「月兆·满辉」。"""
    return lunar.moonsign_level(request) >= 2


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, IllugaState())
    if state.song and state.stacks == 0:
        raise ValueError(f"Illuga's {SONG_NAME} needs at least one {STACK_NAME} stack")
    if state.c2_counter and cons_of(member) < 2:
        raise ValueError("Illuga's consumed-stack counter requires constellation 2")
    if state.oath and member.character.ascension < 1:
        raise ValueError(f"Illuga's {OATH_NAME} requires ascension 1")


def reaction_capabilities(request):
    """月兆祝赐·凌冬不凋：叶洛亚计为月兆角色（不开启月反应）。"""
    return lunar.capabilities(ID)


# ---- 魇夜的莺歌 ----------------------------------------------------------------------------

def a4_count(request, member):
    """突破四：队伍中水元素或岩元素角色数（含叶洛亚），至多 3；未突破四为 0。"""
    if member.character.ascension < 4:
        return 0
    return min(3, sum(m.character.element in (Element.GEO, Element.HYDRO) for m in request.party))


def song_ratio(request, member, state, lunar_hit):
    """夜莺之歌按叶洛亚元素精通的比例（小数）：爆发参数加突破四的人数加成。"""
    name = 'song_lunar_mastery' if lunar_hit else 'song_geo_mastery'
    ratio = DEFINITION.named_parameter(name, state.burst_level)
    count = a4_count(request, member)
    if count:
        ratio += (A4_LUNAR_RATIOS if lunar_hit else A4_GEO_RATIOS)[count - 1] / 100
    return ratio


def add_construct_stacks(state, constructs, reason):
    """岩元素创造物：每个 5 层，每次爆发至多额外 15 层；返回实际增加的层数。"""
    if not state.song or constructs <= 0:
        return 0
    per = DEFINITION.named_parameter('song_construct_stacks', state.burst_level)
    gained = min(state.construct_budget, constructs * per)
    # gcsim 按 5 层一份扣除额度，额度不足一份时不再获得。
    gained -= gained % per
    state.stacks += gained
    state.construct_budget -= gained
    record_rule('burst', gained > 0, f'岩元素创造物使叶洛亚获得{STACK_NAME}', reason=reason, gained=gained,
                stacks=state.stacks)
    return gained


def start_song(request, effects, state):
    """鉴照无影：获得魇夜的莺歌与 21 层夜莺之歌，场上的岩元素创造物额外提供层数，重置二命计数。"""
    level = DEFINITION.action_level(request, 'combat3')
    duration = DEFINITION.named_parameter('song_duration', level)
    state.song, state.burst_level, state.c2_counter = True, level, 0
    state.stacks = int(DEFINITION.named_parameter('song_stacks', level))
    state.construct_budget = MAX_CONSTRUCT_STACKS
    record_rule('burst', True, f'获得{SONG_NAME}', stacks=state.stacks, duration=duration)
    constructs = state.constructs + request.geo_constructs + (MOONDRIFT_CONSTRUCTS if getattr(request, 'moondrift', False) else 0)
    add_construct_stacks(state, constructs, '施放时场上的岩元素创造物')
    state_event(effects, 'song', 'refresh', duration)


def end_song(state, effects, reason):
    state.song, state.stacks, state.construct_budget = False, 0, 0
    record_rule('expire', True, f'{SONG_NAME}结束', reason=reason)
    if effects is not None:
        state_event(effects, 'song', 'clear')


def apply_song(request, resolution, context, effects):
    """当前场上角色的岩元素普攻 / 重击 / 下落攻击 / 战技 / 爆发或直接月结晶命中：消耗 1 层夜莺之歌并提升伤害。"""
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None or not state.song or not state.stacks:
        return
    skill = resolution.skill
    if request.caster_index != request.active_index or skill.element != Element.GEO:
        return
    if skill.reaction_damage == LCR and skill.damage_type is None:
        lunar_hit = True
    elif skill.reaction_damage is None and skill.damage_type in SONG_DAMAGE_TYPES:
        lunar_hit = False
    else:
        return
    mastery = resolve_member_stats(request, index)['elemental_mastery']
    addition = song_ratio(request, member, state, lunar_hit) * mastery
    holder = request.party[request.caster_index].character.id
    if lunar_hit:
        resolution.buffs.append(_buff('song', name=f'{STACK_NAME}·月结晶', reaction_modifiers=[
            ReactionModifier(name=STACK_NAME, reactions={LCR}, additive_base_damage=addition)]))
    else:
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(BuffUsage(
            name=f'{STACK_NAME}·附加伤害', origin=origin('song'), recipient_id=holder,
            values={'additive_base_damage': addition}, category='modifier'))
    state.stacks -= 1
    record_rule('song', True, f'消耗{STACK_NAME}，按叶洛亚元素精通提升伤害', holder=holder, lunar=lunar_hit,
                addition=addition, stacks=state.stacks)
    if cons_of(member) >= 2:
        counter = state.c2_counter + 1
        state.c2_counter = counter % C2_STACKS
        if counter >= C2_STACKS:
            record_rule('c2', True, f'消耗 {C2_STACKS} 层{STACK_NAME}，阿咚追加岩元素伤害')
            effects.followups.append(FollowupAction(source_id=ID, reason=C2_NAME, phase='after_hit',
                                                    skill=DEFINITION.damage('c2_hit', level_mode='final')))
    if not state.stacks:
        end_song(state, effects, f'{STACK_NAME}耗尽')


def reaction_state(request, event, effects):
    """魇夜的莺歌期间月结晶形成新的月笼（3 个岩元素创造物）：额外获得夜莺之歌。"""
    if event.kind != 'moondrift_created':
        return
    state = request.character_states.get(ID)
    if state is not None:
        add_construct_stacks(state, MOONDRIFT_CONSTRUCTS, '月结晶形成月笼')


# ---- 执灯之誓 ------------------------------------------------------------------------------

def oath_values(member):
    """执灯之誓的暴击率、暴击伤害与满辉元素精通（六命强化）。"""
    if cons_of(member) >= 6:
        return C6_CRIT_RATE, C6_CRIT_DAMAGE, C6_MASTERY
    return A1_CRIT_RATE, A1_CRIT_DAMAGE, A1_MASTERY


def grant_oath(effects, state, member, reason):
    if member.character.ascension < 1:
        return
    state.oath = True
    record_rule('a1', True, f'队伍其他角色获得{OATH_NAME}', reason=reason, duration=A1_DURATION)
    state_event(effects, 'oath', 'refresh', A1_DURATION)


def apply_oath(request, resolution, context, effects):
    """执灯之誓：其他角色造成的岩元素伤害（含直接月结晶）暴击率与暴击伤害提升。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or not state.oath:
        return
    caster = request.party[request.caster_index].character.id
    if caster == ID or resolution.skill.element != Element.GEO:
        return
    rate, damage, _ = oath_values(member)
    resolution.buffs.append(_buff('a1', name=f'{A1_NAME}·{OATH_NAME}', crit_rate=rate, crit_damage=damage))
    record_rule('a1', True, f'{OATH_NAME}：岩元素伤害暴击提升', holder=caster, crit_rate=rate, crit_damage=damage)


# ---- 命中 --------------------------------------------------------------------------------

def _own_key(request, skill):
    if request.party[request.caster_index].character.id != ID or skill.source is None:
        return None
    return skill.source.key if skill.source.character_id == ID else None


def apply_defense_part(request, resolution):
    """衔莺破晓、鉴照无影与二命阿咚的防御力部分：作为附加基础伤害加入。"""
    skill = resolution.skill
    key = _own_key(request, skill)
    if key not in (*SKILL_KEYS, 'burst', 'c2_hit'):
        return
    index, member = owner(request)
    if key == 'c2_hit':
        ratio = C2_DEFENSE_RATIO / 100
    else:
        level = DEFINITION.effective_level(skill, member.character, member.constellation)
        ratio = DEFINITION.named_parameter(f'{key}_defense', level)
    addition = ratio * resolve_member_stats(request, index)['defense']
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(
        name=f'{skill.name}·防御力', origin=origin('skill' if key in SKILL_KEYS else 'burst'),
        recipient_id=ID, values={'additive_base_damage': addition}, category='modifier'))


def apply_hit_modifiers(request, resolution, context, effects):
    if not context.hit:
        return
    apply_defense_part(request, resolution)
    apply_oath(request, resolution, context, effects)
    apply_song(request, resolution, context, effects)


# ---- 月结晶修正与常驻属性 -----------------------------------------------------------------

def prepare_reaction_damage(request, damage, effects):
    """执灯之誓：其他角色贡献的月结晶反应伤害暴击提升（直接月结晶已在命中前处理）。"""
    if damage.reaction != LCR or damage.origin == 'direct':
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or not state.oath:
        return
    rate, crit_damage, _ = oath_values(member)
    for contribution in damage.contributors:
        if contribution.source_id == ID:
            continue
        contribution.modifiers.append(ReactionModifier(name=f'{A1_NAME}·{OATH_NAME}', reactions={LCR},
                                                       crit_rate=rate, crit_damage=crit_damage))
        record_rule('a1', True, f'{OATH_NAME}：月结晶反应暴击提升', contributor=contribution.source_id,
                    crit_rate=rate, crit_damage=crit_damage)


def collect_buffs(request, index):
    """执灯之誓满辉元素精通（其他角色）与四命当前场上角色防御力。只读。"""
    own_index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return []
    result = []
    if state.oath and index != own_index and gleam(request):
        result.append(_buff('a1', name=f'{OATH_NAME}·月兆·满辉', elemental_mastery=oath_values(member)[2]))
    if state.song and cons_of(member) >= 4 and index == request.active_index:
        result.append(_buff('c4', name=C4_NAME, flat_defense=C4_DEFENSE))
    return result


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('song', 'oath')


def expire_illuga(request, key):
    """结束指定状态并返回新请求：song 或 oath。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'song':
        if state.song:
            end_song(state, None, '持续时间结束')
        return
    if key == 'oath':
        state.oath = False
        record_rule('expire', True, f'{OATH_NAME}结束')
        return
    raise ValueError(f'Unknown Illuga effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key in ('skill', 'skill_hold'):
        level = DEFINITION.action_level(request, 'combat2')
        grant_oath(effects, state, member, SKILL_NAME_OF[key])
        effects.damages = [DEFINITION.damage('skill_press' if key == 'skill' else 'skill_hold', level, 'final')]
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        grant_oath(effects, state, member, '鉴照无影')
        start_song(request, effects, state)
        effects.damages = [DEFINITION.damage('burst', level, 'final')]
    else:
        raise ValueError(f'Unsupported Illuga action: {key}')
    return effects

