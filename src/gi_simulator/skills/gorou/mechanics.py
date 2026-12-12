"""五郎：动作效果、大将旗指物/大将威仪领域与天赋命座规则。

规则来源：genshin-db ChineseSimplified/talents/gorou.json、constellations/gorou.json；
动作帧、附着、快照与周期偏移参考 gcsim（internal/characters/gorou）。
一命减冷却按本地描述限定当前场上角色（gcsim 未检查是否前台）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    aimed_shot, burst_initial, charged_attack, crystal_collapse, high_plunge, low_plunge,
    normal_attack_1, normal_attack_2, normal_attack_3, normal_attack_4, plunge_collision, skill,
)
from .definition import (
    A1_DEF_PERCENT, A1_DURATION, A4_BURST_DEF_RATIO, A4_SKILL_DEF_RATIO, C4_HEAL_DEF_PERCENT,
    C6_CRIT_DAMAGE, C6_DURATION, CHARACTER_ID, DEFAULT_TRAVEL, DEFINITION, FIELD_LINGER_DURATION,
    TALENT_NAMES, CONSTELLATION_NAMES,
)
from .models import GorouState

ID = CHARACTER_ID
SOURCE = 'character:gorou'
EXPIRY_KEYS = frozenset(('war_banner', 'glory', 'a1', 'c6'))

BASIC_ATTACKS = {
    'normal_attack_1': normal_attack_1,
    'normal_attack_2': normal_attack_2,
    'normal_attack_3': normal_attack_3,
    'normal_attack_4': normal_attack_4,
    'aimed_shot': aimed_shot,
    'plunge_collision': plunge_collision,
    'low_plunge': low_plunge,
    'high_plunge': high_plunge,
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> GorouState | None:
    return request.character_states.get(ID)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **fields) -> Buff:
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects: ActionEffects, key: str, *, operation: str = 'refresh',
                duration: float | None = None, target_id: int | None = None) -> None:
    effects.state_events.append(StateEvent(
        source_id=ID, key=f'gorou.{key}', operation=operation, duration=duration, target_id=target_id,
    ))


def geo_char_count(request: ActionRequest) -> int:
    return max(1, sum(1 for member in request.party if member.character.element == Element.GEO))


def parse_hold(params: dict[str, int] | None, *, default: int = 1) -> int:
    value = default if not params else params.get('hold', default)
    if value not in (0, 1):
        raise ValueError(f'gorou charged_attack hold must be 0 or 1, got {value!r}')
    return int(value)


def parse_travel(params: dict[str, int] | None, *, default: int = DEFAULT_TRAVEL) -> int:
    value = default if not params else params.get('travel', default)
    if value < 0:
        raise ValueError(f'gorou projectile travel must be >= 0, got {value!r}')
    return int(value)


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, GorouState())


def banner_buff(skill_level: int, geo_count: int) -> Buff:
    flat_def = DEFINITION.named_parameter('skill_def_bonus', skill_level)
    fields: dict = {'name': '大将旗指物', 'flat_defense': flat_def}
    if geo_count >= 3:
        geo_bonus = DEFINITION.named_parameter('skill_geo_bonus', skill_level) * 100
        fields['elemental_damage_bonus'] = {Element.GEO: geo_bonus}
    return _buff('banner', **fields)


def banner_applied_effect(skill_level: int, geo_count: int, target_index: int) -> AppliedEffect:
    return AppliedEffect(
        effect_id='gorou.banner_buff',
        source_id=ID,
        target='member',
        target_index=target_index,
        duration=FIELD_LINGER_DURATION,
        origin=origin('banner'),
        buff=banner_buff(skill_level, geo_count),
    )


def a1_applied_effects(request: ActionRequest) -> list[AppliedEffect]:
    buff = _buff('a1', name=TALENT_NAMES['passive1'], defense_percent=A1_DEF_PERCENT)
    return [
        AppliedEffect(
            effect_id='gorou.a1',
            source_id=ID,
            target='member',
            target_index=i,
            duration=A1_DURATION,
            origin=origin('a1'),
            buff=buff,
        )
        for i in range(len(request.party))
    ]


def c6_applied_effects(request: ActionRequest, geo_count: int) -> list[AppliedEffect]:
    tier = min(max(geo_count, 1), 3) - 1
    crit_dmg = C6_CRIT_DAMAGE[tier]
    buff = _buff('c6', name=CONSTELLATION_NAMES['c6'], elemental_crit_damage={Element.GEO: crit_dmg})
    return [
        AppliedEffect(
            effect_id='gorou.c6',
            source_id=ID,
            target='member',
            target_index=i,
            duration=C6_DURATION,
            origin=origin('c6'),
            buff=buff,
        )
        for i in range(len(request.party))
    ]


def c4_healing_effect(heal_def: float) -> HealingEffect:
    return HealingEffect(
        target='active',
        healing=Healing(
            name=CONSTELLATION_NAMES['c4'],
            scaling_stat=ScalingStat.DEFENSE,
            multiplier=0.0,
            flat=heal_def * (C4_HEAL_DEF_PERCENT / 100.0),
        ),
    )


def activate_skill_effects(request: ActionRequest, state: GorouState, skill_level: int,
                           geo_count: int, cons: int, effects: ActionEffects) -> bool:
    """战技生效：未处于大将威仪时展开大将旗指物；六命施加全队岩元素暴伤。返回是否新建了大将旗指物。"""
    created_banner = False
    if not state.glory_active:
        created_banner = True
        state.war_banner_active = True
        state.field_skill_level = skill_level
        state.field_geo_count = geo_count
        effects.applied_effects.append(banner_applied_effect(skill_level, geo_count, request.active_index))
        duration = DEFINITION.named_parameter('skill_duration', skill_level)
        if not state.battle_managed:
            state_event(effects, 'war_banner', duration=duration)
        record_rule('banner', True, '展开大将旗指物', geo_count=geo_count, skill_level=skill_level)
    else:
        record_rule('banner', False, '大将威仪持续中，不产生大将旗指物')
    if cons >= 6:
        state.c6_geo_count = geo_count
        effects.applied_effects.extend(c6_applied_effects(request, geo_count))
        if not state.battle_managed:
            state_event(effects, 'c6', duration=C6_DURATION)
        record_rule('c6', True, f'{CONSTELLATION_NAMES["c6"]}：提升全队岩元素暴击伤害', geo_count=geo_count)
    return created_banner


def activate_burst_effects(request: ActionRequest, state: GorouState, own_idx: int,
                           burst_level: int, skill_level: int, geo_count: int,
                           cons: int, ascension: int, effects: ActionEffects) -> None:
    """爆发生效：摧毁大将旗指物并展开大将威仪；触发突破一与六命。"""
    state.war_banner_active = False
    state.glory_active = True
    state.field_skill_level = skill_level
    state.field_geo_count = geo_count
    state.c2_extensions = 0
    effects.applied_effects.append(banner_applied_effect(skill_level, geo_count, request.active_index))
    duration = DEFINITION.named_parameter('burst_duration', burst_level)
    if not state.battle_managed:
        state_event(effects, 'war_banner', operation='clear')
        state_event(effects, 'glory', duration=duration)
    record_rule('banner', True, '展开大将威仪', geo_count=geo_count, skill_level=skill_level)
    if ascension >= 1:
        state.a1_active = True
        effects.applied_effects.extend(a1_applied_effects(request))
        if not state.battle_managed:
            state_event(effects, 'a1', duration=A1_DURATION)
        record_rule('a1', True, f'{TALENT_NAMES["passive1"]}：全队防御力提升 25%')
    if cons >= 4 and geo_count >= 2:
        # gcsim 在施放突破一之后快照防御力用于四命持续治疗。
        new_buffs = [e for e in effects.applied_effects if e.target == 'member' and e.target_index == own_idx]
        new_ids = {e.effect_id for e in new_buffs}
        own_member = request.party[own_idx]
        merged_buffs = [b for b in own_member.buffs if getattr(b, 'effect_id', None) not in new_ids] + new_buffs
        party_copy = list(request.party)
        party_copy[own_idx] = own_member.model_copy(update={'buffs': merged_buffs})
        req = request.model_copy(update={'party': party_copy})
        state.c4_heal_def = resolve_member_stats(req, own_idx)['defense']
    else:
        state.c4_heal_def = 0.0
    if cons >= 6:
        state.c6_geo_count = geo_count
        effects.applied_effects.extend(c6_applied_effects(request, geo_count))
        if not state.battle_managed:
            state_event(effects, 'c6', duration=C6_DURATION)
        record_rule('c6', True, f'{CONSTELLATION_NAMES["c6"]}：提升全队岩元素暴击伤害', geo_count=geo_count)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    params = request.action.params
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[BASIC_ATTACKS[key](level=level, level_mode='final')])
    if key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        hold = parse_hold(params, default=1)
        parse_travel(params)
        factory = aimed_shot if hold == 0 else charged_attack
        return ActionEffects(damages=[factory(level=level, level_mode='final')])
    own_idx, member = owner(request)
    state = state_of(request)
    if state is None:
        state = GorouState()
        request.character_states[ID] = state
    cons = cons_of(member) if member is not None else 0
    ascension = member.character.ascension if member is not None else 0
    if key in ('skill', 'skill_hold'):
        skill_level = DEFINITION.action_level(request, 'combat2')
        effects = ActionEffects(damages=[skill(level=skill_level, level_mode='final')])
        if not state.battle_managed:
            activate_skill_effects(request, state, skill_level, geo_char_count(request), cons, effects)
        return effects
    if key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        effects = ActionEffects(damages=[burst_initial(level=burst_level, level_mode='final')])
        if not state.battle_managed and own_idx is not None:
            skill_level = DEFINITION.talent_level('combat2', getattr(member.talents, 'skill', 10) if member and member.talents else 10, cons, 'base')
            activate_burst_effects(request, state, own_idx, burst_level, skill_level,
                                   geo_char_count(request), cons, ascension, effects)
        return effects
    if key == 'crystal_collapse':
        burst_level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[crystal_collapse(level=burst_level, level_mode='final')])
    raise ValueError(f'Unsupported gorou action: {key}')


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """突破四「报恩之守」：战技伤害提高防御力的 156%，爆发与岩晶崩破伤害提高防御力的 15.6%。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    if source.key not in ('skill', 'burst_initial', 'crystal_collapse'):
        return
    own_idx, member = owner(request)
    if member is None or member.character.ascension < 4:
        return
    ratio = A4_SKILL_DEF_RATIO if source.key == 'skill' else A4_BURST_DEF_RATIO
    defense = resolve_member_stats(request, own_idx)['defense']
    addition = defense * ratio
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(
        name=TALENT_NAMES['passive2'],
        origin=origin('a4'),
        recipient_id=ID,
        values={'additive_base_damage': addition},
        category='modifier',
    ))
    record_rule('a4', True, f'{TALENT_NAMES["passive2"]}：基于防御力提高伤害',
                skill_key=source.key, defense=defense, addition=addition)


def expire_in_place(world, key: str) -> None:
    state = world.character_states.get(ID)
    if state is None:
        return
    if key == 'war_banner':
        state.war_banner_active = False
    elif key == 'glory':
        state.glory_active = False
        state.c2_extensions = 0
    elif key == 'a1':
        state.a1_active = False
    elif key == 'c6':
        state.c6_geo_count = 0
