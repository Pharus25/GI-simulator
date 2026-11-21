"""菲林斯：幽焰显迹、北国枪阵、夜客致访与雷霆交响、月感电修正与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/flins.json、constellations/flins.json；帧数与本地描述未给出的
时机参考 gcsim。单目标：雷暴云始终在范围内。按本地描述，夜客致访的满辉额外中间段也要求附近存在雷暴云
（gcsim 只判断满辉）。北国枪阵的冷却不受其他效果影响。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.skills import lunar
from .definition import (
    CHARACTER_ID, DEFINITION, SYMPHONY_WINDOW, A1_BONUS, A4_RATIO, A4_CAP, C4_A4_RATIO, C4_A4_CAP, C4_ATTACK,
    LUNAR_BASE_PER_100, LUNAR_BASE_MAX, C1_ENERGY, C1_INTERVAL, C2_WINDOW, C2_SHRED, C2_SHRED_DURATION,
    C6_ELEVATION, C6_PARTY_ELEVATION, FLAME_START_FRAME, A4_NAME, C1_NAME, C2_NAME, C4_NAME, FLAME_NAME,
)
from .models import FlinsState

ID = CHARACTER_ID
SOURCE = 'character:flins'
LC = Reaction.LUNAR_CHARGED
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',),
    'normal_attack_4': ('normal_attack_4',) * 2,
    'normal_attack_5': ('normal_attack_5',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
FLAME_ATTACKS = {
    'flame_normal_attack_1': ('flame_normal_attack_1',),
    'flame_normal_attack_2': ('flame_normal_attack_2',),
    'flame_normal_attack_3': ('flame_normal_attack_3',),
    'flame_normal_attack_4': ('flame_normal_attack_4',) * 2,
    'flame_normal_attack_5': ('flame_normal_attack_5',),
    'flame_charged_attack': ('flame_charged_attack',),
}
MIDDLE_HITS, GLEAM_MIDDLE_HITS = 2, 2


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'flins.{key}', operation=operation, duration=duration))


def lunar_skill(key, level=None, level_mode='final'):
    return DEFINITION.damage(key, level, level_mode).model_copy(update={'reaction_damage': LC})


def gleam(request):
    """队伍月兆为「月兆·满辉」。"""
    return lunar.moonsign_level(request) >= 2


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, FlinsState())
    if not isinstance(state, FlinsState):
        raise ValueError('Invalid Flins state')
    if state.c2_pending and cons_of(member) < 2:
        raise ValueError("Flins's Devil's Wall strike requires constellation 2")


def reaction_capabilities(request):
    """月兆祝赐：队伍的感电转为月感电；菲林斯计为月兆角色。"""
    return lunar.capabilities(ID, {LC})


# ---- 幽焰显迹与北国枪阵 ---------------------------------------------------------------------

def enter_flame(effects, state, level):
    state.flame, state.skill_level = True, level
    duration = DEFINITION.named_parameter('flame_duration', level) + FLAME_START_FRAME / 60
    record_rule('flame', True, f'进入{FLAME_NAME}', duration=duration, level=level)
    state_event(effects, 'flame', 'refresh', duration)


def leave_field(request):
    """菲林斯离场：结束幽焰显迹与雷霆交响窗口，返回新请求（按帧战斗在切人时自动执行）。"""
    request = request.model_copy(deep=True)
    leave_field_in_place(request)
    return request


def leave_field_in_place(request):
    state = request.character_states.get(ID)
    if state is None or not state.flame:
        return
    state.flame = state.symphony_ready = False
    record_rule('expire', True, '菲林斯离场，幽焰显迹结束')


def spearstorm(effects, state, member):
    effects.damages.append(DEFINITION.damage('spearstorm', state.skill_level, 'final'))
    state.symphony_ready = True
    record_rule('spearstorm', True, '北国枪阵：元素爆发替换为雷霆交响', window=SYMPHONY_WINDOW)
    state_event(effects, 'symphony', 'refresh', SYMPHONY_WINDOW)
    if cons_of(member) >= 2:
        state.c2_pending = True
        record_rule('c2', True, '北国枪阵后，下一次普攻命中追加月感电伤害', window=C2_WINDOW)
        state_event(effects, 'c2', 'refresh', C2_WINDOW)


# ---- 命中 --------------------------------------------------------------------------------

def after_own_hit(request, resolution, context, effects, health_events):
    """二命：北国枪阵后下一次普攻命中追加直接月感电；满辉时菲林斯在场的雷元素攻击降低敌人雷抗。"""
    skill = resolution.skill
    if (request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.character_id != ID or not context.hit):
        return
    index, member = owner(request)
    state = request.character_states[ID]
    if cons_of(member) < 2:
        return
    if state.c2_pending and skill.damage_type == 'normal':
        state.c2_pending = False
        state_event(effects, 'c2', 'clear')
        record_rule('c2', True, '普攻命中，追加月感电伤害')
        effects.followups.append(FollowupAction(source_id=ID, reason=C2_NAME, phase='after_hit',
                                                skill=lunar_skill('c2_strike')))
    if skill.element == Element.ELECTRO and request.active_index == index and gleam(request):
        record_rule('c2_shred', True, '满辉：雷元素攻击降低敌人雷元素抗性', shred=C2_SHRED)
        effects.applied_effects.append(AppliedEffect(
            effect_id='flins.c2_shred', source_id=ID, target='enemy', duration=C2_SHRED_DURATION,
            origin=origin('c2_shred'),
            buff=_buff('c2_shred', name=f'{C2_NAME}·满辉', elemental_resistance_shred={Element.ELECTRO: C2_SHRED})))


# ---- 月感电修正与命座 ---------------------------------------------------------------------

def prepare_reaction_damage(request, damage, effects):
    """月感电（含直接月感电）：月兆祝赐基础伤害、突破一满辉增伤、六命擢升，按贡献者修正。"""
    if damage.reaction != LC:
        return
    index, member = owner(request)
    if member is None:
        return
    cons = cons_of(member)
    full = gleam(request)
    base = lunar.base_bonus(resolve_member_stats(request, index)['attack'], 100, LUNAR_BASE_PER_100, LUNAR_BASE_MAX)
    for contribution in damage.contributors:
        own = contribution.source_id == ID
        bonus = A1_BONUS if own and full and member.character.ascension >= 1 else 0
        elevation = (C6_ELEVATION if own else 0) + (C6_PARTY_ELEVATION if full else 0) if cons >= 6 else 0
        contribution.modifiers.append(ReactionModifier(name='菲林斯·月感电修正', reactions={LC},
                                                       base_damage_bonus=base, damage_bonus=bonus, elevation=elevation))
        record_rule('lunar_base', True, '月感电反应修正', contributor=contribution.source_id,
                    base_damage_bonus=base, damage_bonus=bonus, elevation=elevation)


def on_event(request, event, effects):
    """一命：队伍触发月感电反应时恢复元素能量（5.5 秒一次）。"""
    if not isinstance(event, ReactionEvent) or event.reaction != LC:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or cons_of(member) < 1:
        return
    if not state.c1_ready:
        record_rule('c1', False, '一命回能限频中')
        return
    state.c1_ready = False
    state_event(effects, 'c1_icd', 'refresh', C1_INTERVAL)
    record_rule('c1', True, '触发月感电，恢复元素能量', energy=C1_ENERGY)
    effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                             amount=C1_ENERGY, reason=C1_NAME))


def collect_buffs(request, index):
    """突破四按攻击力换算元素精通；四命攻击力并强化突破四。只读，只作用于菲林斯自身。"""
    own_index, member = owner(request)
    if member is None or index != own_index:
        return []
    cons = cons_of(member)
    result = []
    if cons >= 4:
        result.append(_buff('c4', name=C4_NAME, attack_percent=C4_ATTACK))
    if member.character.ascension >= 4:
        ratio, cap = (C4_A4_RATIO, C4_A4_CAP) if cons >= 4 else (A4_RATIO, A4_CAP)
        result.append(_buff('a4', name=A4_NAME, conversions=[
            StatConversion(source='attack', target='elemental_mastery', ratio=ratio / 100, cap=cap)]))
    return result


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('flame', 'symphony', 'c2', 'c1_icd')


def expire_flins(request, key):
    """结束指定状态并返回新请求：flame、symphony、c2，或 c1_icd（恢复就绪）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'flame':
        state.flame = state.symphony_ready = False
    elif key == 'symphony':
        state.symphony_ready = False
    elif key == 'c2':
        state.c2_pending = False
    elif key == 'c1_icd':
        state.c1_ready = True
    else:
        raise ValueError(f'Unknown Flins effect: {key}')
    record_rule('expire', True, f'菲林斯状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def burst_middle_count(request, state):
    extra = gleam(request) and state.thundercloud
    return MIDDLE_HITS + (GLEAM_MIDDLE_HITS if extra else 0)


def symphony_hits(request, state):
    return 2 if gleam(request) and state.thundercloud else 1


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Flins actions require Flins as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        if state.flame:
            raise ValueError(f'Flins cannot use {key} during Manifest Flame; use flame_* attacks')
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key in FLAME_ATTACKS:
        if not state.flame:
            raise ValueError('Manifest Flame attacks require the Manifest Flame form')
        effects.damages = [DEFINITION.damage(name, state.skill_level, 'final') for name in FLAME_ATTACKS[key]]
    elif key == 'skill':
        if state.flame:
            raise ValueError('During Manifest Flame the Elemental Skill is Northland Spearstorm (skill_spearstorm)')
        enter_flame(effects, state, DEFINITION.action_level(request, 'combat2'))
    elif key == 'skill_spearstorm':
        if not state.flame:
            raise ValueError('Northland Spearstorm requires the Manifest Flame form')
        spearstorm(effects, state, member)
    elif key == 'burst':
        if state.symphony_ready:
            raise ValueError('After Northland Spearstorm the Elemental Burst is Thunderous Symphony (burst_symphony)')
        level = DEFINITION.action_level(request, 'combat3')
        middle = burst_middle_count(request, state)
        effects.damages = [DEFINITION.damage('burst_initial', level, 'final'),
                           *(lunar_skill('burst_middle', level) for _ in range(middle)),
                           lunar_skill('burst_final', level)]
        record_rule('burst', True, '夜客致访', middle_hits=middle)
    elif key == 'burst_symphony':
        if not state.symphony_ready:
            raise ValueError('Thunderous Symphony requires a Northland Spearstorm within 6 seconds')
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [lunar_skill('symphony', level)]
        if symphony_hits(request, state) > 1:
            effects.damages.append(lunar_skill('symphony_extra', level))
        state.symphony_ready = False
        state_event(effects, 'symphony', 'clear')
        record_rule('symphony', True, '雷霆交响', hits=len(effects.damages))
    else:
        raise ValueError(f'Unsupported Flins action: {key}')
    return effects
