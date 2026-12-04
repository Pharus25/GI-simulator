"""闲云的时间相关特例：步天梯三段、闲云冲击波产球与减冷却、竹星治疗周期与协同延迟、风翎独立计时、洞中仙攻击力采样。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import shift_snapshot
from gi_simulator.data.upstream import read_character_weapon_type
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import (
    A1_DURATION_FRAMES,
    A4_ATK_UPDATE_INTERVAL_FRAMES,
    A4_ICD_FRAMES,
    AIRBORNE_JUMP_DURATION,
    AIRBORNE_JUMP_TRANSITIONS,
    AIRBORNE_LONG_WEAPONS,
    BURST_DURATION_FRAMES,
    BURST_HEAL_FIRST_OFFSET,
    BURST_HEAL_INTERVAL_FRAMES,
    BURST_HEAL_TICKS,
    BURST_HITMARK,
    C1_SKILL_CHARGES,
    C2_DURATION_FRAMES,
    C4_ICD_FRAMES,
    C6_DURATION_FRAMES,
    CHARGE_WINDUP_FRAMES,
    NORMAL_TRAVEL_DEFAULT,
    PARTICLE_ICD_FRAMES,
    PLUNGE_COLLISION_FRAME,
    PLUNGE_PARAMS,
    SKILL_CANCEL_CD_REDUCTION_FRAMES,
    SKILL_MAX_LEAPS,
    SKILL_PARTICLES,
    STARWICKER_DELAY_FRAMES,
    TRAVEL_PARAMS,
)
from .mechanics import (
    DRIFTCLOUD_KEYS,
    EXPIRY_KEYS,
    ID,
    expire_in_place,
    plunge_collision_enabled,
    record_rule,
    travel_param,
)

TALENT_CATEGORIES = {
    'skill_2': 'skill',
    'skill_3': 'skill',
    'driftcloud_wave_1': 'skill',
    'driftcloud_wave_2': 'skill',
    'driftcloud_wave_3': 'skill',
    'starwicker': 'burst',
    'burst_heal_tick': 'burst',
}

ACTION_PARAMS = {
    'normal_attack_1': TRAVEL_PARAMS,
    'normal_attack_2': TRAVEL_PARAMS,
    'normal_attack_3': TRAVEL_PARAMS,
    'normal_attack_4': TRAVEL_PARAMS,
    'charged_attack': TRAVEL_PARAMS,
    'low_plunge': PLUNGE_PARAMS,
    'high_plunge': PLUNGE_PARAMS,
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _owner_index(ctx) -> int:
    return next(i for i, m in enumerate(ctx.world.party) if m.character.id == ctx.owner)


def resolve_action(state, key: str) -> str:
    if state is not None and state.skill_state_active and state.skill_counter > 0:
        if key == 'skill' and state.skill_counter < SKILL_MAX_LEAPS:
            return f'skill_{state.skill_counter + 1}'
        if key in ('low_plunge', 'high_plunge'):
            return f'driftcloud_wave_{state.skill_counter}'
    return key


def battle_adapter() -> BattleAdapter:
    skill_was_c6 = False

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def charges(ctx, key: str) -> int:
        if key == 'skill':
            return C1_SKILL_CHARGES if _cons(ctx) >= 1 else 1
        return 1

    def adjust_timing(ctx, key, previous, timing, origins):
        state = ctx.state
        if key in ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4', 'charged_attack'):
            travel = travel_param(ctx.action_params)
            if travel != NORMAL_TRAVEL_DEFAULT and origins.get('hit_frames') == 'builtin':
                delta = travel - NORMAL_TRAVEL_DEFAULT
                timing.hit_frames = [f + delta for f in timing.hit_frames]
            if key == 'charged_attack' and previous == 'normal':
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [f - CHARGE_WINDUP_FRAMES for f in timing.hit_frames]
                shift_snapshot(timing, -CHARGE_WINDUP_FRAMES)
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = max(0.0, timing.duration_frames - CHARGE_WINDUP_FRAMES)
                for target, value in list(timing.transition_frames.items()):
                    if origins.get(f'transition_frames.{target}') == 'builtin':
                        timing.transition_frames[target] = max(0.0, value - CHARGE_WINDUP_FRAMES)
        elif key in ('low_plunge', 'high_plunge') and plunge_collision_enabled(ctx.action_params):
            if origins.get('hit_frames') == 'builtin':
                plunge_hit = timing.hit_frames[-1]
                timing.hit_frames = [float(PLUNGE_COLLISION_FRAME), plunge_hit]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0, icd_frames=0),
                    1: AttachmentConfig(aura_units=1, icd_frames=0, blunt=True),
                }
        elif key == 'jump' and state is not None and state.burst_active and state.adeptal_assist_stacks > 0:
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(AIRBORNE_JUMP_DURATION)
            for target, frames in AIRBORNE_JUMP_TRANSITIONS.items():
                if origins.get(f'transition_frames.{target}') in (None, 'builtin'):
                    timing.transition_frames[target] = frames
        elif key == 'skill' and state is not None and _cons(ctx) >= 6 and state.c6_charges > 0:
            if origins.get('cooldown_frames') == 'builtin':
                timing.cooldown_frames = 0.0

    def sample_cast(ctx, execution):
        nonlocal skill_was_c6
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            state = ctx.state
            skill_was_c6 = state is not None and _cons(ctx) >= 6 and state.c6_charges > 0

    def prepare_hit(ctx, execution, hit_context):
        key = getattr(execution.action, 'key', '')
        state = ctx.state
        if key in ('skill_2', 'skill_3') and state is not None and state.skill_enemies_hit:
            hit_context.hit = False

    def state_event(ctx, event):
        if event.source_id != ID:
            return False
        name = event.key.removeprefix('xianyun.')
        if name == 'skill_state' and event.operation == 'refresh':
            version = ctx.version('skill_state')
            dur_frames = round((event.duration or 0) * 60)

            def expire_skill_state():
                if not ctx.current('skill_state', version):
                    return
                expire_in_place(ctx.world, 'skill_state')
                ctx.reduce_cooldown('skill', SKILL_CANCEL_CD_REDUCTION_FRAMES)
                ctx.log('state_expire', key='xianyun.skill_state', target_id=None)

            ctx.schedule(ctx.frame + dur_frames, expire_skill_state, priority=0)
            return True

        if name == 'burst' and event.operation == 'refresh':
            version = ctx.version('burst')
            own_idx = _owner_index(ctx)

            def update_a4_atk():
                if not ctx.current('burst', version) or ctx.state is None or not ctx.state.burst_active:
                    return
                ctx.state.a4_atk = resolve_member_stats(ctx.world, own_idx)['attack']
                ctx.schedule(ctx.frame + A4_ATK_UPDATE_INTERVAL_FRAMES, update_a4_atk)

            if ctx.member.character.ascension >= 4:
                update_a4_atk()

            def expire_burst():
                if not ctx.current('burst', version):
                    return
                expire_in_place(ctx.world, 'burst')
                ctx.log('state_expire', key='xianyun.burst', target_id=None)

            ctx.schedule(ctx.frame + BURST_DURATION_FRAMES, expire_burst, priority=0)
            return True

        if name == 'a1_stack':
            def expire_a1_stack():
                if ctx.state is not None and ctx.state.a1_stacks > 0:
                    ctx.state.a1_stacks -= 1

            ctx.schedule(ctx.frame + A1_DURATION_FRAMES, expire_a1_stack, priority=0)
            return True

        if name == 'a4_icd':
            version = ctx.version('a4_icd')

            def reset_a4():
                if ctx.current('a4_icd', version) and ctx.state is not None:
                    ctx.state.a4_ready = True

            ctx.schedule(ctx.frame + A4_ICD_FRAMES, reset_a4, priority=0)
            return True

        if name == 'c2':
            version = ctx.version('c2')

            def expire_c2():
                if not ctx.current('c2', version):
                    return
                expire_in_place(ctx.world, 'c2')
                ctx.log('state_expire', key='xianyun.c2', target_id=None)

            ctx.schedule(ctx.frame + C2_DURATION_FRAMES, expire_c2, priority=0)
            return True

        if name == 'c4_icd':
            version = ctx.version('c4_icd')

            def reset_c4():
                if ctx.current('c4_icd', version) and ctx.state is not None:
                    ctx.state.c4_ready = True

            ctx.schedule(ctx.frame + C4_ICD_FRAMES, reset_c4, priority=0)
            return True

        if name == 'c6':
            version = ctx.version('c6')

            def expire_c6():
                if not ctx.current('c6', version):
                    return
                expire_in_place(ctx.world, 'c6')
                ctx.log('state_expire', key='xianyun.c6', target_id=None)

            ctx.schedule(ctx.frame + C6_DURATION_FRAMES, expire_c6, priority=0)
            return True

        return False

    def configure_period(ctx, execution, effect, period):
        if effect.effect_id == 'xianyun.burst_heal':
            period.first = BURST_HITMARK + BURST_HEAL_FIRST_OFFSET
            period.interval = BURST_HEAL_INTERVAL_FRAMES
            period.count = BURST_HEAL_TICKS

    def followup_delay(ctx, followup, ordinal):
        if followup.skill.source is not None and followup.skill.source.key == 'starwicker':
            return float(STARWICKER_DELAY_FRAMES)
        return None

    def resolved(ctx, execution, skill):
        nonlocal skill_was_c6
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key in DRIFTCLOUD_KEYS:
            ctx.version('skill_state')
            if not skill_was_c6 and ctx.ready('particles'):
                ctx.gate('particles', PARTICLE_ICD_FRAMES)
                ctx.particles(SKILL_PARTICLES, 'anemo')
                record_rule('skill', True, f'闲云冲击波命中，产生 {SKILL_PARTICLES} 个风元素微粒')
            skill_was_c6 = False

    def expire_state(ctx, key, target):
        name = key.removeprefix('xianyun.')
        if not key.startswith('xianyun.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    def adjust_party_timing(ctx, actor, key, previous, timing, origins):
        """仙力助推期间其他角色的跳跃：照 gcsim 通用 Jump（template/character/stam.go），60 帧内只能接下落攻击，
        单手剑 / 长柄武器 5 / 9 帧、其余武器 4 / 8 帧接低空 / 高空下落攻击（闲云自身见 adjust_timing）。"""
        state = ctx.state
        if actor == ctx.owner or key != 'jump' or state is None:
            return
        if not (state.burst_active and state.adeptal_assist_stacks > 0):
            return
        low, high = (5.0, 9.0) if read_character_weapon_type(actor) in AIRBORNE_LONG_WEAPONS else (4.0, 8.0)
        if origins.get('duration_frames') == 'builtin':
            timing.duration_frames = float(AIRBORNE_JUMP_DURATION)
        for target, frames in (('low_plunge', low), ('high_plunge', high)):
            if origins.get(f'transition_frames.{target}') in (None, 'builtin'):
                timing.transition_frames[target] = frames

    return BattleAdapter(
        normal_count=4,
        talent_categories=TALENT_CATEGORIES,
        action_params=ACTION_PARAMS,
        resolve_action=resolve_action,
        initialize=initialize,
        charges=charges,
        adjust_timing=adjust_timing,
        adjust_party_timing=adjust_party_timing,
        prepare_hit=prepare_hit,
        sample_cast=sample_cast,
        state_event=state_event,
        configure_period=configure_period,
        followup_delay=followup_delay,
        resolved=resolved,
        expire_state=expire_state,
    )
