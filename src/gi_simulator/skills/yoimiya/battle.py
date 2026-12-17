"""宵宫的时间相关特例：放箭帧判定庭火焰硝、产球 2 秒间隔、瞄准蓄力与焰硝矢参数、
爆发第 75 帧触发突破四、琉金火光 1 帧爆炸延迟、爆炸间隔与四命减冷却、六命 50% 额外炽焰箭抽样、退场解除战技。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import (
    A4_NAME,
    AIM_PARAMS,
    AIMED_DURATIONS,
    AIMED_HITMARKS,
    AUROUS_BLAZE_HIT_DELAY,
    BURST_HITMARK,
    C4_CD_REDUCTION_FRAMES,
    C6_CHANCE,
    C6_EXTRA_DELAY,
    DEFAULT_TRAVEL,
    NIWABI_TERM,
    NORMAL_HITMARKS,
    NORMAL_PARAMS,
    PARTICLE_COUNT,
    PARTICLE_ICD_FRAMES,
    SKILL_NAME,
)
from .mechanics import (
    EXPIRY_KEYS,
    ID,
    NORMAL_HITS,
    NORMALS,
    a4_effects,
    effective_aim_hold,
    expire_in_place,
    parse_aim_params,
    parse_travel,
    record_rule,
)
from .models import YoimiyaHitInputs, YoimiyaInputs

ICD_KEY = 'yoimiya.aurous_blaze_icd'
ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'aurous_blaze': 'burst',
    **{f'c6_kindling_{step}': 'normal' for step in NORMAL_HITMARKS},
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def battle_adapter() -> BattleAdapter:
    # 每场战斗独立的闭合状态：放箭锁面板帧采样到的庭火焰硝状态、可产球的普攻执行、当前普攻弹道飞行帧。
    # 按 id(execution) 建索引时同时保存执行对象本身并做身份比对：只存 id 的话，执行对象被回收后
    # id 可能被之后的新执行复用（例如战技结束后的普攻），误判为庭火焰硝期间的普攻。
    blazing_flags: dict[tuple[int, int], tuple[object, bool]] = {}
    particle_execs: dict[int, object] = {}
    last_normal_travel = DEFAULT_TRAVEL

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
            hold, travel, kindling_travel = parse_aim_params(params)
            eff_hold = effective_aim_hold(hold, ctx.state)
            release = AIMED_HITMARKS[eff_hold]
            duration = AIMED_DURATIONS[eff_hold]
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {'dash': float(release), 'jump': float(release)}
            if origins.get('snapshot_frame') == 'builtin':
                timing.snapshot_frame = float(release)
            if origins.get('hit_frames') == 'builtin':
                if eff_hold == 0:
                    timing.hit_frames = [float(release + travel)]
                    timing.hit_applications = {0: AttachmentConfig(aura_units=0.0)}
                else:
                    hits = [float(release + travel)]
                    apps = {0: AttachmentConfig(aura_units=1.0, icd_frames=0.0)}
                    for idx in range(1, eff_hold):
                        hits.append(float(release + kindling_travel))
                        apps[idx] = AttachmentConfig(aura_units=1.0, icd_group='yoimiya.kindling_arrow')
                    timing.hit_frames = hits
                    timing.hit_applications = apps

    def sample_cast(ctx, execution):
        nonlocal last_normal_travel
        key = _action_key(execution)
        if key in NORMALS:
            last_normal_travel = parse_travel(execution.action.params)
            step, _ = NORMALS[key]
            skill_active = bool(ctx.state is not None and ctx.state.skill_active)
            if skill_active:
                particle_execs[id(execution)] = execution
                if _cons(ctx) >= 6:
                    ctx.world.character_inputs[ID] = YoimiyaInputs(
                        c6_extra_arrow=ctx.random() < C6_CHANCE,
                    )
            for idx, release in enumerate(NORMAL_HITMARKS[step]):
                def capture_blazing(exe=execution, hit_idx=idx):
                    blazing_flags[(id(exe), hit_idx)] = (exe, bool(ctx.state is not None and ctx.state.skill_active))
                ctx.schedule(execution.start + release, capture_blazing)
        elif key == 'burst':
            if ctx.member.character.ascension >= 4:
                cast_stacks = ctx.state.a1_stacks if ctx.state is not None else 0

                def apply_a4():
                    live_stacks = ctx.state.a1_stacks if ctx.state is not None else 0
                    effects = ActionEffects(applied_effects=a4_effects(ctx.world, max(cast_stacks, live_stacks)))
                    if effects.applied_effects:
                        ctx.run_effects(effects, A4_NAME)

                ctx.schedule(execution.start + BURST_HITMARK, apply_a4, priority=0)

    def prepare_hit(ctx, execution, hit_context):
        if execution.actor != ctx.owner:
            return
        damages = execution.effects.damages
        index = len(damages) - execution.remaining
        owner_exe, blazing = blazing_flags.get((id(execution), index), (None, False))
        if owner_exe is execution:
            hit_context.character_inputs[ID] = YoimiyaHitInputs(blazing_arrow=blazing)

    def followup_delay(ctx, followup, ordinal):
        key = followup.skill.source.key if followup.skill.source else ''
        if key == 'aurous_blaze':
            return AUROUS_BLAZE_HIT_DELAY
        if key.startswith('c6_kindling_'):
            step = int(key[-1])
            return NORMAL_HITMARKS[step][0] + last_normal_travel + C6_EXTRA_DELAY
        return None

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key in NORMAL_HITS and particle_execs.get(id(execution)) is execution and ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_ICD_FRAMES, inclusive=True)
            ctx.particles(PARTICLE_COUNT, 'pyro')

    def before_switch(ctx):
        if ctx.state is not None and ctx.state.skill_active and ctx.active_id == ctx.owner:
            ctx.state.skill_active = False
            ctx.invalidate_state('yoimiya.skill')
            record_rule('skill', True, f'{SKILL_NAME}：宵宫退场，{NIWABI_TERM}解除')

    def state_event(ctx, event):
        if event.source_id != ID:
            return False
        if event.key == 'yoimiya.c4_cd_reduce':
            ctx.reduce_cooldown('skill', C4_CD_REDUCTION_FRAMES)
            return True
        if event.key == ICD_KEY and event.operation == 'refresh' and event.duration is not None:
            # gcsim internal/characters/yoimiya/burst.go:116,145（AddStatus 120 帧 + StatusIsActive）：
            # 到期当帧仍处于冷却，与显式模式共用 StateEvent，故在到期帧 +1 帧（priority=0）清除。
            version = ctx.version(ICD_KEY)

            def expire():
                if ctx.current(ICD_KEY, version):
                    expire_in_place(ctx.world, 'aurous_blaze_icd')

            ctx.schedule(ctx.frame + math.ceil(event.duration * 60) + 1, expire, priority=0)
            return True
        return False

    def expire_state(ctx, key, target):
        name = key.removeprefix('yoimiya.')
        if not key.startswith('yoimiya.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=5,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        prepare_hit=prepare_hit,
        followup_delay=followup_delay,
        resolved=resolved,
        before_switch=before_switch,
        state_event=state_event,
        expire_state=expire_state,
    )
