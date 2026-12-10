"""蓝砚：凤缕随翦舞的突进、元素转化与凤缕护盾、翦月环、鹍弦踏月出与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/lanyan.json、constellations/lanyan.json；帧数与转化顺序参考 gcsim。
显式接口中施放战技即接触敌人、转化元素并唤出护盾（转化元素由 ``LanyanInputs.absorb`` 提供）；按帧战斗由适配器
（battle.py）在突进接触的帧调用 ``dash_contact``，并在护盾存在期间按二命恢复护盾。
"""
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.base import parse_element
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ShieldEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (
    CHARACTER_ID, DEFINITION, A4_BURST_MASTERY, A4_RING_MASTERY, C2_RESTORE, C4_DURATION, C4_MASTERY, CHARGED_HITS,
    BURST_HITS, RING_HITS, C1_NAME, C4_NAME, A4_NAME, SHIELD_NAME, RING_NAME,
)
from .models import LanyanInputs, LanyanState

ID = CHARACTER_ID
SOURCE = 'character:lanyan'
SHIELD_KEY = f'character:{ID}'
BASIC = {'normal_attack_1': ('normal_attack_1',),
         'normal_attack_2': ('normal_attack_2_hit_1', 'normal_attack_2_hit_2'),
         'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
         'normal_attack_4': ('normal_attack_4',),
         'charged_attack': ('charged_attack',) * CHARGED_HITS,
         'plunge_collision': ('plunge_collision',), 'low_plunge': ('low_plunge',), 'high_plunge': ('high_plunge',)}
RING_KEYS = ('ring', 'ring_absorbed')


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


def initialize_state(request):
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, LanyanState())


def own_stats(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)


# ---- 凤缕护盾 -------------------------------------------------------------------------------

def shield_absorption(request, state):
    """凤缕护盾的完整吸收量：攻击力 × 比例 + 固定值（施放战技时的等级，当前攻击力）。"""
    return (DEFINITION.named_parameter('shield_attack', state.skill_level) * own_stats(request)['attack']
            + DEFINITION.named_parameter('shield_flat', state.skill_level))


def shield_event(request, effects, state, *, absorption=None, duration=None, element=None):
    """唤出（或以给定吸收量重新登记）凤缕护盾：保护当前场上角色，元素为转化结果，默认风元素。"""
    effects.emitted_events.append(ShieldEvent(
        source_id=ID, element=element or state.absorbed or 'anemo',
        target_id=request.party[request.active_index].character.id,
        absorption=shield_absorption(request, state) if absorption is None else absorption,
        duration=DEFINITION.named_parameter('shield_duration', state.skill_level) if duration is None else duration))


def absorb_element(member, present):
    """突破一：突进接触时周围的火、水、雷、冰元素（按此优先顺序）转化护盾与翦月环；未突破或没有时为 None。"""
    from .definition import ABSORB_ELEMENTS
    if member.character.ascension < 1:
        return None
    return next((element for element in ABSORB_ELEMENTS if element in present), None)


def dash_contact(state, member, present):
    """突进接触敌人：向后腾跃（下一次普攻或战技抛出翦月环），并按突破一记录转化元素。"""
    state.leap_back = True
    state.absorbed = absorb_element(member, present)
    record_rule('a1', state.absorbed is not None,
                f'{SHIELD_NAME}转化为{state.absorbed}元素' if state.absorbed else f'{SHIELD_NAME}未发生元素转化',
                element=state.absorbed)


def restore_shield(request, effects, state, current, remaining_frames):
    """二命：凤缕护盾恢复 40% 完整吸收量，至多恢复至完整吸收量；元素与到期时间不变（gcsim restoreShield）。

    ``current`` 为现有护盾（剩余吸收量 ``hp``、元素 ``element``），``remaining_frames`` 为距到期的帧数。"""
    full = shield_absorption(request, state)
    amount = min(current.hp + full * C2_RESTORE / 100, full)
    # 按帧登记时持续时间向上取整：减去极小量，到期帧与原护盾相同。
    shield_event(request, effects, state, absorption=amount, duration=(remaining_frames - 1e-6) / 60,
                 element=current.element)
    record_rule('c2', True, f'恢复{SHIELD_NAME}吸收量', previous=current.hp, absorption=amount, full=full)
    return amount


# ---- 动作 ---------------------------------------------------------------------------------

def cast_skill(request, effects, state, member):
    """施放凤缕随翦舞：重置腾跃与转化；未延后时立即接触敌人并唤出护盾（按帧战斗由适配器在第 7 帧起安排）。"""
    state.skill_level = DEFINITION.action_level(request, 'combat2')
    state.leap_back, state.absorbed = False, None
    inputs = request.character_inputs.get(ID) or LanyanInputs()
    if inputs.defer_contact:
        return
    dash_contact(state, member, {inputs.absorb} if inputs.absorb else set())
    shield_event(request, effects, state)


def ring_damages(state, member, level):
    """翦月环的伤害段，顺序与按帧战斗的命中帧一致：按段排列，每段先本体、再一命的额外一枚，
    每枚先风元素、再转化元素（突破一）；同帧命中的先后与 gcsim 的入队顺序相同。"""
    absorbed = state.absorbed if member.character.ascension >= 1 else None
    rings = 2 if absorbed is not None and cons_of(member) >= 1 else 1
    ring = DEFINITION.damage('ring', level, 'final')
    mixed = None
    if absorbed is not None:
        mixed = DEFINITION.damage('ring_absorbed', level, 'final')
        mixed = mixed.model_copy(update={'element': parse_element(absorbed)})
    damages = []
    for _ in range(RING_HITS):
        for _ in range(rings):
            damages.append(ring)
            if mixed is not None:
                damages.append(mixed)
    return damages


def cast_ring(request, effects, state, member):
    """腾跃时抛出翦月环（结束腾跃）；一命在转化后额外抛出一枚。记录突破四使用的元素精通。"""
    if not state.leap_back:
        raise ValueError(f'{RING_NAME} requires the leap from {SHIELD_NAME} (cast skill first)')
    state.leap_back = False
    state.ring_mastery = own_stats(request)['elemental_mastery']
    level = DEFINITION.action_level(request, 'combat2')
    effects.damages = ring_damages(state, member, level)
    if state.absorbed is not None and member.character.ascension >= 1 and cons_of(member) >= 1:
        record_rule('c1', True, f'额外抛出一枚{RING_NAME}')


def cast_burst(request, effects, state, member):
    state.burst_mastery = own_stats(request)['elemental_mastery']
    level = DEFINITION.action_level(request, 'combat3')
    effects.damages = [DEFINITION.damage('burst', level, 'final') for _ in range(BURST_HITS)]
    if cons_of(member) >= 4:
        record_rule('c4', True, '全队元素精通提升', mastery=C4_MASTERY)
        # 施放时立即生效（gcsim 同）；突破四的伤害值提升已在此前按施放时的元素精通记录，不含本次加成。
        for index in range(len(request.party)):
            effect = AppliedEffect(
                effect_id='lanyan.c4', source_id=ID, target='member', target_index=index, duration=C4_DURATION,
                origin=origin('c4'), buff=_buff('c4', name=C4_NAME, elemental_mastery=C4_MASTERY))
            effects.immediate_effects.append(effect)
            effects.applied_effects.append(effect)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC[key]]
    elif key == 'skill':
        cast_skill(request, effects, state, member)
    elif key == 'ring':
        cast_ring(request, effects, state, member)
    elif key == 'burst':
        cast_burst(request, effects, state, member)
    else:
        raise ValueError(f'Unsupported Lanyan action: {key}')
    return effects


# ---- 命中前修正 -------------------------------------------------------------------------------

def apply_hit_modifiers(request, resolution, context, effects):
    """突破四：翦月环与爆发的伤害值提升（抛出 / 施放时元素精通的 309% / 774%）。"""
    skill = resolution.skill
    source = skill.source
    if source is None or source.character_id != ID or source.key not in (*RING_KEYS, 'burst'):
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or member.character.ascension < 4:
        return
    ring = source.key in RING_KEYS
    bonus = (A4_RING_MASTERY if ring else A4_BURST_MASTERY) / 100 * (state.ring_mastery if ring else state.burst_mastery)
    if bonus <= 0:
        return
    resolution.additive_base_damage += bonus
    resolution.modifier_usages.append(BuffUsage(
        name=A4_NAME, origin=origin('a4'), recipient_id=ID, values={'additive_base_damage': bonus},
        category='modifier'))
