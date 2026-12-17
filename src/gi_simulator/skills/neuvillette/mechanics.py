"""那维莱特：衡平推裁、源水之滴、灵息之刺、遗龙之荣与生命值相关规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/neuvillette.json、constellations/neuvillette.json。
源水之滴视为都在吸收范围内。四命受治疗时生成源水之滴；六命的延长与额外洪流随时间发生，由按帧战斗处理（battle.py），
显式接口的衡平推裁仍为 8 次结算。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction, ScalingStat
from gi_simulator.models.events import HealingResolvedEvent, ReactionEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.health import HealthChange
from gi_simulator.skills.sourcewater import take_droplets
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (CHARACTER_ID, DEFINITION, DROPLET_NAME, A1_NAME, A4_NAME, C2_NAME, LOW_HP, A1_MULTIPLIERS,
                         A1_DURATION, A4_THRESHOLD, A4_PER_PERCENT, A4_CAP, C2_CRIT_DAMAGE, JUDGMENT_TICKS, MAX_PICKUP, judgment_ticks,
                         DROPLETS, C4_NAME, C4_INTERVAL, C6_CURRENTS)
from .models import NeuvilletteInputs, NeuvilletteState

ID = CHARACTER_ID
SOURCE = 'character:neuvillette'
BASIC_ATTACKS = {key: (key,) for key in (
    'normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack_short', 'plunge_collision', 'low_plunge',
    'high_plunge')}
GLORY_REACTIONS = {Reaction.VAPORIZE: 'vaporize', Reaction.FREEZE: 'freeze', Reaction.ELECTRO_CHARGED: 'electro_charged',
                   Reaction.LUNAR_CHARGED: 'lunar_charged', Reaction.BLOOM: 'bloom', Reaction.LUNAR_BLOOM: 'lunar_bloom',
                   Reaction.LUNAR_CRYSTALLIZE: 'lunar_crystallize'}
HYDRO_VARIANTS = {Reaction.SWIRL: 'swirl_hydro', Reaction.CRYSTALLIZE: 'crystallize_hydro'}
MAX_DROPLETS = 20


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'neuvillette.{key}', operation=operation,
                                           duration=duration))


def own_key(request, skill):
    source = skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source.key


def health_ratio(request):
    health = request.health_states.get(ID)
    return 1.0 if health is None else health.current / health.maximum


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, NeuvilletteState())


def glory_stacks(request):
    """遗龙之荣层数（至多 3）：每种仍有效的反应一层，一命另计常驻一层。"""
    state = request.character_states[ID]
    _, member = owner(request)
    if member.character.ascension < 1:
        return 0
    return min(3, len(state.glory) + (1 if cons_of(member) >= 1 else 0))


# ---- Buff 与命中修正 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破四：当前生命值超出 30% 的部分每 1% 获得 0.6% 水伤加成，至多 30%。"""
    own, member = owner(request)
    if member is None or index != own or member.character.ascension < 4:
        return []
    bonus = min(A4_CAP, max(0.0, (health_ratio(request) * 100 - A4_THRESHOLD) * A4_PER_PERCENT))
    if not bonus:
        return []
    return [_buff('a4', name=A4_NAME, elemental_damage_bonus={Element.HYDRO: bonus})]


JUDGMENT_KEYS = ('judgment', 'judgment_current')


def apply_hit_modifiers(request, resolution, context, effects):
    """突破一：衡平推裁（含六命洪流）按遗龙之荣层数提高伤害；二命：每层暴击伤害 +14%。"""
    if own_key(request, resolution.skill) not in JUDGMENT_KEYS:
        return
    stacks = glory_stacks(request)
    if not stacks:
        return
    multiplier = A1_MULTIPLIERS[stacks]
    resolution.talent_multiplier *= multiplier
    resolution.modifier_usages.append(BuffUsage(name=A1_NAME, origin=origin('a1'), recipient_id=ID,
                                                values={'talent_multiplier': multiplier}, category='modifier'))
    _, member = owner(request)
    if cons_of(member) >= 2:
        resolution.buffs.append(_buff('c2', name=C2_NAME, crit_damage=C2_CRIT_DAMAGE * stacks))


def add_droplets(state, effects, count):
    state.droplets = min(MAX_DROPLETS, state.droplets + count)
    state_event(effects, 'droplets', DEFINITION.named_parameter('droplet_duration', 1))


def after_hit(request, resolution, context, effects, health_events):
    """战技、爆发与水瀑命中时生成源水之滴（各一次）。"""
    key = own_key(request, resolution.skill)
    if not context.hit or key not in DROPLETS:
        return
    state = request.character_states[ID]
    add_droplets(state, effects, DROPLETS[key])
    record_rule('droplets', True, f'生成{DROPLET_NAME}', count=DROPLETS[key], total=state.droplets)


def on_party_healing(request, event: HealingResolvedEvent, effects):
    """四命：那维莱特在场上受到治疗时生成 1 枚源水之滴，4 秒一次（gcsim OnHeal，满血时的治疗也算）。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if (state is None or member is None or cons_of(member) < 4 or not state.c4_ready or event.active_id != ID
            or not any(h.target_id == ID for h in event.healings)):
        return
    state.c4_ready = False
    # gcsim 冷却在到期当帧仍有效（该帧的治疗不触发），按帧计长 1 帧。
    state_event(effects, 'c4_icd', (round(C4_INTERVAL * 60) + 1) / 60)
    add_droplets(state, effects, 1)
    record_rule('c4', True, f'{C4_NAME}：受到治疗，生成{DROPLET_NAME}', total=state.droplets)


def on_event(request, event, effects):
    """突破一：队伍触发指定反应时获得对应的遗龙之荣，各自持续 30 秒。"""
    if not isinstance(event, ReactionEvent):
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or member.character.ascension < 1:
        return
    name = GLORY_REACTIONS.get(event.reaction)
    if name is None and event.reaction in HYDRO_VARIANTS and Element.HYDRO in event.elements:
        name = HYDRO_VARIANTS[event.reaction]
    if name is None:
        return
    if name not in state.glory:
        state.glory = sorted([*state.glory, name])
    state_event(effects, f'glory_{name}', A1_DURATION)
    record_rule('a1', True, f'获得{A1_NAME}·遗龙之荣', reaction=name, stacks=glory_stacks(request))


# ---- 动作 ------------------------------------------------------------------------------------

def pickup_droplets(request):
    """吸收至多 3 枚场上的源水之滴（含希格雯生成的），返回吸收数。"""
    return take_droplets(request.character_states, ID, MAX_PICKUP)


def droplet_heal(request):
    heal = DEFINITION.named_parameter('droplet_heal', DEFINITION.action_level(request, 'combat1')) * 100
    return HealingEffect(target='caster', healing=Healing(name=f'{DROPLET_NAME}·治疗', scaling_stat=ScalingStat.HP,
                                                           multiplier=heal))


def judgment(request, effects, state, member):
    """衡平推裁：吸收至多 3 枚源水之滴（每枚治疗 16% 生命值上限），之后持续造成 8 次伤害。"""
    level = DEFINITION.action_level(request, 'combat1')
    inputs = request.character_inputs.get(ID)
    if isinstance(inputs, NeuvilletteInputs):
        picked = inputs.picked  # 按帧战斗：吸收、扣减与治疗在吸收帧另行结算
    else:
        picked = pickup_droplets(request)
        effects.healings = [droplet_heal(request) for _ in range(picked)]
    ticks = judgment_ticks(request.action.params)
    if isinstance(inputs, NeuvilletteInputs) and inputs.deferred_final:
        ticks = ticks[:-1]
    effects.damages = [DEFINITION.damage('judgment', level, 'final') for _ in ticks]
    record_rule('judgment', True, '施放衡平推裁', droplets=picked)


def judgment_drain(request, effects):
    """衡平推裁期间：生命值高于 50% 时消耗 8% 生命值上限。"""
    health = request.health_states.get(ID)
    if health is None or health.current <= health.maximum * LOW_HP / 100:
        record_rule('drain', False, '生命值不高于 50%，不消耗生命值')
        return
    index, _ = owner(request)
    amount = DEFINITION.named_parameter('judgment_drain', 1) * resolve_member_stats(request, index)['hp']
    settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=-amount, reason='drain')], effects)
    record_rule('drain', True, '衡平推裁消耗生命值', amount=amount)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
        if key == 'charged_attack_short':
            pickup_droplets(request)
    elif key == 'charged_attack':
        judgment(request, effects, state, member)
    elif key == 'judgment_tick':
        # 六命按帧战斗：最后一次结算与延长后的各次结算。
        effects.damages = [DEFINITION.damage('judgment', DEFINITION.action_level(request, 'combat1'), 'final')]
    elif key == 'judgment_current':
        effects.damages = [DEFINITION.damage('judgment_current') for _ in range(C6_CURRENTS)]
        record_rule('c6', True, '释放额外的洪流')
    elif key == 'judgment_drain':
        judgment_drain(request, effects)
    elif key == 'droplet_heal':
        effects.healings = [droplet_heal(request)]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('skill', level, 'final')]
        if state.thorn_ready:
            state.thorn_ready = False
            state_event(effects, 'thorn_icd', DEFINITION.named_parameter('thorn_interval', level))
            effects.damages.append(DEFINITION.damage('thorn', level, 'final'))
            record_rule('thorn', True, '降下灵息之刺')
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage(k, level, 'final') for k in ('burst', 'waterfall_1', 'waterfall_2')]
    else:
        raise ValueError(f'Unsupported Neuvillette action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

def expire_neuvillette(request, key):
    """清除指定状态并返回新请求：droplets、thorn_icd、c4_icd 或 glory_<反应>。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'droplets':
        state.droplets = 0
    elif key == 'thorn_icd':
        state.thorn_ready = True
    elif key == 'c4_icd':
        state.c4_ready = True
    elif key.startswith('glory_'):
        state.glory = [g for g in state.glory if g != key.removeprefix('glory_')]
    else:
        raise ValueError(f'Unknown Neuvillette effect: {key}')
