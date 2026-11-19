"""奥黛塔：独舞倒影、破晓终奏、雪鹄之梦、华彩与星烁反应修正；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/odette.json、constellations/odette.json；本地描述未给出的
数值与时机（华彩每层 15%、舞步星烁强化 20 秒、帧数）参考 gcsim。单目标：倒影与敌人始终在范围内。
辉映状态在显式接口由调用方写入 ``OdetteState.radiance``，按帧战斗从元素系统同步。
"""
from enka.enums.gi import Element
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionContext, ReactionModifier
from gi_simulator.engine.action_log import register_buff_source
from .definition import (
    CHARACTER_ID, DEFINITION, A1_STACKS, C1_EXTRA_STACKS, C1_TRANSFER_RATE, RECAST_WINDOW, UPGRADE_DURATION,
    SPLENDOR_BONUS, A4_THRESHOLD, A4_PER_100, A4_MAX, STELLAR_BASE_PER_100, STELLAR_BASE_MAX, C2_ATTACK_PER_STACK,
    C2_SHRED, C4_PARTY_RATIO, C4_INTERVAL, C6_ELEVATION, C6_ODETTE_EXTRA, STELLAR_REACTIONS, SPLENDOR_NAME,
    DREAM_NAME,
)
from .models import OdetteState

ID = CHARACTER_ID
SOURCE = 'character:odette'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    'normal_attack_4': ('normal_attack_4',),
    'normal_attack_5': ('normal_attack_5',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
CODA_TICKS = 3
STELLAR = {Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL}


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'odette.{key}', operation=operation, duration=duration))


def stellar_kind(state):
    """辉映·星扩散时为星扩散，其余（辉映·星超导或无辉映）为星超导。"""
    return 'swirl' if state.radiance == 'stellar_swirl' else 'conduct'


def stellar_skill(key, level=None, level_mode='final'):
    reaction = Reaction.STELLAR_SWIRL if key.endswith('_swirl') else Reaction.STELLAR_CONDUCT
    return DEFINITION.damage(key, level, level_mode).model_copy(update={'reaction_damage': reaction})


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, OdetteState())
    if not isinstance(state, OdetteState):
        raise ValueError('Invalid Odette state')
    limit = A1_STACKS + (C1_EXTRA_STACKS if cons_of(member) >= 1 else 0)
    if max(state.splendor_self, state.splendor_others) > limit:
        raise ValueError(f'Marvelous Splendor stacks exceed {limit} for this constellation')


def reaction_capabilities(request):
    """星耀祝礼：队伍的超导/冰扩散转为星超导/星扩散。"""
    return [ReactionContext(enabled_variants={Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})]


# ---- 独舞倒影与华彩 --------------------------------------------------------------------

def max_splendor(cons):
    return A1_STACKS + (C1_EXTRA_STACKS if cons >= 1 else 0)


def summon_double(state, effects, member, level, duration, *, refresh):
    cons = cons_of(member)
    state.double_active = True
    state.skill_level = level
    if not refresh:
        state.next_move = 'plume'
        if member.character.ascension >= 1:
            state.splendor_self, state.splendor_others = max_splendor(cons), 0
            record_rule('a1_splendor', True, '召唤独舞倒影，获得华彩', stacks=state.splendor_self)
    record_rule('double', True, '召唤独舞倒影' if not refresh else '刷新独舞倒影', duration=duration)
    state_event(effects, 'double', 'refresh', duration)


def transfer_in_place(state, cons):
    """奥黛塔在后台的一次转移：向队友转移一层（一命两层）华彩；六命自己的层数不减少。返回是否继续。"""
    if not state.double_active or not state.splendor_self or state.splendor_others >= max_splendor(cons):
        return False
    rate = C1_TRANSFER_RATE if cons >= 1 else 1
    moved = min(rate, state.splendor_self)
    if cons < 6:
        state.splendor_self -= moved
    state.splendor_others = min(max_splendor(cons), state.splendor_others + moved)
    record_rule('a1_splendor', True, '奥黛塔在后台，向队友转移华彩', own=state.splendor_self, others=state.splendor_others)
    return True


def transfer_splendor(request, seconds: int):
    """显式接口：调用方确认奥黛塔在后台度过的整秒数，返回新请求。"""
    if type(seconds) is not int or seconds < 0:
        raise ValueError('seconds must be a nonnegative integer')
    request = request.model_copy(deep=True)
    _, member = owner(request)
    state = request.character_states[ID]
    for _ in range(seconds):
        if not transfer_in_place(state, cons_of(member)):
            break
    return request


# ---- 命中与反应修正 -----------------------------------------------------------------------

def a4_multiplier(request):
    index, member = owner(request)
    if member.character.ascension < 4:
        return 1
    excess = max(0, resolve_member_stats(request, index)['attack'] - A4_THRESHOLD)
    return 1 + min(A4_MAX, excess / 100 * A4_PER_100) / 100


def apply_a4(request, resolution, context, effects):
    """突破四：奥黛塔的直接星烁伤害额外造成原本至多 30% 的伤害（倍率乘区）。"""
    if (request.party[request.caster_index].character.id != ID or resolution.skill.reaction_damage not in STELLAR):
        return
    multiplier = a4_multiplier(request)
    if multiplier > 1:
        resolution.talent_multiplier *= multiplier
        record_rule('a4_glimmer', True, '攻击力超过一千提高直接星烁伤害', multiplier=multiplier)


def prepare_reaction_damage(request, damage, effects):
    """星烁反应：星耀祝礼基础伤害、华彩、雪鹄之梦、四命与六命擢升，按贡献者分别修正。"""
    if damage.reaction not in STELLAR:
        return
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None:
        return
    cons = cons_of(member)
    attack = resolve_member_stats(request, index)['attack']
    base_bonus = min(STELLAR_BASE_MAX, attack / 100 * STELLAR_BASE_PER_100)
    for contribution in damage.contributors:
        own = contribution.source_id == ID
        bonus, elevation = 0.0, 0.0
        stacks = (state.splendor_self if own else state.splendor_others) if state.double_active else 0
        if member.character.ascension >= 1:
            bonus += SPLENDOR_BONUS * stacks
        if state.dream_active and (own or cons >= 4):
            bonus += state.dream_bonus * (1 if own else C4_PARTY_RATIO)
        if cons >= 6 and stacks:
            elevation = C6_ELEVATION + (C6_ODETTE_EXTRA if own else 0)
        contribution.modifiers.append(ReactionModifier(
            name='奥黛塔·星烁修正', reactions=set(STELLAR), base_damage_bonus=base_bonus,
            damage_bonus=bonus, elevation=elevation))
        record_rule('stellar_base', True, '星烁反应修正', contributor=contribution.source_id,
                    base_damage_bonus=base_bonus, damage_bonus=bonus, elevation=elevation)


def on_reaction_damage(request, event, effects):
    """四命：队伍造成星烁反应伤害时协同攻击（3.5 秒一次）。"""
    if event.result.breakdown.reaction not in STELLAR:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or cons_of(member) < 4:
        return
    if not state.c4_ready:
        record_rule('c4_strike', False, '协同攻击限频中')
        return
    state.c4_ready = False
    state_event(effects, 'c4_icd', 'refresh', C4_INTERVAL)
    kind = stellar_kind(state)
    record_rule('c4_strike', True, '星烁反应伤害触发协同攻击', reaction=kind)
    effects.followups.append(FollowupAction(source_id=ID, reason='奥黛塔四命协同攻击', phase='after_hit',
                                            skill=stellar_skill(f'c4_{kind}')))


def collect_buffs(request, index):
    """二命：华彩攻击力；辉映时倒影附近敌人冰与雷/风抗性降低（以攻击方减抗表示）。只读。"""
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if state is None or member is None or not state.double_active or cons_of(member) < 2:
        return []
    result = []
    stacks = state.splendor_self if index == own_index else state.splendor_others
    if member.character.ascension >= 1 and stacks:
        result.append(register_buff_source(Buff(name=f'{SPLENDOR_NAME}·攻击力', attack_percent=C2_ATTACK_PER_STACK * stacks),
                                           SOURCE, f'{SOURCE}.c2', owner_id=ID))
    if state.radiance != 'none':
        other = Element.ELECTRO if state.radiance == 'stellar_conduct' else Element.ANEMO
        result.append(register_buff_source(Buff(name='独舞倒影·减抗',
                                                elemental_resistance_shred={Element.CRYO: C2_SHRED, other: C2_SHRED}),
                                           SOURCE, f'{SOURCE}.c2', owner_id=ID))
    return result


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('double', 'recast', 'upgrade', 'dream', 'c4_icd')


def expire_odette(request, key):
    """清除指定状态并返回新请求：double、recast、upgrade、dream，或 c4_icd（恢复四命就绪）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'double':
        state.double_active = state.upgraded = False
        state.splendor_self = state.splendor_others = 0
    elif key == 'recast':
        state.recast_ready = False
    elif key == 'upgrade':
        state.upgraded = False
    elif key == 'dream':
        state.dream_active, state.dream_bonus = False, 0
    elif key == 'c4_icd':
        state.c4_ready = True
    else:
        raise ValueError(f'Unknown Odette effect: {key}')
    record_rule('expire', True, f'奥黛塔状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def after_own_hit(request, resolution, context, effects, health_events):
    """爆发最终段命中后获得雪鹄之梦。"""
    skill = resolution.skill
    if (request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.key != 'burst_final'):
        return
    state = request.character_states[ID]
    level = skill.source.level
    state.dream_active = True
    state.dream_bonus = DEFINITION.named_parameter('dream_bonus', level) * 100
    duration = DEFINITION.named_parameter('dream_duration', level)
    record_rule('dream', True, f'获得{DREAM_NAME}', bonus=state.dream_bonus, duration=duration)
    state_event(effects, 'dream', 'refresh', duration)


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Odette actions require Odette as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(DEFINITION.damage('skill', level, 'final'))
        summon_double(state, effects, member, level, DEFINITION.named_parameter('double_duration', level), refresh=False)
        state.recast_ready = True
        state_event(effects, 'recast', 'refresh', RECAST_WINDOW)
    elif key == 'skill_recast':
        if not state.recast_ready or not state.double_active:
            raise ValueError('Coda at Dawn requires a recent skill or burst with the Dance Double on field')
        level = DEFINITION.action_level(request, 'combat2')
        kind = stellar_kind(state)
        effects.damages = [DEFINITION.damage('coda_tick', level, 'final') for _ in range(CODA_TICKS)]
        effects.damages.append(stellar_skill(f'coda_{kind}', level))
        if cons >= 1:
            effects.damages.append(stellar_skill(f'c1_{kind}'))
            record_rule('c1_extra', True, '共舞结束追加星烁伤害', reaction=kind)
        state.recast_ready = False
        state_event(effects, 'recast', 'clear')
        state.upgraded = True
        state.next_move = 'plume'
        record_rule('coda', True, '施放破晓终奏，倒影舞步获得星烁强化', reaction=kind)
        state_event(effects, 'upgrade', 'refresh', UPGRADE_DURATION)
    elif key == 'double_tick':
        if not state.double_active:
            raise ValueError('Dance Double move requires an active Solo Dance Double')
        move = state.next_move
        effects.damages.append(DEFINITION.damage(move, state.skill_level, 'final'))
        if state.upgraded and state.radiance != 'none':
            effects.damages.append(stellar_skill(f'{move}_{stellar_kind(state)}', state.skill_level))
            record_rule('double_stellar', True, '强化舞步附带星烁伤害', move=move)
        state.next_move = 'wing' if move == 'plume' else 'plume'
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [*(DEFINITION.damage('burst_slash', level, 'final') for _ in range(3)),
                           DEFINITION.damage('burst_final', level, 'final')]
        # 倒影舞步按元素战技等级计算；由爆发召唤时沿用最近一次战技的最终等级（默认 10）。
        summon_double(state, effects, member, state.skill_level,
                      DEFINITION.named_parameter('burst_double_duration', level), refresh=state.double_active)
        state.recast_ready = True
        state_event(effects, 'recast', 'refresh', RECAST_WINDOW)
    else:
        raise ValueError(f'Unsupported Odette action: {key}')
    return effects
