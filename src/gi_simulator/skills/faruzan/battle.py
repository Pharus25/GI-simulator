"""珐露珊的时间相关特例：疾风示现、飓烈箭蓄力缩短与风压坍陷、爆发多面体周期、产球与限频。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects, EnergyEvent, FollowupAction
from gi_simulator.models.battle import AttachmentConfig
from .actions import pressurized_collapse
from .definition import (
    A4_ICD_FRAMES,
    AIMED_A1_DURATION,
    AIMED_A1_HITMARK,
    AIMED_DURATIONS,
    AIMED_HITMARKS,
    AIM_PARAMS,
    BURST_BUFF_REFRESH_INTERVAL_FRAMES,
    BURST_C2_EXTRA_FRAMES,
    BURST_DURATION_FRAMES,
    BURST_EFFECT_FRAME,
    BURST_WHIRLWIND_FIRST_OFFSET,
    BURST_WHIRLWIND_INTERVAL_FRAMES,
    C4_ENERGY_SINGLE,
    C6_ICD_FRAMES,
    DEFAULT_TRAVEL,
    DEFINITION,
    MANIFEST_GALE_DURATION_FRAMES,
    NORMAL_PARAMS,
    PARTICLE_COUNT,
    PARTICLE_ICD_FRAMES,
    PRESSURIZED_COLLAPSE_DELAY_FRAMES,
    PRESSURIZED_COLLAPSE_TERM,
    SKILL_EFFECT_FRAME,
)
from .models import FaruzanState
from .mechanics import (
    A4_ICD_STATE_KEY,
    BASIC_ATTACKS,
    C6_ICD_STATE_KEY,
    ID,
    MANIFEST_GALE_STATE_KEY,
    SOURCE,
    cons_of,
    parse_aim_params,
    parse_travel,
    perfidious_wind_effect,
    prayerful_wind_effects,
)

NORMALS = frozenset(k for k in BASIC_ATTACKS if k.startswith('normal_attack_'))
ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'pressurized_collapse': 'skill',
}


def battle_adapter() -> BattleAdapter:
    hurricane_executions: dict[int, object] = {}

    def initialize(ctx, supplied) -> None:
        state = ctx.world.character_states.setdefault(ID, FaruzanState())
        state.battle_managed = True
        cons = cons_of(ctx.member)
        base_skill = ctx.member.talents.skill if ctx.member.talents is not None else 10
        base_burst = ctx.member.talents.burst if ctx.member.talents is not None else 10
        state.skill_level = min(15, base_skill + (3 if cons >= 3 else 0))
        state.burst_level = min(15, base_burst + (3 if cons >= 5 else 0))

    def adjust_timing(ctx, key, previous, timing, origins) -> None:
        params = ctx.action_params
        if key in NORMALS or key == 'aimed_shot':
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
            return

        if key == 'charged_attack':
            hold, travel = parse_aim_params(params)
            if hold == 0:
                release = AIMED_HITMARKS[0]
                duration = AIMED_DURATIONS[0]
                aura_units = 0.0
            else:
                has_a1 = (
                    ctx.member.character.ascension >= 1
                    and ctx.state is not None
                    and ctx.state.manifest_gale_charges > 0
                )
                release = AIMED_A1_HITMARK if has_a1 else AIMED_HITMARKS[1]
                duration = AIMED_A1_DURATION if has_a1 else AIMED_DURATIONS[1]
                aura_units = 1.0

            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {'dash': float(release), 'jump': float(release)}
            if origins.get('snapshot_frame') == 'builtin':
                timing.snapshot_frame = float(release)
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(release + travel)]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=aura_units, icd_frames=0.0),
                }

    def sample_cast(ctx, execution) -> None:
        act_key = getattr(execution.action, 'key', '')
        if act_key == 'skill':
            skill_level = DEFINITION.action_level(ctx.world, 'combat2')
            if ctx.state is not None:
                ctx.state.skill_level = skill_level
                ctx.state.manifest_gale_charges = 2 if cons_of(ctx.member) >= 1 else 1
                version = ctx.version(MANIFEST_GALE_STATE_KEY)

                def expire_manifest_gale() -> None:
                    if ctx.current(MANIFEST_GALE_STATE_KEY, version) and ctx.state is not None:
                        ctx.state.manifest_gale_charges = 0

                ctx.schedule(ctx.frame + MANIFEST_GALE_DURATION_FRAMES, expire_manifest_gale, priority=0)
            return

        if act_key == 'charged_attack':
            hold, _ = parse_aim_params(getattr(execution.action, 'params', None))
            if hold == 1 and ctx.state is not None and ctx.state.manifest_gale_charges > 0:
                ctx.state.manifest_gale_charges -= 1
                if ctx.state.manifest_gale_charges == 0:
                    ctx.invalidate_state(MANIFEST_GALE_STATE_KEY)
                hurricane_executions[id(execution)] = execution
            return

        if act_key == 'burst':
            burst_level = DEFINITION.action_level(ctx.world, 'combat3')
            if ctx.state is not None:
                ctx.state.burst_level = burst_level
            burst_version = ctx.version('faruzan.burst_polyhedron')
            duration = BURST_DURATION_FRAMES + (BURST_C2_EXTRA_FRAMES if cons_of(ctx.member) >= 2 else 0)

            def apply_whirlwind_shred() -> None:
                if not ctx.current('faruzan.burst_polyhedron', burst_version):
                    return
                eff = perfidious_wind_effect(ctx.world, burst_level)
                if eff is not None:
                    ctx.run_effects(ActionEffects(applied_effects=[eff]), 'faruzan.burst_whirlwind')

            def apply_prayerful_buff() -> None:
                if not ctx.current('faruzan.burst_polyhedron', burst_version):
                    return
                effs = prayerful_wind_effects(ctx.world, burst_level)
                if effs:
                    ctx.run_effects(ActionEffects(applied_effects=effs), 'faruzan.burst_buff')

            # gcsim 默认几何（玩家 (0,0) 朝北 (0,1)、敌人 (0,2.4) 半径 2、烈风波半径 6，有效判定半径 8）：
            # 顶点 0: (+5.19, 10.5) 距目标 ~9.62 > 8（未命中）
            # 顶点 1: (-5.19, 10.5) 距目标 ~9.62 > 8（未命中）
            # 顶点 2: (0, 1.5) 距目标 0.90 <= 8（命中）
            # 注：sample_cast 在 effect_frame（43 帧）调用，因此此处不再叠加 BURST_EFFECT_FRAME。
            count = 0
            offset = BURST_WHIRLWIND_FIRST_OFFSET
            while offset <= duration:
                if count % 3 == 2:
                    ctx.schedule(ctx.frame + offset, apply_whirlwind_shred)
                count += 1
                offset += BURST_WHIRLWIND_INTERVAL_FRAMES

            buff_offsets = list(range(0, duration + 1, BURST_BUFF_REFRESH_INTERVAL_FRAMES))
            if not buff_offsets or buff_offsets[-1] != duration:
                buff_offsets.append(duration)
            for buff_offset in buff_offsets:
                ctx.schedule(ctx.frame + buff_offset, apply_prayerful_buff)

    def state_event(ctx, event) -> bool:
        if event.key == A4_ICD_STATE_KEY:
            version = ctx.version(A4_ICD_STATE_KEY)

            def reset_a4() -> None:
                if ctx.current(A4_ICD_STATE_KEY, version) and ctx.state is not None:
                    ctx.state.a4_ready = True

            # gcsim internal/characters/faruzan/asc.go:51,59（AddStatus 48 帧 + StatusIsActive）：
            # 到期当帧仍处于冷却，与显式模式共用 StateEvent，故在 +1 帧（priority=0）恢复就绪。
            ctx.schedule(ctx.frame + A4_ICD_FRAMES + 1, reset_a4, priority=0)
            return True

        if event.key == C6_ICD_STATE_KEY:
            version = ctx.version(C6_ICD_STATE_KEY)

            def reset_c6() -> None:
                if ctx.current(C6_ICD_STATE_KEY, version) and ctx.state is not None:
                    ctx.state.c6_ready = True

            # gcsim internal/characters/faruzan/cons.go:76,79（AddStatus 180 帧 + StatusIsActive）：
            # 到期当帧仍处于冷却，与显式模式共用 StateEvent，故在 +1 帧（priority=0）恢复就绪。
            ctx.schedule(ctx.frame + C6_ICD_FRAMES + 1, reset_c6, priority=0)
            return True

        return False

    def followup_delay(ctx, followup, ordinal) -> float:
        if followup.skill.source is not None and followup.skill.source.key == 'pressurized_collapse':
            return float(PRESSURIZED_COLLAPSE_DELAY_FRAMES)
        raise ValueError(f'Unsupported faruzan followup: {followup.skill.name}')

    def resolved(ctx, execution, skill) -> None:
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return

        if source.key == 'charged_attack':
            if hurricane_executions.pop(id(execution), None) is execution:
                skill_level = ctx.state.skill_level if ctx.state is not None else DEFINITION.action_level(ctx.world, 'combat2')
                ctx.run_effects(
                    ActionEffects(
                        followups=[
                            FollowupAction(
                                source_id=ID,
                                reason=PRESSURIZED_COLLAPSE_TERM,
                                phase='after_hit',
                                skill=pressurized_collapse(level=skill_level, level_mode='final'),
                            )
                        ]
                    ),
                    'faruzan.hurricane_arrow',
                )
            return

        if source.key == 'pressurized_collapse':
            if ctx.ready('particles'):
                ctx.gate('particles', PARTICLE_ICD_FRAMES, inclusive=True)
                ctx.particles(PARTICLE_COUNT, 'anemo')
            burst_level = ctx.state.burst_level if ctx.state is not None else DEFINITION.action_level(ctx.world, 'combat3')
            applied = []
            energy_events = []
            if ctx.member.character.ascension >= 1:
                eff = perfidious_wind_effect(ctx.world, burst_level)
                if eff is not None:
                    applied.append(eff)
            if cons_of(ctx.member) >= 4:
                energy_events.append(
                    EnergyEvent(
                        kind='direct_energy',
                        source_id=ID,
                        target_id=ID,
                        amount=C4_ENERGY_SINGLE,
                        reason=f'{SOURCE}.c4',
                    )
                )
            if applied or energy_events:
                ctx.run_effects(
                    ActionEffects(applied_effects=applied, energy_events=energy_events),
                    'faruzan.pressurized_collapse',
                )
            return

        if source.key == 'burst_damage':
            burst_level = ctx.state.burst_level if ctx.state is not None else DEFINITION.action_level(ctx.world, 'combat3')
            eff = perfidious_wind_effect(ctx.world, burst_level)
            if eff is not None:
                ctx.run_effects(ActionEffects(applied_effects=[eff]), 'faruzan.burst_hit')

    return BattleAdapter(
        normal_count=4,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        state_event=state_event,
        followup_delay=followup_delay,
        resolved=resolved,
    )
