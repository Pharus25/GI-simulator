"""瓦列里：冲击势能、蓄雷护盾、攻斥指令、雷霰重弹与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/valeriy.json、constellations/valeriy.json 与游戏内术语说明。
- 攻斥指令：仅当前场上角色的普攻/重击/下落/战技/爆发命中时消耗 1 层（非辉映时作用于普通雷伤，辉映·星超导时作用于直接星超导雷伤）。
- 冲击势能初始上限 100（游戏内术语说明，四命 +30 至 130）；施放 E/Q 后 0.8 秒内若势能 ≥ 40，下一次普攻转为特殊重击。
- 突破一：保持本地文本「队伍中附近的当前场上其他角色」（术语词条写「当前场上角色」，以本地为准）。
- 显式接口中施放特殊重击后触发「攻斥指令」；按帧战斗由适配器同步极星辉域的「辉映·星超导」状态。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ShieldEndEvent, ShieldEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    burst_initial,
    cast_salvo_tick,
    charged_attack,
    high_plunge,
    low_plunge,
    mortar_shot,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    plunge_collision,
    salvo_tick,
    skill_damage,
)
from .definition import (
    A1_MOMENTUM_CAP,
    A1_MOMENTUM_GAIN,
    A4_NORMAL_BONUS_PER_MOMENTUM,
    A4_RADIANCE_BONUS_PER_MOMENTUM,
    BURST_NAME,
    C1_BASE_ENERGY,
    C1_COOLDOWN,
    C1_FIRST_SKILL_EXTRA_RATIO,
    C1_MAX_ENERGY,
    C1_NAME,
    C1_STEP_ENERGY,
    C1_STEP_MOMENTUM,
    C2_EM,
    C2_EM_DURATION,
    C2_MAX_OVERFLOW_CONVERTED,
    C2_NAME,
    C2_SHIELD_ATK_PER_OVERFLOW,
    C4_A1_MOMENTUM_CAP,
    C4_GAIN_EFFICIENCY,
    C4_MAX_BONUS,
    C6_DAMAGE_BONUS,
    C6_DEBUFF_DURATION,
    C6_ELECTRO_CRIT_RATE,
    C6_NAME,
    C6_STELLAR_CRIT_DAMAGE,
    CHARACTER_ID,
    DEFINITION,
    DIRECTIVE_NAME,
    IMPACT_MOMENTUM_MAX,
    NA_TO_MORTAR_WINDOW,
    SKILL_MOMENTUM_GAIN,
    SPECIAL_CA_THRESHOLD,
)
from .models import ValeriyInputs, ValeriyState

ID = CHARACTER_ID
SOURCE = 'character:valeriy'
SHIELD_KEY = f'character:{ID}'
EXPIRY_KEYS = frozenset({'directive', 'burst_salvo', 'c1_icd', 'c6_debuff', 'na_to_mortar'})
DIRECTIVE_DAMAGE_TYPES = frozenset({'normal', 'charged', 'plunge', 'skill', 'burst'})

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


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


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'valeriy.{key}', operation=operation, duration=duration))


def own_attack(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['attack']


def initialize_state(request):
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, ValeriyState())


def momentum_cap(cons: int) -> float:
    return IMPACT_MOMENTUM_MAX + (C4_MAX_BONUS if cons >= 4 else 0.0)


def a1_momentum_cap(cons: int) -> float:
    return C4_A1_MOMENTUM_CAP if cons >= 4 else A1_MOMENTUM_CAP


def gain_momentum(request, state: ValeriyState, member, raw_amount: float) -> tuple[float, float]:
    """增加冲击势能（含四命获取效率）；二命在护盾庇护下溢出时返回追加的护盾吸收量。"""
    cons = cons_of(member)
    amount = raw_amount * (C4_GAIN_EFFICIENCY if cons >= 4 else 1.0)
    cap = momentum_cap(cons)
    headroom = max(0.0, cap - state.impact_momentum)
    gained = min(amount, headroom)
    state.impact_momentum += gained
    overflow = amount - gained
    shield_bonus = 0.0
    if cons >= 2 and state.shield_active and overflow > 0 and state.impact_momentum >= cap:
        remaining_cap = max(0.0, C2_MAX_OVERFLOW_CONVERTED - state.c2_overflow_converted)
        converted = min(overflow, remaining_cap)
        if converted > 0:
            state.c2_overflow_converted += converted
            shield_bonus = converted * C2_SHIELD_ATK_PER_OVERFLOW * own_attack(request)
            record_rule('c2', True, '溢出冲击势能转化为蓄雷护盾吸收量',
                        converted=converted, shield_bonus=shield_bonus)
    return gained, shield_bonus


def shield_base_absorption(request, level: int) -> float:
    return DEFINITION.named_parameter('shield_atk_ratio', level) * own_attack(request) + \
        DEFINITION.named_parameter('shield_flat', level)


def cast_skill(request, effects, state: ValeriyState, member, level: int):
    state.skill_level = level
    cons = cons_of(member)
    base_absorption = shield_base_absorption(request, level)
    duration = DEFINITION.named_parameter('shield_duration', level)
    state.shield_active = True
    state.c2_overflow_converted = 0.0
    state.na_to_mortar_active = True
    state_event(effects, 'na_to_mortar', 'refresh', NA_TO_MORTAR_WINDOW)

    raw_gain = SKILL_MOMENTUM_GAIN
    if cons >= 1 and not state.c1_first_skill_used:
        state.c1_first_skill_used = True
        raw_gain *= 1.0 + C1_FIRST_SKILL_EXTRA_RATIO
        record_rule('c1', True, '首次施放战技额外获得 150% 冲击势能', raw_gain=raw_gain)

    gained, shield_bonus = gain_momentum(request, state, member, raw_gain)
    effects.emitted_events.append(ShieldEvent(
        source_id=ID,
        element='electro',
        target_id=request.party[request.active_index].character.id,
        absorption=base_absorption + shield_bonus,
        duration=duration,
    ))
    record_rule('shield', True, '施放战技展开蓄雷护盾并获得冲击势能',
                gained=gained, momentum=state.impact_momentum, absorption=base_absorption + shield_bonus)

    if cons >= 2:
        buff = register_buff_source(
            Buff(name=C2_NAME, elemental_mastery=C2_EM), SOURCE, f'{SOURCE}.c2', owner_id=ID
        )
        for index in range(len(request.party)):
            effect = AppliedEffect(
                effect_id='valeriy.c2_em',
                source_id=ID,
                target='member',
                target_index=index,
                duration=C2_EM_DURATION,
                buff=buff,
                origin=origin('c2'),
            )
            effects.immediate_effects.append(effect)
            effects.applied_effects.append(effect)
        record_rule('c2', True, '施放战技后全队元素精通提升', mastery=C2_EM, duration=C2_EM_DURATION)

    effects.damages.append(skill_damage(level=level, level_mode='final'))


def cast_special_charged(request, effects, state: ValeriyState, member, level: int):
    consumed = state.impact_momentum
    state.impact_momentum = 0.0
    state.na_to_mortar_active = False
    state.pending_directive_consumed = consumed
    state.directive_level = level
    record_rule('momentum', True, '消耗冲击势能施放臼炮直射·抵近轰击', consumed=consumed)

    if cons_of(member) >= 1:
        if state.c1_ready:
            # 超过 40 点的部分每 10 点额外恢复 1.5 点，至多 15 点（按连续比例折算）。
            energy = min(C1_MAX_ENERGY, C1_BASE_ENERGY + ((consumed - SPECIAL_CA_THRESHOLD) / C1_STEP_MOMENTUM) * C1_STEP_ENERGY)
            effects.energy_events.append(EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID, amount=energy, reason=C1_NAME
            ))
            state.c1_ready = False
            state_event(effects, 'c1_icd', 'refresh', C1_COOLDOWN)
            record_rule('c1', True, '特殊重击恢复元素能量', energy=energy, consumed=consumed)
        else:
            record_rule('c1', False, '一命回能处于 15 秒冷却中')

    effects.damages.append(mortar_shot(level=level, level_mode='final'))


def cast_charged(request, effects, state: ValeriyState, member, level: int):
    inputs = request.character_inputs.get(ID) or ValeriyInputs()
    if not inputs.force_normal_charged and state.impact_momentum >= SPECIAL_CA_THRESHOLD:
        cast_special_charged(request, effects, state, member, level)
    else:
        effects.damages.append(charged_attack(level=level, level_mode='final'))


def cast_burst(request, effects, state: ValeriyState, level: int, base_level: int):
    duration = DEFINITION.named_parameter('burst_duration', level)
    state.burst_active = True
    state.a1_gained = 0.0
    state.na_to_mortar_active = True
    state_event(effects, 'burst_salvo', 'refresh', duration)
    state_event(effects, 'na_to_mortar', 'refresh', NA_TO_MORTAR_WINDOW)
    effects.damages.append(burst_initial(level=level, level_mode='final'))
    effects.periodic_effects.append(PeriodicEffect(
        effect_id='valeriy.burst_salvo',
        source_id=ID,
        name=BURST_NAME,
        target='enemy',
        duration=duration,
        action=cast_salvo_tick(level=base_level, level_mode=request.action.level_mode),
        interval=None,
        snapshot=True,
    ))
    record_rule('burst', True, '施放元素爆发并降下雷霰重弹', duration=duration)


def trigger_a1(request, state: ValeriyState, member) -> tuple[float, float]:
    """突破一：雷霰重弹期间场上其他角色的雷元素攻击命中时获得 5 点冲击势能（至多 80 / 四命 104）。
    注：游戏内术语词条写「当前场上角色」，本地天赋描述写「当前场上其他角色」，以本地为准。"""
    if member.character.ascension < 1 or not state.burst_active:
        return 0.0, 0.0
    cons = cons_of(member)
    cap = a1_momentum_cap(cons)
    if state.a1_gained >= cap:
        record_rule('a1', False, '本次爆发通过突破一获得的冲击势能已达上限', cap=cap)
        return 0.0, 0.0
    raw = A1_MOMENTUM_GAIN
    eff = raw * (C4_GAIN_EFFICIENCY if cons >= 4 else 1.0)
    allowed_eff = min(eff, cap - state.a1_gained)
    state.a1_gained += allowed_eff
    # 按效率折算回 raw 传入 gain_momentum，避免重复乘 C4_GAIN_EFFICIENCY
    raw_allowed = allowed_eff / (C4_GAIN_EFFICIENCY if cons >= 4 else 1.0)
    gained, shield_bonus = gain_momentum(request, state, member, raw_allowed)
    record_rule('a1', True, '雷霰重弹期间其他角色雷伤命中获得冲击势能',
                a1_gained=state.a1_gained, momentum=state.impact_momentum)
    return gained, shield_bonus


def directive_attack_ratio(state: ValeriyState, member, *, stellar: bool) -> float:
    param = 'directive_stellar_bonus' if stellar else 'directive_electro_bonus'
    ratio = DEFINITION.named_parameter(param, state.directive_level)
    if member.character.ascension >= 4:
        per_point = A4_RADIANCE_BONUS_PER_MOMENTUM if state.radiance == 'stellar_conduct' else A4_NORMAL_BONUS_PER_MOMENTUM
        ratio += state.directive_consumed * per_point
    return ratio


def apply_directive_hit(request, resolution):
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None or state.directive_stacks <= 0:
        return
    if request.caster_index != request.active_index:
        return
    skill = resolution.skill
    if skill.element != Element.ELECTRO or skill.damage_type not in DIRECTIVE_DAMAGE_TYPES:
        return
    radiance_conduct = state.radiance == 'stellar_conduct'
    if radiance_conduct:
        if skill.reaction_damage != Reaction.STELLAR_CONDUCT:
            return
    else:
        if skill.reaction_damage is not None:
            return
    state.directive_stacks -= 1
    holder_id = request.party[request.caster_index].character.id
    addition = directive_attack_ratio(state, member, stellar=radiance_conduct) * resolve_member_stats(request, index)['attack']
    if radiance_conduct:
        resolution.buffs.append(register_buff_source(
            Buff(
                name=DIRECTIVE_NAME,
                reaction_modifiers=[ReactionModifier(
                    name=f'{DIRECTIVE_NAME}·附加伤害',
                    reactions={Reaction.STELLAR_CONDUCT},
                    additive_base_damage=addition,
                    origin=origin('directive'),
                )],
            ),
            SOURCE,
            f'{SOURCE}.directive',
            owner_id=ID,
        ))
    else:
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(BuffUsage(
            name=f'{DIRECTIVE_NAME}·附加伤害',
            origin=origin('directive'),
            recipient_id=holder_id,
            values={'additive_base_damage': addition},
            category='modifier',
        ))
    record_rule('directive', True, '攻斥指令提高伤害',
                holder=holder_id, addition=addition, stellar=radiance_conduct, remaining=state.directive_stacks)


def apply_c6_hit(request, resolution):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or cons_of(member) < 6:
        return
    skill = resolution.skill
    source = skill.source
    if source is not None and source.character_id == ID and source.key in ('mortar_shot', 'salvo_tick'):
        resolution.buffs.append(register_buff_source(
            Buff(name=C6_NAME, damage_bonus=C6_DAMAGE_BONUS), SOURCE, f'{SOURCE}.c6', owner_id=ID
        ))
        record_rule('c6', True, '六命提高特殊重击/雷霰重弹伤害', action_key=source.key)
    if state.c6_debuff_active and skill.element == Element.ELECTRO and skill.reaction_damage is None:
        resolution.buffs.append(register_buff_source(
            Buff(name=C6_NAME, crit_rate=C6_ELECTRO_CRIT_RATE), SOURCE, f'{SOURCE}.c6', owner_id=ID
        ))
        record_rule('c6', True, '六命提高敌人受到的雷元素伤害暴击率', crit_rate=C6_ELECTRO_CRIT_RATE)


def before_hit(request, resolution, context, effects):
    apply_c6_hit(request, resolution)
    apply_directive_hit(request, resolution)


def after_hit(request, resolution, context, effects, health_events):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    if source.key == 'mortar_shot':
        stacks = int(DEFINITION.named_parameter('directive_stacks', state.directive_level))
        duration = DEFINITION.named_parameter('directive_duration', state.directive_level)
        state.directive_stacks = stacks
        state.directive_consumed = state.pending_directive_consumed
        state.pending_directive_consumed = 0.0
        state_event(effects, 'directive', 'refresh', duration)
        record_rule('directive', True, '特殊重击命中后赋予攻斥指令',
                    stacks=stacks, duration=duration, consumed=state.directive_consumed)
    if cons_of(member) >= 6 and source.key in ('mortar_shot', 'salvo_tick'):
        state.c6_debuff_active = True
        state_event(effects, 'c6_debuff', 'refresh', C6_DEBUFF_DURATION)
        record_rule('c6', True, '六命施加雷伤暴击率与星超导暴伤增益状态', duration=C6_DEBUFF_DURATION)


def prepare_reaction_damage(request, damage, effects):
    if damage.reaction != Reaction.STELLAR_CONDUCT:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    if cons_of(member) >= 6 and state.c6_debuff_active:
        mod = ReactionModifier(
            name=C6_NAME,
            reactions={Reaction.STELLAR_CONDUCT},
            crit_rate=C6_ELECTRO_CRIT_RATE,
            crit_damage=C6_STELLAR_CRIT_DAMAGE,
        )
        for contribution in damage.contributors:
            contribution.modifiers.append(mod)


def on_event(request, event, effects):
    state = request.character_states.get(ID)
    if state is None:
        return
    if isinstance(event, ShieldEndEvent) and event.key == SHIELD_KEY:
        state.shield_active = False
        state.c2_overflow_converted = 0.0
        record_rule('shield', True, '蓄雷护盾结束', reason=event.reason)


def expire_in_place(request, key: str):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'directive':
        state.directive_stacks = 0
        state.directive_consumed = 0.0
    elif key == 'burst_salvo':
        state.burst_active = False
    elif key == 'c1_icd':
        state.c1_ready = True
    elif key == 'c6_debuff':
        state.c6_debuff_active = False
    elif key == 'na_to_mortar':
        state.na_to_mortar_active = False
    else:
        raise ValueError(f'Unknown Valeriy effect: {key}')
    record_rule(key, True, f'瓦列里状态 {key} 到期')


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key.startswith('normal_attack_') and state.na_to_mortar_active and state.impact_momentum >= SPECIAL_CA_THRESHOLD:
        level = DEFINITION.action_level(request, 'combat1')
        cast_special_charged(request, effects, state, member, level)
        return effects
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        cast_charged(request, effects, state, member, level)
        return effects
    if key == 'mortar_shot':
        level = DEFINITION.action_level(request, 'combat1')
        if state.impact_momentum < SPECIAL_CA_THRESHOLD:
            raise ValueError('mortar_shot requires at least 40 Impact Momentum')
        cast_special_charged(request, effects, state, member, level)
        return effects
    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        cast_skill(request, effects, state, member, level)
        return effects
    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        cast_burst(request, effects, state, level, request.action.level)
        return effects
    if key == 'salvo_tick':
        if not state.burst_active:
            raise ValueError('Valeriy salvo_tick requires an active burst')
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(salvo_tick(level=level, level_mode='final'))
        return effects
    raise ValueError(f'Unsupported Valeriy action: {key}')
