"""安柏的时间相关特例：瞄准蓄力与飞行延迟、兔兔伯爵生命周期与手动引爆、四命充能与冷却、产球、到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from .definition import (
    AIMED_DURATIONS,
    AIMED_HITMARKS,
    AIMED_ICD_GROUP,
    AIM_PARAMS,
    AMBER_ICD_FRAMES,
    AMBER_ICD_HITS,
    BUNNY_DURATION_FRAMES,
    BUNNY_LAND_FRAME,
    BUNNY_PARTICLES,
    C1_DELAY_FRAMES,
    C4_SKILL_CD_FRAMES,
    C4_SKILL_CHARGES,
    DEFAULT_TRAVEL,
    DEFINITION,
    NORMAL_PARAMS,
    SKILL_PARAMS,
)
from .mechanics import (
    NORMALS,
    apply_c6_buff,
    expire_in_place,
    parse_aim_params,
    parse_skill_hold,
    parse_travel,
    record_rule,
)
from .models import BunnyState

ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
    'skill': SKILL_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'bunny_explode': 'skill',
    'bunny_manual_explode': 'skill',
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def battle_adapter() -> BattleAdapter:
    # bunny_id -> snapshot
    bunny_runtime: dict[int, object] = {}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def charges(ctx, key):
        if key == 'skill' and _cons(ctx) >= 4:
            return C4_SKILL_CHARGES
        return 1

    def adjust_timing(ctx, key, previous, timing, origins):
        params = ctx.action_params
        cons = _cons(ctx)

        if key in NORMALS:
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
            return

        if key == 'aimed_shot':
            travel = parse_travel(params)
            release = AIMED_HITMARKS[0]
            if origins.get('hit_frames') == 'builtin':
                if cons >= 1:
                    timing.hit_frames = [float(release + travel), float(release + C1_DELAY_FRAMES + travel)]
                    timing.snapshot_frame = None
                    timing.hit_snapshot_frames = {0: float(release), 1: float(release + C1_DELAY_FRAMES)}
                    timing.hit_applications = {0: AttachmentConfig(aura_units=0.0), 1: AttachmentConfig(aura_units=0.0)}
                else:
                    timing.hit_frames = [float(release + travel)]
                    timing.snapshot_frame = float(release)
                    timing.hit_snapshot_frames = {}
                    timing.hit_applications = {0: AttachmentConfig(aura_units=0.0)}
            return

        if key == 'charged_attack':
            hold, travel, _, bunny = parse_aim_params(params)
            release = AIMED_HITMARKS[hold]
            duration = AIMED_DURATIONS[hold]
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {'dash': float(release), 'jump': float(release)}

            if cons >= 2 and bunny != 0 and hold == 1:
                timing.hit_frames = []
                timing.snapshot_frame = None
                timing.hit_snapshot_frames = {}
                timing.hit_applications = {}
                return

            if origins.get('hit_frames') == 'builtin':
                if hold == 1:
                    app = AttachmentConfig(
                        aura_units=2.0,
                        icd_group=AIMED_ICD_GROUP,
                        icd_frames=AMBER_ICD_FRAMES,
                        icd_hits=AMBER_ICD_HITS,
                    )
                else:
                    app = AttachmentConfig(aura_units=0.0)

                if cons >= 1:
                    timing.hit_frames = [float(release + travel), float(release + C1_DELAY_FRAMES + travel)]
                    timing.snapshot_frame = None
                    timing.hit_snapshot_frames = {0: float(release), 1: float(release + C1_DELAY_FRAMES)}
                    timing.hit_applications = {0: app, 1: app}
                else:
                    timing.hit_frames = [float(release + travel)]
                    timing.snapshot_frame = float(release)
                    timing.hit_snapshot_frames = {}
                    timing.hit_applications = {0: app}
            return

        if key == 'skill':
            hold = parse_skill_hold(params)
            if hold:
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames += float(hold)
                if origins.get('cooldown_start_frame') == 'builtin':
                    timing.cooldown_start_frame += float(hold)
                if origins.get('transition_frames') == 'builtin':
                    timing.transition_frames = {k: v + float(hold) for k, v in timing.transition_frames.items()}
            if cons >= 4 and origins.get('cooldown_frames') == 'builtin':
                timing.cooldown_frames = float(C4_SKILL_CD_FRAMES)

    def explode_bunny(ctx, bunny_state: BunnyState, manual: bool) -> None:
        snap = bunny_runtime.pop(bunny_state.bunny_id, None)
        action_key = 'bunny_manual_explode' if manual else 'bunny_explode'
        # gcsim bunny.go: Kill/OnExpiry -> QueueAttackEvent(b.ae, 1)
        ctx.schedule(ctx.frame + 1, lambda: ctx.start_action(action_key, snapshot=snap), priority=0)

    def spawn_bunny(ctx) -> None:
        if ctx.state is None:
            return
        base_skill = ctx.member.talents.skill if ctx.member.talents is not None else 10
        skill_level = DEFINITION.talent_level('combat2', base_skill, _cons(ctx), 'base')
        snap = capture_stat_snapshot(ctx.world, ctx.index)
        bid = ctx.state.next_bunny_id
        ctx.state.next_bunny_id += 1
        bunny = BunnyState(bunny_id=bid, talent_level=skill_level)
        ctx.state.bunnies.append(bunny)
        bunny_runtime[bid] = snap

        def on_expiry(target_id=bid):
            if ctx.state is None:
                return
            found = next((b for b in ctx.state.bunnies if b.bunny_id == target_id), None)
            if found is None:
                return
            ctx.state.bunnies = [b for b in ctx.state.bunnies if b.bunny_id != target_id]
            explode_bunny(ctx, found, manual=False)

        ctx.schedule(ctx.frame + BUNNY_DURATION_FRAMES, on_expiry, priority=0)

    def manual_explode_first(ctx) -> None:
        if ctx.state is None or not ctx.state.bunnies:
            record_rule('manual_explode', False, '场上没有兔兔伯爵，无法手动引爆')
            return
        bunny = ctx.state.bunnies.pop(0)
        explode_bunny(ctx, bunny, manual=True)

    def sample_cast(ctx, execution):
        key = _action_key(execution)
        start = execution.start
        if key == 'skill':
            hold = parse_skill_hold(execution.action.params)
            ctx.schedule(start + BUNNY_LAND_FRAME + hold, lambda: spawn_bunny(ctx), priority=0)
        elif key == 'charged_attack':
            hold, travel, _, bunny = parse_aim_params(execution.action.params)
            if _cons(ctx) >= 2 and bunny != 0 and hold == 1:
                ctx.schedule(start + AIMED_HITMARKS[1] + travel, lambda: manual_explode_first(ctx), priority=0)
        elif key == 'burst':
            if _cons(ctx) >= 6:
                def apply_c6():
                    fx = ActionEffects()
                    apply_c6_buff(fx, len(ctx.world.party), ctx.state)
                    ctx.run_effects(fx, 'amber.c6')

                ctx.schedule(start + 1, apply_c6, priority=0)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is not None and source.character_id == ctx.owner and source.key == 'bunny_explode':
            ctx.particles(BUNNY_PARTICLES, 'pyro')

    def on_event(ctx, event):
        if _cons(ctx) < 2 or ctx.state is None or not ctx.state.bunnies:
            return
        if (
            isinstance(event, ReactionEvent)
            and event.source_id == ctx.owner
            and event.reaction == Reaction.OVERLOADED
            and event.damage_type == 'charged'
        ):
            bunnies = list(ctx.state.bunnies)
            ctx.state.bunnies.clear()
            for bunny in bunnies:
                explode_bunny(ctx, bunny, manual=True)

    def expire_state(ctx, key, target):
        name = key.removeprefix('amber.')
        if not key.startswith('amber.') or name not in ('a4', 'c6'):
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=5,
        initialize=initialize,
        charges=charges,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        on_event=on_event,
        expire_state=expire_state,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
    )
