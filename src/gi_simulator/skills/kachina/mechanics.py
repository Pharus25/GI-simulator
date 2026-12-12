"""卡齐娜：夜魂加持、冲天转转（独立/搭乘）、超级钻钻领域、突破与命座；不推进时钟、不抽随机数。"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import (
    CombatStatus, EnergyEvent, NightsoulBurstEvent, NightsoulConsumeEvent,
    ReactionEvent, ShieldEndEvent, ShieldEvent, StateEvent,
)
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    burst, c6_blast, charged_attack, high_plunge, low_plunge, normal_attack_1,
    normal_attack_2_hit_1, normal_attack_2_hit_2, normal_attack_3, normal_attack_4,
    plunge_collision, twirly_independent, twirly_ride,
)
from .definition import (
    A1_DURATION, A1_GEO_BONUS, A1_NAME, A4_DEF_RATIO, A4_NAME,
    C1_ENERGY, C1_ENERGY_COOLDOWN, C1_NAME, C2_NAME, C2_NIGHTSOUL,
    C4_DEFENSE_SINGLE, C4_NAME, C6_COOLDOWN, C6_NAME, CHARACTER_ID,
    DEFINITION, NIGHTSOUL_COST_PER_SLAM, SKILL_NAME, TWIRLY_NAME,
)
from .models import KachinaState
from gi_simulator.skills.nightsoul import consumed, generated

ID = CHARACTER_ID
SOURCE = 'character:kachina'
TWIRLY_PERIOD = 'kachina.twirly'
TWIRLY_MAX_DURATION = 300.0
EXPIRY_KEYS = ('a1', 'field', 'c1_energy', 'c6')

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2_hit_1, normal_attack_2_hit_2),
    'normal_attack_3': (normal_attack_3,),
    'normal_attack_4': (normal_attack_4,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, duration=None, operation='refresh'):
    effects.state_events.append(StateEvent(source_id=ID, key=f'kachina.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, KachinaState())


def statuses(request):
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return []
    return [CombatStatus(source_id=ID, target_id=ID, key='nightsoul_blessing')]


def nightsoul_max(state):
    return DEFINITION.named_parameter('nightsoul_max', state.skill_level)


def exit_blessing(state, effects=None):
    """夜魂耗尽或手动结束时退出夜魂加持并收回冲天转转。"""
    if state.blessing or state.twirly_active:
        state.blessing = False
        state.twirly_active = False
        state.mounted = False
        state.nightsoul = 0.0
        record_rule('skill', True, '夜魂加持结束，冲天转转消失')
        if effects is not None:
            state_event(effects, 'blessing', operation='clear')
        return True
    return False


def consume_nightsoul(state, effects, amount):
    """消耗夜魂值，发出 NightsoulConsumeEvent；耗尽时结束加持并收回冲天转转。"""
    if not state.blessing or amount <= 0:
        return 0.0
    before = state.nightsoul
    state.nightsoul = max(0.0, before - amount)
    used = before - state.nightsoul
    consumed(effects, ID, used)
    if state.nightsoul < 0.001:
        exit_blessing(state, effects)
    return used


def independent_period(skill_level):
    return PeriodicEffect(
        effect_id=TWIRLY_PERIOD, source_id=ID, name=TWIRLY_NAME, target='enemy',
        duration=TWIRLY_MAX_DURATION,
        action=DEFINITION.action('twirly_tick', skill_level, 'final'),
    )


def expire_in_place(world, name):
    state = world.character_states.get(ID)
    if state is None:
        return
    if name == 'a1':
        state.a1_active = False
    elif name == 'field':
        state.field_active = False
    elif name == 'c1_energy':
        state.c1_energy_ready = True
    elif name == 'c6':
        state.c6_ready = True


# ---- 增益与命中修正 ---------------------------------------------------------------------------

def collect_buffs(request, index):
    own_idx, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return []
    buffs = []
    if index == own_idx and member.character.ascension >= 1 and state.a1_active:
        buffs.append(_buff('a1', name=A1_NAME, elemental_damage_bonus={Element.GEO: A1_GEO_BONUS}))
    if cons_of(member) >= 4 and state.field_active and index == request.active_index:
        buffs.append(_buff('c4', name=C4_NAME, defense_percent=C4_DEFENSE_SINGLE))
    return buffs


def apply_hit_modifiers(request, resolution, context, effects):
    """突破四：冲天转转（搭乘/独立）造成的伤害提升卡齐娜防御力的 20%。"""
    own_idx, member = owner(request)
    if member is None or member.character.ascension < 4:
        return
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key not in ('twirly_ride', 'twirly_independent'):
        return
    defense = resolve_member_stats(request, own_idx)['defense']
    addition = defense * (A4_DEF_RATIO / 100)
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(
        name=A4_NAME,
        origin=origin('a4'),
        recipient_id=ID,
        values={'additive_base_damage': addition},
        category='modifier',
    ))
    record_rule('a4', True, f'{A4_NAME}：冲天转转附加基础伤害', bonus=addition)


# ---- 事件监听 ---------------------------------------------------------------------------------

def on_nightsoul_burst(request, event, effects):
    """突破一：队伍触发夜魂迸发后，卡齐娜岩元素伤害加成 +20%，持续 12 秒。"""
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or member.character.ascension < 1:
        return
    state.a1_active = True
    state_event(effects, 'a1', duration=A1_DURATION)
    record_rule('a1', True, '夜魂迸发：岩元素伤害加成提升 20%', duration=A1_DURATION)


def on_crystallize_event(request, event, effects):
    """一命：队伍角色获取结晶晶片或触发月结晶反应时，为卡齐娜恢复 3 点元素能量（5 秒一次）。"""
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or cons_of(member) < 1:
        return
    if not state.c1_energy_ready:
        record_rule('c1', False, '一命回能冷却中')
        return
    state.c1_energy_ready = False
    state_event(effects, 'c1_energy', duration=C1_ENERGY_COOLDOWN)
    effects.energy_events.append(EnergyEvent(
        kind='direct_energy', source_id=ID, target_id=ID, amount=C1_ENERGY, reason='kachina.c1',
    ))
    record_rule('c1', True, '获取结晶晶片/触发月结晶：恢复 3 点元素能量', energy=C1_ENERGY)


def trigger_c6(state, effects):
    """六命：触发 200% 防御力岩元素范围伤害，进入 5 秒冷却。"""
    state.c6_ready = False
    state_event(effects, 'c6', duration=C6_COOLDOWN)
    effects.followups.append(FollowupAction(
        source_id=ID,
        skill=c6_blast(),
        reason=C6_NAME,
        phase='after_cast',
    ))
    record_rule('c6', True, '当前场上角色护盾被替换或摧毁：触发 200% 防御力岩伤')


def on_shield_end(request, event, effects):
    """显式事件接口：护盾被替换或摧毁时触发六命（按帧战斗中由 battle.py 补充处理替换与全队结晶盾）。"""
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None or cons_of(member) < 6 or not state.c6_ready:
        return
    active_id = request.party[request.active_index].character.id
    if event.target_id is not None and event.target_id != active_id:
        return
    trigger_c6(state, effects)


def on_event(request, event, effects):
    if isinstance(event, NightsoulBurstEvent):
        on_nightsoul_burst(request, event, effects)
    elif isinstance(event, ShieldEvent) and event.shield_type == 'crystallize':
        on_crystallize_event(request, event, effects)
    elif isinstance(event, ReactionEvent) and event.reaction == Reaction.LUNAR_CRYSTALLIZE:
        on_crystallize_event(request, event, effects)
    elif isinstance(event, ShieldEndEvent) and event.reason in ('broken', 'replaced'):
        on_shield_end(request, event, effects)


# ---- 动作效果 ---------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        if state.blessing and state.mounted and key.startswith('normal_attack_'):
            raise ValueError('Kachina uses ride_slam while mounted on Turbo Twirly')
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]]
        return effects

    if key in ('skill', 'skill_hold'):
        if state.twirly_active:
            raise ValueError('Turbo Twirly is already active; use skill_ride or skill_dismount')
        skill_level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = skill_level
        state.blessing = True
        state.twirly_active = True
        state.mounted = (key == 'skill_hold')
        state.nightsoul = nightsoul_max(state)
        state_event(effects, 'blessing', operation='activate')
        if not state.mounted:
            effects.periodic_effects.append(independent_period(skill_level))
        record_rule('skill', True, f'施放{SKILL_NAME}', mounted=state.mounted, nightsoul=state.nightsoul)
        return effects

    if key == 'skill_ride':
        if not state.twirly_active:
            raise ValueError('skill_ride requires an active Turbo Twirly')
        state.mounted = True
        record_rule('skill', True, '搭乘冲天转转')
        return effects

    if key == 'skill_dismount':
        if not state.twirly_active:
            raise ValueError('skill_dismount requires an active Turbo Twirly')
        state.mounted = False
        effects.periodic_effects.append(independent_period(state.skill_level))
        record_rule('skill', True, '脱离冲天转转，转为独立存在')
        return effects

    if key == 'ride_slam':
        if not state.twirly_active or not state.mounted:
            raise ValueError('ride_slam requires mounting Turbo Twirly')
        skill_level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [twirly_ride(level=skill_level, level_mode='final')]
        consume_nightsoul(state, effects, NIGHTSOUL_COST_PER_SLAM)
        return effects

    if key == 'twirly_tick':
        if not state.twirly_active or state.mounted:
            raise ValueError('twirly_tick requires independent Turbo Twirly')
        effects.damages = [twirly_independent(level=state.skill_level, level_mode='final')]
        consume_nightsoul(state, effects, NIGHTSOUL_COST_PER_SLAM)
        return effects

    if key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [burst(level=burst_level, level_mode='final')]
        duration = DEFINITION.named_parameter('burst_duration', burst_level)
        state.field_active = True
        state_event(effects, 'field', duration=duration)
        if cons_of(member) >= 2:
            skill_level = DEFINITION.action_level(request, 'combat2')
            state.skill_level = skill_level
            max_ns = DEFINITION.named_parameter('nightsoul_max', skill_level)
            if state.twirly_active:
                before = state.nightsoul
                state.nightsoul = min(max_ns, before + C2_NIGHTSOUL)
                generated(effects, ID, state.nightsoul - before)
                record_rule('c2', True, f'{C2_NAME}：恢复 20 点夜魂值', nightsoul=state.nightsoul)
            else:
                state.blessing = True
                state.twirly_active = True
                state.mounted = False
                state.nightsoul = min(max_ns, C2_NIGHTSOUL)
                state_event(effects, 'blessing', operation='activate')
                effects.periodic_effects.append(independent_period(skill_level))
                record_rule('c2', True, f'{C2_NAME}：进入夜魂加持并召唤冲天转转', nightsoul=state.nightsoul)
        return effects

    if key == 'c6_blast':
        effects.damages = [c6_blast()]
        return effects

    raise ValueError(f'Unsupported kachina action: {key}')
