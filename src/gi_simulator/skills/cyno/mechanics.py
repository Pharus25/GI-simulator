"""赛诺：启途誓使形态、冥祭与裁定、九弓的执命、命座及启示星超导变体；不推进时钟、不抽随机数。"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    c6_duststalker_bolt,
    c6_duststalker_bolt_stellar,
    charged_attack,
    duststalker_bolt,
    duststalker_bolt_stellar,
    high_plunge,
    low_plunge,
    mortuary_rite,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3_hit_1,
    normal_attack_3_hit_2,
    normal_attack_4,
    pactsworn_charged,
    pactsworn_high_plunge,
    pactsworn_low_plunge,
    pactsworn_normal_1,
    pactsworn_normal_2,
    pactsworn_normal_3,
    pactsworn_normal_4_hit_1,
    pactsworn_normal_4_hit_2,
    pactsworn_normal_5,
    pactsworn_plunge_collision,
    plunge_collision,
    skill as skill_damage,
)
from .definition import (
    A1_BOLT_COUNT,
    A1_MORTUARY_BONUS,
    A4_BOLT_EM_RATIO,
    A4_NORMAL_EM_RATIO,
    A4_REVELATION_BOLT_EM_RATIO,
    BURST_DURATION_FRAMES,
    BURST_EM_BONUS,
    BURST_NAME,
    C1_DURATION,
    C1_NAME,
    C1_REV_EM,
    C1_REV_NAME,
    C2_DURATION,
    C2_ELECTRO_PER_STACK,
    C2_ICD,
    C2_MAX_STACKS,
    C2_NAME,
    C2_REV_STELLAR_PER_STACK,
    C4_ENERGY,
    C4_MAX_PROCS,
    C4_NAME,
    C4_REV_ENERGY,
    C4_REV_ICD,
    C6_DURATION,
    C6_ICD,
    C6_MAX_STACKS,
    C6_NAME,
    C6_STACKS_GAINED,
    CHARACTER_ID,
    DEFINITION,
    JUDICATION_NAME,
    MAX_BURST_EXTENSIONS,
    PACTSWORN_NAME,
    REVELATION_NAME,
    REVELATION_PACTSWORN_FRAMES,
)
from .models import CynoInputs, CynoState

ID = CHARACTER_ID
SOURCE = 'character:cyno'

BASE_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
    'normal_attack_4': (normal_attack_4,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}

PACTSWORN_ATTACKS = {
    'normal_attack_1': (pactsworn_normal_1,),
    'normal_attack_2': (pactsworn_normal_2,),
    'normal_attack_3': (pactsworn_normal_3,),
    'normal_attack_4': (pactsworn_normal_4_hit_1, pactsworn_normal_4_hit_2),
    'normal_attack_5': (pactsworn_normal_5,),
    'charged_attack': (pactsworn_charged,),
    'plunge_collision': (pactsworn_plunge_collision,),
    'low_plunge': (pactsworn_low_plunge,),
    'high_plunge': (pactsworn_high_plunge,),
    'pactsworn_normal_1': (pactsworn_normal_1,),
    'pactsworn_normal_2': (pactsworn_normal_2,),
    'pactsworn_normal_3': (pactsworn_normal_3,),
    'pactsworn_normal_4': (pactsworn_normal_4_hit_1, pactsworn_normal_4_hit_2),
    'pactsworn_normal_5': (pactsworn_normal_5,),
    'pactsworn_charged': (pactsworn_charged,),
    'pactsworn_plunge_collision': (pactsworn_plunge_collision,),
    'pactsworn_low_plunge': (pactsworn_low_plunge,),
    'pactsworn_high_plunge': (pactsworn_high_plunge,),
}

PACTSWORN_NORMAL_KEYS = frozenset({
    'pactsworn_normal_1',
    'pactsworn_normal_2',
    'pactsworn_normal_3',
    'pactsworn_normal_4_hit_1',
    'pactsworn_normal_4_hit_2',
    'pactsworn_normal_5',
})

C4_DIRECT_REACTIONS = frozenset({
    Reaction.ELECTRO_CHARGED,
    Reaction.LUNAR_CHARGED,
    Reaction.SUPERCONDUCT,
    Reaction.STELLAR_CONDUCT,
    Reaction.OVERLOADED,
    Reaction.QUICKEN,
    Reaction.AGGRAVATE,
    Reaction.HYPERBLOOM,
})

EXPIRY_KEYS = ('pactsworn', 'endseer', 'c1', 'together_we_rise', 'c2', 'c2_icd', 'c2_rev_icd', 'c4_rev_icd', 'c6', 'c6_icd')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def revealed(member):
    return member is not None and member.revelation


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'cyno.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, CynoState())


def own_key(request, resolution):
    source = resolution.skill.source
    if request.party[request.caster_index].character.id != ID or source is None or source.character_id != ID:
        return None
    return source.key


def _enter_pactsworn(own, member, state, effects, duration, burst_level=None, from_burst=True):
    state.pactsworn = True
    state.burst_extensions = 0 if from_burst else MAX_BURST_EXTENSIONS
    if burst_level is not None:
        state.burst_level = burst_level
    if from_burst:
        state.c4_count = 0
        state.c6_stacks = 0
    state_event(effects, 'pactsworn', 'refresh', duration)

    cons = cons_of(member)
    if from_burst and cons >= 1 and member.character.ascension >= 1:
        state.c1_active = True
        state_event(effects, 'c1', 'refresh', C1_DURATION)
        record_rule('c1', True, '施放元素爆发：普通攻击攻速 +20%')
    if from_burst and cons >= 6 and member.character.ascension >= 1:
        state.c6_stacks = min(C6_MAX_STACKS, state.c6_stacks + C6_STACKS_GAINED)
        state_event(effects, 'c6', 'refresh', C6_DURATION)
        record_rule('c6', True, '施放元素爆发：获得 4 层豺祭', stacks=state.c6_stacks)

    if revealed(member):
        if cons >= 1:
            state.c2_rev_stacks = 0
        if cons >= 1 and state.radiance == 'stellar_conduct':
            state.together_we_rise = True
            state.together_we_rise_holder = own
            state_event(effects, 'together_we_rise', 'refresh', duration)
            record_rule('c1_revelation', True, '辉映·星超导下进入启途誓使：获得并肩而起（精通 +200）')


def collect_buffs(request, index):
    """启途誓使 +100 精通、二命雷伤加成、启示版一命/二命。只读。"""
    own, member = owner(request)
    if member is None:
        return []
    state = request.character_states.get(ID)
    if state is None:
        return []
    result = []
    cons = cons_of(member)
    if index == own and state.pactsworn:
        result.append(_buff('burst', name=PACTSWORN_NAME,
                            elemental_mastery=DEFINITION.named_parameter('burst_em_bonus', state.burst_level)))
    if index == own and cons >= 2 and state.c2_stacks > 0:
        result.append(_buff('c2', name=C2_NAME,
                            elemental_damage_bonus={Element.ELECTRO: C2_ELECTRO_PER_STACK * state.c2_stacks}))
    if revealed(member) and cons >= 1 and state.together_we_rise and index == state.together_we_rise_holder:
        result.append(_buff('c1_revelation', name=C1_REV_NAME, elemental_mastery=C1_REV_EM))
        if cons >= 2 and state.c2_rev_stacks > 0:
            result.append(_buff('c2_revelation', name=f'{C2_NAME}·{REVELATION_NAME}', reaction_modifiers=[
                ReactionModifier(
                    name=f'{C2_NAME}·{REVELATION_NAME}',
                    reactions={Reaction.STELLAR_CONDUCT},
                    origins={'direct'},
                    damage_bonus=C2_REV_STELLAR_PER_STACK * state.c2_rev_stacks,
                ),
            ]))
    return result


def apply_hit_modifiers(request, resolution, context, effects):
    """突破一裁定 +35% 冥祭伤害；突破四九弓的执命按元素精通附加基础伤害。"""
    key = own_key(request, resolution)
    if key is None:
        return
    own, member = owner(request)
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'mortuary_rite' and state.endseer and member.character.ascension >= 1:
        resolution.buffs.append(_buff('a1', name=JUDICATION_NAME, damage_bonus=A1_MORTUARY_BONUS,
                                      damage_types=['skill']))
        record_rule('a1', True, '末途真眼期间施放冥祭：触发裁定，本次冥祭伤害 +35%')
    if member.character.ascension < 4:
        return
    if key in ('duststalker_bolt_stellar', 'c6_duststalker_bolt_stellar'):
        em = resolve_member_stats(request, own)['elemental_mastery']
        addition = A4_REVELATION_BOLT_EM_RATIO / 100 * em
        if addition > 0:
            resolution.buffs.append(_buff('revelation', name='九弓的执命', reaction_modifiers=[
                ReactionModifier(
                    name='九弓的执命',
                    reactions={Reaction.STELLAR_CONDUCT},
                    origins={'direct'},
                    additive_base_damage=addition,
                ),
            ]))
        return
    ratio = None
    if key in PACTSWORN_NORMAL_KEYS:
        ratio = A4_NORMAL_EM_RATIO
    elif key in ('duststalker_bolt', 'c6_duststalker_bolt'):
        ratio = A4_BOLT_EM_RATIO
    if ratio is not None:
        em = resolve_member_stats(request, own)['elemental_mastery']
        addition = ratio / 100 * em
        if addition > 0:
            resolution.additive_base_damage += addition
            resolution.modifier_usages.append(BuffUsage(
                name='九弓的执命', origin=origin('a4'), recipient_id=ID,
                values={'additive_base_damage': addition}, category='modifier',
            ))


def after_hit(request, resolution, context, effects, health_events):
    """二命普攻叠层、六命普攻消耗豺祭发射渡荒之雷、启示版二命普攻/重击叠层。"""
    if not context.hit:
        return
    own, member = owner(request)
    if member is None:
        return
    state = request.character_states.get(ID)
    if state is None:
        return
    cons = cons_of(member)
    damage_type = resolution.skill.damage_type

    if (revealed(member) and cons >= 2 and state.together_we_rise
            and request.caster_index == state.together_we_rise_holder
            and damage_type in ('normal', 'charged') and state.c2_rev_ready):
        state.c2_rev_ready = False
        state_event(effects, 'c2_rev_icd', 'refresh', C2_ICD)
        state.c2_rev_stacks = min(C2_MAX_STACKS, state.c2_rev_stacks + 1)
        record_rule('c2_revelation', True, '并肩而起角色普攻/重击命中：星超导直接伤害提升叠层',
                    stacks=state.c2_rev_stacks)

    if request.caster_index != own or damage_type != 'normal':
        return
    if cons >= 2 and state.c2_ready:
        state.c2_ready = False
        state_event(effects, 'c2_icd', 'refresh', C2_ICD)
        state.c2_stacks = min(C2_MAX_STACKS, state.c2_stacks + 1)
        state_event(effects, 'c2', 'refresh', C2_DURATION)
        record_rule('c2', True, '普通攻击命中：雷元素伤害加成叠层', stacks=state.c2_stacks)

    if (cons >= 6 and member.character.ascension >= 1 and state.pactsworn
            and state.c6_stacks > 0 and state.c6_ready):
        state.c6_ready = False
        state_event(effects, 'c6_icd', 'refresh', C6_ICD)
        state.c6_stacks -= 1
        use_stellar = revealed(member) and state.together_we_rise
        bolt = c6_duststalker_bolt_stellar() if use_stellar else c6_duststalker_bolt()
        effects.followups.append(FollowupAction(
            source_id=ID, reason=C6_NAME, phase='after_hit', skill=bolt,
        ))
        record_rule('c6', True, '消耗 1 层豺祭发射渡荒之雷', remaining=state.c6_stacks, stellar=use_stellar)


def on_event(request, event, effects):
    """四命：启途誓使期间赛诺触发雷相关反应为队友回能；启示版：并肩而起队友触发为赛诺回 20 能量。"""
    if not isinstance(event, ReactionEvent):
        return
    if not (event.reaction in C4_DIRECT_REACTIONS
            or (event.reaction == Reaction.SWIRL and Element.ELECTRO in event.elements)):
        return
    own, member = owner(request)
    if member is None or cons_of(member) < 4:
        return
    state = request.character_states.get(ID)
    if state is None:
        return
    if event.source_id == ID:
        if not state.pactsworn or state.c4_count >= C4_MAX_PROCS:
            return
        state.c4_count += 1
        for m in request.party:
            if m.character.id != ID:
                effects.energy_events.append(EnergyEvent(
                    kind='direct_energy', source_id=ID, target_id=m.character.id,
                    amount=C4_ENERGY, reason=C4_NAME,
                ))
        record_rule('c4', True, '触发雷元素相关反应：为其他队友恢复元素能量', count=state.c4_count)
        return

    if not (revealed(member) and state.together_we_rise and state.together_we_rise_holder is not None):
        return
    holder_id = request.party[state.together_we_rise_holder].character.id
    if event.source_id != holder_id or not state.c4_rev_ready:
        return
    state.c4_rev_ready = False
    state_event(effects, 'c4_rev_icd', 'refresh', C4_REV_ICD)
    effects.energy_events.append(EnergyEvent(
        kind='direct_energy', source_id=ID, target_id=ID,
        amount=C4_REV_ENERGY, reason=f'{C4_NAME}·{REVELATION_NAME}',
    ))
    record_rule('c4_revelation', True, '并肩而起队友触发反应：为赛诺恢复 20 点元素能量')


def expire_status(world, key):
    state = world.character_states.get(ID)
    if state is None:
        return False
    if key == 'pactsworn':
        state.pactsworn = False
        state.endseer = False
        state.endseer_extended = False
        state.c6_stacks = 0
        record_rule('burst', True, '启途誓使状态结束')
    elif key == 'endseer':
        state.endseer = False
        state.endseer_extended = False
    elif key == 'c1':
        state.c1_active = False
    elif key == 'together_we_rise':
        state.together_we_rise = False
        state.together_we_rise_holder = None
        state.c2_rev_stacks = 0
    elif key == 'c2':
        state.c2_stacks = 0
    elif key == 'c2_icd':
        state.c2_ready = True
    elif key == 'c2_rev_icd':
        state.c2_rev_ready = True
    elif key == 'c4_rev_icd':
        state.c4_rev_ready = True
    elif key == 'c6':
        state.c6_stacks = 0
    elif key == 'c6_icd':
        state.c6_ready = True
    else:
        return False
    return True


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    own, member = owner(request)
    state = request.character_states.get(ID)
    if state is None:
        state = CynoState()
        request.character_states[ID] = state
    inputs = request.character_inputs.get(ID) or CynoInputs()
    pactsworn = state.pactsworn

    if pactsworn and key in PACTSWORN_ATTACKS:
        level = state.burst_level
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in PACTSWORN_ATTACKS[key]])
    if not pactsworn and key in BASE_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASE_ATTACKS[key]])
    if key in PACTSWORN_ATTACKS and key not in BASE_ATTACKS:
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in PACTSWORN_ATTACKS[key]])

    if key == 'skill' and not pactsworn:
        level = DEFINITION.action_level(request, 'combat2')
        effects = ActionEffects(damages=[skill_damage(level=level, level_mode='final')])
        if revealed(member):
            _enter_pactsworn(own, member, state, effects, REVELATION_PACTSWORN_FRAMES / 60,
                             burst_level=DEFINITION.action_level(request, 'combat3'), from_burst=False)
            record_rule('revelation', True, '启示版施放战技：进入启途誓使状态')
        return effects

    if key == 'mortuary_rite' or (key == 'skill' and pactsworn):
        level = DEFINITION.action_level(request, 'combat2')
        effects = ActionEffects(damages=[mortuary_rite(level=level, level_mode='final')])
        if state.endseer and member is not None and member.character.ascension >= 1:
            use_stellar = revealed(member) and state.radiance == 'stellar_conduct'
            bolt_factory = duststalker_bolt_stellar if use_stellar else duststalker_bolt
            for _ in range(A1_BOLT_COUNT):
                effects.damages.append(bolt_factory())
            cons = cons_of(member)
            if cons >= 1 and state.c1_active:
                state_event(effects, 'c1', 'refresh', C1_DURATION)
                record_rule('c1', True, '触发裁定：刷新一命攻速加成')
            if cons >= 6:
                state.c6_stacks = min(C6_MAX_STACKS, state.c6_stacks + C6_STACKS_GAINED)
                state_event(effects, 'c6', 'refresh', C6_DURATION)
                record_rule('c6', True, '触发裁定：获得 4 层豺祭', stacks=state.c6_stacks)
        if state.burst_extensions < MAX_BURST_EXTENSIONS:
            state.burst_extensions += 1
            ext = DEFINITION.named_parameter('pactsworn_extension', level)
            state_event(effects, 'pactsworn', 'extend', ext)
            if state.together_we_rise:
                state_event(effects, 'together_we_rise', 'extend', ext)
            record_rule('skill', True, '冥祭延长启途誓使持续时间', extensions=state.burst_extensions)
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects = ActionEffects()
        duration = (BURST_DURATION_FRAMES / 60
                    if inputs.battle_duration
                    else DEFINITION.named_parameter('burst_duration', level))
        _enter_pactsworn(own, member, state, effects, duration, burst_level=level, from_burst=True)
        record_rule('burst', True, f'施放{BURST_NAME}：进入{PACTSWORN_NAME}状态')
        return effects

    raise ValueError(f'Unsupported cyno action: {key}')
