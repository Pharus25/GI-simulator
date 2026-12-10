"""阿罗夏：伏袭霆击与弋猎印记、猎者之准、守猎进踞的轰霆猎场与图加林、突破天赋、星赴险域与命座规则；不推进时钟、
不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/alyosha.json、constellations/alyosha.json；印记的结算时机、二命的施加
方式、突破四的充能计法与星赴险域的作用范围参考 gcsim。单目标：弋猎印记记在 ``AlyoshaState.mark``。显式接口中印记在
命中时结算；按帧战斗由适配器（battle.py）在命中后 6 帧结算，并安排轰霆猎场与图加林的后台动作。
"""
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin
from .definition import (
    CHARACTER_ID, DEFINITION, A1_HEAL_ATTACK, A4_PER_ER, A4_MAX, STELLAR_BONUS, C2_DURATION, C4_HEAL_ATTACK, C6_STACKS,
    C6_MASTERY, A1_NAME, A4_NAME, C4_NAME, C6_NAME, MARK_NAME, PRECISION_NAME, RADIANCE_NAME, TUGARIN_NAME,
)
from .models import AlyoshaInputs, AlyoshaState

ID = CHARACTER_ID
SOURCE = 'character:alyosha'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    'normal_attack_4': ('normal_attack_4',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
SKILL_COMPONENTS = {'skill': 'skill_press', 'skill_hold': 'skill_hold'}
# 命中后结算弋猎印记的分量：True 表示可以施加印记，False 只激活已有印记（图加林）。
MARK_SOURCES = {'normal_attack_4': True, 'skill_press': True, 'skill_hold': True, 'tugarin': False}
EXPIRY_KEYS = ('mark', 'precision', 'field')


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'alyosha.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, AlyoshaState())
    if state.precision > max_precision(member):
        raise ValueError(f"Alyosha's {PRECISION_NAME} stacks beyond 1 require constellation 6")


def max_precision(member):
    return C6_STACKS if cons_of(member) >= 6 else 1


# ---- 弋猎印记与猎者之准 --------------------------------------------------------------------

def mark_hit(state, member, can_apply, effects):
    """一次结算：敌人已有弋猎印记时移除印记，获得猎者之准（未处于猎者之准时从 0 层开始，六命至多 2 层）；否则在
    ``can_apply`` 时施加印记。返回 'activated'、'applied' 或 None。"""
    if state.mark:
        state.mark = False
        state.precision = min(state.precision + 1, max_precision(member))
        duration = DEFINITION.named_parameter('precision_duration', state.skill_level)
        record_rule('mark', True, f'激活{MARK_NAME}，获得{PRECISION_NAME}', stacks=state.precision, duration=duration)
        state_event(effects, 'mark', 'clear')
        state_event(effects, 'precision', 'refresh', duration)
        return 'activated'
    if not can_apply:
        return None
    apply_mark(state, effects, '命中')
    return 'applied'


def apply_mark(state, effects, reason):
    duration = DEFINITION.named_parameter('mark_duration', state.skill_level)
    state.mark = True
    record_rule('mark', True, f'对敌人施加{MARK_NAME}', reason=reason, duration=duration)
    state_event(effects, 'mark', 'refresh', duration)


def mark_source(request, skill):
    """本次命中是否结算弋猎印记：返回可否施加（True / False），不结算时为 None。"""
    source = skill.source
    if (request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID):
        return None
    return MARK_SOURCES.get(source.key)


def after_hit(request, resolution, context, effects, health_events):
    """显式接口：普攻第四段、战技与图加林命中时立即结算弋猎印记（按帧战斗延后 6 帧，由适配器结算）。"""
    if not context.hit:
        return
    can_apply = mark_source(request, resolution.skill)
    if can_apply is None:
        return
    inputs = request.character_inputs.get(ID) or AlyoshaInputs()
    if inputs.defer:
        return
    _, member = owner(request)
    mark_hit(request.character_states[ID], member, can_apply, effects)


# ---- 守猎进踞 ----------------------------------------------------------------------------

def burst_duration(member, level):
    return DEFINITION.named_parameter('burst_duration', level) + (C2_DURATION if cons_of(member) >= 2 else 0)


def field_effects(request, effects, state, member):
    """轰霆猎场：一次雷元素范围伤害；二命时随后为敌人施加弋猎印记（不激活已有印记，gcsim）。"""
    effects.damages = [DEFINITION.damage('field', DEFINITION.action_level(request, 'combat3'), 'final')]
    if cons_of(member) >= 2:
        apply_mark(state, effects, '二命：轰霆猎场')


def health_ratio(request, index):
    health = request.health_states.get(request.party[index].character.id)
    return 1.0 if health is None else health.current / health.maximum


def lowest_health_index(request, own_index):
    """生命值百分比最低的角色：从阿罗夏开始，只有严格更低时才替换（gcsim 同；未跟踪生命值视为全满）。"""
    lowest, ratio = own_index, health_ratio(request, own_index)
    for index in range(len(request.party)):
        if health_ratio(request, index) < ratio:
            lowest, ratio = index, health_ratio(request, index)
    return lowest


def tugarin_effects(request, effects, member, own_index):
    """图加林撕咬：雷元素伤害；突破一治疗当前场上角色，四命治疗生命值百分比最低的角色。"""
    effects.damages = [DEFINITION.damage('tugarin', DEFINITION.action_level(request, 'combat3'), 'final')]
    if member.character.ascension >= 1:
        record_rule('a1', True, f'{TUGARIN_NAME}攻击，治疗当前场上角色', ratio=A1_HEAL_ATTACK)
        effects.healings.append(HealingEffect(
            healing=Healing(name=f'{A1_NAME}·{TUGARIN_NAME}治疗', multiplier=A1_HEAL_ATTACK), target='active'))
    if cons_of(member) >= 4:
        target = lowest_health_index(request, own_index)
        record_rule('c4', True, f'{TUGARIN_NAME}攻击，治疗生命值百分比最低的角色',
                    target=request.party[target].character.id, ratio=C4_HEAL_ATTACK)
        effects.healings.append(HealingEffect(
            healing=Healing(name=f'{C4_NAME}·{TUGARIN_NAME}治疗', multiplier=C4_HEAL_ATTACK),
            target='member', target_index=target))


# ---- 常驻属性与反应修正 -------------------------------------------------------------------

def collect_buffs(request, index):
    """猎者之准（当前场上角色攻击力，六命 2 层时元素精通）与突破四（阿罗夏战技与爆发伤害，引擎按充能换算）。只读。"""
    own_index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return []
    result = []
    if index == own_index and member.character.ascension >= 4:
        result.append(_buff('a4', name=A4_NAME, damage_types=['skill', 'burst'], conversions=[StatConversion(
            source='energy_recharge', target='damage_bonus', ratio=A4_PER_ER, cap=A4_MAX / 100)]))
    if state.precision and index == request.active_index:
        ratio = DEFINITION.named_parameter('precision_attack', state.skill_level) * 100 * state.precision
        result.append(_buff('precision', name=f'{PRECISION_NAME}×{state.precision}', attack_percent=ratio))
        if state.precision >= C6_STACKS:
            result.append(_buff('c6', name=f'{C6_NAME}·{PRECISION_NAME}', elemental_mastery=C6_MASTERY))
    return result


def prepare_reaction_damage(request, damage, effects):
    """星赴险域：阿罗夏处于辉映·星超导与猎者之准时，当前场上角色贡献的星超导反应伤害提升（每层）。"""
    if damage.reaction != Reaction.STELLAR_CONDUCT:
        return
    state = request.character_states.get(ID)
    if state is None or not state.precision or state.radiance != 'stellar_conduct':
        return
    active = request.party[request.active_index].character.id
    bonus = STELLAR_BONUS * state.precision
    for contribution in damage.contributors:
        if contribution.source_id != active:
            continue
        contribution.modifiers.append(ReactionModifier(
            name=f'{RADIANCE_NAME}·{PRECISION_NAME}', reactions={Reaction.STELLAR_CONDUCT}, damage_bonus=bonus))
        record_rule('stellar', True, '辉映·星超导：场上角色星超导反应伤害提升', contributor=active, bonus=bonus)


# ---- 到期 ---------------------------------------------------------------------------------

def expire_alyosha(request, key):
    """结束指定状态并返回新请求：mark、precision 或 field。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Alyosha effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'mark':
        state.mark = False
    elif key == 'precision':
        state.precision = 0
    else:
        state.field = False
    record_rule('expire', True, '状态结束', effect=key)


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    own_index, member = owner(request)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in SKILL_COMPONENTS or request.party[request.caster_index].talents is not None:
        state.skill_level = DEFINITION.action_level(request, 'combat2')
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key in SKILL_COMPONENTS:
        effects.damages = [DEFINITION.damage(SKILL_COMPONENTS[key], state.skill_level, 'final')]
    elif key == 'burst':
        duration = burst_duration(member, DEFINITION.action_level(request, 'combat3'))
        state.field = True
        record_rule('burst', True, f'召唤{TUGARIN_NAME}，生成轰霆猎场', duration=duration)
        state_event(effects, 'field', 'refresh', duration)
    elif key == 'field_tick':
        field_effects(request, effects, state, member)
    elif key == 'tugarin':
        tugarin_effects(request, effects, member, own_index)
    else:
        raise ValueError(f'Unsupported Alyosha action: {key}')
    return effects
