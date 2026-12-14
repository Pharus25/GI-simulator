"""艾梅莉埃：柔灯之匣的品阶与香韵、香氛演绎的三阶、突破天赋与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/emilie.json、constellations/emilie.json；触发时机、限频与帧数参考 gcsim。
柔灯之匣的攻击节奏、燃烧时产生香韵、萃集、品阶回落、三阶的落点与放回由按帧适配器处理；显式接口由调用方按需调用
``spawn_case`` / ``open_burst_case`` / ``end_burst_case`` / ``return_case`` / ``generate_scent`` / ``collect_scents``，
并施放 ``case_attack`` / ``case_attack_2`` / ``case_attack_3`` / ``spiritbreath`` / ``cleardew`` 动作。

与 gcsim 一致的取舍：一阶 / 二阶的纯露芳息不触发二命减抗；只有燃烧检查产生的香韵会重置 8 秒品阶回落计时，一命、
六命产生的香韵不会；突破四按本次命中前敌人是否处于燃烧状态判断。一命对燃烧状态的敌人造成草元素伤害的触发只在按帧
战斗中由适配器判断（显式接口只响应燃烧反应事件）。突破天赋「顶空集香」降低燃烧对队伍的伤害，本项目不模拟自伤。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from .definition import (CHARACTER_ID, DEFINITION, BURST_LEVEL, CASE_MAX_LEVEL, UPGRADE_SCENTS, A4_PER_1000_ATTACK,
                         A4_CAP, C1_BONUS, C1_INTERVAL, C2_SHRED, C2_DURATION, C6_DURATION, C6_SCENTS, C6_RATIO,
                         A4_NAME, C1_NAME, C2_NAME, C6_NAME, CASE_NAME, SCENT_NAME, CLEARDEW_NAME, TRACE_NAME)
from .models import EmilieHitInputs, EmilieInputs, EmilieState

ID = CHARACTER_ID
SOURCE = 'character:emilie'
NORMALS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4')
TRACE_ATTACKS = (*NORMALS, 'charged_attack')
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
CASE_ATTACKS = {'case_attack': ('case_level1', 1), 'case_attack_2': ('case_level2', 2)}
BURST_TICK = 'case_attack_3'
C2_KEYS = ('skill', 'spiritbreath', 'case_level3', 'cleardew')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation='refresh', duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'emilie.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, EmilieState())


def _context(request):
    _, member = owner(request)
    return member, request.character_states.get(ID)


def _own_key(skill):
    source = skill.source
    return source.key if source is not None and source.character_id == ID else None


# ---- 柔灯之匣与香韵 ----------------------------------------------------------------------------

def spawn_case(state: EmilieState) -> bool:
    """元素战技创造一阶柔灯之匣并清空香韵；三阶存在期间不创造（返回 False，按帧战斗只刷新品阶回落计时）。"""
    if state.case_level == BURST_LEVEL:
        record_rule('skill', False, f'{CASE_NAME}·三阶存在：不创造新的{CASE_NAME}')
        return False
    state.case_level, state.scents = 1, 0
    record_rule('skill', True, f'创造{CASE_NAME}·一阶')
    return True


def expire_case(state: EmilieState):
    """一阶 / 二阶柔灯之匣持续时间结束。"""
    if 0 < state.case_level < BURST_LEVEL:
        state.case_level = 0
        record_rule('skill', True, f'{CASE_NAME}持续时间结束')


def open_burst_case(state: EmilieState):
    """香氛演绎：收存现有的一阶 / 二阶柔灯之匣，创造三阶；香韵保留（gcsim）。"""
    state.stored_level = state.case_level if 0 < state.case_level < BURST_LEVEL else 0
    state.case_level = BURST_LEVEL
    record_rule('burst', True, f'创造{CASE_NAME}·三阶', stored=state.stored_level)


def end_burst_case(state: EmilieState):
    """三阶持续时间结束；收存的柔灯之匣在 ``return_case`` 时放回。"""
    if state.case_level == BURST_LEVEL:
        state.case_level = 0
        record_rule('burst', True, f'{CASE_NAME}·三阶持续时间结束')


def return_case(state: EmilieState) -> int:
    """放回收存的柔灯之匣（未收存时为一阶），持续时间重置；返回放回的品阶。"""
    level, state.stored_level = state.stored_level or 1, 0
    state.case_level = level
    record_rule('burst', True, f'放回{CASE_NAME}', level=level)
    return level


def generate_scent(state: EmilieState, reason: str):
    state.scents += 1
    record_rule('scent', True, f'产生{SCENT_NAME}', reason=reason, scents=state.scents, level=state.case_level)


def collect_scents(state: EmilieState, member, reset_expired: bool = False) -> bool:
    """萃集香韵（gcsim lumidouceScentCollect）：8 秒未产生香韵时二阶回到一阶并清空香韵；满两枚时一阶提升为二阶，
    二阶则由突破一消耗两枚浸析出清露香氛。返回是否应施放 ``cleardew``。"""
    if not 0 < state.case_level < BURST_LEVEL:
        return False
    if reset_expired and state.case_level > 1:
        state.case_level, state.scents = 1, 0
        record_rule('collect', True, f'8 秒内未萃集{SCENT_NAME}：回到一阶')
    if state.scents < UPGRADE_SCENTS:
        return False
    if state.case_level < CASE_MAX_LEVEL:
        state.case_level += 1
        state.scents -= UPGRADE_SCENTS
        record_rule('collect', True, f'萃集两枚{SCENT_NAME}：{CASE_NAME}提升为二阶', scents=state.scents)
        return False
    if member.character.ascension < 1:
        return False
    state.scents -= UPGRADE_SCENTS
    record_rule('a1', True, f'萃集两枚{SCENT_NAME}：浸析出{CLEARDEW_NAME}', scents=state.scents)
    return True


def c1_scent(request, effects, reason):
    """一命：队伍触发燃烧，或对燃烧状态的敌人造成草元素伤害时额外产生一枚香韵（2.9 秒一次）。"""
    member, state = _context(request)
    if member is None or state is None or cons_of(member) < 1:
        return
    if not state.c1_ready:
        record_rule('c1', False, f'{C1_NAME}限频中', reason=reason)
        return
    state.c1_ready = False
    state_event(effects, 'c1', duration=C1_INTERVAL)
    generate_scent(state, f'{C1_NAME}：{reason}')


def apply_trace(request, state, member, effects):
    """六命：创造柔灯之匣或三阶时获得香迹留驻（5 秒；12 秒一次，``EmilieInputs.trace_ready`` 确认）。"""
    if cons_of(member) < 6:
        return
    inputs = request.character_inputs.get(ID) or EmilieInputs()
    if not inputs.trace_ready:
        record_rule('c6', False, f'{TRACE_NAME}限频中')
        return
    state.trace, state.trace_scents = True, 0
    state_event(effects, 'trace', duration=C6_DURATION)
    record_rule('c6', True, f'获得{TRACE_NAME}')


def on_event(request, event, effects):
    if isinstance(event, ReactionEvent) and event.reaction == Reaction.BURNING and not event.ongoing:
        c1_scent(request, effects, '触发燃烧')


# ---- 伤害与增益 --------------------------------------------------------------------------------

def target_burning(request, context):
    """突破四判定：显式逐段输入优先，否则读 ``enemy_auras``（本次命中反应前的状态）；未知为 False。"""
    inputs = context.character_inputs.get(ID)
    if isinstance(inputs, EmilieHitInputs) and inputs.target_burning is not None:
        return inputs.target_burning
    return context.enemy_auras is not None and 'burning' in context.enemy_auras


def apply_hit_modifiers(request, resolution, context, effects):
    """突破四：对燃烧状态的敌人增伤；一命：撷萃调香与清露香氛增伤 20%；六命：香迹留驻的普攻 / 重击附加伤害。"""
    key = _own_key(resolution.skill)
    if key is None:
        return
    index, member = owner(request)
    if member.character.ascension >= 4 and target_burning(request, context):
        resolution.buffs.append(_buff('a4', name=A4_NAME, conversions=[StatConversion(
            source='attack', target='damage_bonus', ratio=A4_PER_1000_ATTACK / 100 / 1000, cap=A4_CAP / 100)]))
    if cons_of(member) >= 1 and (resolution.skill.damage_type == 'skill' or key == 'cleardew'):
        resolution.buffs.append(_buff('c1', name=C1_NAME, damage_bonus=C1_BONUS))
    if key in TRACE_ATTACKS and resolution.skill.element == Element.DENDRO and cons_of(member) >= 6:
        flat = C6_RATIO / 100 * resolve_member_stats(request, index)['attack']
        resolution.additive_base_damage += flat
        record_rule('c6', True, f'{TRACE_NAME}：附加伤害', flat=flat)


def after_hit(request, resolution, context, effects, health_events):
    """二命：撷萃调香、香氛演绎与清露香氛命中时降低草元素抗性；六命：香迹留驻的普攻 / 重击命中后产生香韵。"""
    key = _own_key(resolution.skill)
    if key is None or not context.hit:
        return
    member, state = _context(request)
    if key in C2_KEYS and cons_of(member) >= 2:
        effects.applied_effects.append(AppliedEffect(
            effect_id='emilie.c2', source_id=ID, target='enemy', duration=C2_DURATION,
            buff=_buff('c2', name=C2_NAME, elemental_resistance_shred={Element.DENDRO: C2_SHRED})))
    if key in TRACE_ATTACKS and resolution.skill.element == Element.DENDRO and cons_of(member) >= 6:
        generate_scent(state, TRACE_NAME)
        if state.trace:
            if state.trace_scents + 1 >= C6_SCENTS:
                state.trace, state.trace_scents = False, 0
                state_event(effects, 'trace', 'clear')
                record_rule('c6', True, f'产生 {C6_SCENTS} 枚{SCENT_NAME}：{TRACE_NAME}结束')
            else:
                state.trace_scents += 1


# ---- 动作 ------------------------------------------------------------------------------------

def _trace_attack(skill):
    """香迹留驻：普攻与重击转为不能被附魔覆盖的草元素伤害（施放时判定，gcsim 同）。"""
    return skill.model_copy(update={'element': Element.DENDRO})


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in TRACE_ATTACKS or key in PLUNGES:
        skill = DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final')
        if key in TRACE_ATTACKS and state.trace and cons_of(member) >= 6:
            skill = _trace_attack(skill)
        effects.damages = [skill]
    elif key == 'skill':
        effects.damages = [DEFINITION.damage('skill', DEFINITION.action_level(request, 'combat2'), 'final')]
        spawn_case(state)
        apply_trace(request, state, member, effects)  # gcsim：三阶期间施放也会尝试获得香迹留驻
    elif key in CASE_ATTACKS:
        component, count = CASE_ATTACKS[key]
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage(component, level, 'final') for _ in range(count)]
    elif key == 'spiritbreath':
        effects.damages = [DEFINITION.damage('spiritbreath', DEFINITION.action_level(request, 'combat2'), 'final')]
    elif key == 'cleardew':
        if member.character.ascension < 1:
            raise ValueError(f'Emilie needs ascension 1 for {CLEARDEW_NAME}')
        effects.damages = [DEFINITION.damage('cleardew', 10, 'final')]
    elif key == 'burst':
        open_burst_case(state)
        apply_trace(request, state, member, effects)
    elif key == BURST_TICK:
        effects.damages = [DEFINITION.damage('case_level3', DEFINITION.action_level(request, 'combat3'), 'final')]
    else:
        raise ValueError(f'Unsupported Emilie action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('trace', 'c1', 'case')


def expire_emilie(request, key):
    """推进指定状态的到期并返回新请求（``trace`` / ``c1`` / ``case``）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'trace':
        state.trace, state.trace_scents = False, 0
        record_rule('c6', True, f'{TRACE_NAME}持续时间结束')
    elif key == 'c1':
        state.c1_ready = True
    elif key == 'case':
        expire_case(state)
    else:
        raise ValueError(f'Unknown Emilie effect: {key}')
