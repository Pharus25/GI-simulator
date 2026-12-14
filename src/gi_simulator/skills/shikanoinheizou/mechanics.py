"""鹿野院平藏：动作效果、变格与正论、聚风真眼、天赋与命座规则。

规则来源：genshin-db ChineseSimplified/talents/shikanoinheizou.json、constellations/shikanoinheizou.json；
动作帧数、长按蓄力间隔（45 帧/层，满层长按 17 帧）、产球冷却（0.2 秒）、聚风真眼延迟（40 帧）与
元素转化优先级（火>水>雷>冰）参考 gcsim。
与 gcsim 的已知差异：
1. 变格持续时间按本地数据 60 秒在到期时清零（gcsim 未实现变格自然过期）。
2. 四命「虚言假说百物语」按本地描述在「聚风真眼」爆发命中后恢复能量，无附着未生成真眼时不回能
   （gcsim 在真空弹命中判定标记时即回能 9 点）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    FollowupAction,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4_hit_1,
    normal_attack_4_hit_2,
    normal_attack_4_hit_3,
    normal_attack_5,
    plunge_collision,
)
from .definition import (
    A4_DURATION,
    A4_EM_BONUS,
    C4_EXTRA_ENERGY,
    C4_FIRST_ENERGY,
    C4_MAX_ENERGY,
    C6_CONVICTION_CRIT_DAMAGE,
    C6_CRIT_RATE_PER_STACK,
    CHARACTER_ID,
    CONSTELLATION_NAMES,
    DEFINITION,
    IRIS_ELEMENTS,
    MAX_DECLENSION,
    SKILL_PARAMS,
    SWIRL_REACTIONS,
    TALENT_NAMES,
)
from .models import ShikanoinheizouHitInputs, ShikanoinheizouInputs, ShikanoinheizouState

ID = CHARACTER_ID
SOURCE = 'character:shikanoinheizou'
EXPIRY_KEYS = ('declension',)

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'normal_attack_4': (normal_attack_4_hit_1, normal_attack_4_hit_2, normal_attack_4_hit_3),
    'normal_attack_5': (normal_attack_5,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace(
        'character_mechanism',
        SOURCE,
        message,
        mechanism_id=f'{SOURCE}.{key}',
        status='triggered' if applied else 'skipped',
        owner_id=ID,
        **details,
    )


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects: ActionEffects, key: str, operation: str, duration: float | None = None) -> None:
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'shikanoinheizou.{key}', operation=operation, duration=duration)
    )


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, ShikanoinheizouState())


def parse_skill_hold(params: dict[str, int] | None) -> bool:
    if not params:
        return False
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Unsupported shikanoinheizou skill params: {sorted(unknown)}')
    hold = params.get('hold', 0)
    if hold < 0:
        raise ValueError(f'shikanoinheizou skill hold must be non-negative, got {hold}')
    return hold != 0


def grant_declension_in_place(state: ShikanoinheizouState, amount: int = 1) -> int:
    """增加变格层数（上限 4），返回实际增加后的层数。"""
    before = state.declension_stacks
    state.declension_stacks = min(MAX_DECLENSION, before + amount)
    return state.declension_stacks


def expire_in_place(request: ActionRequest, name: str) -> None:
    state = request.character_states.get(ID)
    if state is None:
        return
    if name == 'declension':
        state.declension_stacks = 0


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    params = request.action.params or {}
    if key in BASIC_ATTACKS:
        if params:
            raise ValueError(f'Unsupported shikanoinheizou.{key} params: {sorted(params)}')
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(
            damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]]
        )
    if key in ('skill', 'skill_hold'):
        if key == 'skill_hold' and params:
            raise ValueError(f'Unsupported shikanoinheizou.skill_hold params: {sorted(params)}')
        if key == 'skill':
            parse_skill_hold(params)
        level = DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[DEFINITION.damage('skill', level, 'final')])
    if key == 'burst':
        if params:
            raise ValueError(f'Unsupported shikanoinheizou.burst params: {sorted(params)}')
        state = request.character_states.get(ID)
        if state is not None:
            state.burst_c4_energy_gained = 0.0
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[DEFINITION.damage('burst', level, 'final')])
    if key == 'windmuster_iris':
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[DEFINITION.damage('windmuster_iris', level, 'final')])
    raise ValueError(f'Unsupported shikanoinheizou action: {key}')


def apply_skill_declension(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """命中前应用变格/正论倍率提升与六命暴击率/暴伤加成。"""
    skill_obj = resolution.skill
    if (
        request.party[request.caster_index].character.id != ID
        or skill_obj.source is None
        or skill_obj.source.character_id != ID
        or skill_obj.source.key != 'skill'
    ):
        return
    state = request.character_states.get(ID)
    inputs = request.character_inputs.get(ID)
    if isinstance(inputs, ShikanoinheizouInputs) and inputs.declension_stacks is not None:
        stacks = inputs.declension_stacks
    elif state is not None:
        stacks = state.declension_stacks
    else:
        stacks = 0

    level = DEFINITION.action_level(request, 'combat2')
    base_mult = DEFINITION.parameter('combat2', 'param1', level)
    dec_bonus = DEFINITION.named_parameter('declension_bonus', level)
    conv_bonus = DEFINITION.named_parameter('conviction_bonus', level)
    extra_mult = stacks * dec_bonus
    if stacks >= MAX_DECLENSION:
        extra_mult += conv_bonus
    if extra_mult:
        resolution.talent_multiplier *= (base_mult + extra_mult) / base_mult
    record_rule(
        'skill_declension',
        stacks > 0,
        f'勠心拳消耗 {stacks} 层变格',
        stacks=stacks,
        conviction=stacks >= MAX_DECLENSION,
        extra_multiplier=extra_mult * 100.0,
    )

    _, member = owner(request)
    if member is not None and cons_of(member) >= 6 and stacks > 0:
        cr = stacks * C6_CRIT_RATE_PER_STACK
        cd = C6_CONVICTION_CRIT_DAMAGE if stacks >= MAX_DECLENSION else 0.0
        resolution.buffs.append(
            buff('c6', name=CONSTELLATION_NAMES['c6'], crit_rate=cr, crit_damage=cd)
        )
        record_rule('c6', True, '六命奇想天开捕物帐加成', crit_rate=cr, crit_damage=cd)


def _resolve_iris_element(context) -> str | None:
    """聚风真眼的元素：显式输入优先，否则取真空弹结算后（扩散消耗之后）目标仍有的附着，按火、水、雷、冰的顺序（gcsim
    的附着检查回调在真空弹扩散之后执行，附着被扩散耗尽时不生成真眼）。"""
    hit_input = context.character_inputs.get(ID)
    if isinstance(hit_input, ShikanoinheizouHitInputs) and hit_input.iris_element is not None:
        return hit_input.iris_element
    if context.auras_after_hit is not None:
        present = {a.lower() for a in context.auras_after_hit}
        if 'frozen' in present:
            present.add('cryo')
        for ele in IRIS_ELEMENTS:
            if ele in present:
                return ele
    return None


def resolve_hit_triggers(
    request: ActionRequest, resolution, context, effects: ActionEffects, health_events
) -> None:
    """命中后：勠心拳清零变格并触发突破二；真空弹触发聚风真眼；聚风真眼触发四命回能。"""
    skill_obj = resolution.skill
    if (
        request.party[request.caster_index].character.id != ID
        or skill_obj.source is None
        or skill_obj.source.character_id != ID
        or not context.hit
    ):
        return
    index, member = owner(request)
    if member is None:
        return
    state = request.character_states.get(ID)
    src_key = skill_obj.source.key

    if src_key == 'skill':
        if state is not None and state.declension_stacks > 0:
            state.declension_stacks = 0
            state_event(effects, 'declension', 'clear')
        if member.character.ascension >= 4:
            for target in range(len(request.party)):
                if target != index:
                    effects.applied_effects.append(
                        AppliedEffect(
                            effect_id='shikanoinheizou.a4',
                            source_id=ID,
                            target='member',
                            target_index=target,
                            duration=A4_DURATION,
                            buff=buff('a4', name='因由勘破', elemental_mastery=A4_EM_BONUS),
                            origin=origin('a4'),
                        )
                    )
            record_rule('a4', True, '勠心拳命中，全队其他角色元素精通提高 80 点', mastery=A4_EM_BONUS)

    elif src_key == 'burst':
        ele = _resolve_iris_element(context)
        if ele is not None:
            level = DEFINITION.action_level(request, 'combat3')
            iris_skill = DEFINITION.damage('windmuster_iris', level, 'final').model_copy(
                update={'element': Element[ele.upper()]}
            )
            effects.followups.append(
                FollowupAction(
                    source_id=ID,
                    reason=f'{TALENT_NAMES["combat3"]} · 聚风真眼',
                    phase='after_hit',
                    skill=iris_skill,
                )
            )
            record_rule('burst_iris', True, '凝聚聚风真眼', element=ele)
        else:
            record_rule('burst_iris', False, '目标无有效水火雷冰附着，未生成聚风真眼')

    elif src_key == 'windmuster_iris':
        if cons_of(member) >= 4 and state is not None:
            if state.burst_c4_energy_gained < C4_MAX_ENERGY:
                if state.burst_c4_energy_gained == 0.0:
                    gain = C4_FIRST_ENERGY
                else:
                    gain = min(C4_EXTRA_ENERGY, C4_MAX_ENERGY - state.burst_c4_energy_gained)
                state.burst_c4_energy_gained += gain
                effects.energy_events.append(
                    EnergyEvent(
                        kind='direct_energy',
                        source_id=ID,
                        target_id=ID,
                        amount=gain,
                        reason=CONSTELLATION_NAMES['c4'],
                    )
                )
                record_rule('c4', True, f'聚风真眼爆发恢复 {gain} 点元素能量', energy=gain)


def apply_swirl_a1(request: ActionRequest, event, effects: ActionEffects) -> bool:
    """突破一：鹿野院平藏在场上触发扩散、星扩散反应时获得 1 层变格。"""
    if (
        not isinstance(event, ReactionEvent)
        or event.source_id != ID
        or event.reaction.value not in SWIRL_REACTIONS
    ):
        return False
    index, member = owner(request)
    if member is None or member.character.ascension < 1:
        return False
    if request.active_index != index:
        return False
    state = request.character_states.get(ID)
    if state is None:
        return False
    stacks = grant_declension_in_place(state, 1)
    duration = DEFINITION.named_parameter('declension_duration', 10)
    state_event(effects, 'declension', 'refresh', duration)
    record_rule('a1', True, '在场触发扩散反应，获得 1 层变格', stacks=stacks)
    return True
