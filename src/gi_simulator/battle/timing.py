"""Lazily load built-in timings, select actions and merge field-wise overrides."""
import re
from functools import cache
from importlib.resources import files

from gi_simulator.models.battle import ActionTiming, BattleTimingData

# 元素微粒从产生到拾取的默认帧数，动作未填 particle_delay_frames 时使用（gcsim 角色默认 ParticleDelay 同为 100）。
DEFAULT_PARTICLE_DELAY_FRAMES = 100


@cache
def load_battle_timings() -> BattleTimingData:
    """Validate packaged data on first use; clear the cache to reload on next use."""
    resource = files('gi_simulator.data').joinpath('battle_timings.json')
    try:
        return BattleTimingData.model_validate_json(resource.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise ValueError(f'Cannot load gi_simulator/data/battle_timings.json: {error}') from error


def merge_timings(*layers):
    values, origins = {}, {}
    for name, layer in layers:
        if layer is None: continue
        for field,value in layer.model_dump(exclude_none=True).items():
            if field=='transition_frames':
                values.setdefault(field,{}).update(value)
                for key in value: origins[f'transition_frames.{key}']=name
            elif field=='hit_applications':
                for index, fields in value.items():
                    values.setdefault(field,{}).setdefault(index,{}).update(fields)
                    for key in fields: origins[f'hit_applications.{index}.{key}']=name
            else:
                values[field]=value; origins[field]=name
    return ActionTiming(**values),origins

# 行走 ``walk_<帧数>``（gcsim ``walk[f=N]``）：不造成伤害的移动动作，持续指定帧数；角色可在适配器中把它改写为
# 带前缀的形态动作（如玛拉妮的 ``surf_walk_<帧数>``），时长仍取后缀帧数。
WALK = re.compile(r'(?:[a-z0-9]+_)*walk_([1-9]\d*)')
PLAIN_WALK = re.compile(r'walk_[1-9]\d*')


def walk_frames(action):
    match = WALK.fullmatch(action)
    return int(match.group(1)) if match else None


def category(action):
    if walk_frames(action) is not None: return 'walk'
    if 'normal' in action: return 'normal'
    if 'charged' in action: return 'charged'
    if action.startswith('burst'): return 'burst'
    if action.startswith('skill'): return 'skill'
    return action

def resolve_timing(char, key, profile, template=None, instance=None, *, state=None, background=False, adapter=None):
    builtins=load_battle_timings().actions
    if adapter is None:
        from gi_simulator.extensions.registry import characters
        from .hooks import load_adapter
        registration=characters().get(char)
        adapter=load_adapter(registration) if registration is not None else None
    timing_key=adapter.timing_key(state,key) if adapter is not None and adapter.timing_key else key
    builtin=builtins.get(f'{char}.{timing_key}')
    if key in ('dash','jump'):
        builtin=builtins.get(f'{char}.{key}', builtins.get(f'default.{key}'))
    elif walk_frames(key) is not None:
        builtin=ActionTiming(duration_frames=walk_frames(key),hit_frames=[],effect_frame=0,persist_hits=True)
    result,origins=merge_timings(('builtin',builtin),('profile',profile.get(f'{char}.{key}')),
                               ('template',template),('instance',instance))
    if result.duration_frames is None or result.hit_frames is None:
        raise ValueError(f'Missing timing for {char}.{key}: maintain duration_frames and hit_frames in gi_simulator/data/battle_timings.json, or supply an advanced timing override')
    if any(index >= len(result.hit_frames) for index in result.hit_applications):
        raise ValueError(f'{char}.{key}: hit_applications index must be within hit_frames (zero-based)')
    if result.effect_frame is None: result.effect_frame=0
    if result.effect_frame>result.duration_frames and not background:
        raise ValueError(f'{char}.{key}: effect_frame exceeds duration_frames')
    if result.snapshot:
        raise ValueError('Snapshot timings require an explicit registered snapshot adapter; current actions use dynamic attributes')
    return result,origins
