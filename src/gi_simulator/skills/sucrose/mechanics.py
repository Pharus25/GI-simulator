"""砂糖：风灵作成、大型风灵与元素转化、触媒置换术、小小的慧风与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/sucrose.json、constellations/sucrose.json；领域跳数、
吸收检查与产球参考 gcsim。元素转化在显式接口由调用方用 ``absorb_element`` 确认；按帧战斗按敌人当前附着检查。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .definition import (CHARACTER_ID, DEFINITION, BURST_NAME, ABSORB_ELEMENTS, SWIRL_REACTIONS, A1_MASTERY,
                         A1_DURATION, A4_MASTERY_RATIO, A4_DURATION, C6_BONUS, A1_NAME, A4_NAME, C6_NAME,
                         field_frames)
from gi_simulator.catalog.affiliations import is_hexerei, secret_rite
from .definition import (RITE_DAMAGE_TYPES, RITE_SKILL_BONUS, RITE_SKILL_DURATION, RITE_BURST_BONUS,
                         RITE_BURST_DURATION, RITE_C6_BONUS)
from .models import SucroseState

ID = CHARACTER_ID
SOURCE = 'character:sucrose'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4', 'charged_attack',
                 'plunge_collision', 'low_plunge', 'high_plunge')
A4_KEYS = ('skill', 'field_tick', 'field_absorb')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'sucrose.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, SucroseState())
    if not isinstance(state, SucroseState):
        raise ValueError('Invalid Sucrose state')


# ---- 元素转化 -------------------------------------------------------------------------

def absorb_in_place(state, element):
    """大型风灵存在期间只吸收一次；返回是否吸收。"""
    if element not in ABSORB_ELEMENTS:
        raise ValueError(f'Sucrose can only absorb {ABSORB_ELEMENTS}')
    if not state.field_active or state.field_absorb is not None:
        return False
    state.field_absorb = element
    record_rule('absorb', True, '大型风灵元素转化', element=element)
    return True


def absorb_element(request, element):
    """显式接口：调用方确认大型风灵接触了元素，返回新请求。"""
    request = request.model_copy(deep=True)
    state = request.character_states[ID]
    if not state.field_active:
        raise ValueError('No active Sucrose burst to absorb an element')
    absorb_in_place(state, element)
    return request


# ---- 天赋 ---------------------------------------------------------------------------------

def on_swirl(request, event, effects):
    """突破一：砂糖触发扩散或星扩散（星扩散视为冰），对应元素的其他队员元素精通 +50。"""
    if not isinstance(event, ReactionEvent) or event.source_id != ID or event.reaction.value not in SWIRL_REACTIONS:
        return
    index, member = owner(request)
    if member is None or member.character.ascension < 1:
        return
    elements = {e for e in event.elements if e.name.lower() in ABSORB_ELEMENTS}
    targets = [i for i, m in enumerate(request.party) if i != index and m.character.element in elements]
    for target in targets:
        effects.applied_effects.append(AppliedEffect(
            effect_id='sucrose.a1', source_id=ID, target='member', target_index=target, duration=A1_DURATION,
            buff=buff('a1', name=A1_NAME, elemental_mastery=A1_MASTERY), origin=origin('a1')))
    record_rule('a1', bool(targets), '扩散反应，对应元素队员元素精通提高',
                elements=sorted(e.name.lower() for e in elements), targets=targets)


def after_own_hit(request, resolution, context, effects, health_events):
    """突破四：战技或大型风灵命中时，按当时砂糖元素精通的 20% 为其他队员提高元素精通。"""
    skill = resolution.skill
    if (request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.character_id != ID or skill.source.key not in A4_KEYS or not context.hit):
        return
    index, member = owner(request)
    if member.character.ascension < 4:
        return
    amount = A4_MASTERY_RATIO * resolve_member_stats(request, index)['elemental_mastery']
    for target in range(len(request.party)):
        if target != index:
            effects.applied_effects.append(AppliedEffect(
                effect_id='sucrose.a4', source_id=ID, target='member', target_index=target, duration=A4_DURATION,
                buff=buff('a4', name=A4_NAME, elemental_mastery=amount), origin=origin('a4')))
    record_rule('a4', True, '命中敌人，为其他队员提供元素精通', mastery=amount)


def collect_buffs(request, index):
    """六命：大型风灵发生元素转化后，持续期间全队对应元素伤害加成。只读。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or cons_of(member) < 6 or not state.field_active or state.field_absorb is None:
        return []
    element = Element[state.field_absorb.upper()]
    bonus = C6_BONUS + (RITE_C6_BONUS if secret_rite(request.party) and is_hexerei(request.party[index].character) else 0)
    return [buff('c6', name=f'{C6_NAME}·{state.field_absorb}', elemental_damage_bonus={element: bonus})]


def rite_effects(request, effects, key):
    """魔导·秘仪（gcsim）：施放战技为全队、施放爆发为魔女会成员提高普攻、重击、下落、战技与爆发伤害。"""
    if not secret_rite(request.party):
        return
    skill = key == 'skill'
    bonus, duration = (RITE_SKILL_BONUS, RITE_SKILL_DURATION) if skill else (RITE_BURST_BONUS, RITE_BURST_DURATION)
    targets = [i for i, m in enumerate(request.party) if skill or is_hexerei(m.character)]
    for target in targets:
        # 施放时立即生效，本次战技/爆发的伤害也享受（gcsim 同）。
        effect = AppliedEffect(
            effect_id=f'sucrose.rite_{key}', source_id=ID, target='member', target_index=target, duration=duration,
            buff=buff('rite', name=f'魔导·秘仪·{"元素战技" if skill else "元素爆发"}', damage_bonus=bonus,
                      damage_types=list(RITE_DAMAGE_TYPES)), origin=origin('rite'))
        effects.immediate_effects.append(effect)
        effects.applied_effects.append(effect)
    record_rule('rite', True, '魔导·秘仪：提高伤害', cast=key, targets=targets, bonus=bonus)


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('field',)


def expire_sucrose(request, key):
    """清除指定状态并返回新请求：field（大型风灵结束）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Sucrose effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    state.field_active, state.field_absorb = False, None
    record_rule('expire', True, '大型风灵结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def with_element(skill, element):
    return skill.model_copy(update={'element': Element[element.upper()]})


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Sucrose actions require Sucrose as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        effects.damages = [DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final')]
    elif key == 'skill':
        effects.damages = [DEFINITION.damage('skill', DEFINITION.action_level(request, 'combat2'), 'final')]
        rite_effects(request, effects, 'skill')
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.field_active, state.field_level, state.field_absorb = True, level, None
        rite_effects(request, effects, 'burst')
        duration = field_frames(cons_of(member)) / 60
        record_rule('field', True, '生成大型风灵', duration=duration)
        state_event(effects, 'field', 'refresh', duration)
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='sucrose.field', source_id=ID, name=BURST_NAME, target='enemy', duration=duration,
            action=DEFINITION.action('field_tick', request.action.level, request.action.level_mode),
            # 首跳与间隔见 battle_timings.json periods；持续伤害与附加元素伤害在施放时锁定面板（gcsim 同）。
            interval=None, snapshot=True))
    elif key == 'field_tick':
        if not state.field_active:
            raise ValueError('Sucrose field tick requires an active Forbidden Creation')
        effects.damages = [DEFINITION.damage('field_tick', state.field_level, 'final')]
        if state.field_absorb is not None:
            effects.damages.append(with_element(DEFINITION.damage('field_absorb', state.field_level, 'final'),
                                                state.field_absorb))
    else:
        raise ValueError(f'Unsupported Sucrose action: {key}')
    return effects
