"""纳西妲：蕴种印、灭净三业、摩耶之殿、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/nahida.json、constellations/nahida.json；帧数、灭净三业附着与延迟参考
gcsim。单目标：只有一名敌人可带蕴种印，纳西妲与当前场上角色始终位于摩耶之殿中。突破一取施放时队伍面板的最高精通。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (
    CHARACTER_ID, DEFINITION, A1_RATIO, A1_CAP, A4_THRESHOLD, A4_BONUS_PER_EM, A4_BONUS_MAX, A4_CRIT_PER_EM,
    A4_CRIT_MAX, C2_FIXED_CRIT_RATE, C2_FIXED_CRIT_DAMAGE, C2_DEFENSE_SHRED, C2_SHRED_DURATION, C2_LUNAR_CRIT_RATE,
    C2_LUNAR_CRIT_DAMAGE, C4_MASTERY, C6_MASTERY_RATIO, C6_DURATION, C6_MAX, C6_INTERVAL, SEED_NAME, KARMA_NAME,
    SHRINE_NAME, A1_NAME, A4_NAME, C2_NAME, C4_NAME, C6_NAME,
)
from .models import NahidaState

ID = CHARACTER_ID
SOURCE = 'character:nahida'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4', 'charged_attack',
                 'plunge_collision', 'low_plunge', 'high_plunge')
BLOOM_DAMAGE = frozenset({Reaction.BLOOM, Reaction.HYPERBLOOM, Reaction.BURGEON})
CORE_REACTIONS = frozenset({Reaction.HYPERBLOOM, Reaction.BURGEON})
C2_CRIT_REACTIONS = frozenset({Reaction.BURNING, *BLOOM_DAMAGE})
C2_QUICKEN = frozenset({Reaction.QUICKEN, Reaction.AGGRAVATE, Reaction.SPREAD})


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'nahida.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, NahidaState())


def element_counts(request, member):
    """摩耶之殿：队伍中火 / 雷 / 水角色数（一命各加 1），至多 2。"""
    extra = 1 if cons_of(member) >= 1 else 0
    def count(element):
        return min(2, sum(m.character.element == element for m in request.party) + extra)
    return count(Element.PYRO), count(Element.ELECTRO), count(Element.HYDRO)


def karma_interval(state):
    interval = DEFINITION.named_parameter('tri_karma_interval', state.skill_level)
    if state.shrine and state.electro:
        interval -= DEFINITION.named_parameter(f'electro_reduction_{state.electro}', state.burst_level)
    return interval


# ---- 灭净三业 --------------------------------------------------------------------------------

def seeded(state):
    """敌人的蕴种印是否已生效。战技先结算伤害与反应、再施加蕴种印（gcsim 在命中回调中施加），本次命中自身触发的反应不算。"""
    return state is not None and state.seed and not state.seed_pending


def trigger_karma(request, effects, reason):
    state = request.character_states.get(ID)
    if not seeded(state):
        return
    if not state.karma_ready:
        record_rule('tri_karma', False, f'{KARMA_NAME}间隔未就绪')
        return
    state.karma_ready = False
    interval = karma_interval(state)
    state_event(effects, 'karma_icd', 'refresh', interval)
    record_rule('tri_karma', True, f'{reason}，释放{KARMA_NAME}', interval=interval)
    effects.followups.append(FollowupAction(source_id=ID, reason=KARMA_NAME, phase='after_hit',
                                            skill=DEFINITION.damage('tri_karma', state.skill_level, 'final')))


def on_event(request, event, effects):
    # gcsim 订阅全部反应事件，燃烧只在开始时发出 OnBurning。
    if not isinstance(event, ReactionEvent) or event.ongoing:
        return
    # 超绽放、烈绽放由雷 / 火触发草原核，反应对象不是敌人（gcsim 的事件目标为草原核），只在其伤害命中敌人时触发。
    if event.reaction not in CORE_REACTIONS:
        trigger_karma(request, effects, f'对{SEED_NAME}敌人触发{event.reaction.value}')
    state = request.character_states.get(ID)
    _, member = owner(request)
    if seeded(state) and event.reaction in C2_QUICKEN and cons_of(member) >= 2:
        record_rule('c2', True, '激化类反应，敌人防御力降低', shred=C2_DEFENSE_SHRED)
        effects.applied_effects.append(AppliedEffect(
            effect_id='nahida.c2_defense', source_id=ID, target='enemy', duration=C2_SHRED_DURATION,
            origin=origin('c2'), buff=_buff('c2', name=f'{C2_NAME}·减防', defense_shred=C2_DEFENSE_SHRED)))


def on_reaction_damage(request, event, effects):
    if event.result.breakdown.reaction in BLOOM_DAMAGE:
        trigger_karma(request, effects, '草原核伤害命中')


def prepare_reaction_damage(request, damage, effects):
    """二命：蕴种印敌人受到的燃烧 / 绽放类反应可暴击，月绽放暴击提升。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or not state.seed or cons_of(member) < 2:
        return
    if damage.reaction in C2_CRIT_REACTIONS:
        fields = dict(fixed_crit_rate=C2_FIXED_CRIT_RATE, fixed_crit_damage=C2_FIXED_CRIT_DAMAGE)
    elif damage.reaction == Reaction.LUNAR_BLOOM:
        fields = dict(crit_rate=C2_LUNAR_CRIT_RATE, crit_damage=C2_LUNAR_CRIT_DAMAGE)
    else:
        return
    for contribution in damage.contributors:
        contribution.modifiers.append(ReactionModifier(name=C2_NAME, reactions={damage.reaction}, **fields))


# ---- 命中 ---------------------------------------------------------------------------------

def own_key(request, skill):
    if request.party[request.caster_index].character.id != ID or skill.source is None:
        return None
    return skill.source.key if skill.source.character_id == ID else None


def apply_hit_modifiers(request, resolution, context, effects):
    key = own_key(request, resolution.skill)
    if key not in ('tri_karma', 'c6_karma'):
        return
    index, member = owner(request)
    state = request.character_states[ID]
    em = resolve_member_stats(request, index)['elemental_mastery']
    ratio = (DEFINITION.named_parameter('tri_karma_mastery', state.skill_level) if key == 'tri_karma'
             else C6_MASTERY_RATIO / 100)
    resolution.additive_base_damage += ratio * em
    resolution.modifier_usages.append(BuffUsage(name=f'{KARMA_NAME}·元素精通', origin=origin('tri_karma'),
        recipient_id=ID, values={'additive_base_damage': ratio * em}, category='modifier'))
    if key != 'tri_karma':
        return
    fields = {}
    if state.shrine and state.pyro:
        fields['damage_bonus'] = DEFINITION.named_parameter(f'pyro_bonus_{state.pyro}', state.burst_level) * 100
    if member.character.ascension >= 4 and em > A4_THRESHOLD:
        fields['damage_bonus'] = fields.get('damage_bonus', 0) + min(A4_BONUS_MAX, (em - A4_THRESHOLD) * A4_BONUS_PER_EM)
        fields['crit_rate'] = min(A4_CRIT_MAX, (em - A4_THRESHOLD) * A4_CRIT_PER_EM)
    if fields:
        resolution.buffs.append(_buff('a4', name=f'{KARMA_NAME}·增伤', **fields))


def after_hit(request, resolution, context, effects, health_events):
    """战技命中施加蕴种印；六命普攻 / 重击命中释放业障除。"""
    if not context.hit:
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return
    key = own_key(request, resolution.skill)
    if key in ('skill_press', 'skill_hold'):
        state.seed = True
        duration = DEFINITION.named_parameter('seed_duration', state.skill_level)
        record_rule('seed', True, f'施加{SEED_NAME}', duration=duration)
        state_event(effects, 'seed', 'refresh', duration)
    elif key in ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4', 'charged_attack'):
        if cons_of(member) >= 6 and state.c6_active and state.seed and state.c6_ready and state.c6_count < C6_MAX:
            state.c6_count += 1
            state.c6_ready = False
            state_event(effects, 'c6_icd', 'refresh', C6_INTERVAL)
            record_rule('c6', True, '普攻或重击命中，释放灭净三业·业障除', count=state.c6_count)
            effects.followups.append(FollowupAction(source_id=ID, reason=C6_NAME, phase='after_hit',
                                                    skill=DEFINITION.damage('c6_karma', level_mode='final')))


# ---- Buff ---------------------------------------------------------------------------------

def collect_buffs(request, index):
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if state is None or member is None:
        return []
    result = []
    if state.shrine and state.a1_mastery and index == request.active_index:
        # Extra 属性（gcsim 同；KQM 实测赤沙之杖、波乱、圣显之钥等换算不计入）。
        result.append(_buff('a1', name=A1_NAME, elemental_mastery=state.a1_mastery, extra=True))
    if index == own_index and state.seed and cons_of(member) >= 4:
        result.append(_buff('c4', name=C4_NAME, elemental_mastery=C4_MASTERY))
    return result


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('seed', 'shrine', 'karma_icd', 'c6', 'c6_icd')


def expire_nahida(request, key):
    """结束指定状态并返回新请求：seed、shrine、c6，或 karma_icd / c6_icd（恢复就绪）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'seed':
        state.seed = False
    elif key == 'shrine':
        state.shrine, state.a1_mastery = False, 0
    elif key == 'karma_icd':
        state.karma_ready = True
    elif key == 'c6':
        state.c6_active = False
    elif key == 'c6_icd':
        state.c6_ready = True
    else:
        raise ValueError(f'Unknown Nahida effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def open_shrine(request, effects, state, member, level):
    state.shrine, state.burst_level = True, level
    state.pyro, state.electro, state.hydro = element_counts(request, member)
    duration = DEFINITION.named_parameter('shrine_duration', level)
    if state.hydro:
        duration += DEFINITION.named_parameter(f'hydro_extension_{state.hydro}', level)
    state.a1_mastery = 0
    if member.character.ascension >= 1:
        # 取非 Extra 精通（gcsim NonExtraStat；KQM 实测砂糖突破二、圣显之钥的精通不计入，饰金之梦计入）。
        highest = max(resolve_member_stats(request, i, non_extra=True)['elemental_mastery']
                      for i in range(len(request.party)))
        state.a1_mastery = min(A1_CAP, highest * A1_RATIO / 100)
    record_rule('a1' if state.a1_mastery else 'shrine', True, f'展开{SHRINE_NAME}', duration=duration,
                pyro=state.pyro, electro=state.electro, hydro=state.hydro, mastery=state.a1_mastery)
    state_event(effects, 'shrine', 'refresh', duration)
    if cons_of(member) >= 6:
        state.c6_active, state.c6_count, state.c6_ready = True, 0, True
        state_event(effects, 'c6', 'refresh', C6_DURATION)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        effects.damages.append(DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final'))
    elif key in ('skill', 'skill_hold'):
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        effects.damages.append(DEFINITION.damage('skill_press' if key == 'skill' else 'skill_hold', level, 'final'))
    elif key == 'burst':
        open_shrine(request, effects, state, member, DEFINITION.action_level(request, 'combat3'))
    else:
        raise ValueError(f'Unsupported Nahida action: {key}')
    return effects
