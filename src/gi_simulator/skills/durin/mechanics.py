"""杜林：精质转变、白焰/黑蚀之龙、突破天赋与命座规则；不推进时钟、不抽随机数。"""
from enka.enums.gi import Element
from gi_simulator.catalog.affiliations import is_hexerei, secret_rite
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    PeriodicEffect,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    burst_black_1,
    burst_black_2,
    burst_black_3,
    burst_black_dot,
    burst_white_1,
    burst_white_2,
    burst_white_3,
    burst_white_dot,
    cast_burst_black_dot,
    cast_burst_white_dot,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3_hit_1,
    normal_attack_3_hit_2,
    normal_attack_4,
    plunge_collision,
    skill_black_1,
    skill_black_2,
    skill_black_3,
    skill_white,
)
from .definition import (
    A1_HEXEREI_MULT,
    A1_NAME,
    A1_REACT_BASE,
    A1_SHRED_BASE,
    A1_SHRED_DURATION,
    A4_ATK_STEP,
    A4_BONUS_PER_STEP,
    A4_MAX_BONUS,
    A4_MAX_STACKS,
    A4_NAME,
    BURST_DURATION,
    BURST_NAME,
    BURST_PARAMS,
    C1_BLACK_CONSUME,
    C1_BLACK_RATIO,
    C1_DURATION,
    C1_MAX_STACKS,
    C1_NAME,
    C1_WHITE_CONSUME,
    C1_WHITE_RATIO,
    C2_BUFF_DURATION,
    C2_DMG_BONUS,
    C2_DURATION,
    C2_NAME,
    C4_BURST_DMG_BONUS,
    C4_NAME,
    C6_BLACK_DEF_IGNORE,
    C6_DEF_IGNORE,
    C6_NAME,
    C6_WHITE_DEF_SHRED,
    C6_WHITE_SHRED_DURATION,
    CHARACTER_ID,
    DEFAULT_BURST_TRAVEL,
    DEFINITION,
    FORM_DURATION,
    SKILL_ENERGY_ICD,
    SKILL_NAME,
    SKILL_WINDOW_DURATION,
)
from .models import DurinHitInputs, DurinInputs, DurinState

ID = CHARACTER_ID
SOURCE = 'character:durin'
BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
    'normal_attack_4': (normal_attack_4,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}
EXPIRY_KEYS = ('essential_transformation', 'form', 'skill_energy_icd', 'burst_mode', 'c1', 'c2')
C1_WHITE_DAMAGE_TYPES = frozenset(('normal', 'charged', 'plunge', 'skill', 'burst'))
A1_REACTIONS = {
    Reaction.OVERLOADED: (Element.PYRO, Element.ELECTRO),
    Reaction.BURNING: (Element.PYRO, Element.DENDRO),
}
C2_REACTIONS = {
    Reaction.VAPORIZE: (Element.PYRO, Element.HYDRO),
    Reaction.MELT: (Element.PYRO, Element.CRYO),
    Reaction.OVERLOADED: (Element.PYRO, Element.ELECTRO),
    Reaction.BURNING: (Element.PYRO, Element.DENDRO),
}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace(
        'character_mechanism', SOURCE, message,
        mechanism_id=f'{SOURCE}.{key}',
        status='triggered' if applied else 'skipped',
        owner_id=ID, **details,
    )


def buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects: ActionEffects, key: str, operation: str, duration: float | None = None) -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f'durin.{key}', operation=operation, duration=duration))


def initialize_state(request) -> None:
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, DurinState())


def hexerei_a1_mult(request) -> float:
    _, member = owner(request)
    if member is not None and is_hexerei(member.character) and secret_rite(request.party):
        return A1_HEXEREI_MULT
    return 1.0


def parse_burst_travel(params: dict[str, int]) -> int:
    unknown = set(params) - BURST_PARAMS
    if unknown:
        raise ValueError(f'Durin burst does not accept parameters: {", ".join(sorted(unknown))}')
    travel = params.get('travel', DEFAULT_BURST_TRAVEL)
    if type(travel) is not int or travel < 0:
        raise ValueError('Durin burst travel must be a nonnegative integer')
    return travel


# ---- Buff 查询 ------------------------------------------------------------------------------

def collect_buffs(request, index: int) -> list[Buff]:
    own, member = owner(request)
    if member is None or index != own:
        return []
    state = request.character_states.get(ID)
    cons = cons_of(member)
    result: list[Buff] = []

    if member.character.ascension >= 1 and state is not None and state.burst_mode == 'black':
        bonus = A1_REACT_BASE * hexerei_a1_mult(request)
        mod = ReactionModifier(
            name=A1_NAME, origin=origin('a1_black'),
            reactions={Reaction.VAPORIZE, Reaction.MELT}, damage_bonus=bonus,
        )
        result.append(buff('a1_black', name=A1_NAME, reaction_modifiers=[mod]))

    if cons >= 4:
        result.append(buff('c4', name=C4_NAME, damage_bonus=C4_BURST_DMG_BONUS, damage_types=['burst']))

    if cons >= 6:
        def_ignore = C6_DEF_IGNORE
        if state is not None and state.burst_mode == 'black':
            def_ignore += C6_BLACK_DEF_IGNORE
        result.append(buff('c6', name=C6_NAME, defense_ignore=def_ignore, damage_types=['burst']))

    return result


# ---- 命中前：突破四与一命 --------------------------------------------------------------------

def will_c1_trigger(request, skill, hit: bool) -> tuple[bool, int, float, int]:
    """返回 (是否触发, 消耗者角色 ID, 攻击力倍率, 消耗层数)。"""
    if not hit or skill.reaction_damage is not None:
        return False, 0, 0.0, 0
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or cons_of(member) < 1:
        return False, 0, 0.0, 0
    if state.burst_mode not in ('white', 'black'):
        return False, 0, 0.0, 0
    caster_id = request.party[request.caster_index].character.id
    if state.c1_party_stacks.get(caster_id, 0) <= 0:
        return False, 0, 0.0, 0
    if state.burst_mode == 'white':
        if caster_id != ID and request.caster_index == request.active_index and skill.damage_type in C1_WHITE_DAMAGE_TYPES:
            return True, caster_id, C1_WHITE_RATIO, C1_WHITE_CONSUME
        return False, 0, 0.0, 0
    if caster_id == ID and skill.damage_type == 'burst':
        return True, caster_id, C1_BLACK_RATIO, C1_BLACK_CONSUME
    return False, 0, 0.0, 0


def apply_a4_bonus(request, resolution, context) -> None:
    if not context.hit:
        return
    own, member = owner(request)
    state = request.character_states.get(ID)
    skill = resolution.skill
    if (
        own is None or member is None or state is None
        or member.character.ascension < 4
        or state.a4_stacks <= 0
        or state.burst_mode not in ('white', 'black')
        or request.party[request.caster_index].character.id != ID
        or skill.source is None
        or skill.source.character_id != ID
        or skill.source.key not in ('burst_white_dot', 'burst_black_dot')
    ):
        return
    state.a4_stacks -= 1
    atk = resolve_member_stats(request, own)['attack']
    bonus = min(atk / A4_ATK_STEP * A4_BONUS_PER_STEP, A4_MAX_BONUS)
    resolution.talent_multiplier *= 1.0 + bonus
    resolution.modifier_usages.append(BuffUsage(
        name=A4_NAME, origin=origin('a4'), recipient_id=ID,
        values={'talent_multiplier': 1.0 + bonus}, category='modifier',
    ))
    record_rule('a4', True, '消耗肇象提升间歇攻击伤害', bonus=bonus, stacks_left=state.a4_stacks)


def apply_c1_bonus(request, resolution, context) -> None:
    triggered, holder_id, ratio, consume = will_c1_trigger(request, resolution.skill, context.hit)
    if not triggered:
        return
    own, member = owner(request)
    state = request.character_states[ID]
    cons = cons_of(member)
    hit_input = context.character_inputs.get(ID)
    free = cons >= 4 and isinstance(hit_input, DurinHitInputs) and hit_input.c4_free_c1
    if not free:
        state.c1_party_stacks[holder_id] = max(0, state.c1_party_stacks[holder_id] - consume)
    atk = resolve_member_stats(request, own)['attack']
    addition = ratio * atk
    resolution.additive_base_damage += addition
    rule = 'c1_white' if state.burst_mode == 'white' else 'c1_black'
    resolution.modifier_usages.append(BuffUsage(
        name=C1_NAME, origin=origin(rule), recipient_id=holder_id,
        values={'additive_base_damage': addition}, category='modifier',
    ))
    record_rule(rule, True, '消耗轮变启迪附加基础伤害' + ('（四命不消耗）' if free else ''),
                holder=holder_id, addition=addition, stacks_left=state.c1_party_stacks[holder_id])


def before_hit(request, resolution, context, effects) -> None:
    apply_a4_bonus(request, resolution, context)
    apply_c1_bonus(request, resolution, context)


# ---- 命中后与反应监听：六命减防、突破一减抗、二命增伤 -------------------------------------

def after_hit(request, resolution, context, effects, health_events) -> None:
    if not context.hit:
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    skill = resolution.skill
    if (
        member is None or state is None or cons_of(member) < 6
        or request.party[request.caster_index].character.id != ID
        or skill.source is None or skill.source.character_id != ID
        or skill.source.key not in ('burst_white_1', 'burst_white_2', 'burst_white_3', 'burst_white_dot')
    ):
        return
    effects.applied_effects.append(AppliedEffect(
        effect_id='durin.c6_def_shred', source_id=ID, target='enemy',
        duration=C6_WHITE_SHRED_DURATION,
        buff=buff('c6', name=C6_NAME, defense_shred=C6_WHITE_DEF_SHRED),
        origin=origin('c6'),
    ))
    record_rule('c6', True, '白化爆发命中降低敌人防御力', defense_shred=C6_WHITE_DEF_SHRED)


def _apply_a1_shred(request, effects: ActionEffects, elements: tuple[Element, ...]) -> None:
    shred = A1_SHRED_BASE * hexerei_a1_mult(request)
    for elem in elements:
        name = elem.name.lower()
        effects.applied_effects.append(AppliedEffect(
            effect_id=f'durin.a1_shred_{name}', source_id=ID, target='enemy',
            duration=A1_SHRED_DURATION,
            buff=buff('a1_white', name=A1_NAME, elemental_resistance_shred={elem: shred}),
            origin=origin('a1_white'),
        ))
    record_rule('a1_white', True, '白焰之龙降低敌人元素抗性', elements=[e.name for e in elements], shred=shred)


def _apply_c2_buff(request, effects: ActionEffects, elements: tuple[Element, ...]) -> None:
    for elem in elements:
        name = elem.name.lower()
        for idx in range(len(request.party)):
            effects.applied_effects.append(AppliedEffect(
                effect_id=f'durin.c2_{name}', source_id=ID, target='member', target_index=idx,
                duration=C2_BUFF_DURATION,
                buff=buff('c2', name=C2_NAME, elemental_damage_bonus={elem: C2_DMG_BONUS}),
                origin=origin('c2'),
            ))
    record_rule('c2', True, '无底之想提高全队元素伤害加成', elements=[e.name for e in elements], bonus=C2_DMG_BONUS)


def _elements_for_reaction(event: ReactionEvent, table: dict[Reaction, tuple[Element, ...]]) -> tuple[Element, ...] | None:
    if event.reaction in table:
        if event.reaction == Reaction.BURNING and event.ongoing:
            return None
        return table[event.reaction]
    if event.reaction == Reaction.SWIRL and Element.PYRO in event.elements:
        return (Element.PYRO, Element.ANEMO)
    if event.reaction == Reaction.CRYSTALLIZE and Element.PYRO in event.elements:
        return (Element.PYRO, Element.GEO)
    return None


def handle_reaction_event(request, event, effects) -> None:
    if not isinstance(event, ReactionEvent):
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return
    if member.character.ascension >= 1 and state.burst_mode == 'white':
        elems = _elements_for_reaction(event, A1_REACTIONS)
        if elems is not None:
            _apply_a1_shred(request, effects, elems)
    if cons_of(member) >= 2 and (state.c2_window_active or state.burst_mode is not None):
        elems = _elements_for_reaction(event, C2_REACTIONS)
        if elems is not None:
            _apply_c2_buff(request, effects, elems)


def apply_burning_damage_effects(request, effects: ActionEffects, element: Element) -> None:
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or element not in (Element.PYRO, Element.DENDRO):
        return
    burning_elems = (Element.PYRO, Element.DENDRO)
    if member.character.ascension >= 1 and state.burst_mode == 'white':
        _apply_a1_shred(request, effects, burning_elems)
    if cons_of(member) >= 2 and (state.c2_window_active or state.burst_mode is not None):
        _apply_c2_buff(request, effects, burning_elems)


# ---- 到期 ----------------------------------------------------------------------------------

def expire_in_place(request, key: str) -> None:
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'essential_transformation':
        state.essential_transformation = False
    elif key == 'form':
        state.form = None
    elif key == 'skill_energy_icd':
        state.energy_icd_active = False
    elif key == 'burst_mode':
        state.burst_mode = None
        state.a4_stacks = 0
    elif key == 'c1':
        state.c1_party_stacks = {}
    elif key == 'c2':
        state.c2_window_active = False
    else:
        raise ValueError(f'Unknown Durin state key: {key}')


# ---- 动作入口 ------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key not in ('skill', 'skill_white', 'skill_black', 'burst', 'burst_white_dot', 'burst_black_dot'):
        raise ValueError(f'Unsupported durin action: {key}')

    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()

    if key == 'skill' and state.essential_transformation:
        key = 'skill_white'

    if key == 'skill':
        state.essential_transformation = True
        state_event(effects, 'essential_transformation', 'refresh', SKILL_WINDOW_DURATION)
        record_rule('skill_window', True, '开启精质转变窗口', duration=SKILL_WINDOW_DURATION)
        return effects

    if key in ('skill_white', 'skill_black'):
        level = DEFINITION.action_level(request, 'combat2')
        state.essential_transformation = False
        state_event(effects, 'essential_transformation', 'clear')
        is_white = key == 'skill_white'
        state.form = 'white' if is_white else 'black'
        state_event(effects, 'form', 'refresh', FORM_DURATION)

        inputs = request.character_inputs.get(ID)
        grant_energy = inputs.grant_skill_energy if isinstance(inputs, DurinInputs) else True
        if grant_energy and not state.energy_icd_active:
            energy = DEFINITION.named_parameter('skill_energy', level)
            effects.energy_events.append(EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID, amount=energy, reason=SKILL_NAME,
            ))
            state.energy_icd_active = True
            state_event(effects, 'skill_energy_icd', 'refresh', SKILL_ENERGY_ICD)

        if is_white:
            effects.damages.append(skill_white(level=level, level_mode='final'))
        else:
            effects.damages.extend([
                skill_black_1(level=level, level_mode='final'),
                skill_black_2(level=level, level_mode='final'),
                skill_black_3(level=level, level_mode='final'),
            ])
        record_rule('skill_recast', True, f'施放{"转变·白化之是" if is_white else "转变·黑度之否"}', form=state.form)
        return effects

    level = DEFINITION.action_level(request, 'combat3')
    if key == 'burst_white_dot':
        effects.damages.append(burst_white_dot(level=level, level_mode='final'))
        return effects
    if key == 'burst_black_dot':
        effects.damages.append(burst_black_dot(level=level, level_mode='final'))
        return effects

    # burst
    travel = parse_burst_travel(request.action.params)
    is_black = state.form == 'black'
    state.burst_travel = travel
    state.burst_mode = 'black' if is_black else 'white'
    state_event(effects, 'burst_mode', 'refresh', BURST_DURATION)

    if member.character.ascension >= 4:
        state.a4_stacks = A4_MAX_STACKS

    if cons >= 1:
        if is_black:
            state.c1_party_stacks = {ID: C1_MAX_STACKS}
        else:
            state.c1_party_stacks = {m.character.id: C1_MAX_STACKS for m in request.party if m.character.id != ID}
        state_event(effects, 'c1', 'refresh', C1_DURATION)

    if cons >= 2:
        state.c2_window_active = True
        state_event(effects, 'c2', 'refresh', C2_DURATION)

    if is_black:
        effects.damages.extend([
            burst_black_1(level=level, level_mode='final'),
            burst_black_2(level=level, level_mode='final'),
            burst_black_3(level=level, level_mode='final'),
        ])
        dot_action = cast_burst_black_dot(level=request.action.level, level_mode=request.action.level_mode)
        effect_id = 'durin.burst_black'
    else:
        effects.damages.extend([
            burst_white_1(level=level, level_mode='final'),
            burst_white_2(level=level, level_mode='final'),
            burst_white_3(level=level, level_mode='final'),
        ])
        dot_action = cast_burst_white_dot(level=request.action.level, level_mode=request.action.level_mode)
        effect_id = 'durin.burst_white'

    effects.periodic_effects.append(PeriodicEffect(
        effect_id=effect_id,
        source_id=member.character.id,
        name=BURST_NAME,
        target='enemy',
        duration=BURST_DURATION,
        action=dot_action,
        interval=None,
    ))
    record_rule('burst', True, f'施放{"黑度法·如星阴燃" if is_black else "白化法·如光流变"}', mode=state.burst_mode)
    return effects
