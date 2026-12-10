"""塔利雅：雾雨秘迹、西风之眷与圣眷护盾、祝颂与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/dahlia.json、constellations/dahlia.json；延迟与计数间隔参考 gcsim。
显式接口中施放爆发即给予西风之眷与护盾；祝颂的普攻计数、冻结触发与护盾重新唤出需要时间，由按帧适配器
（battle.py）调用这里的规则，显式调用方可直接设置状态后执行 ``shield_regen`` 动作。
"""
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, ShieldEvent, StateEvent
from .definition import (
    CHARACTER_ID, DEFINITION, BENISON_HITS, BENISON_LIMIT, C1_ENERGY, C2_SHIELD_STRENGTH, C2_DURATION,
    C4_EXTRA_DURATION, SHIELD_NAME, FAVOR_NAME, BENISON_NAME, C1_NAME, C2_NAME,
)
from .models import DahliaInputs, DahliaState

ID = CHARACTER_ID
SOURCE = 'character:dahlia'
SHIELD_KEY = f'character:{ID}'
BASIC = {'normal_attack_1': ('normal_attack_1',), 'normal_attack_2': ('normal_attack_2',),
         'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
         'normal_attack_4': ('normal_attack_4',),
         'charged_attack': ('charged_attack_hit_1', 'charged_attack_hit_2'),
         'plunge_collision': ('plunge_collision',), 'low_plunge': ('low_plunge',), 'high_plunge': ('high_plunge',)}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'dahlia.{key}', operation=operation, duration=duration))


def max_hp(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['hp']


def initialize_state(request):
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, DahliaState())


# ---- 西风之眷与圣眷护盾 ------------------------------------------------------------------------

def favor_duration(member):
    """西风之眷持续时间（秒）：十二秒，四命延长三秒。"""
    base = DEFINITION.named_parameter('favor_duration', 1)
    return base + (C4_EXTRA_DURATION if cons_of(member) >= 4 else 0)


def shield_event(request, effects, state, duration):
    """唤出圣眷护盾：水元素护盾，保护当前场上角色，吸收量基于塔利雅的生命值上限。"""
    level = state.burst_level
    absorption = DEFINITION.named_parameter('shield_hp', level) * max_hp(request) + \
        DEFINITION.named_parameter('shield_flat', level)
    effects.emitted_events.append(ShieldEvent(
        source_id=ID, element='hydro', target_id=request.party[request.active_index].character.id,
        absorption=absorption, duration=duration))
    state.shield_active = True


def reset_benison(state):
    state.benison = state.benison_generated = state.normal_hits = 0


def cast_favor(request, effects, state, member):
    """赋予西风之眷并唤出第一面圣眷护盾；护盾持续到西风之眷结束。"""
    duration = favor_duration(member)
    state.favor = True
    state_event(effects, 'favor', 'refresh', duration)
    shield_event(request, effects, state, duration)
    record_rule('burst', True, f'获得{FAVOR_NAME}并唤出{SHIELD_NAME}', duration=duration)


def gain_benison(request, effects, state, member, stacks):
    """获得祝颂（受每次西风之眷四层的上限限制）；一命每层恢复 2.5 点能量。返回实际获得的层数。"""
    gained = min(stacks, BENISON_LIMIT - state.benison_generated)
    if gained <= 0:
        record_rule('benison', False, f'本次{FAVOR_NAME}已获得{BENISON_LIMIT}层{BENISON_NAME}')
        return 0
    state.benison_generated += gained
    state.benison += gained
    record_rule('benison', True, f'获得{BENISON_NAME}', stacks=gained, remaining=state.benison,
                generated=state.benison_generated)
    if cons_of(member) >= 1:
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                 amount=C1_ENERGY * gained, reason=C1_NAME))
        record_rule('c1', True, '获得祝颂恢复元素能量', energy=C1_ENERGY * gained)
    return gained


def count_normal_hit(request, effects, state, member):
    """当前场上角色的普通攻击命中一次（调用方确认西风之眷与计数间隔）；每四次获得一层祝颂。"""
    if state.benison_generated >= BENISON_LIMIT:
        return 0
    hits = state.normal_hits + 1
    if hits < BENISON_HITS:
        state.normal_hits = hits
        return 0
    state.normal_hits = 0
    return gain_benison(request, effects, state, member, 1)


def regenerate_shield(request, effects, state, member, duration):
    """消耗一层祝颂重新唤出圣眷护盾（持续 ``duration`` 秒，即西风之眷的剩余时间）；二命提升护盾强效。"""
    if not state.favor or state.benison <= 0:
        record_rule('shield_regen', False, f'没有{FAVOR_NAME}或{BENISON_NAME}')
        return False
    state.benison -= 1
    shield_event(request, effects, state, duration)
    record_rule('shield_regen', True, f'消耗{BENISON_NAME}重新唤出{SHIELD_NAME}', remaining=state.benison)
    if cons_of(member) >= 2:
        state.c2_active = True
        state_event(effects, 'c2', 'refresh', C2_DURATION)
        record_rule('c2', True, '受圣眷护盾庇护的角色护盾强效提升', shield_strength=C2_SHIELD_STRENGTH)
    return True


# ---- Buff ---------------------------------------------------------------------------------

def collect_buffs(request, index):
    """二命：圣眷护盾存在时，受其庇护的当前场上角色护盾强效提升 25%。"""
    _, member = owner(request)
    state = request.character_states.get(ID)
    if (member is None or state is None or index != request.active_index or cons_of(member) < 2
            or not state.c2_active or not state.shield_active):
        return []
    return [_buff('c2', name=C2_NAME, shield_strength=C2_SHIELD_STRENGTH)]


def on_event(request, event, effects):
    """圣眷护盾被击破或到期：记录护盾已不存在（重新唤出的时机由按帧适配器安排）。"""
    from gi_simulator.models.events import ShieldEndEvent
    state = request.character_states.get(ID)
    if isinstance(event, ShieldEndEvent) and event.key == SHIELD_KEY and state is not None:
        state.shield_active = False


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('favor', 'c2')


def expire_dahlia(request, key):
    """结束指定状态并返回新请求：favor 或 c2。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'favor':
        state.favor = False
        state.normal_hits = 0
    elif key == 'c2':
        state.c2_active = False
    else:
        raise ValueError(f'Unknown Dahlia effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def cast_burst(request, effects, state, member):
    """施放爆发：重置祝颂；未延后时同时给予西风之眷与护盾（按帧战斗延后 31 帧，见 ``DahliaInputs``）。"""
    state.burst_level = DEFINITION.action_level(request, 'combat3')
    effects.damages = [DEFINITION.damage('burst', state.burst_level, 'final')]
    reset_benison(state)
    inputs = request.character_inputs.get(ID) or DahliaInputs()
    if not inputs.defer_favor:
        cast_favor(request, effects, state, member)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC[key]]
    elif key in ('skill', 'skill_hold'):
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('skill', level, 'final')]
    elif key == 'burst':
        cast_burst(request, effects, state, member)
    elif key == 'favor':
        cast_favor(request, effects, state, member)
    elif key == 'shield_regen':
        # 显式接口：持续到西风之眷结束的剩余时间由调用方掌握，这里按完整的持续时间描述。
        regenerate_shield(request, effects, state, member, favor_duration(member))
    else:
        raise ValueError(f'Unsupported Dahlia action: {key}')
    return effects
