"""莱欧斯利：寒烈的惩裁与强化斥逐拳、惩戒·凌跃拳、检偿之敕、黑金狼噬与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/wriothesley.json、constellations/wriothesley.json；时序按 gcsim。
默认按本地数据的原版技能；「启示」版（北极星领域中三、五段斥逐拳与凌跃拳转为星超导伤害）数值与时序取自 gcsim，
成员以 ``PartyMember.revelation`` 开启（gcsim ``revelation=1``）。显式接口不推进时钟：辉映状态由调用方写入
``WriothesleyState.radiance``，按帧战斗从北极星领域同步。体力、抗打断与四命减伤不模拟。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction, ScalingStat
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.health import HealthChange
from gi_simulator.models.reactions import ReactionModifier
from .definition import (CHARACTER_ID, DEFINITION, VAULTING_NAME, EDICT_NAME, C2_NAME, C4_NAME, C6_NAME,
                         ENHANCE_THRESHOLD, DRAIN_INTERVAL, A1_THRESHOLD, A1_BONUS, A1_HEAL, A1_INTERVAL, A4_MAX,
                         A4_ATTACK, C1_BONUS, C1_INTERVAL, C1_EXTENSION, C2_BONUS, C4_HEAL, C4_ACTIVE_DURATION,
                         C4_PARTY_DURATION, C6_CRIT_RATE, C6_CRIT_DAMAGE, CHILLING_FRAMES, C1_NAME,
                         STELLAR_NORMALS, REVELATION_STELLAR_BONUS, LUSTER_THRESHOLD, LUSTER_HEAL,
                         LUSTER_HEAL_INTERVAL, C1_REV_BONUS, C1_REV_DURATION, C2_REV_STELLAR, C2_REV_NORMAL,
                         C2_REV_CHARGED, REVELATION_NAME, LUSTER_NAME)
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
LUSTER_KEYS = ('luster_vaulting', 'luster_icicle')
ICICLE_KEYS = frozenset({'luster_icicle', 'normal_attack_5_icicle'})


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


def revealed(member):
    """该成员使用启示版技能。"""
    return member is not None and member.revelation


def radiant(state, member):
    """启示版处于辉映·星超导（gcsim 的北极星领域状态）。"""
    return revealed(member) and state.radiance == 'stellar_conduct'


def luster_ready(request, state, member):
    """启示版突破一：处于辉映·星超导且生命值低于 60% 时重击为凌跃拳（无间隔，优先于恩典之诫）。"""
    return member.character.ascension >= 1 and radiant(state, member) and health_ratio(request) < LUSTER_THRESHOLD / 100


def c2_revelation(member):
    return revealed(member) and cons_of(member) >= 2 and member.character.ascension >= 4


def ssc_boost(request, state, member):
    """启示版二命：强化期间处于辉映且检偿之敕 5 层时星超导伤害倍率 ×1.5。"""
    return (c2_revelation(member) and state.edict >= A4_MAX and enhanced(request, state)
            and radiant(state, member))


def n5_icicle(request, state, member):
    """启示版六命：施放时预计强化第五段为星超导，追加同帧冰锥（命中时按帧战斗再次确认）。"""
    return cons_of(member) >= 6 and radiant(state, member) and enhanced(request, state)


def luster_icicle(request, state, member):
    """启示版六命：凌跃拳追加同帧冰锥，需命中时（凌跃拳治疗之后）仍处于强化状态。施放时按治疗可用预计。"""
    return (cons_of(member) >= 6 and state.chilling
            and (health_ratio(request) > ENHANCE_THRESHOLD / 100 or state.luster_heal_ready))


def stellar_copy(skill, name=None):
    return skill.model_copy(update={'reaction_damage': Reaction.STELLAR_CONDUCT, 'damage_type': None,
                                    'name': name or f'{skill.name}·星超导'})


def own_source(request, resolution):
    source = resolution.skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source


# ---- Buff 与命中修正 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破四：检偿之敕每层攻击力 +6%（施放战技起 601 帧内，gcsim）；启示版：莱欧斯利的星超导伤害（直接）+30%。"""
    own, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or index != own or state is None:
        return []
    result = []
    if state.edict_window and state.edict:
        result.append(_buff('a4', name=f'{EDICT_NAME}×{state.edict}', attack_percent=A4_ATTACK * state.edict))
    if revealed(member):
        name = f'辉映·星超导·{REVELATION_NAME}'
        result.append(_buff('revelation', name=name, reaction_modifiers=[ReactionModifier(
            name=name, reactions={Reaction.STELLAR_CONDUCT}, origins={'direct'}, damage_bonus=REVELATION_STELLAR_BONUS)]))
    return result


def _c1_bonus(resolution):
    name = f'{C1_NAME}·{REVELATION_NAME}'
    resolution.buffs.append(_buff('c1_revelation', name=name, reaction_modifiers=[ReactionModifier(
        name=name, reactions={Reaction.STELLAR_CONDUCT}, origins={'direct'}, damage_bonus=C1_REV_BONUS)]))


def _consume_c1(state, effects, resolution, flag):
    """一命（启示）：主命中消耗增伤，同帧的冰锥沿用（gcsim 在当帧结束时才移除）。"""
    if getattr(state, flag):
        setattr(state, flag, False)
        state_event(effects, flag, operation='clear')
        state.c1_rev_carry = True
        _c1_bonus(resolution)
        record_rule('c1_revelation', True, '一命（启示）：星超导伤害提升', bonus=C1_REV_BONUS)


def _c6_crit(resolution, rule='c6'):
    resolution.buffs.append(_buff(rule, name=C6_NAME, crit_rate=C6_CRIT_RATE, crit_damage=C6_CRIT_DAMAGE))


def apply_hit_modifiers(request, resolution, context, effects):
    """强化斥逐拳乘以战技倍率；惩戒·凌跃拳增伤（六命暴击）；二命按施放时锁定的层数提高爆发伤害。
    启示版：辉映·星超导中强化的三、五段改为星超导伤害，凌跃拳与冰锥的一/二/六命修正；不处于辉映时二命倍率。"""
    source = own_source(request, resolution)
    if source is None:
        return
    key = source.key
    state = request.character_states[ID]
    _, member = owner(request)
    cons = cons_of(member)
    if key in NORMAL_HITS and enhanced(request, state):
        ratio = DEFINITION.named_parameter('enhanced_ratio', DEFINITION.action_level(request, 'combat2'))
        resolution.talent_multiplier *= ratio
        resolution.skill = resolution.skill.model_copy(update={'name': f'{resolution.skill.name}（强化）'})
        if radiant(state, member):
            if key in STELLAR_NORMALS:
                resolution.talent_multiplier *= STELLAR_NORMALS[key] * (1 + C2_REV_STELLAR * ssc_boost(
                    request, state, member))
                resolution.skill = stellar_copy(resolution.skill)
                if key == 'normal_attack_5':
                    _consume_c1(state, effects, resolution, 'c1_rev_n5')
                record_rule('revelation_stellar', True, '辉映·星超导：强化斥逐拳转为星超导伤害', hit=key)
            if cons >= 6:
                _c6_crit(resolution, 'c6_revelation')
        elif c2_revelation(member):
            resolution.talent_multiplier *= 1 + C2_REV_NORMAL
    elif key == 'normal_attack_5_icicle':
        ratio = DEFINITION.named_parameter('enhanced_ratio', DEFINITION.action_level(request, 'combat2'))
        resolution.talent_multiplier *= ratio * (1 + C2_REV_STELLAR * ssc_boost(request, state, member))
        resolution.skill = stellar_copy(resolution.skill, resolution.skill.name)
        if state.c1_rev_carry:
            state.c1_rev_carry = False
            _c1_bonus(resolution)
        _c6_crit(resolution, 'c6_revelation')
    elif key in LUSTER_KEYS:
        resolution.talent_multiplier *= 1 + C2_REV_STELLAR * state.luster_ssc
        if key == 'luster_vaulting':
            _consume_c1(state, effects, resolution, 'c1_rev_ca')
        elif state.c1_rev_carry:
            state.c1_rev_carry = False
            _c1_bonus(resolution)
        if cons >= 6:
            _c6_crit(resolution, 'c6_revelation')
    elif key == 'charged_attack':
        if state.vaulting:
            bonus = C1_BONUS if cons >= 1 else A1_BONUS
            resolution.buffs.append(_buff('c1' if cons >= 1 else 'rebuke', name=VAULTING_NAME, damage_bonus=bonus))
            if cons >= 6:
                _c6_crit(resolution)
        if state.ca_c2_rev:
            resolution.talent_multiplier *= 1 + C2_REV_CHARGED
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
        if key == 'normal_attack_5' and cons_of(member) >= 1:
            if radiant(state, member) and enhanced(request, state):
                state.c1_rev_ca = True
                state_event(effects, 'c1_rev_ca', C1_REV_DURATION)
                record_rule('c1_revelation', True, '强化第五段斥逐拳命中：下一次凌跃拳星超导伤害提升')
            elif state.chilling and state.rebuke_ready:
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
    elif key == 'luster_vaulting':
        if state.luster_heal_ready:
            state.luster_heal_ready = False
            state_event(effects, 'luster_heal_icd', LUSTER_HEAL_INTERVAL)
            effects.healings.append(HealingEffect(target='caster', healing=Healing(
                name=LUSTER_NAME, scaling_stat=ScalingStat.HP, multiplier=LUSTER_HEAL)))
            record_rule('luster', True, '凌跃拳命中：恢复生命值', heal=LUSTER_HEAL)
        if cons_of(member) >= 1 and radiant(state, member):
            state.c1_rev_n5 = True
            state_event(effects, 'c1_rev_n5', C1_REV_DURATION)
            record_rule('c1_revelation', True, '凌跃拳命中：下一次强化第五段斥逐拳星超导伤害提升')
            if state.chilling and not state.chilling_extended:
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
    # 启示版：处于辉映·星超导时溢出治疗不再给予攻速（改为常驻攻速，见按帧适配器）。
    if cons_of(member) >= 4 and not radiant(state, member) and any(e.target_id == ID and e.reason == 'healing' and e.overflow > 0 for e in events):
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
    state.c1_rev_carry = False
    if key in NORMALS or key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in NORMALS.get(key, (key,))]
        if key == 'normal_attack_5' and n5_icicle(request, state, member):
            effects.damages.append(DEFINITION.damage('normal_attack_5_icicle', level, 'final'))
    elif key == 'charged_attack' and luster_ready(request, state, member):
        # 启示版凌跃拳：施放时确定（gcsim），不消耗恩典之诫，倍率的二命 ×1.5 按施放时判断。
        level = DEFINITION.action_level(request, 'combat1')
        state.luster, state.vaulting, state.vaulting_heal, state.ca_c2_rev = True, False, False, False
        state.luster_ssc = ssc_boost(request, state, member)
        effects.damages = [stellar_copy(DEFINITION.damage('luster_vaulting', level, 'final'), LUSTER_NAME)]
        if luster_icicle(request, state, member):
            icicle = DEFINITION.damage('luster_icicle', level, 'final')
            effects.damages.append(stellar_copy(icicle, icicle.name))
        record_rule('luster', True, '辉映·星超导：重击改为凌跃拳', ssc=state.luster_ssc)
    elif key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        state.luster = False
        state.ca_c2_rev = c2_revelation(member) and enhanced(request, state) and not radiant(state, member)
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

EXPIRY_KEYS = ('chilling', 'edict_window', 'drain_icd', 'rebuke_icd', 'c4_active', 'c4_party', 'luster_heal_icd',
               'c1_rev_ca', 'c1_rev_n5')


def expire_wriothesley(request, key):
    """推进指定状态的到期并返回新请求：``chilling``、``edict_window``、``drain_icd``、``rebuke_icd``、``c4_active``、
    ``c4_party``，以及启示版的 ``luster_heal_icd``、``c1_rev_ca``、``c1_rev_n5``。"""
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
    elif key in ('c4_active', 'c4_party', 'c1_rev_ca', 'c1_rev_n5'):
        setattr(state, key, False)
    elif key == 'luster_heal_icd':
        state.luster_heal_ready = True
    else:
        raise ValueError(f'Unknown Wriothesley effect: {key}')
