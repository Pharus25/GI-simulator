"""旅行者（岩）的时间相关特例：战技点按/短长按与突破一减冷却、荒星（共用造物上限）与二命爆炸、
岩嶂与一命每秒检定、爆发四命单敌去重回能、突破四崩毁延迟。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects, EnergyEvent
from gi_simulator.models.constellations import constellation_level
from gi_simulator.skills.traveler import NORMAL_COUNT, by_variant
from .definition import (
    A1_CD_REDUCTION_FRAMES,
    A4_HITMARK_AETHER,
    A4_HITMARK_LUMINE,
    BURST_DEFAULT_HITS,
    BURST_HITMARK_BASE,
    BURST_MAX_WALLS,
    BURST_START_FRAME,
    BURST_WAVE_INTERVAL,
    C1_BUFF_DURATION,
    C1_MAX_TICKS,
    C1_MAX_TICKS_C6,
    C1_NAME,
    C1_TICK_INTERVAL_FRAMES,
    C2_NAME,
    C4_ENERGY_PER_ENEMY,
    C4_NAME,
    C6_METEORITE_BONUS_SECONDS,
    C6_WALL_BONUS_SECONDS,
    DEFINITION,
    METEORITE_LIMIT,
    SKILL_HITMARKS,
    SKILL_PARTICLE_BASE,
    SKILL_PARTICLE_BONUS_CHANCE,
)
from .mechanics import EXPIRY_KEYS, ID, c1_effect, expire_in_place, parse_non_negative_int, record_rule

ACTION_PARAMS = {
    'skill': frozenset({'no_meteorite'}),
    'skill_hold': frozenset({'no_meteorite'}),
    'burst': frozenset({'hits', 'construct_limit'}),
}
TALENT_CATEGORIES = {'a4_collapse': 'normal', 'c2_explosion': 'skill'}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def battle_adapter() -> BattleAdapter:
    meteorites: list[int] = []
    next_meteorite_id = 0
    active_walls: set[int] = set()
    next_wall_id = 0
    done_particles: dict[int, object] = {}
    c4_awarded: dict[int, object] = {}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        if key in ('skill', 'skill_hold'):
            if ctx.member.character.ascension >= 1 and origins.get('cooldown_frames') == 'builtin':
                timing.cooldown_frames = max(0.0, (timing.cooldown_frames or 0.0) - A1_CD_REDUCTION_FRAMES)
        elif key == 'burst':
            hits = parse_non_negative_int(ctx.action_params, 'hits', BURST_DEFAULT_HITS)
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [
                    float(BURST_HITMARK_BASE + BURST_WAVE_INTERVAL * (i + 1)) for i in range(hits)
                ]

    def _destruct_meteorite(ctx) -> None:
        if _cons(ctx) >= 2:
            ctx.start_action('c2_explosion')
            record_rule('c2', True, f'{C2_NAME}：荒星被摧毁触发爆炸', frame=ctx.frame)

    def sample_cast(ctx, execution):
        nonlocal next_meteorite_id, next_wall_id
        if execution.actor != ctx.owner or execution.background:
            return
        key = _action_key(execution)

        if key == 'normal_attack_5':
            if ctx.member.character.ascension >= 4:
                delay = by_variant(ctx.member, lumine=A4_HITMARK_LUMINE, aether=A4_HITMARK_AETHER)
                ver = ctx.version('a4_collapse')

                def trigger_a4():
                    if not ctx.current('a4_collapse', ver):
                        return
                    ctx.start_action('a4_collapse')

                ctx.schedule(execution.start + delay, trigger_a4)
            return

        if key in ('skill', 'skill_hold'):
            if bool(ctx.action_params.get('no_meteorite', 0)):
                return
            hitmark = SKILL_HITMARKS[1 if key == 'skill_hold' else 0]
            skill_level = DEFINITION.action_level(ctx.world, 'combat2')
            base_dur = float(DEFINITION.named_parameter('meteorite_duration', skill_level))
            cons = _cons(ctx)
            dur_seconds = base_dur + (C6_METEORITE_BONUS_SECONDS if cons >= 6 else 0.0)
            dur_frames = int(round(dur_seconds * 60))

            def spawn_meteorite():
                nonlocal next_meteorite_id
                mid = next_meteorite_id
                next_meteorite_id += 1
                meteorites.append(mid)

                def destroy():
                    # 到期或被全队共用的造物上限顶掉，只处理一次。
                    if mid not in meteorites:
                        return
                    meteorites.remove(mid)
                    if ctx.state is not None:
                        ctx.state.meteorites_active = min(METEORITE_LIMIT, len(meteorites))
                    _destruct_meteorite(ctx)

                ctx.schedule(ctx.frame + dur_frames, destroy)
                ctx.spawn_construct(f'meteorite.{mid}', dur_frames, destroy)
                # 登记后再更新计数：第 4 块登记时最早的一块已被顶掉。
                if ctx.state is not None:
                    ctx.state.meteorites_active = len(meteorites)

            # priority=2：排在同帧战技初始命中之后（同 gcsim）。
            ctx.schedule(execution.start + hitmark, spawn_meteorite, priority=2)
            return

        if key == 'burst':
            construct_limit = parse_non_negative_int(ctx.action_params, 'construct_limit', BURST_MAX_WALLS)
            if construct_limit <= 0:
                return
            burst_level = DEFINITION.action_level(ctx.world, 'combat3')
            base_dur = float(DEFINITION.named_parameter('wall_duration', burst_level))
            cons = _cons(ctx)
            dur_seconds = base_dur + (C6_WALL_BONUS_SECONDS if cons >= 6 else 0.0)
            dur_frames = int(round(dur_seconds * 60))

            def spawn_walls():
                nonlocal next_wall_id
                wid = next_wall_id
                next_wall_id += 1
                active_walls.add(wid)
                if ctx.state is not None:
                    ctx.state.wall_active = True

                def on_wall_expire(target_id=wid):
                    active_walls.discard(target_id)
                    if ctx.state is not None and not active_walls:
                        ctx.state.wall_active = False

                ctx.schedule(ctx.frame + dur_frames, on_wall_expire)
                for index in range(construct_limit):
                    ctx.spawn_construct(f'wall.{wid}.{index}', dur_frames, limited=False)

                if cons >= 1:
                    max_ticks = C1_MAX_TICKS_C6 if cons >= 6 else C1_MAX_TICKS

                    def c1_tick(tick_num: int):
                        if not active_walls or tick_num > max_ticks:
                            return
                        ctx.run_effects(
                            ActionEffects(applied_effects=[c1_effect(ctx.world.active_index, C1_BUFF_DURATION)]),
                            C1_NAME,
                        )
                        record_rule('c1', True, f'{C1_NAME}：场上角色暴击率提升 10%',
                                    tick=tick_num, target_index=ctx.world.active_index)
                        ctx.schedule(ctx.frame + C1_TICK_INTERVAL_FRAMES, lambda n=tick_num + 1: c1_tick(n))

                    ctx.schedule(ctx.frame + C1_TICK_INTERVAL_FRAMES, lambda: c1_tick(1))

            ctx.schedule(execution.start + BURST_START_FRAME, spawn_walls)

    def after_switch(ctx):
        # 切人后清除尚未触发的突破四崩毁任务（对应 gcsim QueueCharTask）。
        ctx.version('a4_collapse')

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key == 'skill':
            if id(execution) not in done_particles:
                done_particles[id(execution)] = execution
                count = 4 if ctx.random() < SKILL_PARTICLE_BONUS_CHANCE else SKILL_PARTICLE_BASE
                ctx.particles(count, 'geo')
        elif source.key == 'burst_wave':
            if _cons(ctx) >= 4 and id(execution) not in c4_awarded:
                c4_awarded[id(execution)] = execution
                ctx.run_effects(
                    ActionEffects(energy_events=[EnergyEvent(
                        kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY_PER_ENEMY, reason=C4_NAME,
                    )]),
                    C4_NAME,
                )
                record_rule('c4', True, f'{C4_NAME}：震荡波命中敌人恢复 {C4_ENERGY_PER_ENEMY} 点能量')

    def expire_state(ctx, key, target):
        name = key.removeprefix('travelergeo.')
        if not key.startswith('travelergeo.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=NORMAL_COUNT,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        after_switch=after_switch,
        resolved=resolved,
        expire_state=expire_state,
    )
