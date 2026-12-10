"""提纳里：藏蕴破障（花筥箭与藏蕴花矢）、识果种雷（通塞识）、造生缠藤箭、眼识殊明、诸叶辨通与命座规则；
不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/tighnari.json、constellations/tighnari.json；帧数、快照与附着按 gcsim。
识蕴领域的敌人嘲讽、瞄准弱点必暴（同其余弓角色）以及突破三小地图显示须弥特产不模拟；单目标下默认敌人位于识蕴领域内。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .actions import NORMAL_KEYS
from .definition import (
    A1_DURATION,
    A1_MASTERY,
    A1_NAME,
    A4_BONUS_MAX,
    A4_BONUS_PER_MASTERY,
    A4_NAME,
    AIM_PARAMS,
    BURST_NAME,
    BURST_PARAMS,
    BURST_SECONDARY_COUNT,
    BURST_SHAFT_COUNT,
    C1_CRIT_RATE,
    C1_NAME,
    C2_DENDRO_BONUS,
    C2_NAME,
    C2_TOTAL_DURATION,
    C4_DURATION,
    C4_MASTERY_BASE,
    C4_MASTERY_ENHANCED,
    C4_NAME,
    C4_REACTIONS,
    C6_NAME,
    CHARACTER_ID,
    CLUSTERBLOOM_COUNT,
    CLUSTERBLOOM_TERM,
    DEFAULT_BURST_TRAVEL,
    DEFAULT_SKILL_TRAVEL,
    DEFAULT_TRAVEL,
    DEFAULT_WREATH_TRAVEL,
    DEFINITION,
    FIELD_TERM,
    NORMAL_PARAMS,
    SKILL_NAME,
    SKILL_PARAMS,
    SUFFUSION_ARROWS,
    SUFFUSION_DURATION,
    SUFFUSION_TERM,
    WREATH_TERM,
)
from .models import TighnariState

ID = CHARACTER_ID
SOURCE = 'character:tighnari'
NORMALS = {f'normal_attack_{step}': (step, keys) for step, keys in NORMAL_KEYS.items()}
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
C4_REACTION_SET = frozenset(Reaction(name) for name in C4_REACTIONS)
EXPIRY_KEYS = ('vijnanasuffusion', 'a1', 'c2')


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> TighnariState | None:
    return request.character_states.get(ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, reason, status='triggered' if triggered else 'skipped',
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def state_event(effects: ActionEffects, key: str, operation: str, duration: float | None = None) -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f'tighnari.{key}', operation=operation, duration=duration))


def initialize_state(request: ActionRequest) -> None:
    idx, member = owner(request)
    if idx is None or member is None:
        return
    state = request.character_states.setdefault(ID, TighnariState())
    if state.a1 and member.character.ascension < 1:
        raise ValueError('Tighnari A1 bonus requires ascension 1')
    if state.c2 and cons_of(member) < 2:
        raise ValueError('Tighnari C2 bonus requires constellation 2')


def parse_travel(params, *, allowed=NORMAL_PARAMS, default=DEFAULT_TRAVEL, label='normal/aimed attack') -> int:
    unknown = set(params) - allowed
    if unknown:
        raise ValueError(f'Tighnari {label} does not accept parameters: {", ".join(sorted(unknown))}')
    travel = params.get('travel', default)
    if type(travel) is not int or travel < 0:
        raise ValueError(f'Tighnari travel param must be a non-negative integer, got {travel!r}')
    return travel


def parse_aim_params(params) -> tuple[int, int, int]:
    """瞄准蓄力参数：``(hold, travel, wreath)``，默认 ``(2, 10, 35)``。"""
    unknown = set(params) - AIM_PARAMS
    if unknown:
        raise ValueError(f'Tighnari charged_attack does not accept parameters: {", ".join(sorted(unknown))}')
    hold = params.get('hold', 2)
    travel = params.get('travel', DEFAULT_TRAVEL)
    wreath = params.get('wreath', DEFAULT_WREATH_TRAVEL)
    if type(hold) is not int or hold not in (0, 1, 2):
        raise ValueError(f'Tighnari hold param must be 0, 1 or 2, got {hold!r}')
    if type(travel) is not int or travel < 0:
        raise ValueError(f'Tighnari travel param must be a non-negative integer, got {travel!r}')
    if type(wreath) is not int or wreath < 0:
        raise ValueError(f'Tighnari wreath param must be a non-negative integer, got {wreath!r}')
    return hold, travel, wreath


def effective_aim_hold(hold: int, state: TighnariState | None) -> int:
    """处于通塞识状态时，瞄准蓄力强制发射花筥箭（hold=2，与 gcsim 一致）。"""
    if state is not None and state.vijnanasuffusion:
        return 2
    return hold


def _c4_party_effects(request: ActionRequest, mastery: float) -> list[AppliedEffect]:
    return [
        AppliedEffect(
            effect_id='tighnari.c4',
            source_id=ID,
            target='member',
            target_index=i,
            duration=C4_DURATION,
            origin=origin('c4'),
            buff=_buff('c4', name=C4_NAME, elemental_mastery=mastery),
        )
        for i in range(len(request.party))
    ]


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """突破一精通 +50、一命重击暴击率 +15%、二命识蕴领域草伤 +20%。只读查询。"""
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or index != own_idx:
        return []
    cons = cons_of(member)
    result: list[Buff] = []
    if state is not None and state.a1 and member.character.ascension >= 1:
        result.append(_buff('a1', name=A1_NAME, elemental_mastery=A1_MASTERY))
    if cons >= 1:
        result.append(_buff('c1', name=C1_NAME, crit_rate=C1_CRIT_RATE, damage_types=['charged']))
    if state is not None and state.c2 and cons >= 2:
        result.append(_buff('c2', name=C2_NAME, elemental_damage_bonus={Element.DENDRO: C2_DENDRO_BONUS}))
    return result


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """突破四「诸叶辨通」：每点实时元素精通使重击与造生缠藤箭伤害提升 0.06%，至多 60%（命中时读取）。"""
    own_idx, member = owner(request)
    if own_idx is None or member is None or request.caster_index != own_idx:
        return
    if member.character.ascension < 4:
        return
    skill = resolution.skill
    if skill.reaction_damage is not None or skill.damage_type not in ('charged', 'burst'):
        return
    # gcsim a4() 为 AttackMod，读取命中时实时精通（即使该段攻击已锁面板）。
    live = request.model_copy(update={'stat_snapshot': None}) if request.stat_snapshot is not None else request
    mastery = resolve_member_stats(live, own_idx)['elemental_mastery']
    if mastery <= 0:
        record_rule('a4', False, f'{A4_NAME}：当前元素精通不高于 0')
        return
    bonus = min(A4_BONUS_MAX, mastery * A4_BONUS_PER_MASTERY)
    resolution.buffs.append(_buff('a4', name=A4_NAME, damage_bonus=bonus))
    record_rule('a4', True, f'{A4_NAME}：元素精通提高重击与爆发伤害', mastery=mastery, bonus=bonus)


def after_damage_phase(request: ActionRequest, effects: ActionEffects) -> None:
    """显式接口：识果种雷施放并结算初始伤害后开启二命 20% 草伤窗口（避免自身初段吃到新开启的二命）。"""
    if request.party[request.caster_index].character.id != ID:
        return
    if getattr(request.action, 'key', '') != 'skill':
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or state.battle_managed or cons_of(member) < 2:
        return
    state.c2 = True
    state_event(effects, 'c2', 'refresh', C2_TOTAL_DURATION)
    record_rule('c2', True, f'{C2_NAME}：{FIELD_TERM}内存在敌人，草元素伤害加成提升',
                bonus=C2_DENDRO_BONUS, duration=C2_TOTAL_DURATION)


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    """四命：造生缠藤箭触发燃烧、绽放、月绽放、原激化或蔓激化时，全队精通提升至 120 并刷新 8 秒。"""
    if not isinstance(event, ReactionEvent) or event.source_id != ID:
        return
    if event.damage_type != 'burst' or event.reaction not in C4_REACTION_SET:
        return
    if event.reaction == Reaction.BURNING and event.ongoing:
        return
    _, member = owner(request)
    if member is None or cons_of(member) < 4:
        return
    effects.applied_effects.extend(_c4_party_effects(request, C4_MASTERY_ENHANCED))
    record_rule('c4', True, f'{C4_NAME}：{BURST_NAME}触发{event.reaction.value}，全队精通进一步提升',
                mastery=C4_MASTERY_ENHANCED, duration=C4_DURATION, reaction=event.reaction.value)


def build_effects(request: ActionRequest) -> ActionEffects:
    action = request.action
    key, params = action.key, action.params
    own_idx, member = owner(request)
    if own_idx is None or member is None:
        raise ValueError('Tighnari is not in the party')
    state = state_of(request)
    if state is None:
        state = TighnariState()
        request.character_states[ID] = state
    cons = cons_of(member)
    effects = ActionEffects()

    if key in NORMALS:
        parse_travel(params)
        _, hit_keys = NORMALS[key]
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in hit_keys]
        return effects

    if key == 'aimed_shot':
        parse_travel(params)
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage('aimed_shot', level, 'final')]
        return effects

    if key == 'charged_attack_1':
        parse_travel(params)
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage('charged_attack_1', level, 'final')]
        return effects

    if key == 'charged_attack':
        hold, _, _ = parse_aim_params(params)
        eff_hold = effective_aim_hold(hold, state)
        level = DEFINITION.action_level(request, 'combat1')
        if eff_hold == 0:
            effects.damages = [DEFINITION.damage('aimed_shot', level, 'final')]
            return effects
        if eff_hold == 1:
            effects.damages = [DEFINITION.damage('charged_attack_1', level, 'final')]
            return effects

        # 花筥箭（二段蓄力）
        consumed_suffusion = False
        if state.vijnanasuffusion:
            state.wreath_arrows -= 1
            consumed_suffusion = True
            if state.wreath_arrows == 0:
                state_event(effects, 'vijnanasuffusion', 'clear')
        if not state.battle_managed and member.character.ascension >= 1:
            state.a1 = True
            state_event(effects, 'a1', 'refresh', A1_DURATION)
            record_rule('a1', True, f'{A1_NAME}：发射{WREATH_TERM}，元素精通提升',
                        mastery=A1_MASTERY, duration=A1_DURATION)
        damages = [
            DEFINITION.damage('wreath_arrow', level, 'final'),
            *(DEFINITION.damage('clusterbloom_arrow', level, 'final') for _ in range(CLUSTERBLOOM_COUNT)),
        ]
        if cons >= 6:
            damages.append(DEFINITION.damage('c6_clusterbloom_arrow', 10, 'final'))
            record_rule('c6', True, f'{C6_NAME}：额外产生 1 枚{CLUSTERBLOOM_TERM}', multiplier=150.0)
        effects.damages = damages
        record_rule('wreath_arrow', True, f'发射{WREATH_TERM}',
                    consumed_suffusion=consumed_suffusion, remaining_arrows=state.wreath_arrows,
                    clusterbloom_count=CLUSTERBLOOM_COUNT + (1 if cons >= 6 else 0))
        return effects

    if key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final')]
        return effects

    if key == 'skill':
        parse_travel(params, allowed=SKILL_PARAMS, default=DEFAULT_SKILL_TRAVEL, label='skill')
        skill_level = DEFINITION.action_level(request, 'combat2')
        state.wreath_arrows = SUFFUSION_ARROWS
        state_event(effects, 'vijnanasuffusion', 'refresh', SUFFUSION_DURATION)
        effects.damages = [DEFINITION.damage('skill', skill_level, 'final')]
        record_rule('skill', True, f'施放{SKILL_NAME}，获得{SUFFUSION_TERM}',
                    skill_level=skill_level, arrows=SUFFUSION_ARROWS, duration=SUFFUSION_DURATION)
        return effects

    if key == 'burst':
        parse_travel(params, allowed=BURST_PARAMS, default=DEFAULT_BURST_TRAVEL, label='burst')
        burst_level = DEFINITION.action_level(request, 'combat3')
        if cons >= 4:
            c4 = _c4_party_effects(request, C4_MASTERY_BASE)
            effects.immediate_effects.extend(c4)
            effects.applied_effects.extend(c4)
            record_rule('c4', True, f'{C4_NAME}：施放{BURST_NAME}，全队元素精通提升',
                        mastery=C4_MASTERY_BASE, duration=C4_DURATION)
        effects.damages = [
            *(DEFINITION.damage('tanglevine_shaft', burst_level, 'final') for _ in range(BURST_SHAFT_COUNT)),
            *(DEFINITION.damage('secondary_tanglevine_shaft', burst_level, 'final') for _ in range(BURST_SECONDARY_COUNT)),
        ]
        record_rule('burst', True, f'施放{BURST_NAME}', burst_level=burst_level, hits=len(effects.damages))
        return effects

    raise ValueError(f'Unknown Tighnari action {key!r}')


def expire_in_place(request: ActionRequest, window: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if window == 'vijnanasuffusion':
        state.wreath_arrows = 0
        record_rule('expire', True, f'{SUFFUSION_TERM}结束')
    elif window == 'a1':
        state.a1 = False
        record_rule('expire', True, f'{A1_NAME}结束')
    elif window == 'c2':
        state.c2 = False
        record_rule('expire', True, f'{C2_NAME}结束')
    else:
        raise ValueError(f'Unknown Tighnari expiry window {window!r}')


def expire(request: ActionRequest, window: str) -> ActionRequest:
    if window not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Tighnari expiry window {window!r}')
    updated = request.model_copy(deep=True)
    expire_in_place(updated, window)
    return updated
