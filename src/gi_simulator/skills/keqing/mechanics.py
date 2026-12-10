"""刻晴：星斗归位两段与雷暴连斩、天街巡游、抵天雷罚附魔、玉衡之贵与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/keqing.json、constellations/keqing.json；雷楔与附魔的帧持续时间、
一命斩击先后与共用附着冷却、二命触发后才进冷却、六命仅在首段战技刷新等细节参考 gcsim。长按瞄准方向与突破三
探索派遣不模拟。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from .definition import (CHARACTER_ID, DEFINITION, A1_NAME, A4_NAME, C1_NAME, C4_NAME, C6_NAME, INFUSION_NAME,
                         THUNDERCLAP_HITS, BURST_SLASH_HITS, STILETTO_FRAMES, A1_INFUSION_FRAMES, A4_CRIT_RATE,
                         A4_ENERGY_RECHARGE, A4_DURATION, C1_HITS, C4_ATTACK_PERCENT, C4_DURATION,
                         C6_ELECTRO_BONUS, C6_DURATION, ELECTRO_REACTIONS)
from .models import KeqingState

ID = CHARACTER_ID
SOURCE = 'character:keqing'
NORMALS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',),
    'normal_attack_4': ('normal_attack_4_hit_1', 'normal_attack_4_hit_2'),
    'normal_attack_5': ('normal_attack_5',),
}
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
INFUSION_DAMAGE_TYPES = ('normal', 'charged', 'plunge')
C4_REACTIONS = frozenset(Reaction(r) for r in ELECTRO_REACTIONS)
C6_FIELDS = ('c6_normal', 'c6_charged', 'c6_skill', 'c6_burst')
EXPIRY_KEYS = ('stiletto', 'infusion', 'a4', 'c4', *C6_FIELDS)


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'keqing.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, KeqingState())


def own_key(request, skill):
    """刻晴自己造成的伤害段的分量名；其他来源返回 None。"""
    if request.party[request.caster_index].character.id != ID or skill.source is None or skill.source.character_id != ID:
        return None
    return skill.source.key


def _trigger_c6(state, effects, cons, field):
    if cons < 6:
        return
    setattr(state, field, True)
    state_event(effects, field, 'refresh', C6_DURATION)
    record_rule('c6', True, f'{C6_NAME}：{field} 雷元素伤害加成', bonus=C6_ELECTRO_BONUS, duration=C6_DURATION)


# ---- Buff、附魔与反应 ------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破四（暴击率 +15%、充能 +15%）、四命（攻击力 +25%）、六命（每项独立 +6% 雷元素伤害加成）。"""
    state = request.character_states.get(ID)
    own, member = owner(request)
    if state is None or member is None or index != own:
        return []
    cons = cons_of(member)
    result = []
    if state.a4 and member.character.ascension >= 4:
        result.append(_buff('a4', name=A4_NAME, crit_rate=A4_CRIT_RATE, energy_recharge=A4_ENERGY_RECHARGE))
    if state.c4 and cons >= 4:
        result.append(_buff('c4', name=C4_NAME, attack_percent=C4_ATTACK_PERCENT))
    if cons >= 6:
        stacks = sum(bool(getattr(state, field)) for field in C6_FIELDS)
        if stacks:
            result.append(_buff('c6', name=f'{C6_NAME}×{stacks}',
                                elemental_damage_bonus={Element.ELECTRO: C6_ELECTRO_BONUS * stacks}))
    return result


def before_own_hit(request, resolution, context, effects):
    """突破一：雷元素附魔（命中时判断；仅转化物理伤害，可被优先级更高的火元素附魔覆盖）。"""
    skill = resolution.skill
    if own_key(request, skill) is None:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or member.character.ascension < 1 or not state.infusion:
        return
    if skill.damage_type in INFUSION_DAMAGE_TYPES and skill.element == Element.NONE and skill.reaction_damage is None:
        resolution.skill = skill.model_copy(update={'element': Element.ELECTRO})
        record_rule('a1', True, f'{A1_NAME}：{INFUSION_NAME}')


def on_event(request, event, effects):
    """四命：刻晴触发雷元素相关反应后，10 秒内攻击力提升 25%。"""
    if not isinstance(event, ReactionEvent) or event.source_id != ID:
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or cons_of(member) < 4:
        return
    electro = event.reaction in C4_REACTIONS or (
        event.reaction in (Reaction.SWIRL, Reaction.CRYSTALLIZE) and Element.ELECTRO in event.elements)
    if not electro:
        return
    state.c4 = True
    state_event(effects, 'c4', 'refresh', C4_DURATION)
    record_rule('c4', True, f'{C4_NAME}：触发雷元素相关反应，攻击力提升',
                bonus=C4_ATTACK_PERCENT, reaction=event.reaction.value)


# ---- 状态与到期 -------------------------------------------------------------------------------

def expire_keqing(request, key):
    """清除指定状态并返回新请求：stiletto、infusion、a4、c4、c6_normal、c6_charged、c6_skill、c6_burst。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Keqing effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    setattr(state, key, False)
    record_rule('expire', True, f'刻晴状态到期：{key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def _recast_skill(request, member, state, cons, effects):
    level = DEFINITION.action_level(request, 'combat2')
    state.stiletto = False
    state_event(effects, 'stiletto', 'clear')
    damages = []
    if cons >= 1:
        # 一命伤害先于斩击结算，与斩击共用技能附着冷却（gcsim 同）。
        damages.extend(DEFINITION.damage('c1_thundering_might', level, 'final') for _ in range(C1_HITS))
        record_rule('c1', True, f'{C1_NAME}：起点与终点额外雷元素伤害', hits=C1_HITS)
    damages.append(DEFINITION.damage('skill_slash', level, 'final'))
    effects.damages = damages
    if member.character.ascension >= 1:
        state.infusion = True
        state_event(effects, 'infusion', 'refresh', A1_INFUSION_FRAMES / 60)
        record_rule('a1', True, f'{A1_NAME}：获得{INFUSION_NAME}', duration=A1_INFUSION_FRAMES / 60)
    record_rule('skill_recast', True, '星斗归位·再次施放斩击')


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    cons = cons_of(member)
    effects = ActionEffects()
    if key in NORMALS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in NORMALS[key]]
        _trigger_c6(state, effects, cons, 'c6_normal')
    elif key == 'charged_attack':
        normal_level = DEFINITION.action_level(request, 'combat1')
        ca1 = DEFINITION.damage('charged_attack_hit_1', normal_level, 'final')
        ca2 = DEFINITION.damage('charged_attack_hit_2', normal_level, 'final')
        if state.stiletto:
            state.stiletto = False
            state_event(effects, 'stiletto', 'clear')
            skill_level = DEFINITION.action_level(request, 'combat2')
            tc1 = DEFINITION.damage('skill_thunderclap', skill_level, 'final')
            tc2 = DEFINITION.damage('skill_thunderclap', skill_level, 'final')
            # 按命中帧（21, 21, 24, 24）排列：每段重击后紧跟同帧的一段雷暴连斩（与 gcsim 同）。
            effects.damages = [ca1, tc1, ca2, tc2]
            record_rule('thunderclap', True, '清除雷楔并引发雷暴连斩', hits=THUNDERCLAP_HITS)
        else:
            effects.damages = [ca1, ca2]
        _trigger_c6(state, effects, cons, 'c6_charged')
    elif key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final')]
    elif key == 'skill':
        if state.stiletto:
            _recast_skill(request, member, state, cons, effects)
        else:
            level = DEFINITION.action_level(request, 'combat2')
            effects.damages = [DEFINITION.damage('skill_stiletto', level, 'final')]
            state.stiletto = True
            state_event(effects, 'stiletto', 'refresh', STILETTO_FRAMES / 60)
            _trigger_c6(state, effects, cons, 'c6_skill')
            record_rule('skill', True, '投出雷楔', duration=STILETTO_FRAMES / 60)
    elif key == 'skill_recast':
        if not state.stiletto:
            raise ValueError('Keqing skill_recast requires an active Lightning Stiletto')
        _recast_skill(request, member, state, cons, effects)
    elif key == 'skill_hold':
        raise ValueError('Keqing hold aiming is not modeled; use skill')
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        if member.character.ascension >= 4:
            state.a4 = True
            state_event(effects, 'a4', 'refresh', A4_DURATION)
            record_rule('a4', True, f'{A4_NAME}：暴击率与元素充能效率提升',
                        crit_rate=A4_CRIT_RATE, energy_recharge=A4_ENERGY_RECHARGE, duration=A4_DURATION)
        _trigger_c6(state, effects, cons, 'c6_burst')
        effects.damages = [DEFINITION.damage('burst_initial', level, 'final'),
                           *(DEFINITION.damage('burst_slash', level, 'final') for _ in range(BURST_SLASH_HITS)),
                           DEFINITION.damage('burst_final', level, 'final')]
        record_rule('burst', True, '施放天街巡游', hits=len(effects.damages))
    else:
        raise ValueError(f'Unsupported Keqing action: {key}')
    return effects
