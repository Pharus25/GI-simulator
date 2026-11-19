"""Vodyanitsa state transitions. Only engine-owned copies are mutated here."""
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.engine.action_log import explained
from .definition import parameter as semantic_parameter
from .buffs import (
    healing_layer_hp_bonus,
    duet_critical_bonus,
    eternal_song_bonus,
    song_burst_bonus,
    elemental_shred,
    spotlight_attack_bonus,
)
from .models import VodyanitsaReport
from enka.enums.gi import Element
from gi_simulator.models import AppliedEffect, SkillAction
from gi_simulator.models.actions import ActionEffects, HealingEffect, PeriodicEffect
from gi_simulator.models.healing import Healing
from gi_simulator.models.events import StateEvent
from gi_simulator.models.events import ReactionEvent, CombatStatus
from gi_simulator.models.enums import Reaction
from gi_simulator.models.constellations import constellation_level
from .models import (
    VodyanitsaState,
    StellarDamageEvent,
    StellarModifier,
)
from . import actions as a
from .definition import CHARACTER_ID, DEFINITION, SONG_NAME, LEAD_NAME, CHORUS_NAME
from .definition import (
    LEAD_CHARGES, CHORUS_CHARGES, CHARGE_DURATION, HP_THRESHOLD, HP_CAP, ELEMENTAL_PER_HP,
    STELLAR_PER_HP, ANEMO_SHRED, ANEMO_SHRED_DURATION, RADIANCE_EXTENSION,
    VORTEX_AFTERGLOW_DURATION, C1_DURATION, C2_DURATION, C2_STELLAR_CRIT_DAMAGE,
    C2_SONG_EXTENSION, C4_HEALTH_THRESHOLD, C4_HEALING_BONUS, C4_HP_PERCENT, C4_DURATION,
    C4_MAX_LAYERS, C6_ELEVATION,
)

ID = CHARACTER_ID


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, VodyanitsaState())
    if not isinstance(state, VodyanitsaState):
        raise ValueError('Invalid Vodyanitsa state')
    cons = constellation_level(member.character, member.constellation)
    if (state.c2_active and cons < 2) or (state.c4_layers and cons < 4):
        raise ValueError('Vodyanitsa state requires its constellation')
    if (state.lead_remaining or state.chorus_remaining) and member.character.ascension < 4:
        raise ValueError('Lead/chorus requires ascension 4')


def stellar_mode(state):
    return state.vortex_present or state.vortex_afterglow


def collect_buffs(request, index):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return []
    cons = constellation_level(member.character, member.constellation)
    result = []
    if request.party[index].character.id == ID and state.c4_layers:
        result.append(healing_layer_hp_bonus(len(state.c4_layers)))
    if state.c2_active and not stellar_mode(state) and (cons >= 6 or index == request.active_index):
        result.append(duet_critical_bonus())
    if cons >= 6 and state.song_active:
        result.append(eternal_song_bonus())
    return result


def state_event(effects, key, operation, *, duration=None, amount=None, target_id=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'vodyanitsa.{key}',
        operation=operation, duration=duration, amount=amount, target_id=target_id))


def shred(effects, elements, amount, duration, key):
    effects.applied_effects.append(AppliedEffect(effect_id=f'vodyanitsa.{key}', source_id=ID,
        target='enemy', duration=duration,
        buff=elemental_shred(amount, key, elements),
        origin=BuffOrigin(
            source='character:vodyanitsa',
            mechanism_id='character:vodyanitsa.resistance_shred',
            owner_id=ID
        )))


def build_effects(request):
    state = request.character_states[ID]
    _, member = owner(request)
    cons = constellation_level(member.character, member.constellation)
    action = request.action
    key = action.key
    effects = ActionEffects()
    if key in ('horn_tick', 'healing_tick'):
        if not state.song_active:
            raise ValueError('Vodyanitsa periodic actions require active song')
        level = state.skill_level
    else:
        combat = 'combat2' if key == 'skill' else DEFINITION.components[key].combat
        level = DEFINITION.action_level(request, combat)
    if key == 'skill':
        start_eternal_song(request, effects, state, member, cons, level)
    elif key == 'healing_tick':
        effects.healings.append(HealingEffect(target='active', healing=Healing(name=SONG_NAME, scaling_stat='hp',
            multiplier=DEFINITION.named_parameter('heal_percent', level) * 100,
            flat=DEFINITION.named_parameter('heal_flat', level))))
    else:
        effects.damages.append(a.damage(key, level, 'final'))
    return effects


def consume(request, index, effects, *, stellar=False):
    state = request.character_states.get(ID)
    source_index, member = owner(request)
    if state is None or member is None:
        return 0
    if member.character.ascension < 4:
        record_rule('song_charge', False, '未解锁突破四天赋')
        return 0
    if stellar_mode(state) != stellar:
        record_rule('song_charge', False, '当前风旋状态不适用本次伤害类型')
        return 0
    field = 'lead_remaining' if index == request.active_index else 'chorus_remaining'
    count = getattr(state, field)
    if not count:
        record_rule('song_charge', False, '对应领唱或重唱次数已用尽')
        return 0
    from gi_simulator.engine.member_stats import resolve_member_stats
    hp = resolve_member_stats(request, source_index)['hp']
    excess = min(HP_CAP - HP_THRESHOLD, max(0, hp - HP_THRESHOLD))
    addition = excess * (STELLAR_PER_HP if stellar else ELEMENTAL_PER_HP)
    setattr(state, field, count - 1)
    record_rule(
        'song_charge',
        True,
        '领唱或重唱消耗次数并加入基础伤害',
        stellar=stellar,
        additive_base_damage=addition,
        remaining=count-1
    )
    state_event(effects, 'lead' if field == 'lead_remaining' else 'chorus', 'consume',
                amount=1, target_id=request.party[index].character.id)
    return addition


def apply_song_burst_bonus(request, resolution, context, effects):
    """遥久之歌期间，自己的元素爆发获得增伤。"""
    skill = resolution.skill
    state = request.character_states.get(ID)
    if state is None:
        return
    if not (
        skill.source and skill.source.character_id == ID and skill.source.key == 'burst' and state.song_active
    ):
        record_rule('song_burst', False, '未处于遥久之歌或本段不是自身元素爆发')
        return
    from gi_simulator.skills import effective_talent_level
    m = request.party[request.caster_index]
    level = effective_talent_level(skill, m.character, m.constellation)
    resolution.buffs.append(song_burst_bonus(semantic_parameter('song_burst_bonus', level) * 100))
    record_rule('song_burst', True, '遥久之歌提高自身元素爆发伤害')


def consume_elemental_song_charge(request, resolution, context, effects):
    """水冰伤害消耗领唱或重唱次数并加入生命值超额倍率。"""
    skill = resolution.skill
    if not skill.reaction_damage and skill.element in (Element.HYDRO, Element.CRYO) and skill.damage_type in ('normal', 'charged', 'plunge', 'skill', 'burst'):
        addition = consume(request, request.caster_index, effects)
        resolution.additive_base_damage += addition
        if addition:
            from gi_simulator.models.trace import BuffUsage, BuffOrigin
            resolution.modifier_usages.append(BuffUsage(name=f'{SONG_NAME}·{LEAD_NAME}/{CHORUS_NAME}',
                origin=BuffOrigin(source='character:vodyanitsa', mechanism_id='character:vodyanitsa.song_charge', owner_id=ID),
                recipient_id=request.party[request.caster_index].character.id,
                values={'additive_base_damage': addition}, category='modifier'))


def resolve_hit_triggers(request, resolution, context, effects, health_events):
    skill = resolution.skill
    state = request.character_states.get(ID)
    if state is None or not skill.source or skill.source.character_id != ID:
        return
    if skill.source.key not in ('skill_initial', 'horn_tick'):
        return
    _, member = owner(request)
    from gi_simulator.skills import effective_talent_level
    level = effective_talent_level(skill, member.character, member.constellation)
    shred(effects, ('hydro', 'cryo'), semantic_parameter('water_ice_shred', level) * 100,
          semantic_parameter('water_ice_shred_duration', level), 'water_ice_shred')
    if skill.source.key == 'horn_tick' and constellation_level(member.character, member.constellation) >= 2:
        state.c2_active = True
        record_rule('c2_duet', True, '唤春角笛命中刷新黑与白的双音')
        state_event(effects, 'c2', 'refresh', duration=C2_DURATION)


def healing_snapshot(request):
    """Capture all pre-heal inputs before settlement and C4 max-HP changes."""
    if not isinstance(request.action, SkillAction) or request.action.character_id != ID or request.action.key != 'healing_tick':
        return None
    index, member = owner(request)
    from gi_simulator.engine.member_stats import resolve_member_stats
    cons = constellation_level(member.character, member.constellation)
    hp = resolve_member_stats(request, index)['hp']
    ratio = None
    if cons >= 4:
        h = request.health_states.get(request.party[request.active_index].character.id)
        if h is None:
            raise ValueError('Vodyanitsa C4 requires target health before healing')
        ratio = h.current / h.maximum
    return hp, ratio, cons


def grant_spotlight_attack(request, phase, effects):
    snapshot = phase.snapshots.get(ID)
    if snapshot is None:
        return
    hp, ratio, cons = snapshot
    if cons < 1:
        record_rule('c1_spotlight', False, '未解锁一命')
        return
    if cons >= 1:
        record_rule('c1_spotlight', True, '遥久之歌治疗治疗后赋予全队攻击力')
        effects.applied_effects.extend(AppliedEffect(effect_id='vodyanitsa.c1', source_id=ID,
            target='member', target_index=i, duration=C1_DURATION,
            buff=spotlight_attack_bonus(hp),
            origin=BuffOrigin(
                source='character:vodyanitsa',
                mechanism_id='character:vodyanitsa.c1_spotlight',
                owner_id=ID
            )) for i in range(len(request.party)))


def grant_healing_hp_layer(request, phase, effects):
    snapshot = phase.snapshots.get(ID)
    if snapshot is None:
        return
    hp, ratio, cons = snapshot
    if cons < 4:
        record_rule('c4_hp_layer', False, '未解锁四命')
        return
    if ratio < C4_HEALTH_THRESHOLD:
        record_rule('c4_hp_layer', False, '治疗前目标生命值低于四成，使用治疗强化分支')
        return
    if ratio >= C4_HEALTH_THRESHOLD:
        record_rule('c4_hp_layer', True, '治疗前目标生命值不低于四成，获得一层生命上限加成')
        state = request.character_states[ID]
        layer = state.next_layer_id
        state.next_layer_id += 1
        if len(state.c4_layers) == C4_MAX_LAYERS:
            expired = state.c4_layers.pop(0)
            state_event(effects, f'c4.{expired}', 'clear')
        state.c4_layers.append(layer)
        state_event(effects, f'c4.{layer}', 'activate', duration=C4_DURATION, amount=C4_HP_PERCENT)


def create_vortex(request, effects):
    state = request.character_states[ID]
    record_rule('vortex_create', True, '生成流荡风旋并降低风元素抗性')
    state.vortex_present = True
    state.starlight_present = False
    state_event(effects, 'vortex', 'activate')
    shred(effects, ('anemo',), ANEMO_SHRED, ANEMO_SHRED_DURATION, 'anemo_shred')


def resolve_combat_event(request, event, effects):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    cons = constellation_level(member.character, member.constellation)
    if isinstance(event, StellarDamageEvent):
        describe_stellar_damage(request, event, effects, state, cons)
    elif event.kind == 'starlight_created':
        if state.song_active and member.character.ascension >= 1:
            create_vortex(request, effects)
        else:
            state.starlight_present = True
    elif isinstance(event, ReactionEvent) and event.reaction == Reaction.STELLAR_SWIRL:
        if state.song_active and member.character.ascension >= 1:
            create_vortex(request, effects)
    elif event.kind == 'vortex_created':
        if member.character.ascension < 1 or not state.song_active:
            raise ValueError('Creating a drifting vortex requires active song and ascension 1')
        create_vortex(request, effects)
    elif event.kind == 'vortex_detonated':
        detonate_vortex(state, effects)
    elif event.kind == 'radiance_entered':
        extend_radiance(state, member, event, effects)


def statuses(request):
    state = request.character_states.get(ID)
    return [CombatStatus(source_id=ID, target_id=request.party[request.active_index].character.id,
                         key='interruption_resistance')] if state and state.song_active else []


def expire_effect_in_place(request, effect, *, layer_id=None):
    """Clear an owned effect without copying, scheduling or emitting events."""
    state = request.character_states.get(ID)
    if state is None:
        raise ValueError('Vodyanitsa must belong to the party')
    if effect in ('song', 'c2', 'vortex', 'vortex_afterglow', 'starlight'):
        field = {'song': 'song_active', 'c2': 'c2_active', 'vortex': 'vortex_present',
                 'vortex_afterglow': 'vortex_afterglow', 'starlight': 'starlight_present'}[effect]
        setattr(state, field, False)
    elif effect in ('lead', 'chorus'):
        setattr(state, f'{effect}_remaining', 0)
    elif effect == 'c4':
        if type(layer_id) is not int or layer_id < 1:
            raise ValueError('Expire one C4 layer using its positive layer_id')
        state.c4_layers = [i for i in state.c4_layers if i != layer_id]
    elif effect in ('c1', 'water_ice_shred', 'anemo_shred'):
        for entries in [request.enemy_buffs, *(m.buffs for m in request.party)]:
            entries[:] = [
                b for b in entries if not (
                    isinstance(b, AppliedEffect) and b.source_id == ID and b.effect_id == f'vodyanitsa.{effect}'
                )
            ]
    else:
        raise ValueError(f'Unknown Vodyanitsa effect: {effect}')


@explained('expiry')
def expire_vodyanitsa(request, effect, *, layer_id=None):
    """Caller confirms elapsed time; expiring song does not expire 30s charges."""
    updated = request.model_copy(deep=True)
    from gi_simulator.models.registered import normalize_extensions
    normalize_extensions(updated)
    updated.validate_context()
    initialize_state(updated)
    expire_effect_in_place(updated, effect, layer_id=layer_id)
    from gi_simulator.engine.health import sync_health
    sync_health(updated)
    record_rule('window_expire', True, '按调用方确认清除指定效果或独立层数', effect=effect, layer_id=layer_id)
    updated.validate_context()
    return updated


def capture_healing_snapshot(request, phase, effects):
    phase.snapshots[ID] = healing_snapshot(request)


def apply_low_health_healing(request, phase, healing, target_index, effects):
    snapshot = phase.snapshots.get(ID)
    if snapshot is not None and snapshot[1] is not None and snapshot[1] < C4_HEALTH_THRESHOLD:
        healing.amount *= 1 + C4_HEALING_BONUS / 100
        record_rule('c4_low_health_heal', True, '治疗前目标生命值低于四成，本次治疗提高一半')
        state_event(effects, 'c4.healing', 'activate', amount=C4_HEALING_BONUS,
                    target_id=request.party[target_index].character.id)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', 'character:vodyanitsa', message,
               mechanism_id='character:vodyanitsa.' + key,
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def start_eternal_song(request, effects, state, member, cons, level):
    """施放战技：开启遥久之歌，设置唤春角笛与治疗周期，并获得领唱重唱次数。"""
    state.song_active = True
    record_rule('song_start', True, '开启遥久之歌，安排唤春角笛与遥久之歌治疗周期，二命延长持续时间')
    state.skill_level = level
    duration = semantic_parameter('song_duration', level) + (C2_SONG_EXTENSION if cons >= 2 else 0)
    state_event(effects, 'song', 'refresh', duration=duration)
    if member.character.ascension >= 4:
        state.lead_remaining, state.chorus_remaining = LEAD_CHARGES, CHORUS_CHARGES
        record_rule(
            'song_charge_grant',
            True,
            '突破四获得领唱与重唱次数',
            lead=LEAD_CHARGES,
            chorus=CHORUS_CHARGES
        )
        state_event(effects, 'lead', 'refresh', duration=CHARGE_DURATION, amount=LEAD_CHARGES)
        state_event(effects, 'chorus', 'refresh', duration=CHARGE_DURATION, amount=CHORUS_CHARGES)
    if member.character.ascension >= 1 and state.starlight_present:
        state.starlight_present = False
        create_vortex(request, effects)
        effects.immediate_effects.extend(effects.applied_effects)
    for tick, interval, target in (
        ('horn_tick', 'horn_interval', 'enemy'),
        ('healing_tick', 'healing_interval', 'active')
    ):
        effects.periodic_effects.append(PeriodicEffect(effect_id=f'vodyanitsa.{tick}', source_id=ID,
            name=tick, target=target, duration=duration, interval=semantic_parameter(interval, level),
            action=a.action(tick, level, 'final')))
    effects.damages.append(a.damage('skill_initial', level, 'final'))


def describe_stellar_damage(request, event, effects, state, cons):
    """为外部星扩散提供附加基础伤害、暴伤、擢升与减抗快照。"""
    index = next(i for i, m in enumerate(request.party) if m.character.id == event.source_id)
    modifier = stellar_modifier(request, event.source_id, event.base_damage, effects, state, cons)
    effects.character_reports.setdefault(ID, VodyanitsaReport()).stellar_modifiers.append(modifier)
    effects.report_log.append(f'星扩散[{request.party[index].character.name}] 外部基础={modifier.base_damage:g} 附加基础={modifier.additive_base_damage:g}'
        f' 暴伤增量={modifier.crit_damage_bonus:.0%} 擢升={modifier.elevation:.0%}')


def stellar_modifier(request, source_id, base_damage, effects, state, cons):
    """Single consumable-modifier service for reports and real reaction damage."""
    index = next(i for i, m in enumerate(request.party) if m.character.id == source_id)
    from gi_simulator.engine.effects import active_buffs
    anemo_shred = sum(
        b.elemental_resistance_shred.get(Element.ANEMO, 0) for b in active_buffs(request.enemy_buffs)
    )
    modifier = StellarModifier(source_id=source_id, base_damage=base_damage,
        additive_base_damage=consume(request, index, effects, stellar=True),
        crit_damage_bonus=C2_STELLAR_CRIT_DAMAGE / 100 if state.c2_active and stellar_mode(state) and (cons >= 6 or index == request.active_index) else 0,
        elevation=C6_ELEVATION / 100 if cons >= 6 and state.song_active else 0,
        anemo_resistance_shred=anemo_shred)
    record_rule(
        'stellar_modifier',
        bool(
            modifier.additive_base_damage or modifier.crit_damage_bonus or modifier.elevation or modifier.anemo_resistance_shred
        ),
        '结算星扩散的领唱重唱附加、二命暴伤与六命擢升',
        crit_damage_bonus=modifier.crit_damage_bonus,
        elevation=modifier.elevation
    )
    return modifier


def prepare_reaction_damage(request, damage, effects):
    if damage.reaction != Reaction.STELLAR_SWIRL:
        return
    from gi_simulator.models.reactions import ReactionModifier
    state = request.character_states[ID]
    _, member = owner(request)
    cons = constellation_level(member.character, member.constellation)
    # Each shared pool is consumed once per realized ranked hit.
    cached = {}
    for contribution in damage.contributors:
        active = contribution.source_id == request.party[request.active_index].character.id
        if active not in cached:
            cached[active] = stellar_modifier(request, contribution.source_id, contribution.base_damage, effects, state, cons)
        modifier = cached[active].model_copy(update={'source_id': contribution.source_id, 'base_damage': contribution.base_damage})
        contribution.modifiers.append(ReactionModifier(name=f'{SONG_NAME}·星扩散修正', reactions={Reaction.STELLAR_SWIRL},
            additive_base_damage=modifier.additive_base_damage,
            crit_damage=modifier.crit_damage_bonus * 100, elevation=modifier.elevation * 100))
        effects.character_reports.setdefault(ID, VodyanitsaReport()).stellar_modifiers.append(modifier)


def reaction_state(request, event, effects):
    state = request.character_states[ID]
    _, member = owner(request)
    if event.kind == 'vortex_created':
        if state.song_active and member.character.ascension >= 1:
            if not state.vortex_present:
                create_vortex(request, effects)
        else:
            state.starlight_present = True
    elif event.kind == 'vortex_detonated':
        if state.vortex_present:
            detonate_vortex(state, effects)
        state.starlight_present = False
    elif event.kind == 'radiance_entered' and event.reaction == Reaction.STELLAR_SWIRL:
        extend_radiance(state, member, event, effects)
        if state.song_active and member.character.ascension >= 1:
            event.duration_frames += RADIANCE_EXTENSION * 60


def detonate_vortex(state, effects):
    if not state.vortex_present:
        raise ValueError('No drifting vortex to detonate')
    state.vortex_present = False
    state.vortex_afterglow = True
    record_rule('vortex_detonate', True, '引爆流荡风旋，进入余辉并刷新风元素减抗')
    state_event(effects, 'vortex', 'clear')
    state_event(effects, 'vortex_afterglow', 'refresh', duration=VORTEX_AFTERGLOW_DURATION)
    shred(effects, ('anemo',), ANEMO_SHRED, ANEMO_SHRED_DURATION, 'anemo_shred')


def extend_radiance(state, member, event, effects):
    if not state.song_active:
        record_rule('radiance_extension', False, '遥久之歌窗口未开启')
        return
    if member.character.ascension < 1:
        record_rule('radiance_extension', False, '未解锁突破一天赋')
        return
    state_event(effects, 'radiance_extension', 'activate', duration=RADIANCE_EXTENSION, amount=RADIANCE_EXTENSION,
                target_id=event.source_id)
    record_rule('radiance_extension', True, '遥久之歌中进入辉映，延长对应角色辉映四秒',
                target_id=event.source_id)
