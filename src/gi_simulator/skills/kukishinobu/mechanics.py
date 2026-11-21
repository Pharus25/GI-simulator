"""久岐忍：越祓雷草之轮（扣血、草轮）、御咏鸣神刈山祭、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/kukishinobu.json、constellations/kukishinobu.json；帧数与次数参考 gcsim。
战技扣血在战技命中时结算（gcsim 在施放时）；没有生命状态（显式接口未提供 health_states）时不扣血。
爆发伤害在各段命中时读取生命值上限（gcsim 施放时锁面板）。六命的免死效果不模拟。
"""
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (ActionEffects, ActionRequest, AppliedEffect, FollowupAction, HealingEffect,
                                         PeriodicEffect)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import StateEvent
from gi_simulator.models.health import HealthChange
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (
    CHARACTER_ID, DEFINITION, HP_FLOOR, LOW_HP, A1_HEALING_BONUS, A4_HEAL_EM, A4_DAMAGE_EM, C2_EXTENSION, C4_INTERVAL,
    C6_THRESHOLD, C6_MASTERY, C6_DURATION, C6_INTERVAL, RING_START, BURST_HITS, BURST_HITS_LOW_HP, RING_NAME, A1_NAME,
    A4_NAME, C4_NAME, C6_NAME,
)
from .models import KukishinobuState

ID = CHARACTER_ID
SOURCE = 'character:kukishinobu'
BASIC = {'normal_attack_1': ('normal_attack_1',), 'normal_attack_2': ('normal_attack_2',),
         'normal_attack_3': ('normal_attack_3',), 'normal_attack_4': ('normal_attack_4',),
         'charged_attack': ('charged_attack_hit_1', 'charged_attack_hit_2'), 'plunge_collision': ('plunge_collision',),
         'low_plunge': ('low_plunge',), 'high_plunge': ('high_plunge',)}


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'kukishinobu.{key}', operation=operation,
                                           duration=duration))


def health_ratio(request):
    health = request.health_states.get(ID)
    return 1.0 if health is None else health.current / health.maximum


def mastery(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['elemental_mastery']


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, KukishinobuState())
    if not isinstance(state, KukishinobuState):
        raise ValueError('Invalid Kuki Shinobu state')


# ---- 战技 ---------------------------------------------------------------------------------

def skill_hp_cost(request, state):
    """消耗 30% 当前生命值，至多降至生命值上限的 20%；返回生命变化。"""
    health = request.health_states.get(ID)
    if health is None or health.current / health.maximum <= HP_FLOOR / 100:
        return []
    cost = health.current * DEFINITION.named_parameter('skill_hp_cost', state.skill_level)
    cost = min(cost, health.current - health.maximum * HP_FLOOR / 100)
    record_rule('skill', True, '施放战技消耗生命值', amount=cost)
    return [HealthChange(source_id=ID, target_id=ID, amount=-cost, reason='drain')]


def ring_tick(request, effects, state, member):
    effects.damages.append(DEFINITION.damage('ring', state.skill_level, 'final'))
    flat = DEFINITION.named_parameter('ring_heal_flat', state.skill_level)
    if member.character.ascension >= 4:
        flat += mastery(request) * A4_HEAL_EM / 100
    effects.healings.append(HealingEffect(target='active', healing=Healing(
        name=f'{RING_NAME}·治疗', scaling_stat=ScalingStat.HP,
        multiplier=DEFINITION.named_parameter('ring_heal_hp', state.skill_level) * 100, flat=flat)))


def burst_hits(request):
    return BURST_HITS_LOW_HP if health_ratio(request) <= LOW_HP / 100 else BURST_HITS


# ---- 命中 ---------------------------------------------------------------------------------

def own_key(request, skill):
    if request.party[request.caster_index].character.id != ID or skill.source is None:
        return None
    return skill.source.key if skill.source.character_id == ID else None


def apply_hit_modifiers(request, resolution, context, effects):
    """突破四：战技与草轮伤害追加元素精通的 25%。"""
    if own_key(request, resolution.skill) not in ('skill', 'ring'):
        return
    _, member = owner(request)
    if member.character.ascension < 4:
        return
    addition = mastery(request) * A4_DAMAGE_EM / 100
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=A4_NAME, origin=origin('a4'), recipient_id=ID,
                                                values={'additive_base_damage': addition}, category='modifier'))


def after_hit(request, resolution, context, effects, health_events):
    """战技命中时扣血；四命：草轮期间当前场上角色普攻 / 重击 / 下落命中召唤雷草标。"""
    if not context.hit:
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return
    skill = resolution.skill
    if own_key(request, skill) == 'skill':
        changes = skill_hp_cost(request, state)
        if changes:
            health_events.extend(settle_health(request, changes, effects))
        return
    if (cons_of(member) >= 4 and state.ring and request.caster_index == request.active_index
            and skill.damage_type in ('normal', 'charged', 'plunge') and state.c4_ready):
        state.c4_ready = False
        state_event(effects, 'c4_icd', 'refresh', C4_INTERVAL)
        record_rule('c4', True, '雷草标落下')
        effects.followups.append(FollowupAction(source_id=ID, reason=C4_NAME, phase='after_hit',
                                                skill=DEFINITION.damage('c4_thunder', level_mode='final')))


def on_health_events(request, events, effects):
    """六命：生命值降至 25% 以下时元素精通提升（60 秒一次）。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or cons_of(member) < 6 or not state.c6_ready:
        return
    for event in events:
        if event.target_id == ID and event.after / event.maximum < C6_THRESHOLD / 100 <= event.before / event.maximum:
            state.c6_ready, state.c6_active = False, True
            state_event(effects, 'c6', 'refresh', C6_DURATION)
            state_event(effects, 'c6_icd', 'refresh', C6_INTERVAL)
            record_rule('c6', True, '生命值低于 25%，元素精通提升', mastery=C6_MASTERY)
            return


def collect_buffs(request, index):
    own_index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or index != own_index:
        return []
    result = []
    if member.character.ascension >= 1 and health_ratio(request) <= LOW_HP / 100:
        result.append(_buff('a1', name=A1_NAME, healing_bonus=A1_HEALING_BONUS))
    if state is not None and state.c6_active:
        result.append(_buff('c6', name=C6_NAME, elemental_mastery=C6_MASTERY))
    return result


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('c4_icd', 'c6', 'c6_icd')


def expire_kuki(request, key):
    """结束指定状态并返回新请求：ring、c4_icd、c6 或 c6_icd。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'ring':
        state.ring = False
    elif key == 'c4_icd':
        state.c4_ready = True
    elif key == 'c6':
        state.c6_active = False
    elif key == 'c6_icd':
        state.c6_ready = True
    else:
        raise ValueError(f'Unknown Kuki Shinobu effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Kuki Shinobu actions require Kuki Shinobu as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC[key]]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level, state.ring = level, True
        duration = DEFINITION.named_parameter('ring_duration', level) + (C2_EXTENSION if cons_of(member) >= 2 else 0)
        record_rule('ring', True, f'展开{RING_NAME}', duration=duration)
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='kukishinobu.ring', source_id=ID, name=RING_NAME, target='active',
            duration=duration + RING_START / 60, action=DEFINITION.action('ring_tick', level, 'final')))
        effects.damages.append(DEFINITION.damage('skill', level, 'final'))
    elif key == 'ring_tick':
        if not state.ring:
            raise ValueError('Grass Ring of Sanctification is not active')
        ring_tick(request, effects, state, member)
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst_tick', level, 'final') for _ in range(burst_hits(request))]
    else:
        raise ValueError(f'Unsupported Kuki Shinobu action: {key}')
    return effects
