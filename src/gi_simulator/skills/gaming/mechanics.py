"""嘉明：瑞兽登高楼（踏云献瑞）、璨焰金猊舞（舞兽态势与文仔）、突破与命座规则。

规则来源：genshin-db ChineseSimplified/talents/gaming.json、constellations/gaming.json；
帧数、快照时机、附着量、ICD 与产球参考 gcsim internal/characters/gaming/。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    HealingEffect,
    PeriodicEffect,
    SkillAction,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.health import HealthChange
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    charmed_cloudstrider,
    charged_attack,
    charged_attack_finish,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    parse_man_chai_delay,
    plunge_collision,
    suanni_smash,
)
from .definition import (
    A1_DURATION_SECONDS,
    A1_HEAL_PERCENT,
    A1_INTERVAL_SECONDS,
    A4_HP_THRESHOLD,
    A4_INCOMING_HEAL_BONUS,
    A4_PLUNGE_DMG_BONUS,
    BURST_DURATION_SECONDS,
    C1_HEAL_PERCENT,
    C2_ATK_PERCENT,
    C2_DURATION_SECONDS,
    C4_ENERGY,
    C4_ICD_SECONDS,
    C6_CRIT_DMG,
    C6_CRIT_RATE,
    CHARACTER_ID,
    CONSTELLATION_NAMES,
    DEFAULT_MAN_CHAI_BURST_DELAY,
    DEFAULT_MAN_CHAI_PLUNGE_DELAY,
    DEFINITION,
    HP_DRAIN_MIN_RATIO,
    MAN_CHAI_HP_THRESHOLD,
    TALENT_NAMES,
)
from .models import GamingState

ID = CHARACTER_ID
SOURCE = 'character:gaming'
EXPIRY_KEYS = frozenset({'burst', 'man_chai', 'a1', 'c2', 'c4_icd'})

BASIC_ATTACKS = {
    'normal_attack_1': normal_attack_1,
    'normal_attack_2': normal_attack_2,
    'normal_attack_3': normal_attack_3,
    'normal_attack_4': normal_attack_4,
    'charged_attack': charged_attack,
    'charged_attack_finish': charged_attack_finish,
    'plunge_collision': plunge_collision,
    'low_plunge': low_plunge,
    'high_plunge': high_plunge,
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> GamingState | None:
    s = request.character_states.get(ID)
    return s if isinstance(s, GamingState) else None


def initialize_state(request: ActionRequest) -> None:
    if ID in request.character_states and not isinstance(request.character_states[ID], GamingState):
        raise TypeError('gaming state must be GamingState')
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, GamingState())


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}', applied=applied, **details)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, *, name: str, **fields) -> Buff:
    return register_buff_source(Buff(name=name, **fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects: ActionEffects, key: str, duration: float | None = None, *, operation: str = 'refresh') -> None:
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'gaming.{key}', operation=operation, duration=duration)
    )


def hp_ratio_of(request: ActionRequest) -> float:
    health = request.health_states.get(ID)
    if health is None or health.maximum <= 0:
        return 1.0
    return health.current / health.maximum


def _self_healing(multiplier_percent: float, reason: str) -> HealingEffect:
    return HealingEffect(
        target='caster',
        healing=Healing(
            name=reason,
            multiplier=multiplier_percent,
            scaling_stat=ScalingStat.HP,
        ),
    )


def apply_plunge_drain(request: ActionRequest, state: GamingState, effects: ActionEffects) -> list:
    """踏云献瑞落地后消耗 15% 最大生命值，至多降至 10%。"""
    health = request.health_states.get(ID)
    if health is None or health.maximum <= 0:
        return []
    ratio = health.current / health.maximum
    if ratio <= HP_DRAIN_MIN_RATIO:
        return []
    drain_ratio = DEFINITION.named_parameter('skill_hp_cost', state.skill_level)
    drain = drain_ratio * health.maximum
    floor_hp = HP_DRAIN_MIN_RATIO * health.maximum
    if health.current - drain <= floor_hp:
        drain = health.current - floor_hp
    if drain <= 0:
        return []
    events = settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=-drain, reason='drain')], effects)
    record_rule('skill', True, '踏云献瑞落地消耗生命值', amount=drain)
    return events


def enter_burst_stance(request: ActionRequest, state: GamingState, effects: ActionEffects) -> None:
    """进入舞兽态势（持续 12 秒）并恢复 30% 最大生命值。"""
    _, member = owner(request)
    burst_level = DEFINITION.action_level(request, 'combat3')
    heal_pct = DEFINITION.named_parameter('burst_heal_percent', burst_level) * 100.0
    duration = DEFINITION.named_parameter('burst_duration', burst_level)
    state.burst_active = True
    effects.healings.append(_self_healing(heal_pct, TALENT_NAMES['combat3']))
    state_event(effects, 'burst', duration)
    record_rule('burst', True, f'进入{TALENT_NAMES["combat3"]}·舞兽态势并恢复生命值', heal_percent=heal_pct)


def spawn_man_chai(state: GamingState, effects: ActionEffects, delay_frames: int) -> bool:
    """场上至多存在一位猊兽·文仔；若未存在则唤出。"""
    if state.man_chai_active:
        record_rule('man_chai', False, '场上已存在猊兽·文仔，本次不再唤出')
        return False
    state.man_chai_active = True
    state_event(effects, 'man_chai', delay_frames / 60.0, operation='activate')
    record_rule('man_chai', True, '唤出猊兽·文仔', delay_frames=delay_frames)
    return True


def link_man_chai(request: ActionRequest, state: GamingState, effects: ActionEffects) -> bool:
    """文仔返回会合：嘉明在场时退场并触发一命治疗（冷却刷新由按帧适配器执行）。"""
    own_idx, member = owner(request)
    if member is None or not state.man_chai_active:
        return False
    state.man_chai_active = False
    state_event(effects, 'man_chai', operation='clear')
    if request.active_index != own_idx:
        record_rule('man_chai', False, '嘉明在后台，猊兽·文仔未能会合')
        return False
    if cons_of(member) >= 1:
        effects.healings.append(_self_healing(C1_HEAL_PERCENT, CONSTELLATION_NAMES['c1']))
        record_rule('c1', True, f'{CONSTELLATION_NAMES["c1"]}：会合恢复 {C1_HEAL_PERCENT:.0f}% 生命值')
    return True


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    member = request.party[index]
    if member.character.id != ID:
        return []
    result: list[Buff] = []
    state = state_of(request)
    if member.character.ascension >= 4 and hp_ratio_of(request) < A4_HP_THRESHOLD:
        result.append(_buff('a4_heal', name=TALENT_NAMES['passive2'], incoming_healing_bonus=A4_INCOMING_HEAL_BONUS))
    if cons_of(member) >= 2 and state is not None and state.c2_active:
        result.append(_buff('c2', name=CONSTELLATION_NAMES['c2'], attack_percent=C2_ATK_PERCENT))
    return result


def apply_hit_modifiers(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """突破四高血量增伤与六命双暴仅作用于下落攻击·踏云献瑞。"""
    source = getattr(resolution.skill, 'source', None)
    if source is None or source.character_id != ID or source.key != 'charmed_cloudstrider':
        return
    _, member = owner(request)
    if member is None:
        return
    if member.character.ascension >= 4 and hp_ratio_of(request) >= A4_HP_THRESHOLD:
        resolution.buffs.append(
            _buff('a4_dmg', name=TALENT_NAMES['passive2'], damage_bonus=A4_PLUNGE_DMG_BONUS, damage_types=('plunge',))
        )
        record_rule('a4_dmg', True, f'{TALENT_NAMES["passive2"]}：踏云献瑞伤害提高 {A4_PLUNGE_DMG_BONUS:.0f}%')
    if cons_of(member) >= 6:
        resolution.buffs.append(
            _buff(
                'c6',
                name=CONSTELLATION_NAMES['c6'],
                crit_rate=C6_CRIT_RATE,
                crit_damage=C6_CRIT_DMG,
                damage_types=('plunge',),
            )
        )
        record_rule('c6', True, f'{CONSTELLATION_NAMES["c6"]}：踏云献瑞暴击 +{C6_CRIT_RATE:.0f}%、暴伤 +{C6_CRIT_DMG:.0f}%')


def on_charmed_cloudstrider_hit(
    request: ActionRequest, resolution, context, effects: ActionEffects, health_events
) -> None:
    """踏云献瑞命中敌人后触发突破一持续治疗与四命回能。"""
    if not context.hit:
        return
    source = getattr(resolution.skill, 'source', None)
    if source is None or source.character_id != ID or source.key != 'charmed_cloudstrider':
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return

    if member.character.ascension >= 1 and not state.a1_active:
        state.a1_active = True
        effects.periodic_effects.append(
            PeriodicEffect(
                source_id=ID,
                effect_id='gaming.a1_heal',
                name=TALENT_NAMES['passive1'],
                target='caster',
                action=SkillAction(character_key='gaming', character_id=ID, key='a1_heal'),
                interval=A1_INTERVAL_SECONDS,
                duration=A1_DURATION_SECONDS,
            )
        )
        record_rule('a1', True, f'{TALENT_NAMES["passive1"]}：开启持续治疗')

    if cons_of(member) >= 4 and not state.c4_icd_active:
        state.c4_icd_active = True
        effects.energy_events.append(
            EnergyEvent(
                kind='direct_energy',
                source_id=ID,
                target_id=ID,
                amount=C4_ENERGY,
                reason=CONSTELLATION_NAMES['c4'],
            )
        )
        state_event(effects, 'c4_icd', C4_ICD_SECONDS, operation='activate')
        record_rule('c4', True, f'{CONSTELLATION_NAMES["c4"]}：恢复 {C4_ENERGY:.0f} 点元素能量')


def on_health_events(request: ActionRequest, events, effects: ActionEffects) -> None:
    """二命：嘉明受到治疗且回复量溢出时，攻击力提升 20%，持续 5 秒。"""
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or cons_of(member) < 2:
        return
    if any(e.target_id == ID and e.reason == 'healing' and e.overflow > 0 for e in events):
        state.c2_active = True
        state_event(effects, 'c2', C2_DURATION_SECONDS)
        record_rule('c2', True, f'{CONSTELLATION_NAMES["c2"]}：治疗溢出，攻击力提升 {C2_ATK_PERCENT:.0f}%')


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == 'burst':
        state.burst_active = False
    elif key == 'man_chai':
        state.man_chai_active = False
    elif key == 'a1':
        state.a1_active = False
    elif key == 'c2':
        state.c2_active = False
    elif key == 'c4_icd':
        state.c4_icd_active = False


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    state = state_of(request)
    effects = ActionEffects()

    if key in ('low_plunge', 'high_plunge') and state is not None and state.skill_airborne:
        key = 'charmed_cloudstrider'
    elif key == 'plunge_collision' and state is not None and state.skill_airborne:
        raise ValueError('gaming: Charmed Cloudstrider has no plunge collision')

    if key in BASIC_ATTACKS:
        if state is not None:
            state.skill_airborne = False
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages.append(BASIC_ATTACKS[key](level=level, level_mode='final'))
        return effects

    if key == 'skill':
        skill_level = DEFINITION.action_level(request, 'combat2')
        if state is not None:
            state.skill_airborne = True
            state.skill_level = skill_level
        record_rule('skill', True, '施放瑞兽登高楼，腾跃至空中')
        return effects

    if key == 'charmed_cloudstrider':
        skill_level = DEFINITION.action_level(request, 'combat2')
        params = getattr(request.action, 'params', None) or {}
        delay = parse_man_chai_delay(params, default=DEFAULT_MAN_CHAI_PLUNGE_DELAY)
        if state is not None:
            state.skill_airborne = False
            state.skill_level = skill_level
        effects.damages.append(charmed_cloudstrider(level=skill_level, level_mode='final'))
        if state is not None and not state.battle_managed:
            if state.burst_active and hp_ratio_of(request) > MAN_CHAI_HP_THRESHOLD:
                spawn_man_chai(state, effects, delay)
            apply_plunge_drain(request, state, effects)
        return effects

    if key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        params = getattr(request.action, 'params', None) or {}
        delay = parse_man_chai_delay(params, default=DEFAULT_MAN_CHAI_BURST_DELAY)
        effects.damages.append(suanni_smash(level=burst_level, level_mode='final'))
        if state is not None and not state.battle_managed:
            enter_burst_stance(request, state, effects)
            spawn_man_chai(state, effects, delay)
        return effects

    if key == 'a1_heal':
        effects.healings.append(_self_healing(A1_HEAL_PERCENT, TALENT_NAMES['passive1']))
        return effects

    raise ValueError(f'Unsupported gaming action: {key}')
