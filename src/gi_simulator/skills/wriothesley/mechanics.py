"""莱欧斯利：寒烈的惩裁与强化斥逐拳、惩戒·凌跃拳、检偿之敕、黑金狼噬与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/wriothesley.json、constellations/wriothesley.json；时序按 gcsim。
本地数据没有 gcsim 新版的「辉映·星超导」变体（北极星领域中三、五段与凌跃拳转为星超导伤害），不模拟；
与 gcsim 对照时以 ``revelation=0`` 关闭。体力、抗打断与四命减伤不模拟。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.health import HealthChange
from .definition import (CHARACTER_ID, DEFINITION, VAULTING_NAME, EDICT_NAME, C2_NAME, C4_NAME, C6_NAME,
                         ENHANCE_THRESHOLD, DRAIN_INTERVAL, A1_THRESHOLD, A1_BONUS, A1_HEAL, A1_INTERVAL, A4_MAX,
                         A4_ATTACK, C1_BONUS, C1_INTERVAL, C1_EXTENSION, C2_BONUS, C4_HEAL, C4_ACTIVE_DURATION,
                         C4_PARTY_DURATION, C6_CRIT_RATE, C6_CRIT_DAMAGE, CHILLING_FRAMES)
from .models import WriothesleyState

ID = CHARACTER_ID
SOURCE = 'character:wriothesley'
NORMALS = {'normal_attack_1': ('normal_attack_1',), 'normal_attack_2': ('normal_attack_2',),
           'normal_attack_3': ('normal_attack_3',), 'normal_attack_4': ('normal_attack_4_hit_1', 'normal_attack_4_hit_2'),
           'normal_attack_5': ('normal_attack_5',)}
NORMAL_HITS = frozenset(name for names in NORMALS.values() for name in names)
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
BURST_HITS = 5
CHILLING_SECONDS = CHILLING_FRAMES / 60


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, duration=None, operation='refresh'):
    effects.state_events.append(StateEvent(source_id=ID, key=f'wriothesley.{key}', operation=operation, duration=duration))


def health_ratio(request):
    health = request.health_states.get(ID)
    return 1.0 if health is None else health.current / health.maximum


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, WriothesleyState())


def enhanced(request, state):
    """寒烈的惩裁期间生命值高于 50% 时强化斥逐拳（gcsim 在命中时判断）。"""
    return state.chilling and health_ratio(request) > ENHANCE_THRESHOLD / 100


def rebuke_ready(request, state, member):
    """重击施放时是否为惩戒·凌跃拳：突破一需生命值低于 60% 且间隔已过；一命另可由第五段斥逐拳给予。"""
    if member.character.ascension < 1:
        return False
    if cons_of(member) >= 1 and state.c1_rebuke:
        return True
    return state.rebuke_ready and health_ratio(request) < A1_THRESHOLD / 100


def own_source(request, resolution):
    source = resolution.skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source


# ---- Buff 与命中修正 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破四：检偿之敕每层攻击力 +6%（施放战技起 601 帧内，gcsim）。"""
    own, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or index != own or state is None or not state.edict_window or not state.edict:
        return []
    return [_buff('a4', name=f'{EDICT_NAME}×{state.edict}', attack_percent=A4_ATTACK * state.edict)]


def apply_hit_modifiers(request, resolution, context, effects):
    """强化斥逐拳乘以战技倍率；惩戒·凌跃拳增伤（六命暴击）；二命按施放时锁定的层数提高爆发伤害。"""
    source = own_source(request, resolution)
    if source is None:
        return
    key = source.key
    state = request.character_states[ID]
    _, member = owner(request)
    if key in NORMAL_HITS and enhanced(request, state):
        ratio = DEFINITION.named_parameter('enhanced_ratio', DEFINITION.action_level(request, 'combat2'))
        resolution.talent_multiplier *= ratio
        resolution.skill = resolution.skill.model_copy(update={'name': f'{resolution.skill.name}（强化）'})
    elif key == 'charged_attack' and state.vaulting:
        bonus = C1_BONUS if cons_of(member) >= 1 else A1_BONUS
        resolution.buffs.append(_buff('c1' if cons_of(member) >= 1 else 'rebuke', name=VAULTING_NAME, damage_bonus=bonus))
        if cons_of(member) >= 6:
            resolution.buffs.append(_buff('c6', name=C6_NAME, crit_rate=C6_CRIT_RATE, crit_damage=C6_CRIT_DAMAGE))
    elif key in ('burst', 'surging_blade') and state.burst_edict:
        resolution.buffs.append(_buff('c2', name=C2_NAME, damage_bonus=C2_BONUS * state.burst_edict))


def after_hit(request, resolution, context, effects, health_events):
    """强化斥逐拳命中扣血（0.1 秒一次）；一命第五段命中给予恩典之诫；惩戒·凌跃拳命中结算治疗、间隔与一命延长。"""
    if not context.hit:
        return
    source = own_source(request, resolution)
    if source is None:
        return
    key = source.key
    state = request.character_states[ID]
    _, member = owner(request)
    if key in NORMAL_HITS:
        if key == 'normal_attack_5' and cons_of(member) >= 1 and state.chilling and state.rebuke_ready:
            state.c1_rebuke = True
            record_rule('c1', True, '第五段斥逐拳命中：获得恩典之诫')
        if enhanced(request, state) and state.drain_ready and request.health_states.get(ID) is not None:
            state.drain_ready = False
            state_event(effects, 'drain_icd', DRAIN_INTERVAL)
            maximum = request.health_states[ID].maximum
            cost = maximum * DEFINITION.named_parameter('chilling_hp_cost', 10)
            health_events.extend(settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=-cost,
                                                                      reason='drain')], effects))
    elif key == 'charged_attack' and state.vaulting_heal:
        state.vaulting_heal = False
        cons = cons_of(member)
        state.rebuke_ready = False
        state_event(effects, 'rebuke_icd', C1_INTERVAL if cons >= 1 else A1_INTERVAL)
        heal = C4_HEAL if cons >= 4 else A1_HEAL
        effects.healings.append(HealingEffect(target='caster', healing=Healing(
            name=VAULTING_NAME, scaling_stat=ScalingStat.HP, multiplier=heal)))
        record_rule('rebuke', True, '惩戒·凌跃拳命中：恢复生命值', heal=heal)
        if cons >= 1 and state.chilling and not state.chilling_extended:
            state.chilling_extended = True
            state_event(effects, 'chilling', C1_EXTENSION, 'extend')
            record_rule('c1_extend', True, '寒烈的惩裁延长', seconds=C1_EXTENSION)


def _changes_hp(event):
    # 任意来源（gcsim 的 OnPlayerHPDrain 以被扣血者为 ActorIndex），有效治疗不含全部溢出。
    return event.target_id == ID and event.after != event.before


def on_health_events(request, events, effects):
    """突破四：寒烈的惩裁期间场上的莱欧斯利生命值变化（有效治疗或任意来源的扣血）叠加检偿之敕；四命：溢出治疗给予攻速。"""
    own, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return
    active = request.active_index == own
    if member.character.ascension >= 4 and state.chilling and active:
        gains = sum(1 for e in events if _changes_hp(e))
        if gains and state.edict < A4_MAX:
            state.edict = min(A4_MAX, state.edict + gains)
            record_rule('a4', True, '获得检偿之敕', stacks=state.edict)
    if cons_of(member) >= 4 and any(e.target_id == ID and e.reason == 'healing' and e.overflow > 0 for e in events):
        # 两种攻速互相替换（gcsim 先移除旧效果）。
        state.c4_active, state.c4_party = active, not active
        state_event(effects, 'c4_party' if active else 'c4_active', operation='clear')
        state_event(effects, 'c4_active' if active else 'c4_party', C4_ACTIVE_DURATION if active else C4_PARTY_DURATION)
        record_rule('c4', True, '溢出治疗：攻击速度提升', on_field=active)


# ---- 动作 ------------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    cons = cons_of(member)
    if key in NORMALS or key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in NORMALS.get(key, (key,))]
    elif key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        state.vaulting = rebuke_ready(request, state, member)
        state.vaulting_heal = state.vaulting
        state.c1_rebuke = False if cons >= 1 else state.c1_rebuke
        hit = DEFINITION.damage('charged_attack', level, 'final')
        if state.vaulting:
            hit = hit.model_copy(update={'name': VAULTING_NAME})
            record_rule('rebuke', True, '重击强化为惩戒·凌跃拳')
        effects.damages = [hit]
        if state.vaulting and cons >= 6:
            effects.damages.append(hit.model_copy(update={'name': f'{VAULTING_NAME}·冰锥'}))
    elif key == 'skill':
        state.chilling, state.chilling_extended = True, False
        if member.character.ascension >= 4:
            state.edict, state.edict_window = 0, True
            state_event(effects, 'edict_window', CHILLING_SECONDS)
        state_event(effects, 'chilling', CHILLING_SECONDS)
        record_rule('chilling', True, '进入寒烈的惩裁')
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_edict = state.edict if cons >= 2 and member.character.ascension >= 4 and state.chilling else 0
        effects.damages = [*(DEFINITION.damage('burst', level, 'final') for _ in range(BURST_HITS)),
                           DEFINITION.damage('surging_blade', level, 'final')]
        if state.burst_edict:
            record_rule('c2', True, '黑金狼噬按检偿之敕增伤', stacks=state.burst_edict)
    else:
        raise ValueError(f'Unsupported Wriothesley action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('chilling', 'edict_window', 'drain_icd', 'rebuke_icd', 'c4_active', 'c4_party')


def expire_wriothesley(request, key):
    """推进指定状态的到期并返回新请求：``chilling``、``edict_window``、``drain_icd``、``rebuke_icd``、``c4_active``、
    ``c4_party``。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'chilling':
        state.chilling = False
    elif key == 'edict_window':
        state.edict_window = False
    elif key == 'drain_icd':
        state.drain_ready = True
    elif key == 'rebuke_icd':
        state.rebuke_ready = True
    elif key in ('c4_active', 'c4_party'):
        setattr(state, key, False)
    else:
        raise ValueError(f'Unknown Wriothesley effect: {key}')
