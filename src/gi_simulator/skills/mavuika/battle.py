"""玛薇卡的时间相关特例：驰轮车动作映射、驰轮车重击、夜魂值持续消耗、焚曜之环节奏、「基扬戈兹」衰减、产球与退场。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import category
from gi_simulator.models.actions import ActionEffects
from gi_simulator.skills.nightsoul import consumed
from . import flamestrider
from .definition import (DEFINITION, SUNFELL_FRAME, DRAIN_INTERVAL, RING_DRAIN, BIKE_DRAIN, BIKE_CHARGE_DRAIN,
                         BURST_NIGHTSOUL, BURST_NIGHTSOUL_FRAME,
                         RING_INTERVAL_FRAMES, PARTICLE_GATE_FRAMES, PARTICLES, A4_STEPS, CRUCIBLE_FRAME,
                         BURST_THRESHOLD, SPIRIT_NAME)
from .mechanics import (ID, EXPIRY_KEYS, consume_nightsoul, enter_or_regenerate, exit_blessing, expire_in_place,
                        record_rule, state_event)


# gcsim bikeJumpFrames：驰轮车行走中跳跃 42 帧，第 16 帧可接低空下落（坠地冲击）。
BIKE_JUMP_FRAMES = 42
BIKE_JUMP_PLUNGE_FRAMES = 16
BIKE_ACTIONS = {'charged_attack': 'bike_charged', 'dash': 'bike_dash', 'high_plunge': 'bike_high_plunge'}
# gcsim skill[recast=1]：再次施放冷却 60 帧（skillRecastCD）。长按战技在第 24 帧、驰轮车中点按刷新在施放时也开始这段
# 冷却。切到驰轮车的帧数在 timings.json（skillRecastFramesToBike），切回焚曜之环用下面的帧数（skillRecastFramesToRing）。
RECAST_COOLDOWN = 60
RECAST_HOLD_DELAY = 24
RECAST_TO_RING_FRAMES = 38
RECAST_TO_RING_TRANSITIONS = {'normal': 27.0, 'charged': 28.0, 'skill': 28.0, 'burst': 28.0, 'dash': 37.0,
                              'swap': 24.0}


def burst_resource(ctx, key):
    return (SPIRIT_NAME, BURST_THRESHOLD, ctx.state.spirit) if key == 'burst' else None


def resolve_action(state, key):
    """驰轮车夜魂加持期间普攻、重击、冲刺、高空下落改为驰轮车普攻（五段）、重击、冲刺、坠地冲击；普通状态只有四段，
    第五次普攻重新从第一段开始。低空下落只要处于夜魂加持即为坠地冲击（gcsim 不检查形态）。"""
    if key in BIKE_ACTIONS and state is not None and state.blessing and state.form == 'bike':
        return BIKE_ACTIONS[key]
    if key == 'low_plunge' and state is not None and state.blessing:
        return 'bike_low_plunge'
    if key.startswith('normal_attack_'):
        n = int(key.rsplit('_', 1)[1])
        if state is not None and state.blessing and state.form == 'bike':
            return f'bike_attack_{n}'
        return 'normal_attack_1' if n == 5 else key
    return key


def run(ctx, effects):
    if effects.emitted_events or effects.state_events:
        ctx.run_effects(effects, '夜魂值消耗')


def start_ring(ctx, memory):
    version = ctx.version('ring')

    def tick():
        if not ctx.current('ring', version) or not ctx.state.blessing or ctx.state.form != 'ring':
            return
        memory['ring_at'] = ctx.frame
        ctx.start_action('ring')
        ctx.schedule(ctx.frame + RING_INTERVAL_FRAMES, tick)
    ctx.schedule(ctx.frame + RING_INTERVAL_FRAMES, tick)


def start_a4(ctx, first=SUNFELL_FRAME + 60):
    """``first``：距现在的首次衰减帧数（默认按施放时调用；坠日斩命中时调用为 60）。"""
    version = ctx.version('a4')

    def decay():
        if not ctx.current('a4', version) or not ctx.state.a4_steps:
            return
        ctx.state.a4_steps -= 1
        if ctx.state.a4_steps:
            ctx.schedule(ctx.frame + 60, decay)
    ctx.state.a4_steps = A4_STEPS
    # 「基扬戈兹」在坠日斩命中（施放后第 106 帧）时开始，之后每秒降低一次（gcsim）。
    ctx.schedule(ctx.frame + first, decay)


def schedule_burst(ctx):
    """gcsim Burst：施放时消耗战意并切为驰轮车；第 87 帧获得 10 点夜魂值（未处于加持时进入），第 105 帧进入死生之炉
    （此前夜魂值照常消耗），第 106 帧「基扬戈兹」开始（先于同帧的坠日斩命中）。"""
    ctx.state.burst_deferred = True
    version = ctx.version('burst')

    def nightsoul():
        if ctx.current('burst', version):
            effects = ActionEffects()
            enter_or_regenerate(ctx.state, effects, BURST_NIGHTSOUL)
            run(ctx, effects)

    def crucible():
        if ctx.current('burst', version) and ctx.active_id == ctx.owner:
            ctx.state.crucible = True
            record_rule('crucible', True, '进入死生之炉')

    def a4():
        if ctx.current('burst', version) and ctx.member.character.ascension >= 4:
            start_a4(ctx, 60)
    ctx.schedule(ctx.frame + BURST_NIGHTSOUL_FRAME, nightsoul)
    ctx.schedule(ctx.frame + CRUCIBLE_FRAME, crucible)
    ctx.schedule(ctx.frame + SUNFELL_FRAME, a4)


def normal_count_for(state):
    """驰轮车夜魂加持中普攻五段，否则四段。"""
    return 5 if state is not None and state.blessing and state.form == 'bike' else 4


def end_blessing(ctx):
    """gcsim ``exitNightsoul``：驰轮车普攻进行中结束加持时，普攻接着第 min(4, 下一段) 段，否则重新从第一段开始。"""
    foreground = ctx.foreground
    attacking = (ctx.state.form == 'bike' and foreground is not None and foreground.actor == ctx.owner
                 and foreground.key.startswith('bike_attack_') and ctx.frame <= foreground.end)
    ctx.set_normal_step(min(3, ctx.normal_step % 5) if attacking else 0)


def make_state_event(start_drain, memory):
    def state_event(ctx, event):
        if event.key == 'mavuika.blessing' and event.operation == 'clear':
            end_blessing(ctx)
            return True
        if event.operation != 'activate':
            return False
        if event.key == 'mavuika.blessing':
            start_drain(ctx)
        elif event.key == 'mavuika.ring':
            start_ring(ctx, memory)
        elif event.key == 'mavuika.a4':
            start_a4(ctx)
        else:
            return False
        return True
    return state_event


def make_resolved(memory):
    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key == 'ring':
            memory['ring_resolved'] = ctx.frame
        if source.key == 'skill' and ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
            ctx.particles(PARTICLES, 'pyro')
    return resolved


def expire_state(ctx, key, target):
    name = key.removeprefix('mavuika.')
    if not key.startswith('mavuika.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


BIKE_CHARGE_PARAMS = frozenset({'hold', 'final', 'buffered'})
BIKE_DASH_PARAMS = frozenset({'travel', 'collision', 'charge_cancel'})


def battle_adapter():
    # 每场战斗一个实例。ca：进行中的驰轮车重击（gcsim ChargeState）；drain_start：夜魂值消耗计时的起点；
    # charge_until：玛薇卡自己的重击状态在该帧结束（切人等不经过动作的结束）；background：下一个后台重击动作的命中；
    # last_ca：最近一次重击（冲刺取消的锁定按它判断）；charge_cancel：上一次驰轮车冲刺要求以重击取消。
    # ring_at / ring_resolved：最近一次焚曜之环攻击开始、命中结算的帧。
    memory = {'ca': None, 'last_ca': None, 'drain_start': 0, 'charge_until': None, 'background': [],
              'charge_cancel': False, 'ring_at': None, 'ring_resolved': None}

    def end_charge(ctx):
        ca = memory['ca']
        if ca is not None:
            ca.ended = ctx.frame
        memory['ca'] = None

    def charging(ctx):
        """当前处于重击状态（gcsim 的 Player.CurrentState，作用于全队）：最近的动作是重击且动画未结束。"""
        foreground = ctx.foreground
        if foreground is None or category(foreground.key) != 'charged' or ctx.frame > foreground.end:
            return False
        until = memory['charge_until']
        return not (foreground.actor == ctx.owner and until is not None and ctx.frame >= until)

    def start_drain(ctx):
        version = ctx.version('blessing')
        memory['drain_start'] = ctx.frame

        def drain(deferrals=0):
            if not ctx.current('blessing', version) or not ctx.state.blessing:
                return
            if memory['ring_at'] == ctx.frame and memory['ring_resolved'] != ctx.frame and deferrals < 4:
                # gcsim：同一帧的焚曜之环任务排入较早，先命中并消耗 3 点，再执行夜魂值消耗；本项目焚曜之环的命中
                # 在开始之后另行排入，把这次消耗推迟到命中结算之后（同帧重新排入，命中排在前面）。
                ctx.schedule(ctx.frame, lambda: drain(deferrals + 1))
                return
            effects = ActionEffects()
            amount = RING_DRAIN
            if ctx.state.form == 'bike':
                amount = BIKE_DRAIN + (BIKE_CHARGE_DRAIN if charging(ctx) else 0)
            consume_nightsoul(ctx.state, effects, amount)
            run(ctx, effects)
            if ctx.state.blessing:
                ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)
        ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)

    def nightsoul_frames(ctx):
        state = ctx.state
        crucible = None
        if state.crucible and memory.get('burst_at') is not None:
            crucible = memory['burst_at'] + CRUCIBLE_FRAME + round(
                DEFINITION.named_parameter('crucible_duration', state.burst_level) * 60)
        return flamestrider.nightsoul_frames(state.nightsoul, ctx.frame, memory['drain_start'], crucible)

    def previous_action(ctx):
        foreground = ctx.foreground
        # gcsim 的动作状态持续到动画结束那一帧（含）。
        if foreground is None or foreground.actor != ctx.owner or ctx.frame > foreground.end:
            return None
        kind = ('normal' if foreground.key.startswith('bike_attack_') else 'dash' if foreground.key == 'bike_dash'
                else category(foreground.key))
        return kind, foreground.key, foreground.start

    def exhaust(ctx):
        # gcsim：终结前夜魂值将耗尽时，在预计帧一次消耗全部夜魂值并结束加持。
        state = ctx.state
        if not state.blessing:
            return
        effects = ActionEffects()
        used, state.nightsoul = state.nightsoul, 0.0
        consumed(effects, ID, used)
        exit_blessing(state, effects)
        run(ctx, effects)

    def after_segment(ctx, ca, segment):
        if segment.nightsoul_exit is not None:
            ctx.schedule(segment.nightsoul_exit, lambda: exhaust(ctx))
        if segment.final_at is not None:
            src = ca.src

            def landed():
                if memory['ca'] is ca and ca.src == src:
                    end_charge(ctx)
            ctx.schedule(segment.final_at, landed)

    def auto_final(ctx, ca, src):
        # gcsim：未续转、未被中断时，在本段结束的下一帧开始终结。
        if memory['ca'] is not ca or ca.src != src:
            return
        segment = flamestrider.final(ca, ctx.frame, 0, 0, nightsoul_frames(ctx))
        spins = [frame for frame, kind in segment.hits if kind == 'cyclic']
        if spins:
            memory['background'] = [(frame - ctx.frame, 'cyclic') for frame in spins]
            ctx.start_action('bike_spin')
        if segment.nightsoul_exit is not None:
            ctx.schedule(segment.nightsoul_exit, lambda: exhaust(ctx))

        def land():
            # 终结时玛薇卡须在场、仍是同一次重击并处于驰轮车形态（gcsim）。
            if ctx.active_id != ctx.owner or memory['ca'] is not ca or ca.src != src or ctx.state.form != 'bike':
                return
            end_charge(ctx)
            memory['background'] = [(0, 'final')]
            ctx.start_action('bike_final')
        ctx.schedule(segment.final_at, land)

    def adjust_timing(ctx, key, previous, timing, origins):
        state = ctx.state
        if key == 'burst':
            memory['burst_at'] = ctx.frame
            schedule_burst(ctx)
            return
        if key == 'skill_recast':
            recast(ctx, timing, origins)
            return
        if key == 'skill_hold':
            ctx.cooldown('skill_recast', ctx.frame + RECAST_HOLD_DELAY + RECAST_COOLDOWN)
        elif key == 'skill' and state is not None and state.blessing and state.form == 'bike':
            ctx.cooldown('skill_recast', ctx.frame + RECAST_COOLDOWN)
        if key in ('bike_spin', 'bike_final'):
            hits, memory['background'] = memory['background'], []
            timing.hit_frames = [float(frame) for frame, _ in hits]
            timing.duration_frames = 0.0
            state.charge_hits = [kind for _, kind in hits]
            return
        if key == 'bike_dash':
            dash(ctx, timing)
            return
        if (key == 'jump' and previous == 'walk' and state is not None and state.blessing and state.form == 'bike'
                and origins.get('duration_frames') == 'builtin'):
            # gcsim：驰轮车行走中跳跃为驰轮车跳跃（42 帧，第 16 帧可接坠地冲击）。
            timing.duration_frames = float(BIKE_JUMP_FRAMES)
            timing.transition_frames = {'low_plunge': float(BIKE_JUMP_PLUNGE_FRAMES)}
            return
        if key == 'charged_attack' and memory['charge_cancel']:
            raise ValueError('Mavuika can only cancel a dash with a Flamestrider charged attack')
        if key != 'bike_charged':
            return
        params = ctx.action_params
        buffered = params.get('buffered', flamestrider.MAX_BUFFERED)
        nightsoul = nightsoul_frames(ctx)
        ca = memory['ca']
        previous = previous_action(ctx)
        if ca is not None:
            skipped = 0
        elif memory['charge_cancel'] and previous is not None and previous[0] == 'dash':
            skipped = flamestrider.MAX_BUFFERED  # gcsim：冲刺取消时总是省略完整前摇（不受 buffered 限制）
        else:
            skipped = flamestrider.windup_skip(previous, ctx.frame, buffered)
        memory['charge_cancel'] = False
        ca, segment = flamestrider.segment(ca, ctx.frame, params, skipped, nightsoul)
        memory['ca'], memory['last_ca'], memory['charge_until'] = ca, ca, None
        hits = sorted(segment.hits, key=lambda hit: hit[0])
        timing.hit_frames = [float(frame - ctx.frame) for frame, _ in hits]
        state.charge_hits = [kind for _, kind in hits]
        timing.duration_frames = float(segment.animation - ctx.frame)
        timing.transition_frames = {k: float(v - ctx.frame) for k, v in segment.release.items()}
        after_segment(ctx, ca, segment)
        if segment.auto_final is not None:
            src = ca.src
            ctx.schedule(segment.auto_final, lambda: auto_final(ctx, ca, src))

    def recast(ctx, timing, origins):
        """再次施放须在夜魂加持中、战技冷却时（战技可用时 gcsim 报错）；从驰轮车切回焚曜之环时动作较长。"""
        state = ctx.state
        if state is None or not state.blessing:
            raise ValueError("Mavuika skill_recast requires Nightsoul's Blessing")
        if not ctx.on_cooldown('skill'):
            raise ValueError('Mavuika skill_recast requires the Elemental Skill on cooldown; use skill instead')
        if state.form == 'bike' and origins.get('duration_frames') == 'builtin':
            timing.duration_frames = float(RECAST_TO_RING_FRAMES)
            timing.transition_frames = dict(RECAST_TO_RING_TRANSITIONS)

    def dash(ctx, timing):
        params = ctx.action_params
        if params.get('charge_cancel', 0) and flamestrider.lockout(memory['last_ca'], ctx.frame):
            # gcsim：重击转到锁定角度时不能冲刺取消，按普通冲刺处理。
            params['charge_cancel'] = 0
            record_rule('charge_cancel', False, '驰轮车重击处于锁定角度，不能冲刺取消重击')
        memory['charge_cancel'] = bool(params.get('charge_cancel', 0))
        hit, release = flamestrider.dash(params)
        timing.hit_frames = [] if hit is None else [float(hit)]
        timing.duration_frames = float(flamestrider.DASH_FRAMES)
        timing.transition_frames = {k: float(v) for k, v in release.items()}

    def hold_action(ctx, execution, next_category):
        # 不延长动作，只记录重击状态的结束：接重击为续转，接其他动作时这次重击结束（gcsim OnRemoved）。
        key = getattr(execution.action, 'key', '')
        if key == 'bike_charged':
            memory['charge_until'] = ctx.frame
            if next_category != 'charged':
                end_charge(ctx)
        elif key == 'bike_dash' and memory['charge_cancel'] and next_category != 'charged':
            raise ValueError('Mavuika must perform a Flamestrider charged attack after a charge-cancelled dash')
        return None

    def before_switch(ctx):
        """退场时死生之炉解除；夜魂加持中的驰轮车切回焚曜之环（gcsim ``exitBike``），焚曜之环重新开始计时。"""
        state = ctx.state
        if state is None or ctx.active_id != ctx.owner:
            return
        if state.crucible:
            state.crucible = False
            ctx.invalidate_state('mavuika.crucible')
        if state.blessing and state.form == 'bike':
            state.form = 'ring'
            effects = ActionEffects()
            state_event(effects, 'ring', operation='activate')
            record_rule('form', True, '退场时驰轮车切回焚曜之环', form='ring')
            ctx.run_effects(effects, '焚曜之环')

    return BattleAdapter(normal_count=5, normal_count_for=normal_count_for, resolve_action=resolve_action, state_event=make_state_event(start_drain, memory),
                         resolved=make_resolved(memory), before_switch=before_switch, expire_state=expire_state,
                         adjust_timing=adjust_timing, hold_action=hold_action, burst_resource=burst_resource,
                         # 夜魂值提前耗尽时重击变为普通重击，参数同 gcsim 一样忽略，不致整段手法报错。
                         action_params={'bike_charged': BIKE_CHARGE_PARAMS, 'charged_attack': BIKE_CHARGE_PARAMS,
                                        'bike_dash': BIKE_DASH_PARAMS, 'dash': BIKE_DASH_PARAMS},
                         talent_categories={**{f'bike_attack_{n}': 'normal' for n in range(1, 6)}, 'ring': 'skill',
                                            'skill_recast': 'skill'})
