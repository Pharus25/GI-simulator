"""Timed expiry delegates to the same state operations as explicit expiry; horn hits generate particles."""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import expire_effect_in_place

# 唤春角笛每次命中产 1 个水元素微粒，无产球冷却；战技释放本身不产球（ellen.wiki）。
# gcsim 现在给战技和角笛都产球，并共用 0.2 秒间隔；这里仍按 ellen.wiki。
HORN_PARTICLES = 1
# gcsim attack.go：只有第一段普攻按上一状态加前摇。
_N1_WINDUP = {'normal': 9, 'charged': 9, 'skill': 9, 'burst': 2}
# gcsim charge.go：表内已去掉待机前摇，待机 / 爆发后再加回，战技与重击之后另加。
_CHARGE_WINDUP = {'': 15, 'burst': 15, 'skill': 17, 'charged': 32}


def expire_state(ctx, key, target):
    if not key.startswith('vodyanitsa.'): return False
    name = key.split('.', 1)[1]
    if name == 'radiance_extension':
        pass  # Automatic Radiance is owned by the shared reaction lifecycle.
    elif name.startswith('c4.') and name[3:].isdigit():
        expire_effect_in_place(ctx.world, 'c4', layer_id=int(name[3:]))
    else:
        expire_effect_in_place(ctx.world, name)
    return True


def resolved(ctx, execution, skill):
    """唤春角笛命中：产 1 个水元素微粒。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'horn_tick':
        return
    ctx.particles(HORN_PARTICLES, 'hydro')


def _add_windup(timing, origins, windup):
    if not windup:
        return
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames += windup
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [frame + windup for frame in timing.hit_frames]
    if origins.get('snapshot_frame') == 'builtin' and timing.snapshot_frame is not None:
        timing.snapshot_frame += windup
    for name, value in list(timing.transition_frames.items()):
        if origins.get(f'transition_frames.{name}') == 'builtin':
            timing.transition_frames[name] = value + windup


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'normal_attack_1':
        _add_windup(timing, origins, _N1_WINDUP.get(previous, 0))
    elif key == 'charged_attack':
        _add_windup(timing, origins, _CHARGE_WINDUP.get(previous, 0))


def battle_adapter():
    return BattleAdapter(normal_count=4, expire_state=expire_state, resolved=resolved,
                         adjust_timing=adjust_timing)
