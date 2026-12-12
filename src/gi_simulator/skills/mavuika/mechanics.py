"""玛薇卡：诸火武装（焚曜之环 / 驰轮车）、夜魂加持、战意、燔天之时与死生之炉、突破；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/mavuika.json。战意来自 NightsoulConsumeEvent（队伍消耗夜魂值）与
队伍普通攻击命中。驰轮车重击的转圈命中与终结时机见 flamestrider.py（按帧战斗排定）；形态切换的再次施放
（skill_recast）的冷却条件与帧数见 battle.py。命座未实现。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.buffs import Buff
from gi_simulator.models.events import CombatStatus, NightsoulBurstEvent, NightsoulConsumeEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (CHARACTER_ID, DEFINITION, CRUCIBLE_NAME, A1_NAME, A4_NAME, SPIRIT_MAX, BURST_THRESHOLD,
                         SPIRIT_PER_NORMAL, SPIRIT_INTERVAL, BURST_NIGHTSOUL, A1_ATTACK, A1_DURATION, A4_PER_SPIRIT,
                         A4_CAP, A4_STEPS, BIKE_HIT_COST, BIKE_DASH_COST, RING_COST, CRUCIBLE_FRAME)
from .models import MavuikaState
from gi_simulator.skills.nightsoul import consumed, generated

ID = CHARACTER_ID
SOURCE = 'character:mavuika'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',) * 2,
    'normal_attack_3': ('normal_attack_3',) * 3,
    'normal_attack_4': ('normal_attack_4',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
BIKE = tuple(f'bike_attack_{n}' for n in range(1, 6))
BIKE_PLUNGES = ('bike_low_plunge', 'bike_high_plunge')
# 驰轮车重击：bike_charged 为玩家的一段重击动作，bike_spin / bike_final 为未续转时自动终结的转圈与终结（后台）。
BIKE_CHARGE = ('bike_charged', 'bike_spin', 'bike_final')
BIKE_CHARGE_DAMAGE = {'cyclic': 'bike_charged', 'final': 'bike_charged_final'}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, duration=None, operation='refresh'):
    effects.state_events.append(StateEvent(source_id=ID, key=f'mavuika.{key}', operation=operation, duration=duration))


def own_key(request, skill):
    source = skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source.key


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, MavuikaState())


def statuses(request):
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return []
    return [CombatStatus(source_id=ID, target_id=ID, key='nightsoul_blessing')]


def nightsoul_max(state):
    return DEFINITION.named_parameter('nightsoul_max', state.skill_level)


def gain_spirit(state, amount, reason):
    before = state.spirit
    state.spirit = min(SPIRIT_MAX, before + amount)
    if state.spirit != before:
        record_rule('spirit', True, reason, before=before, after=state.spirit)


def consume_nightsoul(state, effects, amount):
    """消耗夜魂值（死生之炉期间不消耗）；通知全队并在耗尽时结束夜魂加持。返回实际消耗量。"""
    if state.crucible or not state.blessing or amount <= 0:
        return 0.0
    before = state.nightsoul
    state.nightsoul = max(0.0, before - amount)
    used = before - state.nightsoul
    consumed(effects, ID, used)
    if state.nightsoul < .001:
        exit_blessing(state, effects)
    return used


def enter_or_regenerate(state, effects, points):
    """未处于夜魂加持时进入（并开始消耗），否则恢复夜魂值。"""
    if not state.blessing:
        state.blessing = True
        state.nightsoul = min(nightsoul_max(state), points)
        state_event(effects, 'blessing', operation='activate')
    else:
        before = state.nightsoul
        state.nightsoul = min(nightsoul_max(state), before + points)
        generated(effects, ID, state.nightsoul - before)


def exit_blessing(state, effects=None):
    """结束夜魂加持；``effects`` 中附上 ``mavuika.blessing`` 的 clear 事件，供按帧战斗调整普攻段数。"""
    if state.blessing:
        state.blessing, state.nightsoul = False, 0.0
        record_rule('blessing_end', True, '夜魂加持结束，诸火武装消失')
        if effects is not None:
            state_event(effects, 'blessing', operation='clear')


# ---- Buff 与命中修正 -------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破一攻击力；突破四：当前场上角色按施放时战意增伤，20 秒内逐秒降低。"""
    state = request.character_states.get(ID)
    own, member = owner(request)
    if state is None or member is None:
        return []
    result = []
    if index == own and state.a1:
        result.append(_buff('a1', name=A1_NAME, attack_percent=A1_ATTACK))
    if state.a4_steps and index == request.active_index:
        bonus = min(A4_CAP, state.burst_spirit * A4_PER_SPIRIT) * state.a4_steps / A4_STEPS
        result.append(_buff('a4', name=A4_NAME, damage_bonus=bonus))
    return result


def apply_hit_modifiers(request, resolution, context, effects):
    """死生之炉：按施放时战意提高坠日斩与驰轮车普攻、重击的伤害（攻击力倍数）。"""
    key = own_key(request, resolution.skill)
    state = request.character_states[ID]
    charged = key in BIKE_CHARGE_DAMAGE.values()
    if not state.crucible or (key != 'sunfell' and key not in BIKE and not charged):
        return
    rate = 'sunfell_per_spirit' if key == 'sunfell' else 'bike_charged_per_spirit' if charged else 'bike_attack_per_spirit'
    index, _ = owner(request)
    addition = state.burst_spirit * DEFINITION.named_parameter(rate, state.burst_level) * \
        resolve_member_stats(request, index)['attack']
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=CRUCIBLE_NAME, origin=origin('crucible'), recipient_id=ID,
                                                values={'additive_base_damage': addition}, category='modifier'))


def after_hit(request, resolution, context, effects, health_events):
    """队伍普通攻击命中获得 1.5 点战意（0.1 秒一次）；驰轮车普攻每次命中消耗 1 点夜魂值；焚曜之环攻击后消耗 3 点
    （gcsim 先结算攻击再消耗，最后一次攻击仍处于夜魂加持中）。"""
    state = request.character_states.get(ID)
    if state is None:
        return
    if own_key(request, resolution.skill) == 'ring':
        consume_nightsoul(state, effects, RING_COST)
    if not context.hit:
        return
    if resolution.skill.damage_type == 'normal' and state.spirit_ready:
        state.spirit_ready = False
        state_event(effects, 'spirit_icd', SPIRIT_INTERVAL)
        gain_spirit(state, SPIRIT_PER_NORMAL, '队伍普通攻击命中获得战意')
    if own_key(request, resolution.skill) in BIKE:
        consume_nightsoul(state, effects, BIKE_HIT_COST)


def on_event(request, event, effects):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    if isinstance(event, NightsoulConsumeEvent):
        gain_spirit(state, event.amount, '队伍消耗夜魂值转化为战意')
    elif isinstance(event, NightsoulBurstEvent) and member.character.ascension >= 1:
        state.a1 = True
        state_event(effects, 'a1', A1_DURATION)
        record_rule('a1', True, '夜魂迸发：攻击力提升', attack=A1_ATTACK)


# ---- 动作 ------------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        if key.startswith('normal_attack_') and state.blessing and state.form == 'bike':
            raise ValueError('Mavuika uses bike_attack_N while riding the Flamestrider')
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key in BIKE:
        if not (state.blessing and state.form == 'bike'):
            raise ValueError('Flamestrider attacks require the Flamestrider in Nightsoul\'s Blessing')
        effects.damages = [DEFINITION.damage(key, DEFINITION.action_level(request, 'combat2'), 'final')]
    elif key in BIKE_PLUNGES:
        if not state.blessing:
            raise ValueError('Flamestrider plunges require Nightsoul\'s Blessing')
        effects.damages = [DEFINITION.damage('bike_plunge', DEFINITION.action_level(request, 'combat2'), 'final')]
    elif key == 'bike_dash':
        if not (state.blessing and state.form == 'bike'):
            raise ValueError('The Flamestrider sprint requires the Flamestrider in Nightsoul\'s Blessing')
        consume_nightsoul(state, effects, BIKE_DASH_COST)
        if request.action.params.get('collision', 1):
            effects.damages = [DEFINITION.damage('bike_dash', DEFINITION.action_level(request, 'combat2'), 'final')]
    elif key in BIKE_CHARGE:
        if key == 'bike_charged' and not (state.blessing and state.form == 'bike'):
            raise ValueError('Flamestrider charged attacks require the Flamestrider in Nightsoul\'s Blessing')
        hits = state.charge_hits
        if hits is None:
            hits = ['final'] if key == 'bike_final' or request.action.params.get('final') else ['cyclic']
        state.charge_hits = None
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage(BIKE_CHARGE_DAMAGE[kind], level, 'final') for kind in hits]
    elif key in ('skill', 'skill_hold'):
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        # 驰轮车夜魂加持中再次点按也只刷新驰轮车（gcsim）。
        state.form = 'bike' if key == 'skill_hold' or (state.blessing and state.form == 'bike') else 'ring'
        effects.damages = [DEFINITION.damage('skill', level, 'final')]
        enter_or_regenerate(state, effects, nightsoul_max(state))
        if state.form == 'ring':
            state_event(effects, 'ring', operation='activate')
        record_rule('skill', True, '召唤诸火武装', form=state.form)
    elif key == 'skill_recast':
        # 再次施放（gcsim skill[recast=1]）：夜魂加持中、战技冷却时切换诸火武装形态；不造成伤害、不恢复夜魂值，
        # 不影响战技冷却。冷却中的前提与 60 帧再次施放冷却由按帧战斗检查。
        if not state.blessing:
            raise ValueError("Mavuika skill_recast requires Nightsoul's Blessing")
        state.form = 'ring' if state.form == 'bike' else 'bike'
        if state.form == 'ring':
            state_event(effects, 'ring', operation='activate')
        record_rule('skill_recast', True, '再次施放：切换诸火武装形态', form=state.form)
    elif key == 'ring':
        if not (state.blessing and state.form == 'ring'):
            raise ValueError('Rings of Searing Radiance require the ring form in Nightsoul\'s Blessing')
        effects.damages = [DEFINITION.damage('ring', state.skill_level, 'final')]
    elif key == 'burst':
        if state.spirit < BURST_THRESHOLD and not request.ignore_burst_energy:
            raise ValueError(f'Mavuika burst requires at least {BURST_THRESHOLD} Fighting Spirit')
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_spirit, state.spirit, state.burst_level = state.spirit, 0.0, level
        state.form = 'bike'
        # 死生之炉在施放后第 105 帧开始，持续时间从那时算起；到期事件在施放时排定。
        state_event(effects, 'crucible', DEFINITION.named_parameter('crucible_duration', level) + CRUCIBLE_FRAME / 60)
        if state.burst_deferred:
            # 按帧战斗：夜魂值（第 87 帧）、死生之炉（第 105 帧）与「基扬戈兹」（第 106 帧）由适配器按 gcsim 延后施加。
            state.burst_deferred = False
        else:
            state.crucible = True
            enter_or_regenerate(state, effects, BURST_NIGHTSOUL)
            if member.character.ascension >= 4:
                state.a4_steps = A4_STEPS
                state_event(effects, 'a4', operation='activate')
        effects.damages = [DEFINITION.damage('sunfell', level, 'final')]
        record_rule('burst', True, f'施放燔天之时，进入{CRUCIBLE_NAME}', spirit=state.burst_spirit)
    else:
        raise ValueError(f'Unsupported Mavuika action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('crucible', 'a1', 'spirit_icd')


def expire_mavuika(request, key):
    """清除指定状态并返回新请求：crucible、a1、spirit_icd。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'crucible':
        state.crucible = False
    elif key == 'a1':
        state.a1 = False
    elif key == 'spirit_icd':
        state.spirit_ready = True
    else:
        raise ValueError(f'Unknown Mavuika effect: {key}')
