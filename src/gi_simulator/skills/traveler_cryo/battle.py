"""旅行者（冰）的时间相关特例：栗烈寒星周期/协同冰晶、聚冰成锋第 36 帧生成投矛、辉映同步与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.skills import stellar
from gi_simulator.skills.traveler import BASIC_ATTACKS, NORMAL_COUNT
from .definition import (
    BURST_SPAWN_FRAME, BURST_TICK_HITMARKS, BURST_TRAVEL_DEFAULT, DEFINITION,
    SKILL_FIRST_TICK_DELAY, SKILL_INTERVAL, SKILL_SSC_DELAY, SKILL_SSC_ICD_FRAMES,
    SKILL_TICK_OFFSETS, SKILL_TRAVEL_DEFAULT,
)
from .mechanics import EXPIRY_KEYS, expire_in_place
from .models import TravelerCryoInputs

TALENT_CATEGORIES = {
    'crystal_tick': 'skill',
    'crystal_pair': 'skill',
    'javelin': 'burst',
}


def sync_radiance(ctx):
    value = stellar.current_radiance(ctx)
    if ctx.state is not None and ctx.state.radiance != value:
        ctx.state.radiance = value


def battle_adapter():
    running = {
        'skill_travel': SKILL_TRAVEL_DEFAULT,
        'burst_travel': BURST_TRAVEL_DEFAULT,
    }

    def adjust_timing(ctx, key, previous, timing, origins):
        state = ctx.state
        if state is None:
            return
        sync_radiance(ctx)
        if key == 'crystal_tick':
            travel = running['skill_travel']
            timing.hit_frames = [float(travel)]
            timing.snapshot_frame = 0.0
        elif key == 'crystal_pair':
            travel = running['skill_travel']
            timing.hit_frames = [float(offset + travel) for offset in SKILL_TICK_OFFSETS]
            timing.hit_snapshot_frames = {i: float(offset) for i, offset in enumerate(SKILL_TICK_OFFSETS)}
        elif key == 'javelin':
            travel = running['burst_travel']
            base_hits = int(DEFINITION.named_parameter('burst_hits', 10))
            extra_hits = int(DEFINITION.named_parameter('burst_extra_hits', 10))
            max_stacks = int(DEFINITION.named_parameter('burst_max_stacks', 10))
            hits = base_hits + (extra_hits if state.frostglow >= max_stacks else 0)
            timing.hit_frames = sorted(float(offset + travel) for offset in BURST_TICK_HITMARKS[:hits])
            timing.snapshot_frame = 0.0
        elif key == 'charged_attack':
            if state.true_moon_enabled and state.icepoint >= 3 and state.skill_active and state.true_moon_ready:
                if state.radiance == 'none':
                    timing.icd_group = 'travelercryo.enhanced_ca'
                    timing.aura_units = 1.0
                else:
                    timing.aura_units = 0.0

    def prepare_inputs(ctx, execution):
        sync_radiance(ctx)
        if getattr(execution.action, 'key', '') == 'burst':
            ctx.world.character_inputs[ctx.owner] = TravelerCryoInputs(defer_burst_spawn=True)

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        start = execution.start
        if key == 'skill':
            running['skill_travel'] = int(execution.action.params.get('travel', SKILL_TRAVEL_DEFAULT))
            version = ctx.version('skill_ticker')

            def tick():
                if not ctx.current('skill_ticker', version) or not ctx.state.skill_active:
                    return
                sync_radiance(ctx)
                if ctx.state.radiance != 'stellar_conduct':
                    ctx.start_action('crystal_pair')
                ctx.schedule(ctx.frame + SKILL_INTERVAL, tick)

            ctx.schedule(start + SKILL_FIRST_TICK_DELAY, tick)
        elif key == 'burst':
            running['burst_travel'] = int(execution.action.params.get('travel', BURST_TRAVEL_DEFAULT))
            ctx.schedule(start + BURST_SPAWN_FRAME, lambda: ctx.start_action('javelin'))

    def resolved(ctx, execution, skill):
        state = ctx.state
        if state is None or not state.skill_active:
            return
        # 重击·真月在辉映下改为星烁反应伤害，但仍是重击命中，同样触发协同冰晶（gcsim naCaPlungeCB）
        if execution.actor != ctx.owner or getattr(execution.action, 'key', '') not in BASIC_ATTACKS:
            return
        sync_radiance(ctx)
        if state.radiance != 'stellar_conduct' or not ctx.ready('skill_ssc_icd'):
            return
        ctx.gate('skill_ssc_icd', SKILL_SSC_ICD_FRAMES, inclusive=True)
        ctx.schedule(ctx.frame + SKILL_SSC_DELAY, lambda: ctx.start_action('crystal_tick') if state.skill_active else None)

    def expire_state(ctx, key, target):
        if not key.startswith('travelercryo.'):
            return False
        name = key.removeprefix('travelercryo.')
        if name not in EXPIRY_KEYS and not name.startswith('c2.'):
            return False
        expire_in_place(ctx.world, name)
        if name == 'skill':
            ctx.version('skill_ticker')
        return True

    return BattleAdapter(
        normal_count=NORMAL_COUNT,
        adjust_timing=adjust_timing,
        prepare_inputs=prepare_inputs,
        sample_cast=sample_cast,
        resolved=resolved,
        expire_state=expire_state,
        talent_categories=TALENT_CATEGORIES,
        action_params={
            'skill': frozenset({'travel'}),
            'burst': frozenset({'travel'}),
        },
    )
