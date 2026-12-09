"""云堇：旋云开相护盾、破嶂见旌仪飞云旗阵、突破四与命座规则。"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ReactionEvent, ShieldEvent, StateEvent
from gi_simulator.models.reactions import Reaction
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    burst,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3_hit_1,
    normal_attack_3_hit_2,
    normal_attack_4_hit_1,
    normal_attack_4_hit_2,
    normal_attack_5,
    plunge_collision,
    skill_charge_1,
    skill_charge_2,
    skill_press,
)
from .definition import (
    A4_ELEMENT_RATIOS,
    C2_DURATION,
    C2_NAME,
    C2_NORMAL_DMG_BONUS,
    C4_DEF_BONUS,
    C4_DURATION,
    C4_NAME,
    CHARACTER_ID,
    DEFINITION,
    FLAG_NAME,
    SKILL_HIT_FRAMES,
    SKILL_MAX_HOLD,
    SKILL_NAME,
    SKILL_PARAMS,
    SKILL_SHIELD_KEY,
)
from .models import YunjinState

ID = CHARACTER_ID
SOURCE = 'character:yunjin'
EXPIRY_KEYS = frozenset(('flag',))

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
    'normal_attack_4': (normal_attack_4_hit_1, normal_attack_4_hit_2),
    'normal_attack_5': (normal_attack_5,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}
SKILL_COMPONENTS = (skill_press, skill_charge_1, skill_charge_2)


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> YunjinState | None:
    return request.character_states.get(ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    emit_trace(
        'character_mechanism',
        SOURCE,
        message,
        mechanism_id=f'{SOURCE}.{key}',
        status='triggered' if applied else 'skipped',
        owner_id=ID,
        **details,
    )


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, YunjinState())
    outsiders = set(state.flag_stacks) - {m.character.id for m in request.party}
    if outsiders:
        raise ValueError(f'Flying Cloud Flag holders must belong to the party: {sorted(outsiders)}')


def parse_skill_params(params: dict[str, int], *, default_hold: int = 0) -> tuple[int, int]:
    """解析并校验战技参数，返回 (动画档位 anim_idx, 伤害蓄力档位 charge_level)。"""
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Yunjin skill does not accept parameters: {", ".join(sorted(unknown))}')
    hold = params.get('hold', default_hold)
    if type(hold) is not int or not 0 <= hold <= SKILL_MAX_HOLD:
        raise ValueError(f'Yunjin skill hold must be 0, 1, or 2, got {hold!r}')
    perfect = params.get('perfect', 0)
    if type(perfect) is not int or perfect not in (0, 1):
        raise ValueError(f'Yunjin skill perfect must be 0 or 1, got {perfect!r}')
    if perfect == 1:
        return 0, 2
    return hold, hold


def a4_bonus_ratio(request: ActionRequest, member) -> float:
    """突破四「莫从恒蹊」：按队伍不同元素类型数量追加云堇防御力比例。"""
    if member.character.ascension < 4:
        return 0.0
    element_count = len({m.character.element for m in request.party})
    return A4_ELEMENT_RATIOS.get(element_count, 0.0)


def c2_normal_bonus() -> Buff:
    return _buff('c2', name=C2_NAME, damage_bonus=C2_NORMAL_DMG_BONUS, damage_types=['normal'])


def c4_def_bonus() -> Buff:
    return _buff('c4', name=C4_NAME, defense_percent=C4_DEF_BONUS)


def cast_skill(request: ActionRequest) -> ActionEffects:
    own_index, _ = owner(request)
    params = dict(getattr(request.action, 'params', None) or {})
    default_hold = 2 if request.action.key == 'skill_hold' else 0
    anim_idx, charge_level = parse_skill_params(params, default_hold=default_hold)
    level = DEFINITION.action_level(request, 'combat2')

    max_hp = resolve_member_stats(request, own_index)['hp']
    shield_ratio = DEFINITION.named_parameter('shield_hp_ratio', level)
    shield_flat = DEFINITION.named_parameter('shield_flat', level)
    absorption = shield_ratio * max_hp + shield_flat
    shield_duration = SKILL_HIT_FRAMES[anim_idx] / 60.0

    record_rule(
        'skill_shield',
        True,
        f'施放{SKILL_NAME}，生成岩元素护盾',
        level=level,
        hold=charge_level,
        perfect=(1 if anim_idx == 0 and charge_level == 2 else 0),
        absorption=absorption,
        duration=shield_duration,
    )
    return ActionEffects(
        damages=[SKILL_COMPONENTS[charge_level](level=level, level_mode='final')],
        emitted_events=[
            ShieldEvent(
                source_id=ID,
                key=SKILL_SHIELD_KEY,
                element='geo',
                absorption=absorption,
                duration=shield_duration,
                protects='target',
                target_id=ID,
            )
        ],
    )


def cast_burst(request: ActionRequest) -> ActionEffects:
    _, member = owner(request)
    level = DEFINITION.action_level(request, 'combat3')
    cons = cons_of(member)
    state = request.character_states.setdefault(ID, YunjinState())

    stacks = int(DEFINITION.named_parameter('burst_stacks', level))
    duration = DEFINITION.named_parameter('burst_duration', level)

    state.flag_active = True
    state.flag_stacks = {m.character.id: stacks for m in request.party}
    state.burst_level = level

    record_rule('flag_grant', True, f'施放破嶂见旌仪，赋予全队{FLAG_NAME}', stacks=stacks, duration=duration, level=level)

    applied_effects: list[AppliedEffect] = []
    immediate_effects: list[AppliedEffect] = []
    if cons >= 2:
        c2_buff = c2_normal_bonus()
        for index in range(len(request.party)):
            effect = AppliedEffect(
                effect_id='yunjin.c2',
                source_id=ID,
                target='member',
                target_index=index,
                duration=C2_DURATION,
                buff=c2_buff,
                origin=origin('c2'),
            )
            applied_effects.append(effect)
            immediate_effects.append(effect)
        record_rule('c2', True, f'{C2_NAME}：全队普通攻击伤害提高 {C2_NORMAL_DMG_BONUS:.0f}%', duration=C2_DURATION)
    else:
        record_rule('c2', False, '未解锁二命')

    return ActionEffects(
        damages=[burst(level=level, level_mode='final')],
        applied_effects=applied_effects,
        immediate_effects=immediate_effects,
        state_events=[StateEvent(source_id=ID, key='yunjin.flag', operation='refresh', duration=duration)],
    )


def apply_flag(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """before_hit：持有飞云旗阵的队友普通攻击命中时，按云堇实时防御力追加基础伤害并消耗 1 次。"""
    state = state_of(request)
    own_index, member = owner(request)
    if state is None or member is None or not state.flag_active:
        return
    skill = resolution.skill
    holder = request.party[request.caster_index].character.id
    remaining = state.flag_stacks.get(holder, 0)
    if not remaining:
        return
    if skill.damage_type != 'normal' or skill.reaction_damage is not None:
        return

    base_ratio = DEFINITION.named_parameter('burst_def_ratio', state.burst_level)
    a4_ratio = a4_bonus_ratio(request, member)
    total_ratio = base_ratio + a4_ratio
    defense = resolve_member_stats(request, own_index)['defense']
    addition = total_ratio * defense

    state.flag_stacks[holder] = remaining - 1
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(
        BuffUsage(
            name=f'{FLAG_NAME}·附加伤害',
            origin=origin('flag_bonus'),
            recipient_id=holder,
            values={'additive_base_damage': addition},
            category='modifier',
        )
    )
    record_rule(
        'flag_bonus',
        True,
        f'{FLAG_NAME}按云堇当前防御力提高普通攻击伤害',
        holder=holder,
        addition=addition,
        ratio=total_ratio,
        remaining=state.flag_stacks[holder],
    )


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    """四命「昇堂吊云」：云堇触发结晶、月结晶反应后，防御力提升 20%，持续 12 秒。"""
    if not isinstance(event, ReactionEvent):
        return
    if event.source_id != ID or event.reaction not in (Reaction.CRYSTALLIZE, Reaction.LUNAR_CRYSTALLIZE):
        return
    own_index, member = owner(request)
    if member is None or cons_of(member) < 4:
        return
    effects.applied_effects.append(
        AppliedEffect(
            effect_id='yunjin.c4',
            source_id=ID,
            target='member',
            target_index=own_index,
            duration=C4_DURATION,
            buff=c4_def_bonus(),
            origin=origin('c4'),
        )
    )
    record_rule('c4', True, f'{C4_NAME}：触发结晶反应，防御力提升 {C4_DEF_BONUS:.0f}%', duration=C4_DURATION)


def expire_yunjin(request: ActionRequest, key: str) -> ActionRequest:
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == 'flag':
        state.flag_active = False
        state.flag_stacks = {}
        record_rule('flag_expire', True, f'{FLAG_NAME}持续时间结束')
    else:
        raise ValueError(f'Unknown Yunjin effect: {key}')


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key in ('skill', 'skill_hold'):
        return cast_skill(request)
    if key == 'burst':
        return cast_burst(request)
    raise ValueError(f'Unsupported Yunjin action: {key}')
