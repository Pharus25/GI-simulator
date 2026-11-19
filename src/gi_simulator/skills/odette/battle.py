"""奥黛塔的时间相关特例：倒影舞步节奏、华彩转移、破晓终奏映射、辉映同步、四命延迟与到期。"""
from fractions import Fraction

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from gi_simulator.skills.stellar import current_radiance
from .definition import (SKILL_SUMMON_FRAME, BURST_SUMMON_FRAME, SKILL_FIRST_TICK, BURST_FIRST_TICK, PLUME_TO_WING,
                         WING_TO_PLUME, CODA_FINAL_FRAME, CODA_RESTART_DELAY, SPLENDOR_TICK_FRAMES, C4_DELAY_FRAMES)
from .mechanics import EXPIRY_KEYS, expire_in_place, transfer_in_place


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def resolve_action(state, key):
    """施放战技或爆发后六秒内、倒影在场时，再次施放元素战技即破晓终奏。"""
    if state is not None and key == 'skill' and state.recast_ready and state.double_active:
        return 'skill_recast'
    return key


def adjust_timing(ctx, key, previous, timing, origins):
    state = ctx.state
    if state is None:
        return
    sync_radiance(ctx)  # 命中段数取决于辉映，须与随后的动作解析读取同一状态
    if key == 'skill_recast' and _cons(ctx) >= 1:
        timing.hit_frames = [*timing.hit_frames, timing.hit_frames[-1]]  # 一命追加星烁与终奏同帧
    if key == 'double_tick' and state.upgraded and state.radiance != 'none':
        timing.hit_frames = [*timing.hit_frames, timing.hit_frames[-1]]


def sync_radiance(ctx):
    value = current_radiance(ctx)
    if ctx.state is not None and ctx.state.radiance != value:
        ctx.state.radiance = value


def prepare_inputs(ctx, execution):
    # 每次动作激活（含命中）同步奥黛塔的辉映，供本段星烁类型、二命减抗与修正使用。
    sync_radiance(ctx)


def start_moves(ctx, first_frame):
    version = ctx.version('double')

    def move():
        if not ctx.current('double', version) or not ctx.state.double_active:
            return
        done = ctx.state.next_move
        ctx.start_action('double_tick')
        ctx.schedule(ctx.frame + (PLUME_TO_WING if done == 'plume' else WING_TO_PLUME), move)
    ctx.schedule(first_frame, move)


def start_splendor(ctx, first_frame):
    if ctx.member.character.ascension < 1:
        return
    version = ctx.version('splendor')
    origin = Fraction(first_frame)

    def tick(n):
        if not ctx.current('splendor', version) or not ctx.state.double_active:
            return
        if ctx.active_id != ctx.owner and not transfer_in_place(ctx.state, _cons(ctx)):
            return
        ctx.schedule(int(origin + (n + 1) * Fraction(str(SPLENDOR_TICK_FRAMES))), lambda: tick(n + 1))
    ctx.schedule(first_frame, lambda: tick(0))


def sample_cast(ctx, execution):
    key = getattr(execution.action, 'key', '')
    start = execution.start
    if key == 'skill':
        start_moves(ctx, start + SKILL_SUMMON_FRAME + SKILL_FIRST_TICK)
        start_splendor(ctx, start + SKILL_SUMMON_FRAME)
    elif key == 'burst':
        refresh = ctx.state.double_active
        start_moves(ctx, start + BURST_SUMMON_FRAME + BURST_FIRST_TICK)
        if not refresh:
            start_splendor(ctx, start + BURST_SUMMON_FRAME)
    elif key == 'skill_recast':
        # 共舞期间倒影暂停，终奏后以拂羽重新开始。
        start_moves(ctx, start + CODA_FINAL_FRAME + CODA_RESTART_DELAY)


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return C4_DELAY_FRAMES if key.startswith('c4_') else None


def expire_state(ctx, key, target):
    name = key.removeprefix('odette.')
    if not key.startswith('odette.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    if name == 'double':
        ctx.version('double')
        ctx.version('splendor')
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, resolve_action=resolve_action, adjust_timing=adjust_timing,
                         prepare_inputs=prepare_inputs, sample_cast=sample_cast, followup_delay=followup_delay,
                         expire_state=expire_state, talent_categories={'skill_recast': 'skill'})
