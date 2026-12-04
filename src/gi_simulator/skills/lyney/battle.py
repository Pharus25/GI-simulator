"""林尼的时间相关特例：瞄准蓄力与飞行延迟、怪笑猫猫帽生命周期与快照、灵息之刺、
战技引爆与产球、爆发巡游与提前引爆、一命冷却与二命在场叠层。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import (
    AIMED_DURATIONS,
    AIMED_HITMARKS,
    AIM_PARAMS,
    BURST_DURATION_FRAMES,
    BURST_EXPLOSION_DELAY,
    C1_ICD_FRAMES,
    C1_NAME,
    C2_INTERVAL_FRAMES,
    C2_MAX_STACKS,
    DEFAULT_PYROTECHNIC_TRAVEL,
    DEFAULT_TRAVEL,
    DEFINITION,
    HAT_AIMED_DURATION_FRAMES,
    HAT_BURST_DURATION_FRAMES,
    NORMAL_PARAMS,
    PYROTECHNIC_ICD_FRAMES,
    PYROTECHNIC_ICD_GROUP,
    PYROTECHNIC_ICD_HITS,
    SKILL_EXPLODE_DELAY,
    SKILL_HITMARK,
    SKILL_PARTICLE_COUNT,
    SKILL_PARTICLE_ICD_FRAMES,
    THORN_DELAY_FRAMES,
    THORN_ICD_FRAMES,
)
from .mechanics import (
    NORMALS,
    drain_for_prop_arrow,
    increase_prop_surplus,
    parse_aim_params,
    parse_travel,
    record_rule,
    summon_hat,
)

ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack_1': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'charged_attack_1': 'normal',
    'skill_burst': 'skill',
}
COOLDOWN_KEYS = {
    'skill_burst': 'skill_burst',
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def battle_adapter() -> BattleAdapter:
    # hat_id -> (snapshot, pyro_travel)
    hat_runtime: dict[int, tuple[object, int]] = {}
    burst_state = {'version': 0}
    c2_state = {'version': 0}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def resolve_action(state, key):
        if key == 'skill' and state is not None and state.burst_active:
            return 'skill_burst'
        return key

    def adjust_timing(ctx, key, previous, timing, origins):
        params = ctx.action_params
        if key in NORMALS or key in ('aimed_shot', 'charged_attack_1'):
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
            return

        if key == 'charged_attack':
            hold, travel, c6_travel, _ = parse_aim_params(params)
            cons = _cons(ctx)
            release = AIMED_HITMARKS[hold]
            duration = AIMED_DURATIONS[hold]
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {'dash': float(release), 'jump': float(release)}

            if hold in (0, 1):
                if origins.get('snapshot_frame') == 'builtin':
                    timing.snapshot_frame = float(release)
                timing.hit_snapshot_frames = {}
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [float(release + travel)]
                    timing.hit_applications = {
                        0: AttachmentConfig(aura_units=0.0) if hold == 0
                        else AttachmentConfig(aura_units=1.0, icd_frames=0.0),
                    }
                return

            # hold == 2：隐具魔术箭（6 命时索引 0 为礼花术弹·重奏，索引 1 为隐具魔术箭）
            if origins.get('hit_frames') == 'builtin':
                if cons >= 6:
                    timing.hit_frames = [float(release + c6_travel), float(release + travel)]
                    timing.snapshot_frame = None
                    timing.hit_snapshot_frames = {0: float(release), 1: float(release)}
                    timing.hit_applications = {
                        0: AttachmentConfig(
                            aura_units=1.0,
                            icd_group=PYROTECHNIC_ICD_GROUP,
                            icd_frames=PYROTECHNIC_ICD_FRAMES,
                            icd_hits=PYROTECHNIC_ICD_HITS,
                        ),
                        1: AttachmentConfig(aura_units=1.0, icd_frames=0.0),
                    }
                else:
                    timing.hit_frames = [float(release + travel)]
                    timing.snapshot_frame = float(release)
                    timing.hit_snapshot_frames = {}
                    timing.hit_applications = {
                        0: AttachmentConfig(aura_units=1.0, icd_frames=0.0),
                    }

    def fire_hat(ctx, hat_id: int, hp_drained: bool, snap, delay: int, explode: bool) -> None:
        prefix = 'pyrotechnic_explode' if explode else 'pyrotechnic_strike'
        action_key = f'{prefix}_a1' if hp_drained else prefix

        def do_fire():
            ctx.start_action(action_key, snapshot=snap)

        if delay <= 0:
            do_fire()
        else:
            ctx.schedule(ctx.frame + delay, do_fire, priority=0)

    def spawn_hat(ctx, hp_drained: bool, duration_frames: int, pyro_travel: int) -> None:
        if ctx.state is None:
            return
        base_normal = ctx.member.talents.normal if ctx.member.talents is not None else 10
        normal_level = DEFINITION.talent_level('combat1', base_normal, _cons(ctx), 'base')
        snap = capture_stat_snapshot(ctx.world, ctx.index)
        evicted = summon_hat(ctx.state, ctx.member, hp_drained, normal_level)
        for ev in evicted:
            ev_info = hat_runtime.pop(ev.hat_id, None)
            if ev_info is not None:
                ev_snap, ev_travel = ev_info
                fire_hat(ctx, ev.hat_id, ev.hp_drained, ev_snap, ev_travel, explode=False)

        hat = ctx.state.hats[-1]
        hat_runtime[hat.hat_id] = (snap, pyro_travel)

        def on_expiry(hid=hat.hat_id):
            if ctx.state is None:
                return
            found = next((h for h in ctx.state.hats if h.hat_id == hid), None)
            if found is None:
                return
            ctx.state.hats = [h for h in ctx.state.hats if h.hat_id != hid]
            info = hat_runtime.pop(hid, None)
            if info is not None:
                h_snap, h_travel = info
                fire_hat(ctx, hid, found.hp_drained, h_snap, h_travel, explode=False)

        ctx.schedule(ctx.frame + duration_frames, on_expiry, priority=0)

    def trigger_explosive_firework(ctx, version: int) -> None:
        if burst_state['version'] != version or ctx.state is None or not ctx.state.burst_active:
            return
        burst_state['version'] += 1
        ctx.state.burst_active = False

        def do_explode():
            ctx.start_action('explosive_firework')

        ctx.schedule(ctx.frame + BURST_EXPLOSION_DELAY, do_explode, priority=0)
        spawn_hat(ctx, False, HAT_BURST_DURATION_FRAMES, DEFAULT_PYROTECHNIC_TRAVEL)
        increase_prop_surplus(ctx.state, 1)

    def sample_cast(ctx, execution):
        key = _action_key(execution)
        start = execution.start

        if key == 'charged_attack':
            hold, travel, _, pyro_travel = parse_aim_params(execution.action.params)
            if hold != 2:
                return
            release = AIMED_HITMARKS[2]
            base_normal = ctx.member.talents.normal if ctx.member.talents is not None else 10
            normal_level = DEFINITION.talent_level('combat1', base_normal, _cons(ctx), 'base')
            drained = {'value': False}

            # priority=5 确保在同帧（103 帧）的 snapshot_frame 冻结面板之后才扣血（避免提前触发逐影猎人）
            def do_drain():
                if ctx.state is None:
                    return
                fx = ActionEffects()
                drained['value'] = drain_for_prop_arrow(ctx.world, ctx.state, fx, normal_level)
                if drained['value']:
                    ctx.run_effects(fx, 'lyney.prop_drain')

            def on_prop_hit():
                if ctx.state is None:
                    return
                hat_count = 1
                if _cons(ctx) >= 1 and ctx.ready('c1'):
                    ctx.gate('c1', C1_ICD_FRAMES)
                    hat_count = 2
                    increase_prop_surplus(ctx.state, 1)
                    record_rule('c1', True, f'{C1_NAME}：额外召唤怪笑猫猫帽并获得 1 层隐具余数')
                for _ in range(hat_count):
                    spawn_hat(ctx, drained['value'], HAT_AIMED_DURATION_FRAMES, pyro_travel)
                if ctx.ready('thorn'):
                    ctx.gate('thorn', THORN_ICD_FRAMES)
                    ctx.schedule(ctx.frame + THORN_DELAY_FRAMES, lambda: ctx.start_action('spiritbreath_thorn'), priority=0)

            ctx.schedule(start + release, do_drain, priority=5)
            ctx.schedule(start + release + travel, on_prop_hit, priority=0)
            return

        if key == 'skill':
            def on_skill_hit():
                if ctx.state is None or not ctx.state.hats:
                    return
                hats = list(ctx.state.hats)
                ctx.state.hats.clear()
                for hat in hats:
                    info = hat_runtime.pop(hat.hat_id, None)
                    if info is not None:
                        h_snap, _ = info
                        fire_hat(ctx, hat.hat_id, hat.hp_drained, h_snap, SKILL_EXPLODE_DELAY, explode=True)

            ctx.schedule(start + SKILL_HITMARK, on_skill_hit, priority=1)
            return

        if key == 'skill_burst':
            trigger_explosive_firework(ctx, burst_state['version'])
            return

        if key == 'burst':
            burst_state['version'] += 1
            ver = burst_state['version']

            def enter_burst():
                if ctx.state is None:
                    return
                ctx.state.burst_active = True

            def expire_burst():
                trigger_explosive_firework(ctx, ver)

            ctx.schedule(start + 100, enter_burst, priority=0)
            ctx.schedule(start + 100 + BURST_DURATION_FRAMES, expire_burst, priority=0)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is not None and source.character_id == ctx.owner and source.key == 'skill':
            if ctx.ready('particles'):
                ctx.gate('particles', SKILL_PARTICLE_ICD_FRAMES)
                ctx.particles(SKILL_PARTICLE_COUNT, 'pyro')

    def prepare_hit(ctx, execution, hit_context):
        if execution.actor == ctx.owner and hit_context.enemy_auras is None:
            hit_context.enemy_auras = list(ctx.enemy_auras)

    def before_switch(ctx):
        c2_state['version'] += 1
        if ctx.state is not None:
            ctx.state.c2_stacks = 0

    def after_switch(ctx):
        if _cons(ctx) < 2 or ctx.state is None:
            return
        c2_state['version'] += 1
        ver = c2_state['version']

        def c2_tick(v=ver):
            if c2_state['version'] != v or ctx.active_id != ctx.owner or ctx.state is None:
                return
            if ctx.state.c2_stacks < C2_MAX_STACKS:
                ctx.state.c2_stacks += 1
                if ctx.state.c2_stacks < C2_MAX_STACKS:
                    ctx.schedule(ctx.frame + C2_INTERVAL_FRAMES, lambda: c2_tick(v), priority=0)

        ctx.schedule(ctx.frame + C2_INTERVAL_FRAMES, lambda: c2_tick(ver), priority=0)

    return BattleAdapter(
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        cooldown_keys=COOLDOWN_KEYS,
        normal_count=4,
        initialize=initialize,
        resolve_action=resolve_action,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        prepare_hit=prepare_hit,
        resolved=resolved,
        before_switch=before_switch,
        after_switch=after_switch,
    )
