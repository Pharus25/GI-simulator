"""五郎的时间相关特例：普攻/瞄准射击参数、战技/爆发领域与 0.3 秒刷新、岩晶崩破与晶片吸引、一命减冷却、二命延长、四命治疗、产球。"""
import math

from enka.enums.gi import Element
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ReactionEvent, ShieldEvent
from gi_simulator.models.reactions import Reaction
from .actions import cast_crystal_collapse
from .definition import (
    FIELD_LINGER_DURATION,
    AIMED_DURATIONS, AIMED_HITMARKS, AIM_PARAMS, BURST_HITMARK, C1_CD_REDUCTION_FRAMES,
    C1_ICD_FRAMES, C2_EXTEND_SECONDS, C2_ICD_FRAMES, C2_MAX_EXTENSIONS, COLLAPSE_INTERVAL,
    DEFAULT_TRAVEL, DEFINITION, FIELD_FIRST_DELAY, FIELD_INTERVAL, NORMAL_PARAMS,
    PARTICLE_COUNT, PARTICLE_GATE_FRAMES, SKILL_HITMARK,
)
from .mechanics import (
    EXPIRY_KEYS, activate_burst_effects, activate_skill_effects, banner_applied_effect,
    c4_healing_effect, expire_in_place, geo_char_count, parse_hold, parse_travel, record_rule,
)

NORMALS = frozenset(('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4'))
ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'crystal_collapse': 'burst',
}

# gcsim 默认站位与晶片飞行（gorou/burst.go、crystallize/shard.go）：敌人在玩家前方 2.4 米、半径 2 米，
# 晶片生成在敌人周围 2.5 米处，被岩晶崩破以每帧 0.4 米吸向场上角色。
ENEMY_DISTANCE = 2.4
SHARD_RADIUS = 2.5
SHARD_PULL_SPEED = 0.4


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _talent_level(ctx, slot: str) -> int:
    attr = {'combat1': 'normal', 'combat2': 'skill', 'combat3': 'burst'}[slot]
    base = getattr(ctx.member.talents, attr) if ctx.member.talents is not None else 10
    return DEFINITION.talent_level(slot, base, _cons(ctx), 'base')


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def battle_adapter() -> BattleAdapter:
    banner_tick_version = 0
    # 大将旗指物每次刷新：{角色序号: 刷新帧}，以及最近一次刷新 (帧, 角色序号, 该角色之前的刷新帧)。
    banner_refreshed: dict[int, int] = {}
    last_banner_tick: list = [None]
    war_banner_expiry_version = 0
    glory_expiry_version = 0
    glory_tick_version = 0
    glory_end_frame = 0

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        params = ctx.action_params
        if key in NORMALS or key == 'aimed_shot':
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
        elif key == 'charged_attack':
            hold = parse_hold(params, default=1)
            travel = parse_travel(params)
            release = AIMED_HITMARKS[hold]
            duration = AIMED_DURATIONS[hold]
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {
                'normal': float(duration),
                'charged': float(duration),
                'skill': float(duration),
                'burst': float(duration),
                'dash': float(release),
                'jump': float(release),
                'swap': float(duration),
            }
            if origins.get('snapshot_frame') == 'builtin':
                timing.snapshot_frame = float(release)
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(release + travel)]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0.0) if hold == 0
                    else AttachmentConfig(aura_units=1.0, icd_frames=0.0),
                }

    def _start_banner_ticks(ctx):
        nonlocal banner_tick_version
        banner_tick_version += 1
        token = banner_tick_version

        def tick():
            state = ctx.state
            if token != banner_tick_version or state is None:
                return
            if not state.war_banner_active and not state.glory_active:
                return
            target = ctx.world.active_index
            last_banner_tick[0] = (ctx.frame, target, banner_refreshed.get(target))
            banner_refreshed[target] = ctx.frame
            eff = banner_applied_effect(state.field_skill_level, state.field_geo_count, target)
            ctx.run_effects(ActionEffects(applied_effects=[eff]), '大将旗指物')
            ctx.schedule(ctx.frame + FIELD_INTERVAL, tick)

        ctx.schedule(ctx.frame + FIELD_FIRST_DELAY, tick)

    def _schedule_war_banner_expiry(ctx, frames: int):
        nonlocal war_banner_expiry_version
        war_banner_expiry_version += 1
        token = war_banner_expiry_version

        def expire():
            if token == war_banner_expiry_version and ctx.state is not None:
                ctx.state.war_banner_active = False

        ctx.schedule(ctx.frame + frames, expire, priority=0)

    def _schedule_glory_expiry(ctx, end_frame: int):
        nonlocal glory_expiry_version, glory_end_frame
        glory_expiry_version += 1
        glory_end_frame = end_frame
        token = glory_expiry_version

        def expire():
            if token == glory_expiry_version and ctx.state is not None:
                ctx.state.glory_active = False
                ctx.state.c2_extensions = 0

        ctx.schedule(end_frame, expire, priority=0)

    def _pull_crystallize_shard(ctx):
        """岩晶崩破时把一枚结晶晶片吸到场上角色处（gcsim gorouCrystalCollapse）：晶片生成在敌人周围
        半径 2.5 米（敌人半径 2 + 0.5）的随机位置，按 gcsim 默认站位（敌人在玩家前方 2.4 米）算出到玩家的距离，
        以每帧 0.4 米飞行；抵达时仍早于最早拾取帧的晶片跳过，取下一枚。晶片角度本项目不记录，拾取时按战斗随机数抽取。"""
        for shard in ctx.crystallize_shards():
            if not shard.created <= ctx.frame < shard.expires:
                continue
            angle = 2 * math.pi * ctx.random()
            distance = math.hypot(SHARD_RADIUS * math.cos(angle), ENEMY_DISTANCE + SHARD_RADIUS * math.sin(angle))
            travel = math.ceil(distance / SHARD_PULL_SPEED)
            if ctx.frame + travel < shard.pickup:
                continue
            identity = shard.identity
            ctx.schedule(ctx.frame + travel, lambda: ctx.pick_up_crystallize(identity))
            break

    def _start_glory_ticks(ctx, burst_level: int):
        nonlocal glory_tick_version
        glory_tick_version += 1
        token = glory_tick_version
        interval = round(COLLAPSE_INTERVAL * 60)

        def tick():
            state = ctx.state
            if token != glory_tick_version or state is None or not state.glory_active:
                return
            ctx.start_action(cast_crystal_collapse(level=burst_level, level_mode='final'))
            _pull_crystallize_shard(ctx)
            if _cons(ctx) >= 4 and state.field_geo_count >= 2 and state.c4_heal_def > 0:
                ctx.run_effects(ActionEffects(healings=[c4_healing_effect(state.c4_heal_def)]), '犬舐·温如水')
            ctx.schedule(ctx.frame + interval, tick)

        ctx.schedule(ctx.frame + interval, tick)

    def sample_cast(ctx, execution):
        key = _action_key(execution)
        if execution.actor != ctx.owner:
            return
        start = execution.start
        if key in ('skill', 'skill_hold'):
            skill_level = _talent_level(ctx, 'combat2')
            cons = _cons(ctx)
            geo_count = geo_char_count(ctx.world)
            version = ctx.version('skill_hitmark')

            def on_skill_hitmark():
                state = ctx.state
                if not ctx.current('skill_hitmark', version) or state is None:
                    return
                effects = ActionEffects()
                created = activate_skill_effects(ctx.world, state, skill_level, geo_count, cons, effects)
                if effects.applied_effects:
                    ctx.run_effects(effects, '犬坂吠吠方圆阵')
                if created:
                    duration_frames = round(DEFINITION.named_parameter('skill_duration', skill_level) * 60)
                    _schedule_war_banner_expiry(ctx, duration_frames)
                    _start_banner_ticks(ctx)

            # priority=2：排在同帧（第 34 帧）战技命中之后，同 gcsim QueueAttack 先于展开领域与 C6。
            ctx.schedule(start + SKILL_HITMARK, on_skill_hitmark, priority=2)

        elif key == 'burst':
            burst_level = _talent_level(ctx, 'combat3')
            skill_level = _talent_level(ctx, 'combat2')
            cons = _cons(ctx)
            asc = ctx.member.character.ascension
            geo_count = geo_char_count(ctx.world)
            version = ctx.version('burst_hitmark')

            def on_burst_hitmark():
                nonlocal war_banner_expiry_version
                state = ctx.state
                if not ctx.current('burst_hitmark', version) or state is None:
                    return
                war_banner_expiry_version += 1
                effects = ActionEffects()
                activate_burst_effects(
                    ctx.world, state, ctx.index, burst_level, skill_level, geo_count, cons, asc, effects,
                )
                if effects.applied_effects:
                    ctx.run_effects(effects, '兽牙逐突形胜战法')
                duration_frames = round(DEFINITION.named_parameter('burst_duration', burst_level) * 60)
                _schedule_glory_expiry(ctx, ctx.frame + duration_frames)
                _start_banner_ticks(ctx)
                _start_glory_ticks(ctx, burst_level)

            # priority=2：排在同帧（第 31 帧）爆发初始命中之后，同 gcsim。
            ctx.schedule(start + BURST_HITMARK, on_burst_hitmark, priority=2)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key == 'skill' and ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES)
            ctx.particles(PARTICLE_COUNT, 'geo')

    def observe_hit(ctx, execution, skill):
        state = ctx.state
        if state is None or _cons(ctx) < 1:
            return
        if not state.war_banner_active and not state.glory_active:
            return
        if execution.actor == ctx.owner or execution.actor != ctx.active_id:
            return
        if skill.element != Element.GEO or skill.multiplier <= 0:
            return
        if not ctx.ready('c1'):
            return
        ctx.gate('c1', C1_ICD_FRAMES)
        ctx.reduce_cooldown('skill', C1_CD_REDUCTION_FRAMES)
        record_rule('c1', True, '犬奔·疾如风：元素战技冷却减少 2 秒')

    def on_event(ctx, event):
        state = ctx.state
        if state is None or _cons(ctx) < 2 or not state.glory_active:
            return
        if state.c2_extensions >= C2_MAX_EXTENSIONS or not ctx.ready('c2'):
            return
        triggered = (
            (isinstance(event, ShieldEvent) and event.shield_type == 'crystallize')
            or (isinstance(event, ReactionEvent) and event.reaction == Reaction.LUNAR_CRYSTALLIZE
                and event.caster_id == ctx.active_id)
        )
        if not triggered:
            return
        ctx.gate('c2', C2_ICD_FRAMES)
        state.c2_extensions += 1
        _schedule_glory_expiry(ctx, glory_end_frame + round(C2_EXTEND_SECONDS * 60))
        record_rule('c2', True, '犬坐·稳如钟：大将威仪持续时间延长 1 秒', extensions=state.c2_extensions)

    def expire_state(ctx, key, target):
        name = key.removeprefix('gorou.')
        if not key.startswith('gorou.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    def party_switch(ctx, previous, current):
        """gcsim 在切人结束帧先换人、再执行同帧的领域刷新：本项目同帧的刷新已先给了切出的角色，
        改给切入的角色，并把切出角色的大将旗指物恢复为上一次刷新时的到期帧。"""
        state = ctx.state
        tick = last_banner_tick[0]
        if state is None or tick is None or tick[0] != ctx.frame:
            return
        _, target, before = tick
        ids = [m.character.id for m in ctx.world.party]
        if ids[target] != previous:
            return
        linger = round(FIELD_LINGER_DURATION * 60)
        if before is not None and before + linger > ctx.frame:
            banner_refreshed[target] = before
            restore = banner_applied_effect(state.field_skill_level, state.field_geo_count, target).model_copy(
                update={'duration': (before + linger - ctx.frame) / 60})
            ctx.run_effects(ActionEffects(applied_effects=[restore]), '大将旗指物')
        new = ctx.world.active_index
        last_banner_tick[0] = (ctx.frame, new, banner_refreshed.get(new))
        banner_refreshed[new] = ctx.frame
        eff = banner_applied_effect(state.field_skill_level, state.field_geo_count, new)
        ctx.run_effects(ActionEffects(applied_effects=[eff]), '大将旗指物')

    return BattleAdapter(
        normal_count=4,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        observe_hit=observe_hit,
        on_event=on_event,
        expire_state=expire_state,
        party_switch=party_switch,
    )
