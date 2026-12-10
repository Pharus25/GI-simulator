"""千织：羽袖一触（袖与上挑攻击）、二刀之形·比翼、量体裁衣（织锦/裁锦）、锦上添花与命座；
不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/chiori.json、constellations/chiori.json；时序与 ICD 按 gcsim。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    a1_tapestry,
    burst,
    charged_attack_1,
    charged_attack_2,
    high_plunge,
    kinu,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3_hit_1,
    normal_attack_3_hit_2,
    normal_attack_4,
    plunge_collision,
    skill_upward_sweep,
    tamoto,
    tamoto_construct,
)
from .definition import (
    A1_NAME,
    A1_TAILORING_DURATION,
    A1_TAPESTRY_DURATION,
    A1_TAPESTRY_ICD,
    A1_TAPESTRY_MAX_HITS,
    A4_DURATION,
    A4_GEO_BONUS,
    A4_NAME,
    BURST_NAME,
    C4_DURATION,
    C4_ICD,
    C4_LOCKOUT,
    C4_MAX_HITS,
    C4_NAME,
    C6_NA_DEF_RATIO,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    KINU_DMG_RATIO,
    SKILL_NAME,
)
from .models import ChioriInputs, ChioriState

ID = CHARACTER_ID
SOURCE = 'character:chiori'

NORMALS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
    'normal_attack_4': (normal_attack_4,),
}
BASIC_ATTACKS = {
    **NORMALS,
    'charged_attack': (charged_attack_1, charged_attack_2),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}
SKILL_CASTS = ('skill', 'skill_hold')
EXPIRY_KEYS = ('seize_the_moment', 'seize_icd', 'tailoring', 'c4', 'c4_icd', 'c4_lockout')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def state_of(request):
    return request.character_states.get(ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, reason, status='triggered' if triggered else 'skipped',
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = ChioriState()


def has_other_geo_member(request) -> bool:
    return any(
        m.character.id != ID and m.character.element.name.lower() == 'geo'
        for m in request.party
    )


def a4_effect(target_index: int) -> AppliedEffect:
    """突破二「锦上添花」：千织获得 20% 岩元素伤害加成，持续 20 秒。"""
    return AppliedEffect(
        effect_id='chiori.a4',
        source_id=ID,
        target='member',
        target_index=target_index,
        duration=A4_DURATION,
        origin=origin('a4'),
        buff=_buff('a4', name=A4_NAME, elemental_damage_bonus={'geo': A4_GEO_BONUS}),
    )


def apply_a4_buff(request: ActionRequest, effects: ActionEffects) -> None:
    idx, member = owner(request)
    if member is None or member.character.ascension < 4:
        return
    effects.applied_effects.append(a4_effect(idx))
    record_rule('a4', True, f'{A4_NAME}：千织获得 {A4_GEO_BONUS:g}% 岩元素伤害加成', duration=A4_DURATION)


def _common_a1_trigger(member, state: ChioriState, effects: ActionEffects) -> None:
    state.a1_window = False
    state.a1_triggered = True
    if cons_of(member) >= 4 and not state.c4_lockout:
        state.c4_lockout = True
        state.c4_active = True
        state.c4_hits_left = C4_MAX_HITS
        state.c4_ready = True
        effects.state_events.append(
            StateEvent(source_id=ID, key='chiori.c4_lockout', operation='refresh', duration=C4_LOCKOUT)
        )
        effects.state_events.append(
            StateEvent(source_id=ID, key='chiori.c4', operation='refresh', duration=C4_DURATION)
        )
        record_rule('c4', True, f'{C4_NAME}：激活 8 秒召唤「绢」窗口', hits=C4_MAX_HITS)


def trigger_a1_tapestry(member, state: ChioriState, effects: ActionEffects) -> None:
    """突破一「织锦」：切人并施加 8 秒「当意即妙」。"""
    _common_a1_trigger(member, state, effects)
    state.seize_the_moment = True
    state.seize_hits_left = A1_TAPESTRY_MAX_HITS
    state.seize_ready = True
    effects.state_events.append(
        StateEvent(source_id=ID, key='chiori.seize_the_moment', operation='refresh', duration=A1_TAPESTRY_DURATION)
    )
    record_rule('a1', True, f'{A1_NAME}·织锦：施加「当意即妙」', duration=A1_TAPESTRY_DURATION)


def trigger_a1_tailoring(member, state: ChioriState, effects: ActionEffects) -> None:
    """突破一「裁锦」：千织获得 5 秒岩元素附魔。"""
    _common_a1_trigger(member, state, effects)
    state.tailoring = True
    effects.state_events.append(
        StateEvent(source_id=ID, key='chiori.tailoring', operation='refresh', duration=A1_TAILORING_DURATION)
    )
    record_rule('a1', True, f'{A1_NAME}·裁锦：千织获得岩元素附魔', duration=A1_TAILORING_DURATION)


def _validate_hold_param(params: dict[str, int]) -> int:
    hold = params.get('hold', 0)
    if hold not in (0, 1):
        raise ValueError(f'chiori skill hold param must be 0 or 1, got {hold!r}')
    return hold


def build_effects(request: ActionRequest) -> ActionEffects:
    initialize_state(request)
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        raise ValueError('Chiori is not in the party')

    key = request.action.key
    raw_inputs = request.character_inputs.get(ID)
    inputs = raw_inputs if isinstance(raw_inputs, ChioriInputs) else ChioriInputs.model_validate(raw_inputs or {})
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        if member.character.ascension >= 1 and state.a1_window and not state.a1_triggered:
            if key in NORMALS or key == 'low_plunge':
                trigger_a1_tailoring(member, state, effects)
        effects.damages = [factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]]
        return effects

    if key in SKILL_CASTS:
        _validate_hold_param(request.action.params)
        if not state.battle_managed and member.character.ascension >= 1 and (
            state.a1_window or inputs.trigger_a1_tapestry
        ):
            trigger_a1_tapestry(member, state, effects)
            return effects

        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        state.tamoto_active = True
        effects.damages = [skill_upward_sweep(level=level, level_mode='final')]

        if not state.battle_managed:
            if inputs.geo_construct_present is not None:
                state.geo_construct_present = inputs.geo_construct_present
            c1_active = cons_of(member) >= 1 and has_other_geo_member(request)
            if c1_active or state.geo_construct_present:
                state.tamoto_construct_active = True
                if c1_active:
                    apply_a4_buff(request, effects)
            if member.character.ascension >= 1:
                state.a1_window = True
                state.a1_triggered = False

        record_rule('skill', True, f'施放{SKILL_NAME}', hold=(key == 'skill_hold' or request.action.params.get('hold') == 1))
        return effects

    if key == 'skill_recast':
        if member.character.ascension >= 1:
            trigger_a1_tapestry(member, state, effects)
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [burst(level=level, level_mode='final')]
        record_rule('burst', True, f'施放{BURST_NAME}')
        return effects

    if key == 'tamoto':
        effects.damages = [tamoto(level=state.skill_level, level_mode='final')]
        return effects

    if key == 'tamoto_construct':
        effects.damages = [tamoto_construct(level=state.skill_level, level_mode='final')]
        return effects

    if key == 'a1_tapestry':
        effects.damages = [a1_tapestry(level=state.skill_level, level_mode='final')]
        return effects

    if key == 'kinu':
        effects.damages = [kinu(level=state.skill_level, level_mode='final')]
        return effects

    raise ValueError(f'Unsupported chiori action: {key}')


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None:
        return
    if request.party[request.caster_index].character.id != ID:
        return

    skill = resolution.skill
    source = skill.source
    if source is None or source.character_id != ID:
        return

    # 1. 突破一「裁锦」：岩元素附魔（不可被覆盖）
    if state.tailoring and skill.damage_type in ('normal', 'charged', 'plunge'):
        resolution.skill = skill.model_copy(update={'element': Element.GEO})
        skill = resolution.skill

    # 2. 攻击力 + 防御力双倍率技能的防御力基础伤害部分
    def_ratio = 0.0
    def_name = SKILL_NAME
    if source.key in ('skill_upward_sweep', 'a1_tapestry'):
        def_ratio = DEFINITION.named_parameter('upward_sweep_def_ratio', state.skill_level)
    elif source.key in ('tamoto', 'tamoto_construct'):
        def_ratio = DEFINITION.named_parameter('tamoto_def_ratio', state.skill_level)
    elif source.key == 'kinu':
        resolution.talent_multiplier *= KINU_DMG_RATIO
        def_ratio = DEFINITION.named_parameter('tamoto_def_ratio', state.skill_level) * KINU_DMG_RATIO
    elif source.key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        def_ratio = DEFINITION.named_parameter('burst_def_ratio', burst_level)
        def_name = BURST_NAME

    if def_ratio > 0:
        defense = resolve_member_stats(request, own_idx)['defense']
        addition = defense * def_ratio
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(BuffUsage(
            name=def_name,
            origin=origin('skill' if source.key != 'burst' else 'burst'),
            recipient_id=ID,
            values={'additive_base_damage': addition},
            category='modifier',
        ))

    # 3. 六命：千织自身普通攻击伤害提升防御力的 235%
    if cons_of(member) >= 6 and member.character.ascension >= 1 and skill.damage_type == 'normal':
        defense = resolve_member_stats(request, own_idx)['defense']
        addition = defense * C6_NA_DEF_RATIO
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(BuffUsage(
            name=C6_NAME,
            origin=origin('c6'),
            recipient_id=ID,
            values={'additive_base_damage': addition},
            category='modifier',
        ))


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or member.character.ascension < 1:
        return
    if not context.hit:
        return
    if resolution.skill.damage_type not in ('normal', 'charged', 'plunge'):
        return
    if request.caster_index != request.active_index:
        return

    # 突破一「当意即妙」协同攻击
    if state.seize_the_moment and state.seize_ready and state.seize_hits_left > 0:
        state.seize_ready = False
        state.seize_hits_left -= 1
        if state.seize_hits_left == 0:
            state.seize_the_moment = False
        effects.state_events.append(
            StateEvent(source_id=ID, key='chiori.seize_icd', operation='refresh', duration=A1_TAPESTRY_ICD)
        )
        effects.followups.append(FollowupAction(
            source_id=ID,
            reason=f'{A1_NAME}·当意即妙',
            phase='after_hit',
            skill=a1_tapestry(level=state.skill_level, level_mode='final'),
        ))
        record_rule('a1', True, f'{A1_NAME}·当意即妙：触发协同攻击', hits_left=state.seize_hits_left)

    # 四命「衣裁三礼」：唤出简易人形「绢」
    if cons_of(member) >= 4 and state.c4_active and state.c4_ready and state.c4_hits_left > 0:
        state.c4_ready = False
        state.c4_hits_left -= 1
        if state.c4_hits_left == 0:
            state.c4_active = False
        effects.state_events.append(
            StateEvent(source_id=ID, key='chiori.c4_icd', operation='refresh', duration=C4_ICD)
        )
        effects.followups.append(FollowupAction(
            source_id=ID,
            reason=C4_NAME,
            phase='after_hit',
            skill=kinu(level=state.skill_level, level_mode='final'),
        ))
        record_rule('c4', True, f'{C4_NAME}：唤出「绢」', hits_left=state.c4_hits_left)


def expire_in_place(state: ChioriState, key: str) -> bool:
    if key == 'chiori.seize_the_moment':
        state.seize_the_moment = False
        state.seize_hits_left = 0
        return True
    if key == 'chiori.seize_icd':
        state.seize_ready = True
        return True
    if key == 'chiori.tailoring':
        state.tailoring = False
        return True
    if key == 'chiori.c4':
        state.c4_active = False
        state.c4_hits_left = 0
        return True
    if key == 'chiori.c4_icd':
        state.c4_ready = True
        return True
    if key == 'chiori.c4_lockout':
        state.c4_lockout = False
        return True
    return False
