"""白术：游丝徵灵、无郤气护盾与灵气脉、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/baizhu.json、constellations/baizhu.json；护盾刷新节奏与延迟参考 gcsim。
护盾按刷新节奏存在至最后一次刷新后到期；按帧战斗中被击破时立即治疗并释放灵气脉，下一次刷新只生成护盾（battle.py）；最后一次「结束」的治疗与灵气脉并入第六次刷新
（gcsim 晚 6 帧）。未实现：六命游丝徵灵命中产生护盾。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (ActionEffects, ActionRequest, AppliedEffect, FollowupAction, HealingEffect,
                                         PeriodicEffect)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction, ScalingStat
from gi_simulator.models.events import ShieldEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (
    CHARACTER_ID, DEFINITION, SPRITE_HITS, A1_HEALING_BONUS, A1_DENDRO_BONUS, A4_HP_CAP, A4_BLOOM_PER_1000,
    A4_CATALYZE_PER_1000, A4_LUNAR_PER_1000, A4_DURATION, C2_HEAL_RATIO, C2_INTERVAL, C4_MASTERY, C4_DURATION,
    C6_FLAT_HP, SPRITE_NAME, SHIELD_NAME, WOOD_NAME, A1_NAME, C2_NAME, C4_NAME, C6_NAME,
)
from .models import BaizhuState

ID = CHARACTER_ID
SOURCE = 'character:baizhu'
BASIC = {'normal_attack_1': ('normal_attack_1',), 'normal_attack_2': ('normal_attack_2',),
         'normal_attack_3': ('normal_attack_3',) * 2, 'normal_attack_4': ('normal_attack_4',),
         'charged_attack': ('charged_attack',), 'plunge_collision': ('plunge_collision',),
         'low_plunge': ('low_plunge',), 'high_plunge': ('high_plunge',)}
REFRESHES = 6  # 5 次刷新 + 最后一面护盾结束


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'baizhu.{key}', operation=operation, duration=duration))


def max_hp(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['hp']


def health_ratio(request, identity):
    health = request.health_states.get(identity)
    return 1.0 if health is None else health.current / health.maximum


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, BaizhuState())


def healing(name, hp_ratio, flat, scale=1.0):
    return Healing(name=name, scaling_stat=ScalingStat.HP, multiplier=hp_ratio * 100 * scale, flat=flat * scale)


# ---- 无郤气护盾 --------------------------------------------------------------------------------

def shield_event(request, effects, state):
    absorption = DEFINITION.named_parameter('shield_hp', state.burst_level) * max_hp(request) + \
        DEFINITION.named_parameter('shield_flat', state.burst_level)
    effects.emitted_events.append(ShieldEvent(
        source_id=ID, element='dendro', target_id=request.party[request.active_index].character.id, absorption=absorption,
        duration=DEFINITION.named_parameter('shield_duration', state.burst_level) + 7 / 60))


def wood_effect(request, member):
    """突破四：木运之岁，按白术生命值上限（至多 50000）提升该角色的反应伤害。"""
    per = min(A4_HP_CAP, max_hp(request)) / 1000
    modifiers = [
        ReactionModifier(name=WOOD_NAME, reactions={Reaction.BLOOM, Reaction.HYPERBLOOM, Reaction.BURGEON,
                                                    Reaction.BURNING}, damage_bonus=per * A4_BLOOM_PER_1000),
        ReactionModifier(name=WOOD_NAME, reactions={Reaction.AGGRAVATE, Reaction.SPREAD},
                         damage_bonus=per * A4_CATALYZE_PER_1000),
        ReactionModifier(name=WOOD_NAME, reactions={Reaction.LUNAR_BLOOM}, damage_bonus=per * A4_LUNAR_PER_1000)]
    return AppliedEffect(effect_id='baizhu.a4', source_id=ID, target='member', target_index=request.active_index,
                         duration=A4_DURATION, origin=origin('a4'),
                         buff=_buff('a4', name=WOOD_NAME, reaction_modifiers=modifiers))


def shield_refresh(request, effects, state, member):
    """一次刷新（或最后一面护盾结束）：治疗当前场上角色、释放灵气脉；突破四给予木运之岁。

    治疗在刷新时立即结算；灵气脉是追加攻击，按帧战斗中 29 帧后命中（gcsim 释放 21 帧 + 飞行 8 帧）。"""
    level = state.burst_level
    effects.healings.append(HealingEffect(target='active', healing=healing(
        f'{SHIELD_NAME}·治疗', DEFINITION.named_parameter('shield_heal_hp', level),
        DEFINITION.named_parameter('shield_heal_flat', level))))
    effects.followups.append(FollowupAction(source_id=ID, reason='灵气脉', phase='after_cast',
                                            skill=DEFINITION.damage('spiritvein', level, 'final')))
    if member.character.ascension >= 4:
        effects.applied_effects.append(wood_effect(request, member))
    record_rule('shield', True, f'{SHIELD_NAME}刷新：治疗并释放灵气脉')


# ---- 命中 ---------------------------------------------------------------------------------

def own_key(request, skill):
    if request.party[request.caster_index].character.id != ID or skill.source is None:
        return None
    return skill.source.key if skill.source.character_id == ID else None


def apply_hit_modifiers(request, resolution, context, effects):
    if own_key(request, resolution.skill) != 'spiritvein':
        return
    _, member = owner(request)
    if cons_of(member) >= 6:
        addition = max_hp(request) * C6_FLAT_HP / 100
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(BuffUsage(name=C6_NAME, origin=origin('c6'), recipient_id=ID,
                                                    values={'additive_base_damage': addition}, category='modifier'))


def after_hit(request, resolution, context, effects, health_events):
    """二命：当前场上角色的攻击命中时释放游丝徵灵·切（5 秒一次）。"""
    index, member = owner(request)
    state = request.character_states.get(ID)
    if (not context.hit or member is None or state is None or cons_of(member) < 2
            or request.caster_index != request.active_index):
        return
    key = own_key(request, resolution.skill)
    if key == 'c2_splice' or not state.c2_ready:
        return
    state.c2_ready = False
    state_event(effects, 'c2_icd', 'refresh', C2_INTERVAL)
    record_rule('c2', True, f'释放{SPRITE_NAME}·切')
    effects.followups.append(FollowupAction(source_id=ID, reason=C2_NAME, phase='after_hit',
                                            skill=DEFINITION.damage('c2_splice', level_mode='final')))


def c2_heal(request):
    """二命游丝徵灵·切返回时的治疗（战技治疗量的 20%）。"""
    state = request.character_states[ID]
    effects = ActionEffects()
    effects.healings.append(HealingEffect(target='active', healing=healing(
        f'{SPRITE_NAME}·切·治疗', DEFINITION.named_parameter('skill_heal_hp', state.skill_level),
        DEFINITION.named_parameter('skill_heal_flat', state.skill_level), C2_HEAL_RATIO / 100)))
    return effects


# ---- Buff ---------------------------------------------------------------------------------

def collect_buffs(request, index):
    own_index, member = owner(request)
    if member is None or index != own_index or member.character.ascension < 1:
        return []
    active = request.party[request.active_index].character.id
    if health_ratio(request, active) < .5:
        return [_buff('a1', name=A1_NAME, healing_bonus=A1_HEALING_BONUS)]
    return [_buff('a1', name=A1_NAME, elemental_damage_bonus={Element.DENDRO: A1_DENDRO_BONUS})]


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('c2_icd',)


def expire_baizhu(request, key):
    """结束指定状态并返回新请求：pulse 或 c2_icd。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'pulse':
        state.pulse = False
    elif key == 'c2_icd':
        state.c2_ready = True
    else:
        raise ValueError(f'Unknown Baizhu effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC[key]]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        effects.damages = [DEFINITION.damage('sprite', level, 'final') for _ in range(SPRITE_HITS)]
        effects.healings.append(HealingEffect(target='party', healing=healing(
            f'{SPRITE_NAME}·治疗', DEFINITION.named_parameter('skill_heal_hp', level),
            DEFINITION.named_parameter('skill_heal_flat', level))))
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.pulse, state.burst_level, state.shield_broken = True, level, False
        shield_event(request, effects, state)
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='baizhu.shield', source_id=ID, name=SHIELD_NAME, target='active',
            duration=DEFINITION.named_parameter('burst_duration', level) + 3,
            action=DEFINITION.action('shield_tick', level, 'final')))
        if cons_of(member) >= 4:
            record_rule('c4', True, '全队元素精通提升', mastery=C4_MASTERY)
            for index in range(len(request.party)):
                effects.applied_effects.append(AppliedEffect(
                    effect_id='baizhu.c4', source_id=ID, target='member', target_index=index, duration=C4_DURATION,
                    origin=origin('c4'), buff=_buff('c4', name=C4_NAME, elemental_mastery=C4_MASTERY)))
    elif key == 'shield_tick':
        if not state.pulse:
            raise ValueError('Seamless Shield refresh requires Pulse of the Pharaoh')
        if state.shield_broken:
            state.shield_broken = False
            record_rule('shield', False, f'{SHIELD_NAME}已被击破：只生成新护盾')
        else:
            shield_refresh(request, effects, state, member)
        shield_event(request, effects, state)
    elif key == 'c2_heal':
        return c2_heal(request)
    else:
        raise ValueError(f'Unsupported Baizhu action: {key}')
    return effects
