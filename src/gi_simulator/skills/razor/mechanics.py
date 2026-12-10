"""雷泽：普通攻击、重击、下落、利爪与苍雷、雷牙、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/razor.json、constellations/razor.json；
帧数、快照、ICD 与产球按 gcsim。gcsim 的魔女会（Hexerei）效果（落雷「Surge of Lightning」与六命加成）在本地数据中
没有收录，故不实现（同菲谢尔）；与 gcsim 对照时给魔女会成员写 ``hexerei=0``。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    BuffOrigin,
    FollowupAction,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from .actions import (
    burst_initial,
    c6_lightning,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
    skill_hold,
    skill_press,
    wolf_companion,
)
from .definition import (
    A4_ENERGY_THRESHOLD,
    A4_ER_PERCENT,
    A4_NAME,
    BURST_DURATION_FRAMES,
    BURST_NAME,
    C1_DMG_BONUS,
    C1_NAME,
    C2_CRIT_RATE,
    C2_NAME,
    C4_DEF_REDUCTION,
    C4_DURATION,
    C4_NAME,
    C6_ICD_SECONDS,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    ENERGY_MAX,
    MAX_SIGILS,
    SIGIL_DURATION,
    SIGIL_ENERGY,
    SIGIL_ER_PERCENT,
    SKILL_NAME,
    SKILL_PARAMS,
)
from .models import RazorState

ID = CHARACTER_ID
SOURCE = 'character:razor'
NORMALS = tuple(f'normal_attack_{step}' for step in range(1, 5))
BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'normal_attack_4': (normal_attack_4,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}
EXPIRY_KEYS = frozenset(('sigil', 'burst', 'c1', 'c6_icd'))


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> RazorState | None:
    return request.character_states.get(ID)


def _origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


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
        StateEvent(source_id=ID, key=f'razor.{key}', operation=operation, duration=duration)
    )


def initialize_state(request: ActionRequest) -> None:
    idx, member = owner(request)
    if idx is None or member is None:
        return
    request.character_states.setdefault(ID, RazorState())


def parse_skill_hold(params) -> int:
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Razor skill does not accept parameters: {", ".join(sorted(unknown))}')
    hold = params.get('hold', 0)
    if type(hold) is not int or hold not in (0, 1):
        raise ValueError(f'Razor skill hold param must be 0 or 1, got {hold!r}')
    return hold


def add_sigil(state: RazorState, effects: ActionEffects) -> None:
    if state.sigils < MAX_SIGILS:
        state.sigils += 1
    state_event(effects, 'sigil', 'refresh', SIGIL_DURATION)
    record_rule('skill_press', True, f'{SKILL_NAME}：获得雷之印', sigils=state.sigils)


def clear_sigils(state: RazorState, effects: ActionEffects, reason: str) -> float:
    if state.sigils <= 0:
        return 0.0
    restored = state.sigils * SIGIL_ENERGY
    state.sigils = 0
    state_event(effects, 'sigil', 'clear')
    effects.energy_events.append(
        EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=restored, reason=reason)
    )
    record_rule('sigil_consume', True, f'{reason}：清除雷之印恢复能量', energy=restored)
    return restored


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    owner_idx, member = owner(request)
    if owner_idx is None or member is None or index != owner_idx:
        return []
    state = state_of(request)
    result: list[Buff] = []
    if state is not None and state.sigils > 0:
        result.append(_buff('skill_press', name=f'{SKILL_NAME}·雷之印', energy_recharge=state.sigils * SIGIL_ER_PERCENT))
    eq_state = request.equipment_states.get(ID)
    if member.character.ascension >= 4 and eq_state is not None and eq_state.energy is not None:
        if eq_state.energy < ENERGY_MAX * A4_ENERGY_THRESHOLD:
            result.append(_buff('a4', name=A4_NAME, energy_recharge=A4_ER_PERCENT))
    if cons_of(member) >= 1 and state is not None and state.c1_active:
        result.append(_buff('c1', name=C1_NAME, damage_bonus=C1_DMG_BONUS))
    return result


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    state = state_of(request)

    if key in BASIC_ATTACKS:
        if key == 'charged_attack' and state is not None and state.burst_active:
            raise ValueError(f'{BURST_NAME}持续期间无法施放重击')
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])

    if key == 'skill':
        params = getattr(request.action, 'params', None) or {}
        hold = parse_skill_hold(params)
        key = 'skill_hold' if hold == 1 else 'skill_press'
    elif key == 'skill_hold':
        params = getattr(request.action, 'params', None) or {}
        if params:
            raise ValueError(f'Razor skill_hold does not accept parameters: {", ".join(sorted(params))}')

    if key == 'skill_press':
        level = DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[skill_press(level=level, level_mode='final')])

    if key == 'skill_hold':
        level = DEFINITION.action_level(request, 'combat2')
        effects = ActionEffects(damages=[skill_hold(level=level, level_mode='final')])
        if state is not None and not state.battle_managed:
            clear_sigils(state, effects, SKILL_NAME)
        return effects

    if key == 'burst':
        params = getattr(request.action, 'params', None) or {}
        if params:
            raise ValueError(f'Razor burst does not accept parameters: {", ".join(sorted(params))}')
        level = DEFINITION.action_level(request, 'combat3')
        effects = ActionEffects(damages=[burst_initial(level=level, level_mode='final')])
        if state is not None:
            clear_sigils(state, effects, BURST_NAME)
            state.burst_active = True
            state.burst_level = level
            state_event(effects, 'burst', 'activate', BURST_DURATION_FRAMES / 60.0)
            record_rule('burst', True, f'{BURST_NAME}：雷狼降临', burst_level=level)
        return effects

    raise ValueError(f'Unsupported razor action: {key}')


def before_hit_effects(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    idx, member = owner(request)
    if idx is None or member is None or request.caster_index != idx:
        return
    state = state_of(request)
    skill_key = resolution.skill.source.key if resolution.skill.source else ''
    if skill_key == 'wolf_companion' and state is not None:
        resolution.talent_multiplier *= state.wolf_normal_multiplier
    if cons_of(member) >= 2 and state is not None and state.c2_enemy_below_30:
        resolution.buffs.append(_buff('c2', name=C2_NAME, crit_rate=C2_CRIT_RATE))
        record_rule('c2', True, f'{C2_NAME}：目标生命值低于 30%，暴击率提高', crit_rate=C2_CRIT_RATE)


def on_hit_effects(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    idx, member = owner(request)
    if idx is None or member is None or request.caster_index != idx:
        return
    state = state_of(request)
    if state is None:
        return
    skill_key = resolution.skill.source.key if resolution.skill.source else ''
    cons = cons_of(member)

    if skill_key == 'skill_press':
        add_sigil(state, effects)
        if cons >= 4:
            effects.applied_effects.append(
                AppliedEffect(
                    source_id=ID,
                    effect_id='razor.c4',
                    target='enemy',
                    duration=C4_DURATION,
                    origin=_origin('c4'),
                    buff=_buff('c4', name=C4_NAME, defense_shred=C4_DEF_REDUCTION),
                )
            )
            record_rule('c4', True, f'{C4_NAME}：点按命中降低敌人防御力', defense_shred=C4_DEF_REDUCTION, duration=C4_DURATION)
        return

    if skill_key in NORMALS:
        if state.burst_active:
            state.wolf_normal_multiplier = resolution.skill.multiplier
            effects.followups.append(
                FollowupAction(
                    source_id=ID,
                    reason=f'{BURST_NAME}·狼魂',
                    phase='after_hit',
                    skill=DEFINITION.damage('wolf_companion', level=state.burst_level, level_mode='final'),
                )
            )
        if cons >= 6 and state.c6_ready:
            state.c6_ready = False
            state_event(effects, 'c6_icd', 'activate', C6_ICD_SECONDS)
            effects.followups.append(
                FollowupAction(
                    source_id=ID,
                    reason=C6_NAME,
                    phase='after_hit',
                    skill=c6_lightning(),
                )
            )
            record_rule('c6', True, f'{C6_NAME}：普通攻击引发落雷')
        return

    if skill_key == 'c6_lightning':
        if not state.burst_active:
            add_sigil(state, effects)


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == 'sigil':
        state.sigils = 0
    elif key == 'burst':
        state.burst_active = False
    elif key == 'c1':
        state.c1_active = False
    elif key == 'c6_icd':
        state.c6_ready = True
    else:
        raise ValueError(f'Unknown razor expiry key: {key}')
