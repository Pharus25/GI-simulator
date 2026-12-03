"""埃洛伊的时间相关特例：放箭帧判定冰驰、非冰驰普攻不计附着冷却、瞄准/战技参数、
冰尘弹命中产 5 颗冰微粒、突破四每秒叠层、退场 30 秒清除线圈。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.battle import AttachmentConfig
from .definition import (
    A4_INTERVAL_FRAMES,
    A4_MAX_STACKS,
    AIM_PARAMS,
    AIMED_DURATIONS,
    AIMED_HITMARKS,
    BOMBLET_STEP_FRAMES,
    COIL_EXIT_CLEAR_FRAMES,
    COIL_TERM,
    DEFAULT_TRAVEL,
    NORMAL_HITMARKS,
    NORMAL_PARAMS,
    SKILL_PARAMS,
    SKILL_PARTICLES,
    SKILL_RELEASE_FRAME,
)
from .mechanics import (
    EXPIRY_KEYS,
    ID,
    NORMALS,
    advance_a4_stack,
    expire_in_place,
    parse_aim_params,
    parse_skill_params,
    parse_travel,
    record_rule,
)
from .models import AloyHitInputs

ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
    'skill': SKILL_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
}


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def battle_adapter() -> BattleAdapter:
    rushing_flags: dict[tuple[int, int], bool] = {}

    def adjust_timing(ctx, key, previous, timing, origins):
        params = ctx.action_params
        if key in NORMALS:
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
            rushing = bool(ctx.state is not None and ctx.state.rushing_ice_active)
            if not rushing and origins.get('icd_group') in (None, 'builtin'):
                # 非冰驰状态下普攻无附着冷却（gcsim ICDTagNone），避免物理箭矢推进冰驰后的普攻附着计数。
                timing.icd_group = 'aloy.normal_no_icd'
                timing.icd_frames = 0.0
        elif key == 'aimed_shot':
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
        elif key == 'charged_attack':
            hold, travel = parse_aim_params(params)
            release = AIMED_HITMARKS[hold]
            duration = AIMED_DURATIONS[hold]
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {'dash': float(release), 'jump': float(release)}
            if origins.get('snapshot_frame') == 'builtin':
                timing.snapshot_frame = float(release)
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(release + travel)]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0.0) if hold == 0
                    else AttachmentConfig(aura_units=1.0, icd_frames=0.0),
                }
        elif key == 'skill':
            travel, bomblets, bomb_delay = parse_skill_params(params)
            if origins.get('snapshot_frame') == 'builtin':
                timing.snapshot_frame = float(SKILL_RELEASE_FRAME)
            if origins.get('hit_frames') == 'builtin':
                main_hit = float(SKILL_RELEASE_FRAME + travel)
                hits = [main_hit]
                apps = {0: AttachmentConfig(aura_units=1.0, icd_frames=0.0)}
                for idx in range(bomblets):
                    hits.append(float(SKILL_RELEASE_FRAME + travel + bomb_delay + (idx + 1) * BOMBLET_STEP_FRAMES))
                    apps[idx + 1] = AttachmentConfig(aura_units=1.0, icd_group='aloy.skill_bomblet')
                timing.hit_frames = hits
                timing.hit_applications = apps

    def sample_cast(ctx, execution):
        key = _action_key(execution)
        if key in NORMALS:
            step, _ = NORMALS[key]
            for idx, release in enumerate(NORMAL_HITMARKS[step]):
                def capture_rushing(eid=id(execution), hit_idx=idx):
                    rushing_flags[(eid, hit_idx)] = bool(ctx.state is not None and ctx.state.rushing_ice_active)
                ctx.schedule(execution.start + release, capture_rushing)

    def prepare_hit(ctx, execution, hit_context):
        if execution.actor != ctx.owner:
            return
        damages = execution.effects.damages
        index = len(damages) - execution.remaining
        if (id(execution), index) in rushing_flags:
            hit_context.character_inputs[ID] = AloyHitInputs(
                rushing_ice=rushing_flags[(id(execution), index)],
            )

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is not None and source.character_id == ctx.owner and source.key == 'freeze_bomb':
            ctx.particles(SKILL_PARTICLES, 'cryo')

    def state_event(ctx, event):
        if event.source_id == ID and event.key == 'aloy.rushing_ice' and event.operation == 'refresh':
            if ctx.member.character.ascension >= 4:
                version = ctx.version('a4')
                for step in range(1, A4_MAX_STACKS):
                    def tick(ver=version):
                        if ctx.current('a4', ver) and ctx.state is not None and ctx.state.rushing_ice_active:
                            advance_a4_stack(ctx.state)
                    ctx.schedule(ctx.frame + step * A4_INTERVAL_FRAMES, tick, priority=0)
            return False
        return False

    def before_switch(ctx):
        if ctx.active_id != ctx.owner or ctx.state is None:
            return
        version = ctx.version('coil_exit')

        def clear_coils(ver=version):
            if (
                ctx.current('coil_exit', ver)
                and ctx.active_id != ctx.owner
                and ctx.state is not None
                and ctx.state.coils > 0
            ):
                ctx.state.coils = 0
                record_rule('expire', True, f'退场超过 30 秒，清除{COIL_TERM}')

        ctx.schedule(ctx.frame + COIL_EXIT_CLEAR_FRAMES, clear_coils, priority=0)

    def after_switch(ctx):
        if ctx.active_id == ctx.owner:
            ctx.version('coil_exit')

    def expire_state(ctx, key, target):
        name = key.removeprefix('aloy.')
        if not key.startswith('aloy.') or name not in EXPIRY_KEYS:
            return False
        if name == 'rushing_ice':
            ctx.version('a4')
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=4,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        prepare_hit=prepare_hit,
        resolved=resolved,
        state_event=state_event,
        before_switch=before_switch,
        after_switch=after_switch,
        expire_state=expire_state,
    )
