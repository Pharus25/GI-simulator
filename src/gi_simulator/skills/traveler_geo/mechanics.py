"""旅行者（岩）：动作效果与规则；不推进时钟、不抽随机数。"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, EnergyEvent, FollowupAction, StateEvent
from gi_simulator.models.buffs import Buff
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.models.constellations import constellation_level
from gi_simulator.skills.traveler import BASIC_ATTACKS, basic_attack_damages
from .actions import a4_collapse, burst_wave, c2_explosion, skill_meteorite
from .definition import (
    A4_NAME,
    BURST_DEFAULT_HITS,
    BURST_MAX_WALLS,
    BURST_NAME,
    C1_BUFF_DURATION,
    C1_CRIT_RATE,
    C1_NAME,
    C2_NAME,
    C4_ENERGY_PER_ENEMY,
    C4_MAX_ENEMIES,
    C4_NAME,
    C6_METEORITE_BONUS_SECONDS,
    C6_WALL_BONUS_SECONDS,
    CHARACTER_ID,
    DEFINITION,
    METEORITE_LIMIT,
    SKILL_NAME,
)
from .models import TravelerGeoInputs, TravelerGeoState

ID = CHARACTER_ID
SOURCE = 'character:travelergeo'
EXPIRY_KEYS = ('meteorite', 'wall')


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> TravelerGeoState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> TravelerGeoInputs:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, TravelerGeoInputs) else TravelerGeoInputs()


def origin(rule: str) -> BuffOrigin:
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


def state_event(effects: ActionEffects, key: str, duration: float | None = None, operation: str = 'refresh') -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f'travelergeo.{key}', operation=operation, duration=duration))


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = TravelerGeoState()


def c1_effect(target_index: int, duration: float = C1_BUFF_DURATION) -> AppliedEffect:
    """一命：处于岩潮叠嶂岩嶂包围中的当前场上角色暴击率提升 10%。"""
    return AppliedEffect(
        effect_id='travelergeo.c1',
        source_id=ID,
        target='member',
        target_index=target_index,
        duration=duration,
        origin=origin('c1'),
        buff=_buff('c1', name=C1_NAME, crit_rate=C1_CRIT_RATE),
    )


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """显式接口下的只读收集：一命给当前场上角色提供 10% 暴击率（按帧战斗改由适配器施加 AppliedEffect）。"""
    state = state_of(request)
    _, member = owner(request)
    if state is None or member is None or state.battle_managed:
        return []
    if state.wall_active and state.c1_active and cons_of(member) >= 1 and index == request.active_index:
        return [_buff('c1', name=C1_NAME, crit_rate=C1_CRIT_RATE)]
    return []


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == 'meteorite':
        state.meteorites_active = 0
    elif key == 'wall':
        state.wall_active = False
        state.c1_active = False
    else:
        raise ValueError(f'Unknown Traveler Geo effect: {key}')


def parse_non_negative_int(params: dict, name: str, default: int) -> int:
    value = params.get(name, default)
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise ValueError(f'travelergeo {name} param must be a non-negative integer, got {value!r}')
    return value


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = state_of(request)
    if state is None:
        state = TravelerGeoState()
        request.character_states[ID] = state
    cons = cons_of(member)
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        effects.damages = basic_attack_damages(DEFINITION, request)
        if key == 'normal_attack_5' and not state.battle_managed and member.character.ascension >= 4:
            effects.damages.append(a4_collapse())
            record_rule('a4', True, f'{A4_NAME}：普通攻击最后一击附带崩毁')
        return effects

    if key == 'a4_collapse':
        effects.damages.append(a4_collapse())
        record_rule('a4', True, f'{A4_NAME}：触发崩毁')
        return effects

    if key in ('skill', 'skill_hold'):
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(skill_meteorite(level=level, level_mode='final'))
        record_rule('skill', True, f'施放{SKILL_NAME}', hold=(key == 'skill_hold'))
        if not state.battle_managed:
            inputs = inputs_of(request)
            if inputs.destroy_meteorite and state.meteorites_active > 0:
                state.meteorites_active -= 1
                if cons >= 2:
                    effects.followups.append(FollowupAction(
                        source_id=ID,
                        skill=c2_explosion(level=level, level_mode='final'),
                        reason=C2_NAME,
                        phase='after_cast',
                    ))
                    record_rule('c2', True, f'{C2_NAME}：荒星被摧毁引发爆炸')
            no_meteorite = inputs.no_meteorite or bool(request.action.params.get('no_meteorite', 0))
            if not no_meteorite:
                dur = float(DEFINITION.named_parameter('meteorite_duration', level))
                if cons >= 6:
                    dur += C6_METEORITE_BONUS_SECONDS
                if state.meteorites_active >= METEORITE_LIMIT:
                    if cons >= 2:
                        effects.followups.append(FollowupAction(
                            source_id=ID,
                            skill=c2_explosion(level=level, level_mode='final'),
                            reason=C2_NAME,
                            phase='after_cast',
                        ))
                        record_rule('c2', True, f'{C2_NAME}：荒星达到上限被顶掉引发爆炸')
                else:
                    state.meteorites_active += 1
                state_event(effects, 'meteorite', dur)
        return effects

    if key == 'c2_explosion':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(c2_explosion(level=level, level_mode='final'))
        record_rule('c2', True, f'{C2_NAME}：荒星爆炸')
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        inputs = inputs_of(request)
        default_hits = BURST_DEFAULT_HITS if state.battle_managed else inputs.burst_hits
        hits = parse_non_negative_int(request.action.params, 'hits', default_hits)
        effects.damages = [burst_wave(level=level, level_mode='final') for _ in range(hits)]
        record_rule('burst', True, f'施放{BURST_NAME}', hits=hits)
        if not state.battle_managed:
            construct_limit = parse_non_negative_int(request.action.params, 'construct_limit', BURST_MAX_WALLS)
            if construct_limit > 0:
                dur = float(DEFINITION.named_parameter('wall_duration', level))
                if cons >= 6:
                    dur += C6_WALL_BONUS_SECONDS
                state.wall_active = True
                if cons >= 1:
                    state.c1_active = True
                    record_rule('c1', True, f'{C1_NAME}：岩嶂内场上角色暴击率提升 {C1_CRIT_RATE}%')
                state_event(effects, 'wall', dur)
            enemies_hit = min(C4_MAX_ENEMIES, inputs.burst_enemies_hit)
            if cons >= 4 and hits > 0 and enemies_hit > 0:
                energy = enemies_hit * C4_ENERGY_PER_ENEMY
                effects.energy_events.append(EnergyEvent(
                    kind='direct_energy', source_id=ID, target_id=ID, amount=energy, reason=C4_NAME,
                ))
                record_rule('c4', True, f'{C4_NAME}：命中 {enemies_hit} 名敌人恢复 {energy} 点能量',
                            enemies=enemies_hit, amount=energy)
        return effects

    raise ValueError(f'Unsupported action for travelergeo: {key}')
