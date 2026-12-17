"""希诺宁：夜魂加持与刃轮巡猎、源音采样、豹烈律动、突破与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/xilonen.json、constellations/xilonen.json。
采样按队伍其他角色的元素转化（火、水、冰、雷各转化一枚；有未转化的采样时保留岩元素）。夜魂值随时间的消耗
由按帧战斗推进；显式接口用 sampler_effects 取得采样减抗。燃素、夜魂传递不模拟。六命「永夜的祝福」由按帧战斗在
希诺宁的动作开始时触发（battle.py），本模块只提供其状态与伤害提升。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import ELEMENT_LABELS, emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import CombatStatus, NightsoulBurstEvent, NightsoulConsumeEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (CHARACTER_ID, DEFINITION, BURST_NAME, SAMPLER_NAME, A1_NAME, A4_NAME, C2_NAME,
                         SKILL_NIGHTSOUL, A1_NIGHTSOUL, A1_INTERVAL, A1_BONUS, A4_DEFENSE, A4_DURATION, A4_INTERVAL,
                         C1_TIME_LIMIT, C2_BONUSES, RHYTHM_FIRST, RHYTHM_LAST, RHYTHM_TICKS, C4_NAME, C4_BUFF_NAME,
                         C4_DEFENSE, C4_STACKS, C4_DURATION, C4_DAMAGE_TYPES, C6_NAME, C6_BUFF_NAME, C6_DEFENSE,
                         C6_DURATION, C6_INTERVAL, C6_HEAL_DEFENSE, C6_DAMAGE_TYPES)
from .models import XilonenState
from gi_simulator.skills.nightsoul import consumed, generated

ID = CHARACTER_ID
SOURCE = 'character:xilonen'
CONVERTIBLE = ('pyro', 'hydro', 'cryo', 'electro')
NIGHTSOUL_MAX = 90
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2_1', 'normal_attack_2_2'),
    'normal_attack_3': ('normal_attack_3',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
ROLLER = tuple(f'roller_attack_{n}' for n in range(1, 5))
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'xilonen.{key}', operation=operation, duration=duration))


def own_key(request, skill):
    source = skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source.key


def samplers(request):
    """(转化的采样数, 采样元素集合)：每名火、水、冰、雷队友转化一枚；还有岩元素采样时含岩元素（gcsim）。"""
    others = [m.character.element.name.lower() for m in request.party if m.character.id != ID]
    converted = sum(e in CONVERTIBLE for e in others)
    elements = {e for e in others if e in CONVERTIBLE}
    if any(e not in CONVERTIBLE for e in others) or len(request.party) < 4:
        elements.add('geo')
    return converted, frozenset(elements)


def can_use_nightsoul(state):
    """能否使用夜魂加持下的刃轮巡猎与夜魂下落：夜魂值不为 0，或处于永夜的祝福（gcsim canUseNightsoul）。"""
    return state is not None and state.blessing and (state.nightsoul >= .001 or state.c6)


def time_limit(member, level):
    """夜魂加持的时间限制（秒）；一命延长 45%。"""
    seconds = DEFINITION.named_parameter('time_limit', level)
    return seconds * (1 + C1_TIME_LIMIT / 100) if cons_of(member) >= 1 else seconds


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, XilonenState())


def statuses(request):
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return []
    return [CombatStatus(source_id=ID, target_id=ID, key='nightsoul_blessing')]


# ---- 采样减抗 -------------------------------------------------------------------------------

def sampler_effects(request, elements, duration):
    """采样激活：对应元素抗性降低（同元素采样不叠加，按效果编号互斥）。"""
    state = request.character_states[ID]
    shred = DEFINITION.named_parameter('sampler_shred', state.skill_level) * 100
    return [AppliedEffect(effect_id=f'xilonen.sampler_{element}', exclusive_group=f'xilonen.sampler_{element}',
                          strength=shred, source_id=ID, target='enemy', duration=duration, origin=origin('samplers'),
                          buff=_buff('samplers', name=f'{SAMPLER_NAME}·{ELEMENT_LABELS[element]}',
                                     elemental_resistance_shred={Element[element.upper()]: shred}))
            for element in sorted(elements)]


# ---- Buff 与命中修正 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破四防御力；二命：岩元素采样始终激活，其余采样激活时同元素角色获得对应加成。"""
    state = request.character_states.get(ID)
    own, member = owner(request)
    if state is None or member is None:
        return []
    result = []
    if index == own and state.a4_defense:
        result.append(_buff('a4', name=A4_NAME, defense_percent=A4_DEFENSE))
    if cons_of(member) >= 2:
        element = request.party[index].character.element.name.lower()
        _, elements = samplers(request)
        active = {'geo'} | (set(elements) if state.samplers else set())
        if element in active and element in C2_BONUSES:
            result.append(_buff('c2', name=C2_NAME, **C2_BONUSES[element]))
    return result


def live_defense(request):
    """希诺宁当前的防御力（gcsim 在命中时读取 ``TotalDef``；希诺宁自己锁面板的命中也按实时面板）。"""
    index, _ = owner(request)
    if getattr(request, 'stat_snapshot', None) is not None:
        request = request.model_copy(update={'stat_snapshot': None})
    return resolve_member_stats(request, index)['defense']


def add_flat(request, resolution, rule, name, ratio, recipient):
    addition = ratio / 100 * live_defense(request)
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=name, origin=origin(rule), recipient_id=recipient,
                                                values={'additive_base_damage': addition}, category='modifier'))
    return addition


def apply_c4(request, resolution):
    """四命荣花之赐：持有者的普攻、重击、下落伤害提升希诺宁防御力的 65%，每次命中消耗一次（gcsim OnEnemyHit）。"""
    state = request.character_states.get(ID)
    skill = resolution.skill
    holder = request.party[request.caster_index].character.id
    remaining = state.c4.get(holder, 0) if state is not None else 0
    if not remaining or skill.damage_type not in C4_DAMAGE_TYPES or skill.reaction_damage is not None:
        return
    state.c4[holder] = remaining - 1
    addition = add_flat(request, resolution, 'c4', f'{C4_NAME}·{C4_BUFF_NAME}', C4_DEFENSE, holder)
    record_rule('c4', True, f'{C4_BUFF_NAME}按希诺宁防御力提高本次伤害', holder=holder, addition=addition,
                remaining=state.c4[holder])


def apply_c6(request, resolution):
    """六命永夜的祝福：希诺宁夜魂性质的普攻与下落伤害提升防御力的 300%（gcsim AttackMod，命中时读取防御力）。"""
    state = request.character_states.get(ID)
    skill = resolution.skill
    if (state is None or not state.c6 or own_key(request, skill) is None or not skill.nightsoul
            or skill.damage_type not in C6_DAMAGE_TYPES or skill.reaction_damage is not None):
        return
    addition = add_flat(request, resolution, 'c6', f'{C6_NAME}·{C6_BUFF_NAME}', C6_DEFENSE, ID)
    record_rule('c6', True, f'{C6_BUFF_NAME}按防御力提高本次伤害', addition=addition)


def apply_hit_modifiers(request, resolution, context, effects):
    """突破一（转化采样少于两枚）：夜魂加持期间普通攻击与下落攻击伤害提升 30%；四命、六命的附加伤害。"""
    apply_c4(request, resolution)
    apply_c6(request, resolution)
    key = own_key(request, resolution.skill)
    if key not in ROLLER and key not in PLUNGES:
        return
    _, member = owner(request)
    state = request.character_states[ID]
    # gcsim：按攻击的夜魂性质判断（夜魂加持中出手的刃轮巡猎在加持结束后命中也享受加成）。
    if member.character.ascension < 1 or not resolution.skill.nightsoul or samplers(request)[0] >= 2:
        return
    resolution.buffs.append(_buff('a1', name=A1_NAME, damage_bonus=A1_BONUS))


def after_hit(request, resolution, context, effects, health_events):
    """突破一（转化采样至少两枚）：夜魂加持期间普攻与下落命中获得 35 点夜魂值（0.1 秒一次）；达到上限时激活全部采样。"""
    key = own_key(request, resolution.skill)
    if not context.hit or (key not in ROLLER and key not in PLUNGES):
        return
    _, member = owner(request)
    state = request.character_states[ID]
    if (member.character.ascension < 1 or not state.blessing or state.nightsoul < .001 or not state.a1_ready
            or samplers(request)[0] < 2):
        return
    state.a1_ready = False
    state_event(effects, 'a1_icd', A1_INTERVAL)
    before = state.nightsoul
    state.nightsoul = min(NIGHTSOUL_MAX, before + A1_NIGHTSOUL)
    generated(effects, ID, state.nightsoul - before)
    record_rule('a1', True, '刃轮巡猎命中获得夜魂值', nightsoul=state.nightsoul)
    if state.nightsoul >= NIGHTSOUL_MAX:
        max_points(request, effects, state, member)


def max_points(request, effects, state, member):
    """夜魂值达到上限：消耗全部夜魂值，激活全部采样 15 秒；突破四触发一次夜魂迸发（14 秒一次）。"""
    consumed(effects, ID, state.nightsoul)
    state.nightsoul = 0
    state.samplers = True
    state_event(effects, 'samplers', DEFINITION.named_parameter('sampler_duration', state.skill_level))
    record_rule('samplers', True, f'夜魂值达到上限，激活{SAMPLER_NAME}')
    if member.character.ascension >= 4 and state.a4_ready:
        state.a4_ready = False
        state_event(effects, 'a4_icd', A4_INTERVAL)
        effects.emitted_events.append(NightsoulBurstEvent(source_id=ID))
        record_rule('a4_burst', True, '夜魂值达到上限，触发夜魂迸发')


def on_event(request, event, effects):
    """突破四：队伍触发夜魂迸发时防御力提升 20%，持续 15 秒。"""
    if not isinstance(event, NightsoulBurstEvent):
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or member.character.ascension < 4:
        return
    state.a4_defense = True
    state_event(effects, 'a4_defense', A4_DURATION)
    record_rule('a4_defense', True, '夜魂迸发：防御力提升', defense=A4_DEFENSE)


# ---- 动作 ------------------------------------------------------------------------------------

def enter_blessing(request, effects, state, member, level):
    state.blessing, state.nightsoul, state.skill_level = True, SKILL_NIGHTSOUL, level
    state_event(effects, 'blessing', time_limit(member, level))
    record_rule('blessing', True, '进入夜魂加持', nightsoul=SKILL_NIGHTSOUL)


def grant_c4(request, effects, state):
    """四命：施放音火锻淬后全队获得荣花之赐（各 6 次，15 秒）。"""
    state.c4 = {m.character.id: C4_STACKS for m in request.party}
    state_event(effects, 'c4', C4_DURATION)
    record_rule('c4_grant', True, f'为全队施加{C4_BUFF_NAME}', stacks=C4_STACKS)


def grant_c6(request, effects):
    """六命：获得永夜的祝福 5 秒（15 秒一次），夜魂加持的时间限制顺延 5 秒。返回是否获得。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if member is None or state is None or cons_of(member) < 6 or not state.blessing or not state.c6_ready:
        return False
    state.c6, state.c6_ready = True, False
    state_event(effects, 'c6', C6_DURATION)
    state_event(effects, 'c6_icd', C6_INTERVAL)
    # gcsim：把夜魂加持的结束时刻改为剩余时间 + 5 秒（期间夜魂值也不消耗，见 battle.py）。
    state_event(effects, 'blessing', C6_DURATION, operation='extend')
    record_rule('c6_grant', True, f'获得{C6_BUFF_NAME}')
    return True


def c6_heal():
    """永夜的祝福：治疗全队，回复量为希诺宁防御力的 120%。"""
    return HealingEffect(target='party', healing=Healing(name=f'{C6_NAME}·{C6_BUFF_NAME}', scaling_stat=ScalingStat.DEFENSE,
                                                         multiplier=C6_HEAL_DEFENSE))


def exit_blessing(request):
    """夜魂加持结束（耗尽、时间限制、退场或再次施放）；返回是否原本处于夜魂加持。永夜的祝福随之结束（gcsim）。"""
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return False
    state.blessing, state.nightsoul, state.c6, state.blessing_expiring = False, 0, False, False
    record_rule('blessing_end', True, '夜魂加持结束')
    return True


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    level = DEFINITION.action_level(request, 'combat1')
    if key in BASIC_ATTACKS:
        damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
        if key in PLUNGES and state.blessing:
            # gcsim：夜魂加持中不能低空下落；高空下落与下坠期间伤害转为具有夜魂性质的岩元素伤害。
            if key == 'low_plunge':
                raise ValueError('Xilonen cannot low_plunge during Nightsoul\'s Blessing')
            damages = [d.model_copy(update={'element': Element.GEO, 'nightsoul': True}) for d in damages]
        elif key.startswith('normal_attack_') and state.blessing:
            raise ValueError('Xilonen uses roller_attack_N during Nightsoul\'s Blessing')
        effects.damages = damages
    elif key in ROLLER:
        if not state.blessing:
            raise ValueError('Blade Roller attacks require Nightsoul\'s Blessing')
        effects.damages = [DEFINITION.damage(key, level, 'final')]
    elif key == 'skill':
        if state.blessing:
            raise ValueError('Recasting the skill ends Nightsoul\'s Blessing: use skill_exit')
        skill_level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('skill', skill_level, 'final')]
        enter_blessing(request, effects, state, member, skill_level)
        if cons_of(member) >= 4:
            grant_c4(request, effects, state)
    elif key == 'skill_exit':
        exit_blessing(request)
        state_event(effects, 'blessing', operation='clear')
    elif key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst', burst_level, 'final')]
        if samplers(request)[0] >= 2:
            interval = (RHYTHM_LAST - RHYTHM_FIRST) / (RHYTHM_TICKS - 1)
            effects.periodic_effects.append(PeriodicEffect(
                effect_id='xilonen.rhythm', source_id=ID, name='欢兴', target='active',
                duration=(RHYTHM_LAST + 1) / 60, interval=interval / 60,
                action=DEFINITION.action('rhythm_heal', burst_level, 'final')))
            record_rule('burst', True, '奏响「欢兴」的律动')
        else:
            effects.damages += [DEFINITION.damage('burst_beat', burst_level, 'final') for _ in range(2)]
            record_rule('burst', True, '奏响「燥烈」的律动')
    elif key == 'rhythm_heal':
        heal_level = DEFINITION.action_level(request, 'combat3')
        effects.healings.append(HealingEffect(target='active', healing=Healing(
            name=f'{BURST_NAME}·欢兴', scaling_stat=ScalingStat.DEFENSE,
            multiplier=DEFINITION.named_parameter('rhythm_heal_def', heal_level) * 100,
            flat=DEFINITION.named_parameter('rhythm_heal_flat', heal_level))))
    else:
        raise ValueError(f'Unsupported Xilonen action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('blessing', 'samplers', 'a1_icd', 'a4_icd', 'a4_defense', 'c4', 'c6', 'c6_icd')


def expire_xilonen(request, key):
    """清除指定状态并返回新请求。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'blessing':
        exit_blessing(request)
    elif key == 'samplers':
        state.samplers = False
    elif key == 'a1_icd':
        state.a1_ready = True
    elif key == 'a4_icd':
        state.a4_ready = True
    elif key == 'a4_defense':
        state.a4_defense = False
    elif key == 'c4':
        state.c4 = {}
    elif key == 'c6':
        state.c6 = False
    elif key == 'c6_icd':
        state.c6_ready = True
    else:
        raise ValueError(f'Unknown Xilonen effect: {key}')
