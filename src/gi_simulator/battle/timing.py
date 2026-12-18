"""Lazily load built-in timings (global settings plus each character's timings.json), select actions and merge
field-wise overrides."""
import re
from functools import cache
from importlib.resources import files

from gi_simulator.catalog.travelers import record_key
from gi_simulator.models.battle import (ActionTiming, BattleTimingData, BattleTimingGlobals, CharacterTimingData,
                                        SharedTimingData)

# 元素微粒从产生到拾取的默认帧数，动作未填 particle_delay_frames 时使用（gcsim 角色默认 ParticleDelay 同为 100）。
DEFAULT_PARTICLE_DELAY_FRAMES = 100

# 全局帧参数在 data/ 下；每个角色的帧表放在自己的目录 skills/<目录>/timings.json。
GLOBAL_TIMINGS = 'gi_simulator/data/battle_timings.json'
CHARACTER_TIMINGS = 'timings.json'


def _read(resource, label, model):
    try:
        return model.model_validate_json(resource.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise ValueError(f'Cannot load {label}: {error}') from error


def character_timing_files():
    """按目录名排序的 (包内路径, 资源)，只含带 ``timings.json`` 的角色目录。"""
    for folder in sorted(files('gi_simulator.skills').iterdir(), key=lambda entry: entry.name):
        resource = folder.joinpath(CHARACTER_TIMINGS) if folder.is_dir() else None
        if resource is not None and resource.is_file():
            yield f'gi_simulator/skills/{folder.name}/{CHARACTER_TIMINGS}', resource


def _include(data, shared):
    """把共用帧表并入角色帧表；角色自己的条目优先。"""
    from gi_simulator.models.battle import TimingVariant
    data.actions = {**shared.actions, **data.actions}
    data.coordinated_delays = {**shared.coordinated_delays, **data.coordinated_delays}
    for name, values in shared.variants.items():
        own = data.variants.get(name, TimingVariant())
        data.variants[name] = TimingVariant(
            actions={**values.actions, **own.actions},
            coordinated_delays={**values.coordinated_delays, **own.coordinated_delays})


@cache
def load_battle_timings() -> BattleTimingData:
    """首次使用时读取并校验全局参数与全部角色帧表，合并为 ``角色键.动作键``；清除缓存后下次使用重新读取。"""
    settings = _read(files('gi_simulator.data').joinpath('battle_timings.json'), GLOBAL_TIMINGS, BattleTimingGlobals)
    actions, periods, delays, sources = {}, {}, {}, {}
    for label, resource in character_timing_files():
        data = _read(resource, label, CharacterTimingData)
        char = data.character
        if char in sources:
            raise ValueError(f'Cannot load {label}: character {char} already has timings in {sources[char]}')
        sources[char] = label
        if data.include is not None:
            _include(data, _read(files('gi_simulator.data').joinpath(data.include), f'gi_simulator/data/{data.include}',
                                 SharedTimingData))
        actions.update({f'{char}.{key}': timing for key, timing in data.actions.items()})
        for variant, values in data.variants.items():
            actions.update({f'{char}.{key}@{variant}': timing for key, timing in values.actions.items()})
            if values.coordinated_delays:
                delays[f'{char}@{variant}'] = values.coordinated_delays
        for key, period in data.periods.items():
            if key in periods:
                raise ValueError(f'Cannot load {label}: period {key} is defined twice')
            periods[key] = period
        if data.coordinated_delays:
            delays[char] = data.coordinated_delays
        delays.update({f'{char}.{variant}': values for variant, values in data.coordinated_variants.items()})
    return BattleTimingData(fps=settings.fps, default_swap_frames=settings.default_swap_frames, actions=actions,
                            periods=periods, coordinated_delays=delays, sources=sources)


def merge_timings(*layers):
    values, origins = {}, {}
    for name, layer in layers:
        if layer is None: continue
        for field,value in layer.model_dump(exclude_none=True).items():
            if field in ('transition_frames','hit_snapshot_frames'):
                values.setdefault(field,{}).update(value)
                for key in value: origins[f'{field}.{key}']=name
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


# 动作参数（gcsim 写法）：``charged_attack[frames=24]``、``charged_attack[beams=1]``，逗号分隔多个，值为整数。
ACTION_WITH_PARAMS = re.compile(r'([a-z0-9_]+)\[([^\[\]]*)\]')
ACTION_PARAM = re.compile(r'\s*([a-z_][a-z0-9_]*)\s*=\s*(-?\d+)\s*')


def split_action(action):
    """``key[name=value,...]`` → (key, {name: value})；不带参数时返回 (action, {})。"""
    match = ACTION_WITH_PARAMS.fullmatch(action)
    if match is None:
        if '[' in action or ']' in action:
            raise ValueError(f'Malformed action parameters: {action}')
        return action, {}
    params = {}
    for part in match.group(2).split(','):
        item = ACTION_PARAM.fullmatch(part)
        if item is None:
            raise ValueError(f'Malformed action parameter {part.strip()!r} in {action}; expected name=integer')
        if item.group(1) in params:
            raise ValueError(f'Duplicate action parameter {item.group(1)!r} in {action}')
        params[item.group(1)] = int(item.group(2))
    return match.group(1), params


def shift_snapshot(timing, frames):
    """把锁面板帧（``snapshot_frame`` / ``hit_snapshot_frames``）随前摇变化整体平移，不早于第 0 帧。"""
    if timing.snapshot_frame is not None:
        timing.snapshot_frame = max(0.0, timing.snapshot_frame + frames)
    timing.hit_snapshot_frames = {i: max(0.0, f + frames) for i, f in timing.hit_snapshot_frames.items()}


def can_queue_after(timing):
    """gcsim ``CanQueueAfter``：该段最后一次命中与各衔接帧里最早的一个；都没有时用完整动作时长。"""
    points = list(timing.transition_frames.values())
    if timing.hit_frames:
        points.append(timing.hit_frames[-1])
    if not points:
        return timing.duration_frames or 0
    return min(points)


def attack_speed_adjust(timing, origins, speed):
    """按 gcsim ``AtkSpdAdjust(f, s) = f - int(min(s, .1 + (s - .1) / 2) * f)`` 缩短内置的普攻后摇与衔接帧，命中帧不变。

    gcsim 的下一动作还要等本段的 ``CanQueueAfter``：近战多为该段最后命中帧，弓与法器为出手帧，少数角色为最早取消帧；
    这些都等于缩短前「最后命中帧与各衔接帧」中最早的一个（本项目弓与法器的命中帧含飞行时间，出手帧即其取消帧）。
    所以缩短后的帧不早于它，也不晚于缩短前。只改来源为内置的帧；``speed`` 为已封顶 60% 的攻速。
    """
    factor = min(speed, .1 + (speed - .1) / 2)
    if not factor:
        return
    queue = min([timing.hit_frames[-1], *timing.transition_frames.values()]) if timing.hit_frames else None

    def shorten(value):
        adjusted = value - int(value * factor)
        return adjusted if queue is None else max(adjusted, min(value, queue))

    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames = shorten(timing.duration_frames)
    for transition, value in list(timing.transition_frames.items()):
        if origins.get('transition_frames.' + transition) == 'builtin':
            timing.transition_frames[transition] = shorten(value)


def walk_frames(action):
    match = WALK.fullmatch(action)
    return int(match.group(1)) if match else None


# 通用冲刺、跳跃按体型取帧（gcsim internal/template/character/stam.go 的 DashLength、DashToJumpLength、
# JumpLength）；体型取上游角色数据的 bodyType（与 gcsim 目录一致）。表中没有的体型（含未知体型）取 gcsim 的缺省值。
DASH_FRAMES = {'BODY_BOY': 21, 'BODY_LOLI': 21, 'BODY_MALE': 19, 'BODY_LADY': 22}
DASH_TO_JUMP_FRAMES = {'BODY_GIRL': 4, 'BODY_LOLI': 4, 'BODY_BOY': 2}
JUMP_FRAMES = {'BODY_BOY': 31, 'BODY_GIRL': 31, 'BODY_MALE': 28, 'BODY_LADY': 32, 'BODY_LOLI': 29}
# 上一个动作（全队最近一次动作，切人也算）是冲刺时的跳跃。
JUMP_AFTER_DASH_FRAMES = {'BODY_GIRL': 34, 'BODY_BOY': 34}
DEFAULT_DASH_FRAMES, DEFAULT_DASH_TO_JUMP_FRAMES, DEFAULT_JUMP_FRAMES, DEFAULT_JUMP_AFTER_DASH_FRAMES = 20, 3, 30, 37


@cache
def body_type(char):
    """角色键对应的上游体型（如 ``BODY_LADY``）；缺少数据时返回 None。"""
    from gi_simulator.data.upstream import read_json
    try:
        return read_json(f'ChineseSimplified/characters/{record_key(char)}.json', keys=('bodyType',))
    except (FileNotFoundError, KeyError, TypeError):
        return None


def movement_timing(char, key, *, after_dash=False, variant=None):
    """按体型生成通用冲刺（``dash``）或跳跃（``jump``）的时序；``variant`` 为版本对应的上游记录键。"""
    body = body_type(variant or char)
    if key == 'dash':
        frames = DASH_FRAMES.get(body, DEFAULT_DASH_FRAMES)
        transitions = {'jump': DASH_TO_JUMP_FRAMES.get(body, DEFAULT_DASH_TO_JUMP_FRAMES)}
    else:
        table, default = ((JUMP_AFTER_DASH_FRAMES, DEFAULT_JUMP_AFTER_DASH_FRAMES) if after_dash
                          else (JUMP_FRAMES, DEFAULT_JUMP_FRAMES))
        frames, transitions = table.get(body, default), {}
    return ActionTiming(duration_frames=frames, transition_frames=transitions, hit_frames=[], effect_frame=0,
                        persist_hits=True, provisional=False)


def category(action):
    action = action.split('[', 1)[0]
    if walk_frames(action) is not None: return 'walk'
    if 'normal' in action: return 'normal'
    if 'charged' in action: return 'charged'
    if action.startswith('burst'): return 'burst'
    if action.startswith('skill'): return 'skill'
    return action

def resolve_timing(char, key, profile, template=None, instance=None, *, state=None, background=False, adapter=None,
                   after_dash=False, variant=None):
    """``after_dash``：上一个动作是冲刺（只影响按体型取帧的通用跳跃）。``variant``：队员选用的版本，有专属帧的动作用专属帧。"""
    builtins=load_battle_timings().actions
    def lookup(name):
        return (builtins.get(f'{char}.{name}@{variant}') if variant else None) or builtins.get(f'{char}.{name}')
    if adapter is None:
        from gi_simulator.extensions.registry import characters
        from .hooks import load_adapter
        registration=characters().get(char)
        adapter=load_adapter(registration) if registration is not None else None
    timing_key=adapter.timing_key(state,key) if adapter is not None and adapter.timing_key else key
    builtin=lookup(timing_key)
    if key in ('dash','jump'):
        # 帧表中的角色专属时序（如塔塔利亚的冲刺）优先，其余按体型。
        builtin=lookup(key) or movement_timing(char,key,after_dash=after_dash,variant=variant)
    elif walk_frames(key) is not None:
        builtin=ActionTiming(duration_frames=walk_frames(key),hit_frames=[],effect_frame=0,persist_hits=True)
    result,origins=merge_timings(('builtin',builtin),('profile',profile.get(f'{char}.{key}')),
                               ('template',template),('instance',instance))
    if result.duration_frames is None or result.hit_frames is None:
        source=load_battle_timings().sources.get(char, f'the character package\'s {CHARACTER_TIMINGS} ("character": "{char}")')
        raise ValueError(f'Missing timing for {char}.{key}: maintain duration_frames and hit_frames in {source}, or supply an advanced timing override')
    if any(index >= len(result.hit_frames) for index in result.hit_applications):
        raise ValueError(f'{char}.{key}: hit_applications index must be within hit_frames (zero-based)')
    if any(index >= len(result.hit_frames) for index in result.hit_snapshot_frames):
        raise ValueError(f'{char}.{key}: hit_snapshot_frames index must be within hit_frames (zero-based)')
    if result.effect_frame is None: result.effect_frame=0
    if result.effect_frame>result.duration_frames and not background:
        raise ValueError(f'{char}.{key}: effect_frame exceeds duration_frames')
    return result,origins
