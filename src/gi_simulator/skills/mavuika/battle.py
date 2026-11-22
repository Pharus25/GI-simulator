"""玛薇卡的时间相关特例：驰轮车动作映射、夜魂值持续消耗、焚曜之环节奏、「基扬戈兹」衰减、产球与退场。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from .definition import (SUNFELL_FRAME, DRAIN_INTERVAL, RING_DRAIN, BIKE_DRAIN, RING_INTERVAL_FRAMES, PARTICLE_GATE_FRAMES, PARTICLES,
                         A4_STEPS)
from .mechanics import EXPIRY_KEYS, consume_nightsoul, expire_in_place


def resolve_action(state, key):
    """驰轮车夜魂加持期间普攻改为驰轮车普攻（五段）；普通状态只有四段，第五次普攻重新从第一段开始。"""
    if key.startswith('normal_attack_'):
        n = int(key.rsplit('_', 1)[1])
        if state is not None and state.blessing and state.form == 'bike':
            return f'bike_attack_{n}'
        return 'normal_attack_1' if n == 5 else key
    return key


def run(ctx, effects):
    if effects.emitted_events or effects.state_events:
        ctx.run_effects(effects, '夜魂值消耗')


def start_drain(ctx):
    version = ctx.version('blessing')

    def drain():
        if not ctx.current('blessing', version) or not ctx.state.blessing:
            return
        effects = ActionEffects()
        consume_nightsoul(ctx.state, effects, BIKE_DRAIN if ctx.state.form == 'bike' else RING_DRAIN)
        run(ctx, effects)
        if ctx.state.blessing:
            ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)
    ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)


def start_ring(ctx):
    version = ctx.version('ring')

    def tick():
        if not ctx.current('ring', version) or not ctx.state.blessing or ctx.state.form != 'ring':
            return
        ctx.start_action('ring')
        ctx.schedule(ctx.frame + RING_INTERVAL_FRAMES, tick)
    ctx.schedule(ctx.frame + RING_INTERVAL_FRAMES, tick)


def start_a4(ctx):
    version = ctx.version('a4')

    def decay():
        if not ctx.current('a4', version) or not ctx.state.a4_steps:
            return
        ctx.state.a4_steps -= 1
        if ctx.state.a4_steps:
            ctx.schedule(ctx.frame + 60, decay)
    ctx.state.a4_steps = A4_STEPS
    # 「基扬戈兹」在坠日斩命中（施放后第 106 帧）时开始，之后每秒降低一次（gcsim）。
    ctx.schedule(ctx.frame + SUNFELL_FRAME + 60, decay)


def state_event(ctx, event):
    if event.operation != 'activate':
        return False
    if event.key == 'mavuika.blessing':
        start_drain(ctx)
    elif event.key == 'mavuika.ring':
        start_ring(ctx)
    elif event.key == 'mavuika.a4':
        start_a4(ctx)
    else:
        return False
    return True


def resolved(ctx, execution, skill):
    source = skill.source
    if (source is not None and source.character_id == ctx.owner and source.key == 'skill'
            and ctx.ready('particles')):
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        ctx.particles(PARTICLES, 'pyro')


def before_switch(ctx):
    """死生之炉在退场时解除。"""
    if ctx.state is not None and ctx.state.crucible and ctx.active_id == ctx.owner:
        ctx.state.crucible = False
        ctx.invalidate_state('mavuika.crucible')


def expire_state(ctx, key, target):
    name = key.removeprefix('mavuika.')
    if not key.startswith('mavuika.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, resolve_action=resolve_action, state_event=state_event, resolved=resolved,
                         before_switch=before_switch, expire_state=expire_state,
                         talent_categories={**{f'bike_attack_{n}': 'normal' for n in range(1, 6)}, 'ring': 'skill'})
