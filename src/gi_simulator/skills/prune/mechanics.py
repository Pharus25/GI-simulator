"""布伦妮：叮铃铃·猎魔之音与咚锵锵·裁魔之惩、铃鸣·狩魔之刻的寻猎模式、突破天赋、魔导·秘仪与命座规则；不推进时钟、
不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/prune.json、constellations/prune.json；扩散的判定范围（星扩散按冰元素）、
振铃鼓舞的攻击力计法、二命的叠加方式、六命的作用对象与魔导·秘仪参考 gcsim。显式接口中被扩散的元素由
``PruneInputs.element`` 声明；按帧战斗由适配器（battle.py）从反应事件判定，并安排饵铃、突破一誓锤与四命弹跳。
"""
from gi_simulator.catalog.affiliations import is_hexerei, secret_rite
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .definition import (
    CHARACTER_ID, DEFINITION, A4_ATTACK_FLOOR, A4_PER_ATTACK, A4_MAX, A4_DURATION, C2_BASE, C2_STEP, C2_MAX,
    C6_DURATION, C6_ATTACK, C6_BUFF_DURATION, C6_WINDOW_FRAMES, RECAST_WINDOW, RITE_SELF_ATTACK, RITE_SWIRL_ATTACK,
    RITE_DURATION, A4_NAME, C2_NAME, C6_NAME, HUNT_NAME, RALLY_NAME, RECAST_NAME, RITE_NAME, WITCH_HUNT_NAME,
)
from .models import PruneInputs, PruneState

ID = CHARACTER_ID
SOURCE = 'character:prune'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack', 'plunge_collision',
                 'low_plunge', 'high_plunge')
# 元素转化后的狩灾誓锤（触发振铃同心、一命与二命）：动作键 -> 分量前缀。
CONVERTED = ('skill_recast', 'hammer', 'ricochet_skill', 'ricochet_burst')
# 四命弹跳：原攻击 -> 弹跳动作（弹跳本身不再弹跳）。
RICOCHETS = {'skill_recast': 'ricochet_skill', 'hammer': 'ricochet_burst'}
RALLY_DAMAGE_TYPES = ['normal', 'charged', 'plunge', 'skill', 'burst']
EXPIRY_KEYS = ('recast', 'hunt', 'rally', 'c6')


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'prune.{key}', operation=operation, duration=duration))


def initialize_state(request):
    own_index, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, PruneState())
    if state.c6_holder is not None and (state.c6_holder >= len(request.party) or state.c6_holder == own_index):
        raise ValueError(f"Prune's {C6_NAME} bonus must belong to another party member")


def inputs_of(request):
    return request.character_inputs.get(ID) or PruneInputs()


def converted_action(skill):
    """命中的分量属于元素转化后的狩灾誓锤时返回动作键（skill_recast / hammer / ricochet_*），否则返回 None。"""
    source = skill.source
    if source is None or source.character_id != ID:
        return None
    return next((key for key in CONVERTED if source.key.startswith(key + '_')), None)


def convert_element(event):
    """扩散 / 星扩散事件中被扩散的元素（星扩散按冰元素，gcsim）；其他反应返回 None。"""
    if event.reaction == Reaction.STELLAR_SWIRL:
        return 'cryo'
    if event.reaction != Reaction.SWIRL:
        return None
    return next((e.name.lower() for e in event.elements if e.name.lower() != 'anemo'), None)


# ---- 叮铃铃·猎魔之音 -----------------------------------------------------------------------

def open_recast(state, effects, element, reason):
    state.recast = element
    record_rule('skill', True, f'战技触发扩散，可重新施放{RECAST_NAME}', element=element, reason=reason,
                duration=RECAST_WINDOW)
    state_event(effects, 'recast', 'refresh', RECAST_WINDOW)


# ---- 铃鸣·狩魔之刻 ------------------------------------------------------------------------

def burst_duration(member, level):
    return DEFINITION.named_parameter('burst_duration', level) + (C6_DURATION if cons_of(member) >= 6 else 0)


def start_hunt(state, member, effects, level):
    """诱巫饵铃进入寻猎模式；二命「寻猎魔女」从 10% 重新开始。"""
    duration = burst_duration(member, level)
    state.hunt = True
    record_rule('burst', True, f'诱巫饵铃进入{HUNT_NAME}模式', duration=duration)
    if cons_of(member) >= 2:
        state.c2_attack = C2_BASE
        record_rule('c2', True, f'获得{WITCH_HUNT_NAME}', attack=C2_BASE)
    state_event(effects, 'hunt', 'refresh', duration)


# ---- 命中：振铃同心与二命 -------------------------------------------------------------------

def rally_bonus(request, own_index):
    """振铃鼓舞：命中时布伦妮攻击力超过 2000 的部分每点 0.025%，至多 50%（实时攻击力，不取锁定面板）。"""
    from gi_simulator.engine.member_stats import resolve_member_stats
    live = request if request.stat_snapshot is None else request.model_copy(update={'stat_snapshot': None})
    attack = resolve_member_stats(live, own_index)['attack']
    return min(max(attack - A4_ATTACK_FLOOR, 0) * A4_PER_ATTACK, A4_MAX)


def after_hit(request, resolution, context, effects, health_events):
    """元素转化后的狩灾誓锤命中：突破四振铃鼓舞（先按当前攻击力计算），随后二命叠加；诱巫饵铃命中也叠加二命。"""
    if not context.hit or request.party[request.caster_index].character.id != ID:
        return
    skill = resolution.skill
    action = converted_action(skill)
    is_bell = skill.source is not None and skill.source.character_id == ID and skill.source.key == 'bell'
    if action is None and not is_bell:
        return
    own_index, member = owner(request)
    state = request.character_states[ID]
    if action is not None and member.character.ascension >= 4:
        bonus = rally_bonus(request, own_index)
        state.rally, state.rally_bonus = True, bonus
        record_rule('a4', True, f'狩灾誓锤命中，其他角色获得{RALLY_NAME}', bonus=bonus, duration=A4_DURATION)
        state_event(effects, 'rally', 'refresh', A4_DURATION)
    if cons_of(member) >= 2 and state.hunt:
        previous = state.c2_attack
        state.c2_attack = min(state.c2_attack + C2_STEP, C2_MAX)
        record_rule('c2', state.c2_attack > previous, f'{WITCH_HUNT_NAME}攻击力提升', attack=state.c2_attack)


# ---- 反应：魔导·秘仪与六命 ------------------------------------------------------------------

def _effect(effect_id, index, duration, buff):
    return AppliedEffect(effect_id=effect_id, source_id=ID, target='member', target_index=index, duration=duration,
                         buff=buff)


def on_event(request, event, effects):
    """处于振铃鼓舞的其他角色触发元素反应：魔导·秘仪（魔女会角色）与六命。"""
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id == ID:
        return
    own_index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or not state.rally:
        return
    trigger = next(i for i, m in enumerate(request.party) if m.character.id == event.source_id)
    triggerer = request.party[trigger]
    if secret_rite(request.party) and is_hexerei(member.character) and is_hexerei(triggerer.character):
        record_rule('rite', True, f'{RITE_NAME}：魔女会角色触发反应，布伦妮攻击力提升', reaction=event.reaction.value,
                    attack=RITE_SELF_ATTACK)
        effects.applied_effects.append(_effect('prune.rite_self', own_index, RITE_DURATION, _buff(
            'rite', name=f'{RITE_NAME}·布伦妮', attack_percent=RITE_SELF_ATTACK)))
        if event.reaction == Reaction.SWIRL:
            record_rule('rite', True, f'{RITE_NAME}：触发扩散的角色攻击力提升', target=event.source_id,
                        attack=RITE_SWIRL_ATTACK)
            effects.applied_effects.append(_effect('prune.rite_swirl', trigger, RITE_DURATION, _buff(
                'rite', name=f'{RITE_NAME}·扩散', attack_percent=RITE_SWIRL_ATTACK)))
    if cons_of(member) >= 6:
        duration = C6_WINDOW_FRAMES / 60
        state.c6_window = True
        state.c6_holder = request.active_index if request.active_index != own_index else None
        record_rule('c6', True, f'处于{RALLY_NAME}的角色触发反应，攻击力提升', reaction=event.reaction.value,
                    attack=C6_ATTACK, holder=state.c6_holder)
        effects.applied_effects.append(_effect('prune.c6_self', own_index, duration, _buff(
            'c6', name=f'{C6_NAME}·布伦妮', flat_attack=C6_ATTACK)))
        state_event(effects, 'c6', 'refresh', duration)


# ---- 常驻属性 ------------------------------------------------------------------------------

def collect_buffs(request, index):
    """二命寻猎魔女（布伦妮）、振铃鼓舞（其他角色的指定伤害）与六命的场上角色攻击力。只读。"""
    own_index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return []
    result = []
    if index == own_index and state.hunt and state.c2_attack and cons_of(member) >= 2:
        result.append(_buff('c2', name=f'{C2_NAME}·{WITCH_HUNT_NAME}', attack_percent=state.c2_attack))
    if index != own_index and state.rally and state.rally_bonus:
        result.append(_buff('a4', name=f'{A4_NAME}·{RALLY_NAME}', damage_bonus=state.rally_bonus,
                            damage_types=RALLY_DAMAGE_TYPES))
    if index != own_index and index == state.c6_holder:
        result.append(_buff('c6', name=f'{C6_NAME}·{RALLY_NAME}', flat_attack=C6_ATTACK))
    return result


# ---- 到期 ---------------------------------------------------------------------------------

def expire_prune(request, key):
    """结束指定状态并返回新请求：recast、hunt、rally 或 c6。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key, *, keep_holder=False):
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Prune effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'recast':
        state.recast = None
    elif key == 'hunt':
        state.hunt = False
    elif key == 'rally':
        state.rally = False
    else:
        state.c6_window = False
        if not keep_holder:
            state.c6_holder = None
    record_rule('expire', True, '状态结束', effect=key)


# ---- 动作入口 -------------------------------------------------------------------------------

def _element(request, key):
    element = inputs_of(request).element
    if element is None:
        raise ValueError(f'Prune {key} needs the converted element (PruneInputs.element)')
    return element


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    _, member = owner(request)
    state = request.character_states[ID]
    inputs = inputs_of(request)
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        effects.damages = [DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final')]
    elif key == 'skill':
        effects.damages = [DEFINITION.damage('skill_press', DEFINITION.action_level(request, 'combat2'), 'final')]
        state.recast = None
        if inputs.element is not None:
            open_recast(state, effects, inputs.element, '显式声明')
    elif key == 'skill_recast':
        if state.recast is None:
            raise ValueError(f'{RECAST_NAME} needs the skill to have swirled an element (PruneState.recast)')
        element = state.recast
        effects.damages = [DEFINITION.damage(f'skill_recast_{element}', DEFINITION.action_level(request, 'combat2'),
                                             'final')]
        state.recast = None
        record_rule('recast', True, f'施放{RECAST_NAME}', element=element)
        state_event(effects, 'recast', 'clear')
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst', level, 'final')]
        if not inputs.defer:
            start_hunt(state, member, effects, level)
    elif key == 'bell':
        effects.damages = [DEFINITION.damage('bell', DEFINITION.action_level(request, 'combat3'), 'final')]
    elif key in ('hammer', 'ricochet_skill', 'ricochet_burst'):
        effects.damages = [DEFINITION.damage(f'{key}_{_element(request, key)}', 10, 'final')]
    else:
        raise ValueError(f'Unsupported Prune action: {key}')
    return effects
