"""可莉的时间相关特例：普攻延迟与提前取消、重击前摇与爆裂火花锁面板、战技两次充能与锁面板、爆发六波次与退场四命、一/六命与产球。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.actions import ActionEffects, SnapshotBuff
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .definition import (DEFINITION, A1_NAME, C1_NAME, C4_NAME, C6_NAME, SPARK_NAME, SKILL_CHARGES, A1_CHANCE,
                         A1_CHARGED_BONUS, A1_ICD_FRAMES, A1_SPARK_DURATION, C1_BASE_CHANCE, C1_FAIL_STEP, C6_ENERGY,
                         C6_ENERGY_FRAMES, NORMAL_BASE_HITMARKS, NORMAL_LAG_FRAMES, EARLY_CANCEL_CATEGORIES,
                         CHARGE_HITMARK, CHARGE_SNAPSHOT_FRAME, CHARGE_WINDUP_FRAMES, PLUNGE_COLLISION_HITMARK,
                         SKILL_BOUNCE_HITMARKS, SKILL_COOLDOWN_DELAY, SKILL_CANCEL_BURST_FRAME, SKILL_PARTICLES,
                         BURST_SNAPSHOT_FRAME, BURST_WAVE_HITMARKS, BURST_SUBWAVE_2_DELAY, BURST_SUBWAVE_3_DELAY,
                         BURST_SUBWAVE_2_EXTRA_CHANCE, BURST_SUBWAVE_3_EXTRA_CHANCE, TRAVEL_PARAMS, PLUNGE_PARAMS,
                         SKILL_PARAMS)
from .mechanics import (ID, SOURCE, NORMALS, EXPIRY_KEYS, expire_in_place, parse_collision, parse_skill_params,
                        parse_travel, record_rule, skill_hit_schedule)

A1_COMPONENTS = frozenset((*NORMALS, 'skill_bounce'))
FOREGROUND_ACTIONS = frozenset((*NORMALS, 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge',
                                'skill', 'burst', 'dash', 'jump'))
ACTION_PARAMS = {
    'normal_attack_1': TRAVEL_PARAMS,
    'normal_attack_2': TRAVEL_PARAMS,
    'normal_attack_3': TRAVEL_PARAMS,
    'charged_attack': TRAVEL_PARAMS,
    'low_plunge': PLUNGE_PARAMS,
    'high_plunge': PLUNGE_PARAMS,
    'skill': SKILL_PARAMS,
}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _burst_level(ctx):
    base = ctx.member.talents.burst if ctx.member.talents is not None else 10
    return DEFINITION.talent_level('combat3', base, _cons(ctx), 'base')


def charges(ctx, key):
    return SKILL_CHARGES if key == 'skill' else 1


def battle_adapter():
    # 每场战斗独立的闭合状态：一命递增概率（gcsim 初始 0）、重击前摇缩减、切人标记、战技产球去重。
    swapped = False
    c1_chance = 0.0
    charge_windup = 0
    particle_done: set[int] = set()

    def prev_action_key(ctx):
        if swapped:
            return None
        fg = ctx.foreground
        if fg is None or fg.actor != ctx.owner or ctx.frame > fg.end:
            return None
        return fg.key

    def roll_c1(ctx, delay):
        nonlocal c1_chance
        if _cons(ctx) < 1:
            return
        if ctx.random() > c1_chance:
            c1_chance += C1_FAIL_STEP
            return
        c1_chance = C1_BASE_CHANCE
        snap = capture_stat_snapshot(ctx.world, ctx.index)
        spark = DEFINITION.damage('c1_spark', _burst_level(ctx), 'final')
        ctx.schedule(ctx.frame + delay, lambda: ctx.start_action(spark, snapshot=snap))
        record_rule('c1', True, f'{C1_NAME}：召唤额外火花', delay=delay)

    def adjust_timing(ctx, key, previous, timing, origins):
        nonlocal swapped, charge_windup
        prev = prev_action_key(ctx)
        if key in FOREGROUND_ACTIONS or key.startswith('walk_'):
            swapped = False
        if key in NORMALS:
            lag = prev in ('dash', 'skill', 'burst')
            if key == 'normal_attack_1' and lag:
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames += NORMAL_LAG_FRAMES
                for t in list(timing.transition_frames):
                    if t not in EARLY_CANCEL_CATEGORIES and origins.get(f'transition_frames.{t}') == 'builtin':
                        timing.transition_frames[t] += NORMAL_LAG_FRAMES
            travel = parse_travel(ctx.action_params)
            if origins.get('hit_frames') == 'builtin':
                if key in ('normal_attack_1', 'normal_attack_2') and ctx.next_category in EARLY_CANCEL_CATEGORIES:
                    release = timing.transition_frames[ctx.next_category]
                else:
                    release = NORMAL_BASE_HITMARKS[key] + (NORMAL_LAG_FRAMES if lag else 0)
                timing.hit_frames = [float(release + travel)]
                if origins.get('snapshot_frame') is None:
                    # 出手（命中前 travel 帧）时锁面板。
                    timing.snapshot_frame = float(release)
        elif key == 'charged_attack':
            windup = CHARGE_WINDUP_FRAMES if prev in ('normal_attack_1', 'normal_attack_2', 'skill') else 0
            charge_windup = windup
            travel = parse_travel(ctx.action_params)
            if windup:
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames -= windup
                for t in list(timing.transition_frames):
                    if origins.get(f'transition_frames.{t}') == 'builtin':
                        timing.transition_frames[t] -= windup
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(CHARGE_HITMARK - windup + travel)]
        elif key in ('low_plunge', 'high_plunge'):
            if parse_collision(ctx.action_params) and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(PLUNGE_COLLISION_HITMARK), *timing.hit_frames]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0.0),
                    1: AttachmentConfig(aura_units=1.0, icd_frames=0.0),
                }
        elif key == 'skill':
            bounce, mine, mine_delay, release = parse_skill_params(ctx.action_params)
            if release == 0:
                if origins.get('transition_frames.burst') == 'builtin':
                    timing.transition_frames['burst'] = float(SKILL_CANCEL_BURST_FRAME)
                timing.cooldown_frames = None
                timing.hit_frames = []
                timing.hit_applications = {}
            elif origins.get('hit_frames') == 'builtin':
                schedule = skill_hit_schedule(bounce, mine, mine_delay)
                timing.hit_frames = [float(f) for f, _, _, _ in schedule]
                timing.hit_applications = {
                    i: AttachmentConfig(aura_units=units, blunt=blunt, icd_group='klee.fire')
                    for i, (_, _, units, blunt) in enumerate(schedule)
                }

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if key in NORMALS:
            travel = parse_travel(execution.action.params)
            release = max(0, round(execution.timing.hit_frames[0] - travel))

            ctx.schedule(execution.start + release, lambda: roll_c1(ctx, travel), priority=0)
        elif key == 'charged_attack':
            windup = charge_windup
            snap_frame = min(CHARGE_SNAPSHOT_FRAME - windup, execution.timing.hit_frames[0])

            def snapshot_charge():
                ctx.freeze_stats(execution)
                if ctx.state is not None and ctx.state.spark and ctx.member.character.ascension >= 1:
                    ctx.state.spark = False
                    ctx.invalidate_state('klee.spark')
                    execution.snapshot.buffs.append(SnapshotBuff(
                        buff=Buff(name=SPARK_NAME, damage_bonus=A1_CHARGED_BONUS),
                        origin=BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.a1', owner_id=ID),
                    ))
                    record_rule('a1', True, f'{A1_NAME}：消耗{SPARK_NAME}，本次重击伤害提升', bonus=A1_CHARGED_BONUS)
            ctx.schedule(execution.start + snap_frame, snapshot_charge, priority=0)
            roll_c1(ctx, execution.timing.hit_frames[0])
        elif key == 'skill':
            _, _, _, release = parse_skill_params(execution.action.params)
            if release == 1:
                ctx.schedule(execution.start + SKILL_COOLDOWN_DELAY,
                             lambda: roll_c1(ctx, SKILL_BOUNCE_HITMARKS[0] - SKILL_COOLDOWN_DELAY))
        elif key == 'burst':
            version = ctx.version('burst')
            burst_level = _burst_level(ctx)
            snap_holder = [None]

            def capture_burst():
                if ctx.current('burst', version):
                    snap_holder[0] = capture_stat_snapshot(ctx.world, ctx.index)
            ctx.schedule(execution.start + BURST_SNAPSHOT_FRAME, capture_burst, priority=0)
            spark = DEFINITION.damage('burst_spark', burst_level, 'final')
            for wave in BURST_WAVE_HITMARKS:
                def fire_wave():
                    if not ctx.current('burst', version) or ctx.state is None or not ctx.state.burst_active:
                        return
                    snap = snap_holder[0]
                    ctx.start_action(spark, snapshot=snap)
                    c2 = 2 if ctx.random() < BURST_SUBWAVE_2_EXTRA_CHANCE else 1
                    c3 = 2 if ctx.random() < BURST_SUBWAVE_3_EXTRA_CHANCE else 1
                    for _ in range(c2):
                        ctx.schedule(ctx.frame + BURST_SUBWAVE_2_DELAY, lambda s=snap: ctx.start_action(spark, snapshot=s))
                    for _ in range(c3):
                        ctx.schedule(ctx.frame + BURST_SUBWAVE_3_DELAY, lambda s=snap: ctx.start_action(spark, snapshot=s))
                ctx.schedule(execution.start + wave, fire_wave)
            if _cons(ctx) >= 6:
                for offset in C6_ENERGY_FRAMES:
                    def tick_energy():
                        if not ctx.current('burst', version) or ctx.state is None or not ctx.state.burst_active:
                            return
                        events = [EnergyEvent(kind='direct_energy', source_id=ID, target_id=m.character.id,
                                              amount=C6_ENERGY, reason=C6_NAME)
                                  for m in ctx.world.party if m.character.id != ID]
                        if events:
                            ctx.run_effects(ActionEffects(energy_events=events), C6_NAME)
                            record_rule('c6', True, f'{C6_NAME}：为队友恢复元素能量', energy=C6_ENERGY)
                    ctx.schedule(execution.start + offset, tick_energy)
            # 排到同帧 begin/drain 之后，确保六命施放爆发的 10% 火伤加成已生效再锁面板（gcsim 同）。
            ctx.schedule(execution.start, lambda: roll_c1(ctx, BURST_WAVE_HITMARKS[0]))

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key in A1_COMPONENTS and ctx.member.character.ascension >= 1 and ctx.ready('a1'):
            if ctx.random() < A1_CHANCE:
                ctx.gate('a1', A1_ICD_FRAMES)
                if ctx.state is not None and not ctx.state.spark:
                    ctx.state.spark = True
                    ctx.state_event(StateEvent(source_id=ID, key='klee.spark', operation='activate',
                                               duration=A1_SPARK_DURATION))
                record_rule('a1', True, f'{A1_NAME}：获得{SPARK_NAME}', duration=A1_SPARK_DURATION)
        if source.key == 'skill_bounce' and id(execution) not in particle_done:
            particle_done.add(id(execution))
            ctx.particles(SKILL_PARTICLES, 'pyro')

    def before_switch(ctx):
        nonlocal swapped
        swapped = True

    def party_switch(ctx, previous, current):
        if previous != ctx.owner or current == ctx.owner:
            return
        if ctx.state is not None and ctx.state.burst_active:
            ctx.state.burst_active = False
            ctx.invalidate_state('klee.burst')
            ctx.version('burst')
            if _cons(ctx) >= 4:
                ctx.start_action(DEFINITION.damage('c4_explosion', 1, 'final'))
                record_rule('c4', True, f'{C4_NAME}：轰轰火花期间退场，引发火元素爆炸')

    def expire_state(ctx, key, target):
        name = key.removeprefix('klee.')
        if not key.startswith('klee.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=3, charges=charges, action_params=ACTION_PARAMS,
                         adjust_timing=adjust_timing, sample_cast=sample_cast, resolved=resolved,
                         before_switch=before_switch, party_switch=party_switch, expire_state=expire_state)
