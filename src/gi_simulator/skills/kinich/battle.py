"""基尼奇的时间相关特例：夜魂加持期间的动作映射、时间推移产点、死角区的角度模型、迴猎贯鳞炮锁面板与产球、
六命弹跳、龙息节奏与退场结束加持（参考 gcsim）。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .definition import (NIGHTSOUL_MAX, POINT_INTERVAL, BLIND_SPOT_DELAY, BLIND_SPOT_OFFSET, BLIND_SPOT_HALF_WIDTH,
                         LOOP_TRAVEL, ANGULAR_SPEED, LOOP_SHOT_POSITION_FRAMES, CANNON_BLIND_SPOT_DELAY, C6_TRAVEL,
                         BREATH_FIRST, BREATH_INTERVALS, BREATH_COUNT, PARTICLE_COUNT, BLIND_SPOT_POINTS)
from gi_simulator.skills.nightsoul import emit_generated
from .mechanics import EXPIRY_KEYS, CANNONS, LOOP_SHOTS, exit_blessing, expire_in_place, gain_nightsoul, record_rule

DIRECTION = -1  # gcsim 环绕射击的默认方向
NORMAL_COUNT = 3
LOOP_COUNT = 2


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _norm360(angle):
    return angle % 360


def _norm180(angle):
    return (angle + 180) % 360 - 180


def enters_blind_spot(position, blind, direction=DIRECTION, travel=LOOP_TRAVEL):
    """本次环绕射击（从 ``position`` 沿 ``direction`` 转 ``travel`` 度）是否进入以 ``blind`` 为中心 ±35° 的死角区；
    返回进入时的边界角度，不进入时为 None（gcsim NextMoveIsInBlindSpot）。"""
    if blind is None:
        return None
    lower, upper = _norm360(position), _norm360(position + direction * travel)
    blind_lower, blind_upper = _norm360(blind - BLIND_SPOT_HALF_WIDTH), _norm360(blind + BLIND_SPOT_HALF_WIDTH)
    if direction == -1:
        lower, upper = upper, lower
        blind_lower, blind_upper = blind_upper, blind_lower

    def inside(angle):
        return lower <= angle <= upper if lower < upper else angle >= lower or angle <= upper
    if inside(blind_lower):
        return blind_lower
    if inside(blind_upper):
        return blind_upper
    return None


def resolve_action(state, key):
    """夜魂加持期间普攻为环绕射击（两段交替），战技在夜魂值满时为迴猎贯鳞炮；不能重击与下落攻击（gcsim）。
    普攻段数按 6 计数（3 段普攻与 2 段环绕射击的公倍数），再折算成各自的段。"""
    blessing = state is not None and state.blessing
    if key.startswith('normal_attack_') and key[14:].isdigit():
        n = int(key[14:])
        return f'loop_shot_{(n - 1) % LOOP_COUNT + 1}' if blessing else f'normal_attack_{(n - 1) % NORMAL_COUNT + 1}'
    if not blessing:
        return key
    if key in ('skill', 'skill_hold'):
        if state.nightsoul < NIGHTSOUL_MAX:
            raise ValueError(f"Kinich can fire Scalespiker Cannon only with {NIGHTSOUL_MAX} Nightsoul points, "
                             f"has {state.nightsoul:g}")
        return 'cannon' if key == 'skill' else 'cannon_hold'
    if key in ('charged_attack', 'low_plunge', 'high_plunge', 'plunge_collision'):
        raise ValueError(f"Kinich cannot use {key} during Nightsoul's Blessing")
    return key


def coordinated_variant(state):
    return 'blessing' if state is not None and state.blessing else None


def battle_adapter():
    spot = {'position': 0., 'blind': None, 'particles': False}

    def create_blind_spot(ctx):
        side = 1 if ctx.random() >= .5 else -1
        spot['blind'] = _norm360(spot['position'] + side * BLIND_SPOT_OFFSET)
        ctx.log('kinich_blind_spot', angle=spot['blind'], position=spot['position'])

    def start_blessing(ctx):
        """进入夜魂加持：每 30 帧产生 1 点夜魂值，21 帧后产生死角区。"""
        version = ctx.version('blessing')
        spot['particles'] = False

        def tick():
            if not ctx.current('blessing', version) or not ctx.state.blessing:
                return
            emit_generated(ctx, gain_nightsoul(ctx.state, 1))
            ctx.schedule(ctx.frame + POINT_INTERVAL, tick)
        ctx.schedule(ctx.frame + POINT_INTERVAL, tick)
        ctx.schedule(ctx.frame + BLIND_SPOT_DELAY,
                     lambda: ctx.current('blessing', version) and create_blind_spot(ctx))

    def end_blessing(ctx):
        exit_blessing(ctx.state)
        spot['blind'] = None
        ctx.version('blessing')
        ctx.state_event(StateEvent(source_id=ctx.owner, key='kinich.blessing', operation='clear'))
        record_rule('blessing', True, '夜魂加持结束')

    def loop_shot(ctx, execution, key):
        boundary = enters_blind_spot(spot['position'], spot['blind'])
        if boundary is not None:
            delay = int(abs(_norm180(boundary - spot['position'])) / ANGULAR_SPEED)

            def enter():
                gained = gain_nightsoul(ctx.state, BLIND_SPOT_POINTS)
                spot['blind'] = None
                record_rule('blind_spot', True, '进入死角区：产生夜魂值', nightsoul=ctx.state.nightsoul)
                emit_generated(ctx, gained)
            ctx.schedule(execution.start + delay, enter)

        def move():
            spot['position'] = _norm360(spot['position'] + DIRECTION * LOOP_TRAVEL)
        ctx.schedule(execution.start + LOOP_SHOT_POSITION_FRAMES[key], move)

    def breath(ctx, step):
        ctx.start_action('dragon_breath')
        if step < BREATH_COUNT:
            interval = BREATH_INTERVALS[ctx.random() >= .5]
            ctx.schedule(ctx.frame + interval, lambda: breath(ctx, step + 1))

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if execution.actor != ctx.owner:
            return
        if key in ('skill', 'skill_hold'):
            start_blessing(ctx)
        elif key in CANNONS:
            # gcsim：出手后一帧消耗夜魂值（锁面板见帧表 snapshot_frame），之后产生新的死角区。
            version = ctx.version('blessing_spot')
            ctx.schedule(ctx.frame + CANNON_BLIND_SPOT_DELAY[key],
                         lambda: ctx.current('blessing_spot', version) and ctx.state.blessing and create_blind_spot(ctx))
        elif key in LOOP_SHOTS:
            loop_shot(ctx, execution, key)
        elif key == 'burst':
            ctx.schedule(execution.start + BREATH_FIRST, lambda: breath(ctx, 1))

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key not in ('cannon', 'c6_bounce'):
            return
        if not spot['particles']:
            spot['particles'] = True
            ctx.particles(PARTICLE_COUNT, 'dendro')
        if source.key == 'cannon' and _cons(ctx) >= 6:
            ctx.schedule(ctx.frame + C6_TRAVEL, lambda: ctx.start_action('c6_bounce', snapshot=execution.frozen()))

    def expire_state(ctx, key, target):
        name = key.removeprefix('kinich.')
        if not key.startswith('kinich.') or name not in EXPIRY_KEYS:
            return False
        if name == 'blessing':
            exit_blessing(ctx.state)
            spot['blind'] = None
            ctx.version('blessing')
            record_rule('blessing', True, '夜魂加持到期')
        else:
            expire_in_place(ctx.world, name)
        return True

    def before_switch(ctx):
        if ctx.state is not None and ctx.state.blessing and ctx.active_id == ctx.owner:
            end_blessing(ctx)

    return BattleAdapter(normal_count=NORMAL_COUNT * LOOP_COUNT, resolve_action=resolve_action,
                         coordinated_variant=coordinated_variant, sample_cast=sample_cast, resolved=resolved,
                         expire_state=expire_state, before_switch=before_switch,
                         talent_categories={'cannon': 'skill', 'cannon_hold': 'skill', 'loop_shot_1': 'skill',
                                            'loop_shot_2': 'skill'})
