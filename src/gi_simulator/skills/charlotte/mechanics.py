"""夏洛蒂：动作效果与机制规则。"""
from functools import lru_cache
from gi_simulator.catalog.travelers import record_key
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.extensions.registry import character_registration
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    burst_damage,
    c6_coordinated,
    charged_attack,
    focused_impression,
    high_plunge,
    kamera_damage,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    plunge_collision,
    skill_hold,
    skill_press,
    snappy_silhouette,
    spiritbreath_thorn,
)
from .definition import (
    A4_BONUS_PER_MEMBER,
    A4_MAX_MEMBERS,
    A4_NAME,
    C1_HEAL_PERCENT,
    C1_NAME,
    C2_ATK_PERCENT,
    C2_DURATION,
    C2_MAX_STACKS,
    C2_NAME,
    C4_DAMAGE_BONUS,
    C4_ENERGY,
    C4_MAX_ENERGY_TRIGGERS,
    C4_NAME,
    C6_HEAL_PERCENT,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    FONTAINE_ASSOC,
    SKILL_MAX_HOLD_FRAMES,
    TALENT_NAMES,
)
from .models import CharlotteInputs, CharlotteState

ID = CHARACTER_ID
BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
    'spiritbreath_thorn': (spiritbreath_thorn,),
}


def state_of(request: ActionRequest) -> CharlotteState:
    raw = request.character_states.get(ID)
    if raw is None:
        state = CharlotteState()
        request.character_states[ID] = state
        return state
    if not isinstance(raw, CharlotteState):
        state = CharlotteState.model_validate(raw)
        request.character_states[ID] = state
        return state
    return raw


def initialize_state(request: ActionRequest) -> None:
    _, member = find_charlotte(request)
    if member is not None:
        state_of(request)


def inputs_of(request: ActionRequest) -> CharlotteInputs:
    raw = request.character_inputs.get(ID)
    if raw is None:
        return CharlotteInputs()
    return raw if isinstance(raw, CharlotteInputs) else CharlotteInputs.model_validate(raw)


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def find_charlotte(request: ActionRequest):
    for index, member in enumerate(request.party):
        if member.character.id == ID:
            return index, member
    return None, None


def record_rule(rule_id: str, triggered: bool, message: str, **details) -> None:
    from gi_simulator.engine.action_log import emit_trace
    emit_trace(
        'character_mechanism',
        'character:charlotte',
        message,
        mechanism_id=f'character:charlotte.{rule_id}',
        status='triggered' if triggered else 'skipped',
        owner_id=ID,
        **details,
    )


def clamp_hold(params: dict | None, *, default: int = 0) -> int:
    raw = (params or {}).get('hold', default)
    if raw <= 0:
        return 0
    return min(raw, SKILL_MAX_HOLD_FRAMES)


def is_hold_skill(request: ActionRequest) -> bool:
    if request.action.key == 'skill_hold':
        return True
    if request.action.key == 'skill':
        return clamp_hold(request.action.params) > 0
    return False


def skill_targets_of(request: ActionRequest) -> int:
    param_targets = request.action.params.get('targets', 1)
    if not isinstance(param_targets, int) or isinstance(param_targets, bool) or param_targets < 1:
        raise ValueError(f'charlotte targets param must be an integer >= 1, got {param_targets!r}')
    return max(inputs_of(request).skill_targets, param_targets)


@lru_cache(maxsize=None)
def _is_fontaine_character(key: str) -> bool:
    try:
        assoc = read_json(f'ChineseSimplified/characters/{record_key(key)}.json', keys=('associationType',))
    except FileNotFoundError:
        return False
    return assoc == FONTAINE_ASSOC


def a4_counts(request: ActionRequest) -> tuple[int, int]:
    fontaine = 0
    non_fontaine = 0
    for member in request.party:
        if member.character.id == ID:
            continue
        key = character_registration(member.character.id).key
        if _is_fontaine_character(key):
            fontaine += 1
        else:
            non_fontaine += 1
    return min(fontaine, A4_MAX_MEMBERS), min(non_fontaine, A4_MAX_MEMBERS)


def _register_buff(buff: Buff, mechanism_id: str) -> Buff:
    return register_buff_source(buff, 'character:charlotte', f'character:charlotte.{mechanism_id}', owner_id=ID)


def a4_buffs(request: ActionRequest, index: int) -> list[Buff]:
    member = request.party[index]
    if member.character.id != ID or member.character.ascension < 4:
        return []
    fontaine, non_fontaine = a4_counts(request)
    buffs: list[Buff] = []
    if fontaine > 0:
        buffs.append(_register_buff(
            Buff(name=f'{A4_NAME} · 治疗加成', healing_bonus=A4_BONUS_PER_MEMBER * fontaine),
            'a4',
        ))
    if non_fontaine > 0:
        buffs.append(_register_buff(
            Buff(name=f'{A4_NAME} · 冰伤加成', elemental_damage_bonus={'cryo': A4_BONUS_PER_MEMBER * non_fontaine}),
            'a4',
        ))
    return buffs


def burst_initial_healing(level: int) -> HealingEffect:
    return HealingEffect(
        target='party',
        healing=Healing(
            name=f"{TALENT_NAMES['combat3']} · 施放治疗",
            scaling_stat=ScalingStat.ATTACK,
            multiplier=DEFINITION.named_parameter('burst_heal_percent', level) * 100,
            flat=DEFINITION.named_parameter('burst_heal_flat', level),
        ),
    )


def kamera_healing(level: int) -> HealingEffect:
    return HealingEffect(
        target='active',
        healing=Healing(
            name=f"{TALENT_NAMES['combat3']} · 相机持续治疗",
            scaling_stat=ScalingStat.ATTACK,
            multiplier=DEFINITION.named_parameter('kamera_heal_percent', level) * 100,
            flat=DEFINITION.named_parameter('kamera_heal_flat', level),
        ),
    )


def c6_healing() -> HealingEffect:
    return HealingEffect(
        target='active',
        healing=Healing(
            name=f'{C6_NAME} · 协同治疗',
            scaling_stat=ScalingStat.ATTACK,
            multiplier=C6_HEAL_PERCENT,
        ),
    )


def c1_healing(target_index: int) -> HealingEffect:
    return HealingEffect(
        target='member',
        target_index=target_index,
        healing=Healing(
            name=f'{C1_NAME} · 核实',
            scaling_stat=ScalingStat.ATTACK,
            multiplier=C1_HEAL_PERCENT,
        ),
    )


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])

    if key in ('skill', 'skill_hold'):
        level = DEFINITION.action_level(request, 'combat2')
        hold = is_hold_skill(request)
        skill_targets_of(request)
        damage = skill_hold(level=level, level_mode='final') if hold else skill_press(level=level, level_mode='final')
        return ActionEffects(damages=[damage])

    if key == 'snappy_mark':
        level = DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[snappy_silhouette(level=level, level_mode='final')])

    if key == 'focused_mark':
        level = DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[focused_impression(level=level, level_mode='final')])

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(
            damages=[burst_damage(level=level, level_mode='final')],
            healings=[burst_initial_healing(level)],
        )

    if key == 'kamera_tick':
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(
            damages=[kamera_damage(level=level, level_mode='final')],
            healings=[kamera_healing(level)],
        )

    if key == 'c6_coordinated':
        return ActionEffects(
            damages=[c6_coordinated(level=1, level_mode='final')],
            healings=[c6_healing()],
        )

    raise ValueError(f'Unsupported charlotte action: {key}')


def apply_mark_after_hit(request: ActionRequest, context, effects: ActionEffects) -> None:
    """战技命中时才施加印记（替换旧印记）；施放到命中之间的爆发跳伤仍按旧印记判断四命。"""
    if not context.hit or request.party[request.caster_index].character.id != ID:
        return
    if request.action.key not in ('skill', 'skill_hold'):
        return
    hold = is_hold_skill(request)
    state_of(request).mark = 'focused' if hold else 'snappy'
    duration = DEFINITION.named_parameter('focused_duration' if hold else 'snappy_duration', 1)
    effects.state_events.append(StateEvent(source_id=ID, key='charlotte.mark', operation='refresh', duration=duration))


def apply_c2_after_hit(request: ActionRequest, context, effects: ActionEffects) -> None:
    if not context.hit:
        return
    index, member = find_charlotte(request)
    if member is None or cons_of(member) < 2:
        return
    if request.party[request.caster_index].character.id != ID:
        return
    if request.action.key not in ('skill', 'skill_hold'):
        return
    targets = min(skill_targets_of(request), C2_MAX_STACKS)
    atk_bonus = C2_ATK_PERCENT * targets
    effects.applied_effects.append(AppliedEffect(
        source_id=ID,
        effect_id='charlotte.c2',
        target='member',
        target_index=index,
        buff=_register_buff(Buff(name=C2_NAME, attack_percent=atk_bonus), 'c2'),
        duration=C2_DURATION,
        origin=BuffOrigin(source='character:charlotte', mechanism_id='character:charlotte.c2', owner_id=ID),
    ))
    effects.state_events.append(StateEvent(source_id=ID, key='charlotte.c2', operation='refresh', duration=C2_DURATION))
    record_rule('c2', True, f'{C2_NAME}：战技命中 {targets} 名敌人，攻击力 +{atk_bonus:.0f}%', targets=targets)


def apply_c4_before_hit(request: ActionRequest, resolution) -> None:
    _, member = find_charlotte(request)
    if member is None or cons_of(member) < 4:
        return
    if request.party[request.caster_index].character.id != ID:
        return
    if request.action.key not in ('burst', 'kamera_tick'):
        return
    state = state_of(request)
    if state.mark is None:
        return
    # 本地描述只限制能量恢复次数（20 秒内至多 5 次），伤害提升 +10% 不受次数限制（gcsim 超过 5 次后连伤害加成也不再给予）。
    resolution.buffs.append(_register_buff(
        Buff(name=C4_NAME, damage_bonus=C4_DAMAGE_BONUS),
        'c4',
    ))
    record_rule('c4', True, f'{C4_NAME}：爆发命中带印记的敌人，伤害 +{C4_DAMAGE_BONUS:.0f}%', mark=state.mark)


def apply_c4_after_hit(request: ActionRequest, context, effects: ActionEffects) -> None:
    if not context.hit:
        return
    _, member = find_charlotte(request)
    if member is None or cons_of(member) < 4:
        return
    if request.party[request.caster_index].character.id != ID:
        return
    if request.action.key not in ('burst', 'kamera_tick'):
        return
    state = state_of(request)
    if state.mark is None:
        return
    if state.c4_energy_count >= C4_MAX_ENERGY_TRIGGERS:
        record_rule('c4', False, f'{C4_NAME}：20 秒内能量恢复已达上限 {C4_MAX_ENERGY_TRIGGERS} 次')
        return
    state.c4_energy_count += 1
    effects.energy_events.append(EnergyEvent(
        kind='direct_energy',
        source_id=ID,
        target_id=ID,
        amount=C4_ENERGY,
        reason='c4',
    ))
    record_rule('c4', True, f'{C4_NAME}：恢复 {C4_ENERGY:.0f} 点能量', count=state.c4_energy_count)
