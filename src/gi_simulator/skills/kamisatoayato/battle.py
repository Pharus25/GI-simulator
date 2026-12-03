"""神里绫人的时间相关特例：泷廻鉴花瞬水剑形态与 3 段普攻、快照帧捕获浪闪层数、水影延迟、
瞬水剑 1.9 秒产球、水花剑周期与单目标命中、突破四后台回能、四命全队攻速、六命追击延迟、退场解除战技。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from .definition import (
    A4_INTERVAL_FRAMES,
    A4_NAME,
    BURST_MARK_CYCLE,
    BURST_RANDOM_HIT,
    BURST_START,
    BURST_TICK_COUNT,
    BURST_TICK_INTERVAL,
    C4_ATTACK_SPEED,
    C6_FIRST_DELAY,
    C6_STRIKE_GAP,
    DEFAULT_ILLUSION_DELAY,
    PARTICLE_EXTRA_CHANCE,
    PARTICLE_ICD_FRAMES,
    PLUNGE_COLLISION_FRAME,
    PLUNGE_PARAMS,
    SKILL_NAME,
    SKILL_PARAMS,
    TAKIMEGURI_TERM,
)
from .mechanics import (
    EXPIRY_KEYS,
    ID,
    SHUNSUIKEN_ACTIONS,
    SHUNSUIKEN_KEYS,
    a4_energy_event,
    exit_skill,
    expire_in_place,
    illusion_delay_frames,
    plunge_collision_enabled,
    record_rule,
)
from .models import KamisatoayatoHitInputs

ACTION_PARAMS = {
    'skill': SKILL_PARAMS,
    'low_plunge': PLUNGE_PARAMS,
    'high_plunge': PLUNGE_PARAMS,
}
TALENT_CATEGORIES = {
    'shunsuiken_normal_attack_1': 'skill',
    'shunsuiken_normal_attack_2': 'skill',
    'shunsuiken_normal_attack_3': 'skill',
    'water_illusion': 'skill',
    'bloomwater_tick': 'burst',
    'c6_shunsuiken': 'skill',
}
SHUNSUIKEN_MAP = {
    'normal_attack_1': 'shunsuiken_normal_attack_1',
    'normal_attack_2': 'shunsuiken_normal_attack_2',
    'normal_attack_3': 'shunsuiken_normal_attack_3',
}


def normal_count_for(state) -> int:
    return 3 if state is not None and state.skill_active else 5


def resolve_action(state, key: str) -> str:
    if state is not None and state.skill_active:
        return SHUNSUIKEN_MAP.get(key, key)
    return key


def coordinated_variant(state) -> str | None:
    return 'skill' if state is not None and state.skill_active else None


def battle_adapter() -> BattleAdapter:
    # 每场战斗独立的闭合状态：最近一次战技的水影破裂延迟、瞬水剑快照帧浪闪层数、水花剑各跳命中结果。
    # 水花剑每 30 帧一跳但 38 帧后才命中，相邻两跳在空中重叠，因此必须在每跳开始时（sample_cast）就判定命中。
    last_illusion_delay = DEFAULT_ILLUSION_DELAY
    captured_namisen: dict[int, int] = {}
    bloom_hits: dict[int, bool] = {}

    def schedule_a4(ctx, delay: int) -> None:
        if ctx.member.character.ascension < 4:
            return
        version = ctx.version('a4')

        def tick():
            if not ctx.current('a4', version):
                return
            event = a4_energy_event(ctx.world)
            if event is None:
                return
            ctx.run_effects(ActionEffects(energy_events=[event]), A4_NAME)
            ctx.schedule(ctx.frame + A4_INTERVAL_FRAMES, tick)

        ctx.schedule(ctx.frame + delay, tick, priority=0 if delay == 0 else 1)

    def initialize(ctx, supplied: bool) -> None:
        schedule_a4(ctx, 0)

    def adjust_timing(ctx, key, previous, timing, origins) -> None:
        if key in ('low_plunge', 'high_plunge') and plunge_collision_enabled(ctx.action_params):
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(PLUNGE_COLLISION_FRAME), *timing.hit_frames]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0.0),
                    1: AttachmentConfig(aura_units=1.0, icd_frames=0.0, blunt=True),
                }

    def sample_cast(ctx, execution) -> None:
        nonlocal last_illusion_delay
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            last_illusion_delay = illusion_delay_frames(execution.action.params)
        elif key in SHUNSUIKEN_ACTIONS:
            stacks = ctx.state.namisen_stacks if ctx.state is not None and ctx.state.skill_active else 0
            captured_namisen[id(execution)] = stacks
        elif key == 'bloomwater_tick' and ctx.state is not None:
            # sample_cast 早于 build_effects，此时 burst_ticks 为 0-based 序号（0, 1, 2, ...）。
            marked = ctx.state.burst_ticks % BURST_MARK_CYCLE == 0
            bloom_hits[id(execution)] = marked or ctx.random() < BURST_RANDOM_HIT

    def prepare_hit(ctx, execution, hit) -> None:
        if execution.actor != ctx.owner:
            return
        eid = id(execution)
        key = getattr(execution.action, 'key', '')
        if key in SHUNSUIKEN_ACTIONS and eid in captured_namisen:
            hit.character_inputs[ID] = KamisatoayatoHitInputs(namisen_stacks=captured_namisen.pop(eid))
        elif key == 'bloomwater_tick' and eid in bloom_hits:
            hit.hit = bloom_hits.pop(eid)

    def configure_period(ctx, execution, effect, period) -> None:
        if effect.effect_id == 'kamisatoayato.burst':
            period.first, period.interval, period.count = BURST_START, BURST_TICK_INTERVAL, BURST_TICK_COUNT

    def followup_delay(ctx, followup, ordinal) -> float | None:
        key = followup.skill.source.key if followup.skill.source else ''
        if key == 'water_illusion':
            return float(last_illusion_delay)
        if key == 'c6_shunsuiken':
            return float(C6_FIRST_DELAY + ordinal * C6_STRIKE_GAP)
        return None

    def resolved(ctx, execution, skill) -> None:
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key not in SHUNSUIKEN_KEYS:
            return
        if ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_ICD_FRAMES)
            count = 2 if ctx.random() < PARTICLE_EXTRA_CHANCE else 1
            ctx.particles(count, 'hydro')

    def before_switch(ctx) -> None:
        if ctx.active_id != ctx.owner:
            return
        if ctx.state is not None and ctx.state.skill_active:
            exit_skill(ctx.state)
            ctx.invalidate_state('kamisatoayato.skill')
            record_rule('skill', True, f'{SKILL_NAME}：神里绫人退场，{TAKIMEGURI_TERM}解除')
        schedule_a4(ctx, A4_INTERVAL_FRAMES)

    def after_switch(ctx) -> None:
        if ctx.active_id == ctx.owner:
            ctx.version('a4')

    def party_attack_speed(ctx, actor) -> float:
        return C4_ATTACK_SPEED / 100 if ctx.state is not None and ctx.state.c4_active else 0.0

    def expire_state(ctx, key, target) -> bool:
        name = key.removeprefix('kamisatoayato.')
        if not key.startswith('kamisatoayato.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=5,
        normal_count_for=normal_count_for,
        resolve_action=resolve_action,
        coordinated_variant=coordinated_variant,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        prepare_hit=prepare_hit,
        configure_period=configure_period,
        followup_delay=followup_delay,
        resolved=resolved,
        before_switch=before_switch,
        after_switch=after_switch,
        party_attack_speed=party_attack_speed,
        expire_state=expire_state,
    )
