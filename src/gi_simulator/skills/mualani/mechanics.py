"""玛拉妮：夜魂加持与鲨鲨撕咬、浪势充能、爆瀑飞弹、突破与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/mualani.json、constellations/mualani.json。
单目标模型：猎物标记、鲨鲨飞弹及多目标伤害衰减不模拟。浪势充能由按帧战斗在冲浪冲刺 / 跳跃中获得，显式接口用
``gain_momentum`` 自行叠层。燃素、夜魂传递、水面移动的消耗降低与一命非战斗状态消耗降低不模拟。
与 gcsim 的差异：gcsim 让每次鲨鲨撕咬都能产生豚豚球、让一命作用于进入加持后的第一次鲨鲨撕咬；这里按天赋描述，
两者都只由巨浪鲨鲨撕咬触发。
"""
from gi_simulator.battle.timing import walk_frames
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import CombatStatus, NightsoulBurstEvent, NightsoulConsumeEvent, StateEvent
from .definition import (CHARACTER_ID, DEFINITION, BITE_NAME, SURGING_NAME, MOMENTUM_NAME, BURST_NAME, C4_NAME, SKILL_NIGHTSOUL,
                         MOMENTUM_MAX, A1_NIGHTSOUL, A1_LIMIT, A4_MAX, A4_DURATION, A4_BONUS, C1_BONUS, C2_MOMENTUM,
                         C2_NIGHTSOUL, C4_BONUS, MISSILE_FRAME, DASH_NIGHTSOUL, JUMP_NIGHTSOUL, DASH_JUMP_NIGHTSOUL, PUFFER_DELAY)
from .models import MualaniState
from gi_simulator.skills.nightsoul import consumed, generated

ID = CHARACTER_ID
SOURCE = 'character:mualani'
NIGHTSOUL_MAX = SKILL_NIGHTSOUL
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack', 'plunge_collision',
                 'low_plunge', 'high_plunge')
BITES = ('shark_bite', 'surging_bite')
MOVES = ('surf_dash', 'surf_jump')


def is_surf(key):
    """冲浪冲刺、跳跃或行走（``surf_walk_<帧数>``）：期间接触敌人获得浪势充能。"""
    return key in MOVES or (key.startswith('surf_walk_') and walk_frames(key) is not None)


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, duration=None, operation='refresh'):
    effects.state_events.append(StateEvent(source_id=ID, key=f'mualani.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, MualaniState())


def statuses(request):
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return []
    return [CombatStatus(source_id=ID, target_id=ID, key='nightsoul_blessing')]


# ---- 夜魂值 ----------------------------------------------------------------------------------

def enter_blessing(state, member, level):
    """进入夜魂加持：60 点夜魂值，重置本次加持的豚豚球与一命；二命获得 2 层浪势充能。"""
    state.blessing, state.nightsoul, state.skill_level = True, float(SKILL_NIGHTSOUL), level
    state.puffers = state.puffer_pending = 0
    state.c1_ready, state.after_dash = True, False
    state.momentum = C2_MOMENTUM if cons_of(member) >= 2 else 0
    record_rule('blessing', True, '进入夜魂加持', nightsoul=SKILL_NIGHTSOUL, momentum=state.momentum)


def exit_blessing(request):
    """夜魂加持结束（耗尽、再次施放或退场）；清除浪势充能。返回是否原本处于夜魂加持。"""
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return False
    state.blessing, state.nightsoul, state.momentum, state.after_dash = False, 0, 0, False
    record_rule('blessing_end', True, '夜魂加持结束')
    return True


def consume_nightsoul(state, effects, amount):
    """消耗夜魂值并通知全队；耗尽时发出结束加持的状态事件。返回实际消耗量。"""
    if not state.blessing or amount <= 0:
        return 0.0
    before = state.nightsoul
    state.nightsoul = max(0.0, before - amount)
    used = before - state.nightsoul
    consumed(effects, ID, used)
    if state.nightsoul <= 1e-5:
        state_event(effects, 'blessing', operation='clear')
    return used


def generate_nightsoul(state, amount, effects=None):
    """夜魂加持中产生夜魂值；给出 ``effects`` 时发出产生事件。返回实际增加量。"""
    if not state.blessing:
        return 0.0
    before = state.nightsoul
    state.nightsoul = min(float(NIGHTSOUL_MAX), before + amount)
    if effects is not None:
        generated(effects, ID, state.nightsoul - before)
    return state.nightsoul - before


# ---- 浪势充能与豚豚球 --------------------------------------------------------------------------

def gain_momentum(state, amount=1):
    """夜魂加持期间获得浪势充能，至多 3 层。返回是否增加。"""
    if not state.blessing or state.momentum >= MOMENTUM_MAX:
        return False
    state.momentum = min(MOMENTUM_MAX, state.momentum + amount)
    record_rule('momentum', True, '获得浪势充能', momentum=state.momentum)
    return True


def pick_puffer(request, effects, *, c2_immediate=True):
    """拾取豚豚球：夜魂加持中恢复 20 点夜魂值；二命获得 1 层浪势充能，第二个豚豚球额外恢复 12 点夜魂值
    （按帧战斗由适配器在 2 秒内逐点恢复，``c2_immediate=False``）；四命恢复 8 点元素能量（由调用方结算）。
    返回是否触发二命的额外恢复。"""
    _, member = owner(request)
    state = request.character_states[ID]
    if state.puffer_pending <= 0:
        return False
    state.puffer_pending -= 1
    if not state.blessing:
        record_rule('a1', False, '豚豚球拾取时已不在夜魂加持中')
        return False
    generate_nightsoul(state, A1_NIGHTSOUL, effects)
    record_rule('a1', True, '拾取豚豚球恢复夜魂值', nightsoul=state.nightsoul)
    cons = cons_of(member)
    extra = False
    if cons >= 2:
        gain_momentum(state)
        if state.puffers == A1_LIMIT:
            extra = True
            if c2_immediate:
                generate_nightsoul(state, C2_NIGHTSOUL, effects)
            record_rule('c2', True, '第二个豚豚球：额外恢复夜魂值', amount=C2_NIGHTSOUL)
    return extra


# ---- 伤害 ------------------------------------------------------------------------------------

def bite_multiplier(state, member, level, surging):
    """鲨鲨撕咬倍率（生命值上限比例）：基础 + 出手时锁定的每层浪势充能；巨浪额外提升；一命（六命不限次数）
    再加 66%。只读。"""
    total = DEFINITION.damage('shark_bite', level, 'final').multiplier
    total += DEFINITION.named_parameter('momentum_bonus', level) * state.bite_momentum
    if surging:
        total += DEFINITION.named_parameter('surging_bonus', level)
        if c1_applies(state, member):
            total += C1_BONUS / 100
    return total


def c1_applies(state, member):
    cons = cons_of(member)
    return cons >= 1 and (state.c1_ready or cons >= 6)


def burst_multiplier(state, member, level):
    """爆瀑飞弹倍率：突破四按施放时清除的逐浪心得层数，每层提高生命值上限的 15%。只读。"""
    total = DEFINITION.damage('burst', level, 'final').multiplier
    if member.character.ascension >= 4:
        total += A4_BONUS / 100 * state.burst_stacks
    return total


def own_hit(request, resolution):
    # 反应、挂载效果等结算时 ``request.action`` 是不带角色的原始 ``Skill``，不算玛拉妮自己的命中。
    source = resolution.skill.source
    if getattr(request.action, 'character_id', None) != ID or source is None or source.character_id != ID:
        return None
    return request.action.key if source.key in ('shark_bite', 'burst') else None


def apply_hit_modifiers(request, resolution, context, effects):
    """鲨鲨撕咬与爆瀑飞弹的额外倍率按天赋倍率乘区结算（基础倍率仍按天赋等级由引擎读取）。"""
    key = own_hit(request, resolution)
    if key is None:
        return
    _, member = owner(request)
    state = request.character_states[ID]
    source = resolution.skill.source
    level = DEFINITION.effective_level(resolution.skill, member.character, member.constellation)
    base = DEFINITION.damage(source.key, level, 'final').multiplier
    if key in BITES:
        total = bite_multiplier(state, member, level, key == 'surging_bite')
    else:
        total = burst_multiplier(state, member, level)
    if total != base:
        resolution.talent_multiplier *= total / base


def collect_buffs(request, index):
    """四命：爆瀑飞弹造成的伤害提升 75%。"""
    own, member = owner(request)
    if member is None or index != own or cons_of(member) < 4:
        return []
    return [_buff('c4', name=C4_NAME, damage_bonus=C4_BONUS, damage_types=['burst'])]


def after_hit(request, resolution, context, effects, health_events):
    """鲨鲨撕咬命中后清除浪势充能（出手后才获得的层数一并清除，gcsim 同；巨浪时消耗一命）；突破一：巨浪鲨鲨撕咬
    命中产生豚豚球（一次夜魂加持至多 2 个），20 帧后拾取。"""
    key = own_hit(request, resolution)
    if key not in BITES:
        return
    _, member = owner(request)
    state = request.character_states[ID]
    record_rule('bite', True, f'{resolution.skill.name}命中', momentum=state.bite_momentum)
    state.momentum = 0
    if key != 'surging_bite':
        return
    if c1_applies(state, member):
        state.c1_ready = False
        record_rule('c1', True, '巨浪鲨鲨撕咬伤害提升', bonus=C1_BONUS)
    if not context.hit or member.character.ascension < 1 or not state.blessing or state.puffers >= A1_LIMIT:
        return
    state.puffers += 1
    state.puffer_pending += 1
    state_event(effects, 'puffer', PUFFER_DELAY / 60)
    record_rule('a1_spawn', True, '巨浪鲨鲨撕咬产生豚豚球', count=state.puffers)


def on_event(request, event, effects):
    """突破四：队伍触发夜魂迸发后获得一层逐浪心得（20 秒，至多 3 层）。"""
    if not isinstance(event, NightsoulBurstEvent):
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or member.character.ascension < 4:
        return
    state.a4_stacks = min(A4_MAX, state.a4_stacks + 1)
    state_event(effects, 'a4', A4_DURATION)
    record_rule('a4_stack', True, '夜魂迸发：获得逐浪心得', stacks=state.a4_stacks)


# ---- 动作 ------------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    after_dash, state.after_dash = state.after_dash, False
    if key in BASIC_ATTACKS:
        if state.blessing and key != 'plunge_collision' and not key.endswith('plunge'):
            raise ValueError('Mualani uses shark_bite / surging_bite during Nightsoul\'s Blessing')
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final')]
    elif key in BITES:
        if not state.blessing:
            raise ValueError('Sharky\'s Bite requires Nightsoul\'s Blessing')
        surging = key == 'surging_bite'
        if surging != (state.momentum >= MOMENTUM_MAX):
            raise ValueError(f'{key} requires {"3" if surging else "fewer than 3"} Wave Momentum stacks')
        level = DEFINITION.action_level(request, 'combat2')
        # 出手时锁定层数：之后到命中前（巨浪 42 帧）获得的浪势充能不计入本次倍率。
        state.bite_momentum = state.momentum
        name = SURGING_NAME if surging else f'{BITE_NAME}（{state.momentum}层{MOMENTUM_NAME}）'
        effects.damages = [DEFINITION.damage('shark_bite', level, 'final').model_copy(update={'name': name})]
    elif key == 'skill':
        if state.blessing:
            raise ValueError('Recasting the skill ends Nightsoul\'s Blessing: use skill_exit')
        enter_blessing(state, member, DEFINITION.action_level(request, 'combat2'))
        state_event(effects, 'blessing', operation='activate')
    elif key == 'skill_exit':
        exit_blessing(request)
        state_event(effects, 'blessing', operation='clear')
    elif is_surf(key):
        if not state.blessing:
            raise ValueError(f'{key} requires Nightsoul\'s Blessing')
        if key in MOVES:
            cost = DASH_NIGHTSOUL if key == 'surf_dash' else DASH_JUMP_NIGHTSOUL if after_dash else JUMP_NIGHTSOUL
            consume_nightsoul(state, effects, cost)
        state.after_dash = key == 'surf_dash' and state.blessing
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_stacks = state.a4_stacks if member.character.ascension >= 4 else 0
        if state.burst_stacks:
            record_rule('a4', True, '清除逐浪心得提高爆瀑飞弹伤害', stacks=state.burst_stacks)
        state.a4_stacks = 0
        # 导弹命中前另有飞行时间：伤害由一次锁面板的追加动作结算（按帧战斗在导弹生成时锁定面板）。
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='mualani.missile', source_id=ID, name=BURST_NAME, target='enemy', duration=(MISSILE_FRAME + 1) / 60,
            action=DEFINITION.action('missile', request.action.level, request.action.level_mode), snapshot=True))
    elif key == 'missile':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst', level, 'final').model_copy(update={'name': BURST_NAME})]
    else:
        raise ValueError(f'Unsupported Mualani action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('puffer', 'a4')


def expire_mualani(request, key):
    """推进指定状态的到期并返回新请求：``puffer`` 拾取豚豚球（四命能量由调用方结算），``a4`` 清除逐浪心得。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key, ActionEffects())
    return request


def expire_in_place(request, key, effects, *, c2_immediate=True):
    state = request.character_states.get(ID)
    if state is None:
        return False
    if key == 'puffer':
        return pick_puffer(request, effects, c2_immediate=c2_immediate)
    if key == 'a4':
        state.a4_stacks = 0
        return False
    raise ValueError(f'Unknown Mualani effect: {key}')
