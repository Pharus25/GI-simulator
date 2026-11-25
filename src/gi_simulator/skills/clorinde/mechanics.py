"""克洛琳德：夜巡与驰猎 / 贯夜、生命之契、流涌之刃、残光将终、突破天赋与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/clorinde.json、constellations/clorinde.json；时序按 gcsim。
贯夜的治疗在命中时结算（gcsim 在第 6 帧、命中前）；六命受击时的明烛之影与减伤、抗打断不模拟；
破夜的明焰只由反应发生时计层，感电后续跳伤不刷新层数（gcsim 每跳都会触发）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction, ScalingStat
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.health import HealthChange
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (CHARACTER_ID, DEFINITION, A1_NAME, A4_NAME, C1_NAME, C4_NAME, C6_NAME, IMPALE_NAME,
                         IMPALE_FULL_NAME, A1_RATIO, A1_CAP, A1_STACKS, A1_DURATION, A4_CRIT_RATE, A4_STACKS,
                         A4_DURATION, C1_INTERVAL, C1_HITS, C2_RATIO, C2_CAP, C4_PER_PERCENT, C4_CAP, C6_CRIT_RATE,
                         C6_CRIT_DAMAGE, C6_DURATION, C6_SHADES, C6_SHADE_INTERVAL, VIGIL_FRAMES, ELECTRO_REACTIONS)
from .models import ClorindeState

ID = CHARACTER_ID
SOURCE = 'character:clorinde'
NORMALS = {'normal_attack_1': ('normal_attack_1',), 'normal_attack_2': ('normal_attack_2',),
           'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
           'normal_attack_4': ('normal_attack_4_hit_1', 'normal_attack_4_hit_2', 'normal_attack_4_hit_3'),
           'normal_attack_5': ('normal_attack_5',)}
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
SWIFT_HUNT = ('swift_hunt_shot', 'swift_hunt_pierce')
IMPALES = ('impale', 'impale_bond', 'impale_full')
BURST_HITS = 5
FULL_HITS = 3
SWIFT_COMBO = 3
# 驰猎的动作键：``vigil_normal_attack_1``～``3``（含 normal，按普通攻击计入协同攻击等判定；gcsim 的 NormalAttackState）。
SWIFT_PREFIX = 'vigil_normal_attack_'
A1_REACTIONS = frozenset(Reaction(r) for r in ELECTRO_REACTIONS)


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, duration=None, operation='refresh'):
    effects.state_events.append(StateEvent(source_id=ID, key=f'clorinde.{key}', operation=operation, duration=duration))


def bond_ratio(request):
    health = request.health_states.get(ID)
    return 0.0 if health is None else health.bond / health.maximum


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, ClorindeState())


def grant_bond(request, effects, ratio, reason):
    """按生命值上限赋予生命之契（未初始化生命值时跳过）。"""
    health = request.health_states.get(ID)
    if health is None:
        record_rule('bond', False, '未初始化生命值：不结算生命之契', reason=reason)
        return []
    return settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=health.maximum * ratio,
                                                reason='bond')], effects)


def add_slot(slots, limit, prefix, duration, effects):
    """独立计时的一层：有空槽时占用最小的空槽，满层时刷新最早获得的一层（gcsim 的 MultipleRefreshNoRemove）。"""
    if len(slots) < limit:
        slot = min(set(range(limit)) - set(slots))
    else:
        slot = slots.pop(0)
    slots.append(slot)
    state_event(effects, f'{prefix}_{slot}', duration)


def _followup(effects, key, level, reason):
    effects.followups.append(FollowupAction(source_id=ID, reason=reason, phase='after_hit',
                                            skill=DEFINITION.damage(key, level, 'final')))


# ---- Buff 与命中修正 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破四：暴击率 +10%/层；六命：施放战技后 12 秒暴击率与暴击伤害提升。"""
    own, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or index != own or state is None:
        return []
    result = []
    if state.a4_slots:
        result.append(_buff('a4', name=f'{A4_NAME}×{len(state.a4_slots)}', crit_rate=A4_CRIT_RATE * len(state.a4_slots)))
    if state.c6:
        result.append(_buff('c6', name=C6_NAME, crit_rate=C6_CRIT_RATE, crit_damage=C6_CRIT_DAMAGE))
    return result


def own_source(request, resolution):
    source = resolution.skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source


def apply_hit_modifiers(request, resolution, context, effects):
    """突破一 / 二命：雷元素普攻与残光将终按攻击力加算；四命：残光将终按生命之契增伤（命中时读取）。"""
    if own_source(request, resolution) is None:
        return
    skill = resolution.skill
    own, member = owner(request)
    state = request.character_states[ID]
    electro_normal = skill.damage_type == 'normal' and skill.element == Element.ELECTRO
    if member.character.ascension >= 1 and state.a1_slots and (electro_normal or skill.damage_type == 'burst'):
        c2 = cons_of(member) >= 2
        ratio, cap = (C2_RATIO, C2_CAP) if c2 else (A1_RATIO, A1_CAP)
        attack = resolve_member_stats(request, own)['attack']
        addition = min(attack * ratio / 100 * len(state.a1_slots), cap)
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(BuffUsage(
            name=f'{A1_NAME}×{len(state.a1_slots)}', origin=origin('c2' if c2 else 'a1'), recipient_id=ID,
            values={'additive_base_damage': addition}, category='modifier'))
    if skill.damage_type == 'burst' and cons_of(member) >= 4:
        bonus = min(bond_ratio(request) * 100 * C4_PER_PERCENT, C4_CAP)
        if bonus:
            resolution.buffs.append(_buff('c4', name=C4_NAME, damage_bonus=bonus))


def after_hit(request, resolution, context, effects, health_events):
    """驰猎：穿透射击赋予生命之契，命中时降下流涌之刃（10 秒一次）；一命：夜巡中雷元素普攻命中唤出夜巡之影；
    六命：贯夜·契令唤出明烛之影。"""
    if not context.hit:
        return
    source = own_source(request, resolution)
    if source is None:
        return
    key = source.key
    state = request.character_states[ID]
    _, member = owner(request)
    skill = resolution.skill
    if key in SWIFT_HUNT:
        if state.surging_ready:
            state.surging_ready = False
            state_event(effects, 'surging_icd', DEFINITION.named_parameter('surging_blade_interval', source.level))
            _followup(effects, 'surging_blade', source.level, '流涌之刃')
        if key == 'swift_hunt_pierce':
            health_events.extend(grant_bond(request, effects, DEFINITION.named_parameter('swift_hunt_bond', source.level),
                                            '驰猎'))
    if (cons_of(member) >= 1 and state.vigil and state.c1_ready and skill.damage_type == 'normal'
            and skill.element == Element.ELECTRO):
        state.c1_ready = False
        state_event(effects, 'c1_icd', C1_INTERVAL)
        for _ in range(C1_HITS):
            _followup(effects, 'c1_shade', 10, C1_NAME)
        record_rule('c1', True, '夜巡之影协同攻击')
    if (key == 'impale_full' and cons_of(member) >= 6 and state.vigil and state.c6_shades
            and state.c6_shade_ready):
        state.c6_shades -= 1
        state.c6_shade_ready = False
        state_event(effects, 'c6_shade_icd', C6_SHADE_INTERVAL)
        _followup(effects, 'c6_glimbright', 10, C6_NAME)
        record_rule('c6_shade', True, '贯夜·契令唤出明烛之影', remaining=state.c6_shades)


# ---- 生命之契与治疗 --------------------------------------------------------------------------

def modify_healing(request, phase, healing, index, effects):
    """夜巡中贯夜以外的治疗无效，转为治疗量 80%（突破四 100%）的生命之契（治疗结算后赋予）。"""
    if request.party[index].character.id != ID or healing.amount <= 0:
        return
    state = request.character_states.get(ID)
    if state is None or not state.vigil:
        return
    caster = request.party[request.caster_index].character.id
    if caster == ID and healing.name in (IMPALE_NAME, IMPALE_FULL_NAME):
        return
    _, member = owner(request)
    ratio = 1 if member.character.ascension >= 4 else DEFINITION.named_parameter('healing_bond', 10)
    state.pending_bond += healing.amount * ratio
    record_rule('vigil_heal', True, '夜巡：治疗转为生命之契', healing=healing.amount, ratio=ratio)
    healing.amount = 0


def after_healing(request, phase, effects):
    state = request.character_states.get(ID)
    if state is None or not state.pending_bond or ID not in request.health_states:
        return
    amount, state.pending_bond = state.pending_bond, 0
    settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=amount, reason='bond')], effects)


def on_health_events(request, events, effects):
    """突破四：生命之契不低于 100% 时数值变化，获得一层暴击率（每层独立 15 秒，至多 2 层）。"""
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or member.character.ascension < 4:
        return
    for event in events:
        if event.target_id == ID and event.bond_after != event.bond_before and event.bond_before >= event.maximum:
            add_slot(state.a4_slots, A4_STACKS, 'a4', A4_DURATION, effects)
            record_rule('a4', True, '契令的酬偿：暴击率提升', stacks=len(state.a4_slots))


def on_event(request, event, effects):
    """突破一：队伍中的角色触发雷元素相关反应，获得一层（每层独立 15 秒，至多 3 层；满层刷新最早的一层）。"""
    if not isinstance(event, ReactionEvent):
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or member.character.ascension < 1:
        return
    electro = event.reaction in A1_REACTIONS or (
        event.reaction in (Reaction.SWIRL, Reaction.CRYSTALLIZE) and Element.ELECTRO in event.elements)
    if not electro:
        return
    add_slot(state.a1_slots, A1_STACKS, 'a1', A1_DURATION, effects)
    record_rule('a1', True, '雷元素相关反应：破夜的明焰', stacks=len(state.a1_slots), reaction=event.reaction.value)


# ---- 动作 ------------------------------------------------------------------------------------

def impale(request, effects, state, level):
    """贯夜：按施放时的生命之契百分比选择形态；有生命之契时按其比例治疗（治疗先抵消生命之契）。"""
    ratio = bond_ratio(request)
    health = request.health_states.get(ID)
    if ratio >= 1:
        effects.damages = [DEFINITION.damage('impale_full', level, 'final') for _ in range(FULL_HITS)]
        heal, name = DEFINITION.named_parameter('impale_full_heal', level), IMPALE_FULL_NAME
    elif ratio > 0:
        effects.damages = [DEFINITION.damage('impale_bond', level, 'final')]
        heal, name = DEFINITION.named_parameter('impale_bond_heal', level), IMPALE_NAME
    else:
        effects.damages = [DEFINITION.damage('impale', level, 'final')]
        heal, name = 0, IMPALE_NAME
    if heal and health is not None:
        effects.healings.append(HealingEffect(target='caster', healing=Healing(
            name=name, scaling_stat=ScalingStat.HP, multiplier=0, flat=health.bond * heal)))
    record_rule('impale', True, f'施放{name}', bond=ratio)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    cons = cons_of(member)
    # 驰猎三段连射的位置：其他动作后重新从第一段开始（gcsim 的 normalSCounter）。
    swift = key.startswith(SWIFT_PREFIX)
    state.swift_index = (state.swift_index + 1) % SWIFT_COMBO if swift else 0
    if key in NORMALS or key in PLUNGES or key == 'charged_attack':
        if state.vigil:
            raise ValueError(f'Clorinde {key}: Night Vigil turns normal attacks into vigil_normal_attack_N and disables charged attacks')
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in NORMALS.get(key, (key,))]
    elif swift:
        if not state.vigil:
            raise ValueError('Swift Hunt requires Night Vigil')
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('swift_hunt_shot' if bond_ratio(request) >= 1 else 'swift_hunt_pierce',
                                             level, 'final')]
    elif key == 'skill':
        if state.vigil:
            raise ValueError('Clorinde uses impale during Night Vigil')
        state.vigil, state.c6_shades = True, C6_SHADES if cons >= 6 else 0
        state.c6_shade_ready = True
        state_event(effects, 'vigil', VIGIL_FRAMES / 60)
        if cons >= 6:
            state.c6 = True
            state_event(effects, 'c6', C6_DURATION)
        record_rule('vigil', True, '进入夜巡')
    elif key == 'impale':
        if not state.vigil:
            raise ValueError('Impale the Night requires Night Vigil')
        impale(request, effects, state, DEFINITION.action_level(request, 'combat2'))
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        grant_bond(request, effects, DEFINITION.named_parameter('burst_bond', level), '残光将终')
        effects.damages = [DEFINITION.damage('burst', level, 'final') for _ in range(BURST_HITS)]
    else:
        raise ValueError(f'Unsupported Clorinde action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('vigil', 'surging_icd', 'c1_icd', 'c6', 'c6_shade_icd',
               *(f'a1_{i}' for i in range(A1_STACKS)), *(f'a4_{i}' for i in range(A4_STACKS)))


def expire_clorinde(request, key):
    """推进指定状态的到期并返回新请求：``vigil``、``a1_<槽位>``、``a4_<槽位>``、``surging_icd``、``c1_icd``、``c6``、
    ``c6_shade_icd``。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'vigil':
        state.vigil = False
    elif key.startswith(('a1_', 'a4_')):
        slots = state.a1_slots if key.startswith('a1_') else state.a4_slots
        slot = int(key[3:])
        if slot in slots:
            slots.remove(slot)
    elif key == 'surging_icd':
        state.surging_ready = True
    elif key == 'c1_icd':
        state.c1_ready = True
    elif key == 'c6':
        state.c6 = False
    elif key == 'c6_shade_icd':
        state.c6_shade_ready = True
    else:
        raise ValueError(f'Unknown Clorinde effect: {key}')
