"""旅行者（冰）业务规则：冰雾剑、栗烈寒星、寒辉、聚冰成锋、突破天赋、命座与重击·真月。"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.skills import stellar
from gi_simulator.skills.traveler import BASIC_ATTACKS, basic_attack_damages
from .definition import (
    A1_MULT_BONUS, A1_NAME, A4_ATK_TO_EM_RATIO, A4_EM_CAP, A4_NAME, C1_ENERGY, C1_ICD,
    C2_DURATION, C2_EM_BASE, C2_EM_UPGRADED, C4_DURATION_MULT, C6_BONUS_PER_STACK, C6_DURATION,
    CHARACTER_ID, CONSTELLATION_NAMES, DEFINITION, FROSTGLOW_MAX, ICEPOINT_ICD, ICEPOINT_MAX,
    SKILL_HITMARK, STELLAR_BASE_MAX, STELLAR_BASE_PER_100, STELLAR_PASSIVE_NAME, TRUE_MOON_CD,
    TRUE_MOON_FROSTGLOW_GAIN, TRUE_MOON_MULT_BONUS,
)
from .models import TravelerCryoInputs, TravelerCryoState

ID = CHARACTER_ID
SOURCE = 'character:travelercryo'
STELLAR = stellar.STELLAR
INFUSION_DAMAGE_TYPES = frozenset({'normal', 'charged', 'plunge'})


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'travelercryo.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, TravelerCryoState())


def reaction_capabilities(request):
    """星耀祝礼·幻变冰镜：队伍的超导/冰扩散转为星超导/星扩散。"""
    return stellar.capabilities()


def _javelin_damages(state, level):
    stacks = state.frostglow
    base_hits = int(DEFINITION.named_parameter('burst_hits', level))
    extra_hits = int(DEFINITION.named_parameter('burst_extra_hits', level))
    max_stacks = int(DEFINITION.named_parameter('burst_max_stacks', level))
    hits = base_hits + (extra_hits if stacks >= max_stacks else 0)
    reaction = stellar.radiance_reaction(state.radiance)
    if reaction is None:
        comp_key = 'burst'
        bonus_param = 'burst_frostglow_bonus'
    elif reaction.value == 'stellar_conduct':
        comp_key = 'burst_conduct'
        bonus_param = 'burst_conduct_frostglow_bonus'
    else:
        comp_key = 'burst_swirl'
        bonus_param = 'burst_swirl_frostglow_bonus'
    per_stack = DEFINITION.named_parameter(bonus_param, level)
    base_skill = DEFINITION.damage(comp_key, level, 'final')
    skill = base_skill.model_copy(update={
        'source': None,
        'multiplier': base_skill.multiplier + per_stack * stacks,
        'reaction_damage': reaction,
    })
    return [skill.model_copy() for _ in range(hits)], stacks


def _spawn_javelins(state, cons, effects, level):
    damages, consumed = _javelin_damages(state, level)
    effects.damages = damages
    state.frostglow = 0
    if cons >= 6 and consumed > 0:
        state.c6_bonus = C6_BONUS_PER_STACK * consumed
        state_event(effects, 'c6', 'refresh', C6_DURATION)
        record_rule('c6', True, '聚冰成锋消耗寒辉，提升其他角色星烁反应伤害',
                    consumed=consumed, bonus=state.c6_bonus)
    elif cons >= 6:
        record_rule('c6', False, '聚冰成锋未消耗寒辉')
    record_rule('burst', True, '生成聚冰成锋投矛', consumed=consumed, hits=len(damages), radiance=state.radiance)
    return effects


def _true_moon_ready(state):
    return (state.true_moon_enabled and state.icepoint >= ICEPOINT_MAX
            and state.skill_active and state.true_moon_ready)


def _apply_true_moon(state, effects, damages):
    state.icepoint = 0
    state.true_moon_ready = False
    state_event(effects, 'true_moon_cd', 'refresh', TRUE_MOON_CD)
    state.frostglow = min(state.frostglow + TRUE_MOON_FROSTGLOW_GAIN, FROSTGLOW_MAX)
    reaction = stellar.radiance_reaction(state.radiance)
    converted = []
    for dmg in damages:
        update = {
            'source': None,
            'element': Element.CRYO,
            'multiplier': dmg.multiplier + TRUE_MOON_MULT_BONUS / 100,
            'name': f'{dmg.name}·真月',
        }
        if reaction is not None:
            update['reaction_damage'] = reaction
            update['damage_type'] = None
        converted.append(dmg.model_copy(update=update))
    record_rule('true_moon', True, '消耗 3 层冰点触发重击·真月',
                frostglow=state.frostglow, radiance=state.radiance)
    return converted


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        damages = basic_attack_damages(DEFINITION, request)
        if key == 'charged_attack' and _true_moon_ready(state):
            damages = _apply_true_moon(state, effects, damages)
        effects.damages = damages
        return effects

    if key == 'skill':
        if 'travel' in request.action.params and request.action.params['travel'] < 0:
            raise ValueError('travel must be non-negative')
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(DEFINITION.damage('skill', level, 'final'))
        duration = DEFINITION.named_parameter('skill_duration', level)
        if cons >= 4:
            duration *= C4_DURATION_MULT
            record_rule('c4', True, '四命延长栗烈寒星持续时间', duration=duration)
        state.skill_active = True
        state.skill_level = level
        state_event(effects, 'skill', 'refresh', SKILL_HITMARK / 60 + duration)
        record_rule('skill', True, '施放冰雾剑，凝结栗烈寒星', duration=duration)
        return effects

    if key == 'crystal_tick':
        if not state.skill_active:
            raise ValueError('Frostpierce Star crystal requires active skill state')
        effects.damages.append(DEFINITION.damage('crystal', state.skill_level, 'final'))
        return effects

    if key == 'crystal_pair':
        if not state.skill_active:
            raise ValueError('Frostpierce Star crystal requires active skill state')
        effects.damages = [DEFINITION.damage('crystal', state.skill_level, 'final') for _ in range(2)]
        return effects

    if key == 'burst':
        if 'travel' in request.action.params and request.action.params['travel'] < 0:
            raise ValueError('travel must be non-negative')
        inputs = request.character_inputs.get(ID)
        if isinstance(inputs, TravelerCryoInputs) and inputs.defer_burst_spawn:
            return effects
        level = DEFINITION.action_level(request, 'combat3')
        return _spawn_javelins(state, cons, effects, level)

    if key == 'javelin':
        level = DEFINITION.action_level(request, 'combat3')
        return _spawn_javelins(state, cons, effects, level)

    raise ValueError(f'Unsupported Cryo Traveler action: {key}')


def apply_hit_modifiers(request, resolution, context, effects):
    """突破一：星超导且栗烈寒星在场时，普攻/重击/下落转为不可覆盖冰伤，倍率 +80%。"""
    if request.party[request.caster_index].character.id != ID:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or member.character.ascension < 1:
        return
    skill = resolution.skill
    if (not state.skill_active or state.radiance != 'stellar_conduct'
            or skill.damage_type not in INFUSION_DAMAGE_TYPES
            or skill.reaction_damage is not None
            or skill.name.endswith('·真月')):
        return
    resolution.skill = skill.model_copy(update={
        'source': None,
        'element': Element.CRYO,
        'multiplier': skill.multiplier + A1_MULT_BONUS / 100,
    })
    record_rule('a1', True, '突破一转化普攻/重击/下落为冰伤并提升倍率', skill=skill.name)


def after_own_hit(request, resolution, context, effects, health_events):
    """冰晶命中 +1 寒辉（上限 8）；二命赋予当前场上角色 60 精通（5 秒）。"""
    if request.party[request.caster_index].character.id != ID:
        return
    skill = resolution.skill
    if skill.source is None or skill.source.key != 'crystal':
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    state.frostglow = min(state.frostglow + 1, FROSTGLOW_MAX)
    record_rule('skill', True, '冰晶命中积攒寒辉', frostglow=state.frostglow)
    if cons_of(member) >= 2:
        active_id = request.party[request.active_index].character.id
        state.c2_targets.setdefault(active_id, False)
        state_event(effects, f'c2.{active_id}', 'refresh', C2_DURATION)
        record_rule('c2', True, '冰晶命中提升场上角色元素精通',
                    target_id=active_id, upgraded=state.c2_targets[active_id])


def collect_buffs(request, index):
    """突破四：自身攻击力 8% 转为元素精通（至多 160，Extra）；二命：场上角色精通加成。只读。"""
    own_index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None:
        return []
    result = []
    if index == own_index and member.character.ascension >= 4:
        result.append(register_buff_source(
            Buff(
                name=A4_NAME,
                conversions=[StatConversion(
                    source='attack',
                    target='elemental_mastery',
                    ratio=A4_ATK_TO_EM_RATIO,
                    cap=A4_EM_CAP,
                )],
                extra=True,
            ),
            SOURCE, f'{SOURCE}.a4', owner_id=ID,
        ))
    if state is not None and cons_of(member) >= 2:
        target_id = request.party[index].character.id
        if target_id in state.c2_targets:
            upgraded = state.c2_targets[target_id]
            em = C2_EM_UPGRADED if upgraded else C2_EM_BASE
            result.append(register_buff_source(
                Buff(name=CONSTELLATION_NAMES['c2'], elemental_mastery=em),
                SOURCE, f'{SOURCE}.c2', owner_id=ID,
            ))
    return result


def prepare_reaction_damage(request, damage, effects):
    """星耀祝礼基础伤害提升（每 100 攻 +0.35%，至多 7%）；六命其他角色星烁伤害提升。"""
    if damage.reaction not in STELLAR:
        return
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None:
        return
    attack = resolve_member_stats(request, index)['attack']
    base_bonus = stellar.base_bonus(attack, STELLAR_BASE_PER_100, STELLAR_BASE_MAX)
    cons = cons_of(member)
    for contribution in damage.contributors:
        bonus = state.c6_bonus if (cons >= 6 and state.c6_bonus > 0 and contribution.source_id != ID) else 0.0
        contribution.modifiers.append(ReactionModifier(
            name=STELLAR_PASSIVE_NAME,
            reactions=set(STELLAR),
            base_damage_bonus=base_bonus,
            damage_bonus=bonus,
        ))
        record_rule('stellar_base', True, '星烁反应修正',
                    contributor=contribution.source_id, base_damage_bonus=base_bonus, damage_bonus=bonus)


def on_reaction_damage(request, event, effects):
    """一命回能；二命升级精通；重击·真月叠层。"""
    reaction = event.result.breakdown.reaction
    if reaction not in STELLAR:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    cons = cons_of(member)
    if cons >= 1 and event.source_id == ID:
        if state.c1_ready:
            state.c1_ready = False
            state_event(effects, 'c1_icd', 'refresh', C1_ICD)
            effects.energy_events.append(EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID,
                amount=C1_ENERGY, reason=CONSTELLATION_NAMES['c1'],
            ))
            record_rule('c1', True, '造成星烁反应伤害恢复能量', energy=C1_ENERGY)
        else:
            record_rule('c1', False, '一命回能限频中')
    if cons >= 2 and event.source_id in state.c2_targets and not state.c2_targets[event.source_id]:
        state.c2_targets[event.source_id] = True
        record_rule('c2', True, '造成星烁伤害，二命精通提升至 120', target_id=event.source_id)
    if state.true_moon_enabled and state.icepoint_ready:
        state.icepoint_ready = False
        state_event(effects, 'icepoint_icd', 'refresh', ICEPOINT_ICD)
        state.icepoint = min(state.icepoint + 1, ICEPOINT_MAX)
        record_rule('true_moon', True, '星烁伤害积攒冰点', icepoint=state.icepoint)


def on_event(request, event, effects):
    """二命：受影响角色触发星烁反应后，精通提升升为 120。"""
    if not isinstance(event, ReactionEvent) or event.reaction not in STELLAR:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or cons_of(member) < 2:
        return
    if event.source_id in state.c2_targets and not state.c2_targets[event.source_id]:
        state.c2_targets[event.source_id] = True
        record_rule('c2', True, '触发星烁反应，二命精通提升至 120', target_id=event.source_id)


EXPIRY_KEYS = frozenset({'skill', 'c1_icd', 'c6', 'icepoint_icd', 'true_moon_cd'})


def expire_traveler_cryo(request, key):
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'skill':
        state.skill_active = False
    elif key == 'c1_icd':
        state.c1_ready = True
    elif key == 'c6':
        state.c6_bonus = 0.0
    elif key == 'icepoint_icd':
        state.icepoint_ready = True
    elif key == 'true_moon_cd':
        state.true_moon_ready = True
    elif key.startswith('c2.'):
        target_id = int(key.removeprefix('c2.'))
        state.c2_targets.pop(target_id, None)
    else:
        raise ValueError(f'Unknown Cryo Traveler effect: {key}')
    record_rule('expire', True, f'旅行者（冰）状态 {key} 结束')
