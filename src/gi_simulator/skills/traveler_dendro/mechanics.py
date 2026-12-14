"""旅行者（草）：动作效果与规则；不推进时钟、不抽随机数。

说明：
- 普攻、重击、下落攻击复用 ``skills/traveler.py`` 的共用组件，重击第二段按空/荧区分倍率。
- 战技无附着冷却；按帧战斗中命中产 2~3 个草微粒，一命每次施放命中回 3.5 点能量。
- 爆发第 54 帧生成草灯莲并锁面板，存在 12 秒（二命 15 秒），第 91 帧首次攻击，之后每 90 帧攻击一次。
- 突破一：每秒 1 层（第 0 秒即 1 层，上限 10 层），每 0.3 秒刷新 1 秒的 6×层数元素精通给当前场上角色，切人移除。
- 突破四：战技 +0.15%/精通、爆发 +0.10%/精通，命中时按实时精通结算（``snapshot: live``）。
- 六命：处于莲光遍照影响下的场上角色获得 12% 草伤与 12% 幻变元素伤害加成，切人移除。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, EnergyEvent
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.skills.traveler import BASIC_ATTACKS, basic_attack_damages
from .actions import lamp_explode, lamp_tick, skill as skill_damage
from .definition import (
    A1_EM_PER_STACK,
    A1_MAX_STACKS,
    A1_NAME,
    A4_BURST_DMG_PER_EM,
    A4_NAME,
    A4_SKILL_DMG_PER_EM,
    BURST_NAME,
    C1_ENERGY_RESTORE,
    C1_NAME,
    C2_EXTRA_DURATION,
    C4_EXTRA_STACKS,
    C4_NAME,
    C6_DMG_BONUS,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    SKILL_NAME,
)
from .models import TravelerDendroInputs, TravelerDendroState

ID = CHARACTER_ID
SOURCE = 'character:travelerdendro'
TRANSFIG_ELEMENT_MAP = {
    'hydro': Element.HYDRO,
    'electro': Element.ELECTRO,
    'pyro': Element.PYRO,
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> TravelerDendroState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> TravelerDendroInputs:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, TravelerDendroInputs) else TravelerDendroInputs()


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


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = TravelerDendroState()


def burst_duration_seconds(member, burst_level: int = 10) -> float:
    base = DEFINITION.named_parameter('burst_duration', burst_level)
    if cons_of(member) >= 2:
        return base + C2_EXTRA_DURATION
    return base


def add_lotuslight_stacks(state: TravelerDendroState, count: int) -> int:
    before = state.lotuslight_stacks
    state.lotuslight_stacks = min(A1_MAX_STACKS, before + count)
    return state.lotuslight_stacks - before


def transfig_lamp(state: TravelerDendroState, member, element: str) -> bool:
    """草灯莲发生莲光幻变（仅一次）；四命且突破 1 以上时额外获得 5 层莲光遍照。"""
    if not state.lamp_active or state.lamp_transfig is not None:
        return False
    if element not in TRANSFIG_ELEMENT_MAP:
        raise ValueError(f'Unsupported Traveler (Dendro) transfiguration element: {element!r}')
    state.lamp_transfig = element
    record_rule('burst', True, f'{BURST_NAME}：莲光幻变', element=element)
    if cons_of(member) >= 4 and member.character.ascension >= 1:
        gained = add_lotuslight_stacks(state, C4_EXTRA_STACKS)
        record_rule('c4', True, f'{C4_NAME}：莲光幻变获得莲光遍照层数', gained=gained, stacks=state.lotuslight_stacks)
    return True


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """只读收集：突破一场上精通、六命场上草伤与幻变元素伤。"""
    state = state_of(request)
    own, member = owner(request)
    if member is None or state is None:
        return []
    result: list[Buff] = []
    target_id = request.party[index].character.id

    if (
        member.character.ascension >= 1
        and state.a1_target_id == target_id
        and state.lotuslight_stacks > 0
    ):
        result.append(_buff(
            'a1',
            name=A1_NAME,
            elemental_mastery=A1_EM_PER_STACK * state.lotuslight_stacks,
        ))

    if cons_of(member) >= 6 and state.c6_target_id == target_id:
        bonuses = {Element.DENDRO: C6_DMG_BONUS}
        if state.lamp_transfig is not None:
            bonuses[TRANSFIG_ELEMENT_MAP[state.lamp_transfig]] = C6_DMG_BONUS
        result.append(_buff('c6', name=C6_NAME, elemental_damage_bonus=bonuses))

    return result


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """突破四「繁庑的丛草」：按命中时实时精通提升草缘剑（0.15%/EM）与偃草若化（0.10%/EM）伤害。"""
    own_idx, member = owner(request)
    if own_idx is None or member is None or request.caster_index != own_idx:
        return
    if member.character.ascension < 4:
        return
    skill = resolution.skill
    if skill.reaction_damage is not None or skill.damage_type not in ('skill', 'burst'):
        return
    # gcsim a4Init 为 AttackMod，即使草灯莲已锁面板也读取命中时的实时精通。
    live = request.model_copy(update={'stat_snapshot': None}) if request.stat_snapshot is not None else request
    mastery = resolve_member_stats(live, own_idx)['elemental_mastery']
    if mastery <= 0:
        record_rule('a4', False, f'{A4_NAME}：当前元素精通不高于 0')
        return
    rate = A4_SKILL_DMG_PER_EM if skill.damage_type == 'skill' else A4_BURST_DMG_PER_EM
    bonus = mastery * rate
    resolution.buffs.append(_buff('a4', name=A4_NAME, damage_bonus=bonus))
    record_rule('a4', True, f'{A4_NAME}：元素精通提高战技/爆发伤害',
                damage_type=skill.damage_type, mastery=mastery, bonus=bonus)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = state_of(request)
    if state is None:
        state = TravelerDendroState()
        request.character_states[ID] = state
    cons = cons_of(member)
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        effects.damages = basic_attack_damages(DEFINITION, request)
        return effects

    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(skill_damage(level=level, level_mode='final'))
        record_rule('skill', True, f'施放{SKILL_NAME}')
        if not state.battle_managed:
            inputs = inputs_of(request)
            if cons >= 1 and inputs.skill_hit:
                effects.energy_events.append(EnergyEvent(
                    kind='direct_energy',
                    source_id=ID,
                    target_id=ID,
                    amount=C1_ENERGY_RESTORE,
                    reason=C1_NAME,
                ))
                record_rule('c1', True, f'{C1_NAME}：草缘剑命中恢复元素能量', amount=C1_ENERGY_RESTORE)
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        duration = burst_duration_seconds(member, level)
        record_rule('burst', True, f'施放{BURST_NAME}：生成草灯莲', duration=duration)
        if not state.battle_managed:
            inputs = inputs_of(request)
            state.lamp_active = True
            state.lamp_transfig = None
            state.lotuslight_stacks = 0
            if member.character.ascension >= 1:
                add_lotuslight_stacks(state, inputs.lotuslight_stacks)
                active_id = request.party[request.active_index].character.id
                state.a1_target_id = active_id if inputs.on_field_in_lamp else None
            else:
                state.a1_target_id = None
            if cons >= 6 and inputs.on_field_in_lamp:
                state.c6_target_id = request.party[request.active_index].character.id
            else:
                state.c6_target_id = None
            if inputs.transfig_element is not None:
                transfig_lamp(state, member, inputs.transfig_element)
        return effects

    if key == 'lamp_tick':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(lamp_tick(level=level, level_mode='final'))
        return effects

    if key == 'lamp_explode':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(lamp_explode(level=level, level_mode='final'))
        return effects

    raise ValueError(f'Unknown Traveler (Dendro) action: {key}')
