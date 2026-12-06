"""安柏：瞄准射击、兔兔伯爵、箭雨、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/amber.json、constellations/amber.json；
帧数、快照、ICD 与产球按 gcsim。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .actions import (
    aimed_shot,
    bunny_explode,
    burst_arrow,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    normal_attack_5,
    plunge_collision,
)
from .definition import (
    A1_BURST_CRIT_RATE,
    A1_NAME,
    A4_ATK_PERCENT,
    A4_DURATION,
    A4_NAME,
    AIM_PARAMS,
    BURST_ARROW_COUNT,
    C1_NAME,
    C1_SECOND_ARROW_RATIO,
    C2_MANUAL_DMG_BONUS,
    C2_NAME,
    C6_ATK_PERCENT,
    C6_DURATION,
    C6_NAME,
    CHARACTER_ID,
    DEFAULT_TRAVEL,
    DEFINITION,
    NORMAL_PARAMS,
    SKILL_PARAMS,
)
from .models import AmberInputs, AmberState

ID = CHARACTER_ID
SOURCE = 'character:amber'
NORMALS = tuple(f'normal_attack_{step}' for step in range(1, 6))
BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'normal_attack_4': (normal_attack_4,),
    'normal_attack_5': (normal_attack_5,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> AmberState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> AmberInputs | None:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, AmberInputs) else None


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace(
        'character_mechanism',
        SOURCE,
        reason,
        status='triggered' if triggered else 'skipped',
        mechanism_id=f'{SOURCE}.{mechanism}',
        owner_id=ID,
        **details,
    )


def state_event(effects: ActionEffects, key: str, operation: str, duration: float | None = None) -> None:
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'amber.{key}', operation=operation, duration=duration)
    )


def initialize_state(request: ActionRequest) -> None:
    idx, member = owner(request)
    if idx is None or member is None:
        return
    request.character_states.setdefault(ID, AmberState())


def parse_travel(params, *, allowed=NORMAL_PARAMS, default=DEFAULT_TRAVEL, label='normal/aimed attack') -> int:
    unknown = set(params) - allowed
    if unknown:
        raise ValueError(f'Amber {label} does not accept parameters: {", ".join(sorted(unknown))}')
    travel = params.get('travel', default)
    if type(travel) is not int or travel < 0:
        raise ValueError(f'Amber travel param must be a non-negative integer, got {travel!r}')
    return travel


def parse_aim_params(params) -> tuple[int, int, int, int]:
    """瞄准蓄力参数：``(hold, travel, weakspot, bunny)``。"""
    unknown = set(params) - AIM_PARAMS
    if unknown:
        raise ValueError(f'Amber charged_attack does not accept parameters: {", ".join(sorted(unknown))}')
    hold = params.get('hold', 1)
    travel = params.get('travel', DEFAULT_TRAVEL)
    weakspot = params.get('weakspot', 0)
    bunny = params.get('bunny', 0)
    if type(hold) is not int or hold not in (0, 1):
        raise ValueError(f'Amber hold param must be 0 or 1, got {hold!r}')
    if type(travel) is not int or travel < 0:
        raise ValueError(f'Amber travel param must be a non-negative integer, got {travel!r}')
    if type(weakspot) is not int or weakspot not in (0, 1):
        raise ValueError(f'Amber weakspot param must be 0 or 1, got {weakspot!r}')
    if type(bunny) is not int or bunny < 0:
        raise ValueError(f'Amber bunny param must be a non-negative integer, got {bunny!r}')
    return hold, travel, weakspot, bunny


def parse_skill_hold(params) -> int:
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Amber skill does not accept parameters: {", ".join(sorted(unknown))}')
    hold = params.get('hold', 0)
    if type(hold) is not int or hold < 0:
        raise ValueError(f'Amber skill hold param must be a non-negative integer, got {hold!r}')
    return hold


def _aimed_damages(hold: int, normal_level: int, cons: int) -> list:
    primary = aimed_shot(level=normal_level, level_mode='final') if hold == 0 else charged_attack(level=normal_level, level_mode='final')
    damages = [primary]
    if cons >= 1:
        second = primary.model_copy(
            update={
                'name': f'{primary.name}（{C1_NAME}）',
            }
        )
        damages.append(second)
        record_rule('c1', True, f'{C1_NAME}：发射额外箭矢（20% 伤害）')
    return damages


def apply_c6_buff(effects: ActionEffects, party_size: int, state: AmberState | None) -> None:
    if state is not None:
        state.c6_active = True
    c6_buff = _buff('c6', name=C6_NAME, attack_percent=C6_ATK_PERCENT)
    for idx in range(party_size):
        effects.applied_effects.append(
            AppliedEffect(
                effect_id='amber.c6',
                source_id=ID,
                target='member',
                target_index=idx,
                duration=C6_DURATION,
                buff=c6_buff,
            )
        )
    state_event(effects, 'c6', 'refresh', C6_DURATION)
    record_rule('c6', True, f'{C6_NAME}：全队攻击力提高 {C6_ATK_PERCENT:.0f}%（持续 {C6_DURATION:.0f} 秒）')


def build_effects(request: ActionRequest) -> ActionEffects:
    initialize_state(request)
    _, member = owner(request)
    if member is None:
        raise ValueError('Amber is not in the party')
    cons = cons_of(member)
    key = request.action.key
    params = request.action.params
    state = state_of(request)
    inputs = inputs_of(request)

    if key in BASIC_ATTACKS:
        if key in NORMALS and params:
            parse_travel(params)
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(
            damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]]
        )

    if key == 'aimed_shot':
        if params:
            parse_travel(params)
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=_aimed_damages(0, level, cons))

    if key == 'charged_attack':
        hold, _, _, bunny = parse_aim_params(params)
        if inputs is not None and inputs.hold is not None and 'hold' not in params:
            hold = inputs.hold
        if cons >= 2 and bunny != 0 and hold == 1:
            # 二命满蓄力瞄准射击射向兔兔伯爵时，不直接对敌人造成瞄准射击伤害
            record_rule('c2_aim', True, f'{C2_NAME}：满蓄力瞄准射击引爆兔兔伯爵')
            return ActionEffects()
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=_aimed_damages(hold, level, cons))

    if key == 'skill':
        parse_skill_hold(params)
        return ActionEffects()

    if key in ('bunny_explode', 'bunny_manual_explode'):
        level = DEFINITION.action_level(request, 'combat2')
        skill = bunny_explode(level=level, level_mode='final')
        if key == 'bunny_manual_explode':
            skill = skill.model_copy(update={'name': '兔兔伯爵（手动引爆）'})
        return ActionEffects(damages=[skill])

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects = ActionEffects(
            damages=[burst_arrow(level=level, level_mode='final') for _ in range(BURST_ARROW_COUNT)]
        )
        if cons >= 6 and not (state is not None and state.battle_managed):
            apply_c6_buff(effects, len(request.party), state)
        return effects

    raise ValueError(f'Unsupported amber action: {key}')


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    own_idx, member = owner(request)
    if own_idx is None or member is None or request.caster_index != own_idx:
        return
    skill = resolution.skill
    if skill.reaction_damage is not None:
        return

    if C1_NAME in skill.name and cons_of(member) >= 1:
        resolution.talent_multiplier *= C1_SECOND_ARROW_RATIO

    if skill.damage_type == 'burst' and member.character.ascension >= 1:
        resolution.buffs.append(_buff('a1', name=A1_NAME, crit_rate=A1_BURST_CRIT_RATE))
        record_rule('a1', True, f'{A1_NAME}：箭雨暴击率提高 {A1_BURST_CRIT_RATE:.0f}%')

    if getattr(request.action, 'key', None) == 'bunny_manual_explode' and cons_of(member) >= 2:
        resolution.buffs.append(_buff('c2', name=C2_NAME, damage_bonus=C2_MANUAL_DMG_BONUS))
        record_rule('c2', True, f'{C2_NAME}：手动引爆兔兔伯爵伤害提高 {C2_MANUAL_DMG_BONUS:.0f}%')


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    own_idx, member = owner(request)
    if own_idx is None or member is None or request.caster_index != own_idx:
        return
    if not context.hit or member.character.ascension < 4:
        return
    skill = resolution.skill
    if skill.reaction_damage is not None or skill.damage_type != 'charged':
        return
    # 仅主瞄准箭矢触发突破四（一命第二支箭不触发，同 gcsim aimed.go）
    if C1_NAME in skill.name:
        return
    inputs = inputs_of(request)
    params = getattr(request.action, 'params', {})  # 原始 ``Skill`` 动作没有动作参数
    weakspot = params.get('weakspot', 0) == 1 or (inputs is not None and inputs.weakspot)
    if not weakspot:
        return

    state = state_of(request)
    if state is not None:
        state.a4_active = True
    effects.applied_effects.append(
        AppliedEffect(
            effect_id='amber.a4',
            source_id=ID,
            target='member',
            target_index=own_idx,
            duration=A4_DURATION,
            buff=_buff('a4', name=A4_NAME, attack_percent=A4_ATK_PERCENT),
        )
    )
    state_event(effects, 'a4', 'refresh', A4_DURATION)
    record_rule('a4', True, f'{A4_NAME}：命中弱点，攻击力提高 {A4_ATK_PERCENT:.0f}%（持续 {A4_DURATION:.0f} 秒）')


def expire_in_place(world, name: str) -> None:
    state = world.character_states.get(ID)
    if state is None:
        return
    if name == 'a4':
        state.a4_active = False
    elif name == 'c6':
        state.c6_active = False
