"""流浪者的时间相关特例：优风倾姿动作映射与空居力消耗、退出下落延迟、A1 元素吸收、A4 倾落抽样、C1 攻速、C6 追加与产球。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import PLAIN_WALK, shift_snapshot
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import (
    A1_ELECTRO_ICD_FRAMES,
    A1_ELEMENTS,
    A1_MAX_ELEMENTS,
    A4_BASE_PROB,
    A4_ICD_FRAMES,
    A4_PROB_STEP,
    A4_RELEASE_FRAMES,
    A4_TRAVEL_FRAMES,
    C1_ATK_SPD,
    C6_EXTRA_DELAY_FRAMES,
    C6_ICD_FRAMES,
    C6_MAX_PROCS,
    C6_POINT_THRESHOLD,
    DRAIN_INTERVAL_FRAMES,
    FALL_DELAY_FRAMES,
    LOW_PLUNGE_HITMARK,
    NORMAL_PARAMS,
    NORMAL_TRAVEL_DEFAULT,
    PARTICLE_ICD_FRAMES,
    PLUNGE_AVAILABLE_FRAMES,
    PLUNGE_COLLISION_HITMARK,
    PLUNGE_FALL_DELAY_FRAMES,
    PLUNGE_PARAMS,
    SKILL_COOLDOWN,
)
from .mechanics import exit_windfavored_in_place, record_rule
from .models import WandererInputs

WINDFAVORED_MAP = {
    'normal_attack_1': 'windfavored_normal_1',
    'normal_attack_2': 'windfavored_normal_2',
    'normal_attack_3': 'windfavored_normal_3',
    'charged_attack': 'windfavored_charged',
    'dash': 'windfavored_dash',
    'jump': 'windfavored_jump',
    'skill': 'skill_exit',
    'burst': 'windfavored_burst',
}

TALENT_CATEGORIES = {
    'windfavored_normal_1': 'normal',
    'windfavored_normal_2': 'normal',
    'windfavored_normal_3': 'normal',
    'windfavored_charged': 'normal',
    'windfavored_dash': 'normal',
    'windfavored_jump': 'normal',
    'skill_exit': 'skill',
    'windfavored_burst': 'burst',
    'a4_arrow': 'normal',
    'c6_extra': 'normal',
}

FOREGROUND = frozenset({
    'normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack',
    'dash', 'jump', 'burst', 'low_plunge', 'high_plunge', 'skill',
})


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _shift_all(timing, frames: float) -> None:
    if frames == 0:
        return
    timing.hit_frames = [f + frames for f in timing.hit_frames]
    shift_snapshot(timing, frames)
    timing.duration_frames = max(0.0, timing.duration_frames + frames)
    timing.transition_frames = {k: max(0.0, v + frames) for k, v in timing.transition_frames.items()}


def resolve_action(state, key: str) -> str:
    if state is not None and state.windfavored and state.points > 0:
        return WINDFAVORED_MAP.get(key, key)
    return key


def coordinated_variant(state) -> str | None:
    return 'windfavored' if state is not None and state.windfavored and state.points > 0 else None


def attack_speed(ctx) -> float:
    if ctx.state is not None and ctx.state.windfavored and ctx.state.points > 0 and _cons(ctx) >= 1:
        return C1_ATK_SPD / 100
    return 0.0


def battle_adapter() -> BattleAdapter:
    plunge = {'until': -1}

    def end_windfavored(ctx, *, plunge_window: bool = True) -> None:
        exit_windfavored_in_place(ctx.world, plunge_available=plunge_window)
        ctx.version('windfavored')
        ctx.invalidate_state('wanderer.windfavored')
        ctx.start_cooldown('skill', round(SKILL_COOLDOWN * 60))
        if plunge_window:
            plunge['until'] = ctx.frame + PLUNGE_AVAILABLE_FRAMES
            plunge_version = ctx.version('plunge')

            def expire_plunge():
                if ctx.current('plunge', plunge_version):
                    plunge['until'] = -1
                    if ctx.state is not None:
                        ctx.state.plunge_available = False

            ctx.schedule(ctx.frame + PLUNGE_AVAILABLE_FRAMES, expire_plunge, priority=0)
        else:
            plunge['until'] = -1

    def start_drain(ctx) -> None:
        version = ctx.version('windfavored')

        def drain():
            if not ctx.current('windfavored', version) or ctx.state is None or not ctx.state.windfavored:
                return
            if ctx.state.points > 0:
                ctx.state.points -= 1
            if ctx.state.points > 0:
                ctx.schedule(ctx.frame + DRAIN_INTERVAL_FRAMES, drain)

        ctx.schedule(ctx.frame + DRAIN_INTERVAL_FRAMES, drain)

    def prepare_inputs(ctx, execution) -> None:
        if execution.actor != ctx.owner:
            return
        key = getattr(execution.action, 'key', '')
        absorb: tuple[str, ...] = ()
        c4_elem = None
        if key == 'skill':
            if ctx.member.character.ascension >= 1:
                present = ctx.absorbable_elements_around_player
                found = [e for e in A1_ELEMENTS if e in present][:A1_MAX_ELEMENTS]
                if not found and ctx.state is not None and ctx.state.absorb_elements:
                    found = [e for e in ctx.state.absorb_elements if e in A1_ELEMENTS][:A1_MAX_ELEMENTS]
                absorb = tuple(found)
                if _cons(ctx) >= 4 and len(absorb) >= 1:
                    remaining = [e for e in A1_ELEMENTS if e not in absorb]
                    if remaining:
                        c4_elem = remaining[min(len(remaining) - 1, int(ctx.random() * len(remaining)))]
        ctx.world.character_inputs[ctx.owner] = WandererInputs(
            absorb_elements=absorb,
            c4_element=c4_elem,
            battle_managed=True,
        )

    def adjust_timing(ctx, key, previous, timing, origins) -> None:
        state = ctx.state
        fall_delay = 0
        if (key in FOREGROUND or PLAIN_WALK.fullmatch(key)) and state is not None and state.windfavored and state.points <= 0:
            end_windfavored(ctx, plunge_window=True)
            fall_delay = PLUNGE_FALL_DELAY_FRAMES if key == 'low_plunge' else FALL_DELAY_FRAMES

        if key == 'low_plunge' and not execution_is_background(key):
            if ctx.frame > plunge['until'] and fall_delay == 0:
                raise ValueError('wanderer.low_plunge: only available after Windfavored state ends')
            plunge['until'] = -1
            if ctx.action_params.get('collision', 0) == 1 and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(PLUNGE_COLLISION_HITMARK), float(LOW_PLUNGE_HITMARK)]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0.0, icd_frames=0),
                    1: AttachmentConfig(aura_units=1.0, icd_frames=0),
                }

        if key in ('normal_attack_1', 'normal_attack_2', 'normal_attack_3',
                   'windfavored_normal_1', 'windfavored_normal_2', 'windfavored_normal_3'):
            travel = ctx.action_params.get('travel', NORMAL_TRAVEL_DEFAULT)
            if travel != NORMAL_TRAVEL_DEFAULT and origins.get('hit_frames') == 'builtin':
                delta = travel - NORMAL_TRAVEL_DEFAULT
                timing.hit_frames = [f + delta for f in timing.hit_frames]

        # gcsim 前摇偏移（attackWindupNormal / attackWindupE / chargeWindupNormal / chargeWindupE）。
        # previous 是上一动作的类别（battle.timing.category）：普攻 'normal'、重击 'charged'、爆发 'burst'，
        # 冲刺 / 跳跃保留键名（状态内为 windfavored_dash / windfavored_jump）。
        if key == 'windfavored_charged' and (speed := attack_speed(ctx)):
            # gcsim 对刀风界的后摇同样按攻速缩放（AtkSpdAdjust）；引擎只缩放普攻类别，这里按同一公式补上一命攻速。
            factor = min(speed, .1 + (speed - .1) / 2)
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames -= int(timing.duration_frames * factor)
            for transition, value in list(timing.transition_frames.items()):
                if origins.get('transition_frames.' + transition) == 'builtin':
                    timing.transition_frames[transition] = value - int(value * factor)

        dash = previous in ('dash', 'windfavored_dash')
        jump = previous in ('jump', 'windfavored_jump')
        windup = 0
        if key == 'normal_attack_1' and previous == 'normal':
            windup = 3
        elif key in ('normal_attack_1', 'normal_attack_2', 'normal_attack_3') and previous in ('charged', 'burst'):
            windup = -2
        elif key in ('windfavored_normal_1', 'windfavored_normal_2', 'windfavored_normal_3'):
            if dash:
                windup = -3
            elif previous == 'charged' or jump:
                windup = -2
        elif key == 'charged_attack':
            if previous == 'normal':
                windup = -2
            elif previous == 'low_plunge':
                windup = -4
        elif key == 'windfavored_charged':
            if previous == 'normal':
                windup = -4
            elif previous == 'charged' or jump:
                windup = -7
            elif previous == 'burst':
                windup = -2
            elif dash:
                windup = -9

        if windup != 0:
            _shift_all(timing, windup)

        if key == 'windfavored_dash' and state is not None and state.a4_active and origins.get('hit_frames') == 'builtin':
            timing.hit_frames = [float(r + A4_TRAVEL_FRAMES) for r in A4_RELEASE_FRAMES]
            timing.hit_snapshot_frames = {i: float(r) for i, r in enumerate(A4_RELEASE_FRAMES)}
            timing.icd_group = 'wanderer.a4'
            timing.icd_frames = 60.0
            timing.icd_sequence = [1.0]
            timing.aura_units = 1.0

        if fall_delay > 0:
            _shift_all(timing, fall_delay)

    def state_event(ctx, event) -> bool:
        if event.source_id != ctx.owner:
            return False
        if event.key == 'wanderer.windfavored':
            if event.operation == 'refresh':
                start_drain(ctx)
                return False
            if event.operation == 'clear':
                end_windfavored(ctx, plunge_window=True)
                return True
        return False

    def expire_state(ctx, key: str, target) -> bool:
        if key == 'wanderer.windfavored':
            if ctx.state is not None and ctx.state.windfavored:
                end_windfavored(ctx, plunge_window=True)
            return True
        if key == 'wanderer.plunge':
            plunge['until'] = -1
            if ctx.state is not None:
                ctx.state.plunge_available = False
            return True
        return False

    def resolved(ctx, execution, skill) -> None:
        source = skill.source
        action_key = getattr(execution.action, 'key', '')
        if source is None or source.character_id != ctx.owner or ctx.state is None:
            return
        if action_key not in ('windfavored_normal_1', 'windfavored_normal_2', 'windfavored_normal_3', 'windfavored_charged'):
            return
        if source.key == 'c6_extra':
            return
        if not ctx.state.windfavored:
            return

        if ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_ICD_FRAMES)
            ctx.particles(1, 'anemo')

        # resolved 在同一次命中的 mechanics.after_hit 之前执行：这里按战斗门控写好就绪标记，
        # 会触发时当帧起算冷却，after_hit 再据此回能 / 回复空居力。
        state = ctx.state
        if 'electro' in state.a1_elements:
            state.a1_electro_ready = ctx.ready('a1_electro')
            if state.a1_electro_ready:
                ctx.gate('a1_electro', A1_ELECTRO_ICD_FRAMES)

        if (_cons(ctx) >= 6 and action_key != 'windfavored_charged' and state.points > 0
                and state.c6_count < C6_MAX_PROCS and state.points < C6_POINT_THRESHOLD):
            state.c6_ready = ctx.ready('c6')
            if state.c6_ready:
                ctx.gate('c6', C6_ICD_FRAMES)

        if ctx.member.character.ascension >= 4 and not ctx.state.a4_active and ctx.ready('a4'):
            ctx.gate('a4', A4_ICD_FRAMES)
            if ctx.random() <= ctx.state.a4_prob:
                ctx.state.a4_active = True
                ctx.state.a4_prob = A4_BASE_PROB
                record_rule('a4', True, '获得倾落效果')
            else:
                ctx.state.a4_prob = min(1.0, ctx.state.a4_prob + A4_PROB_STEP)
                record_rule('a4', False, '未触发倾落，提升下次概率', next_prob=ctx.state.a4_prob)

    def before_switch(ctx) -> None:
        if ctx.active_id != ctx.owner or ctx.state is None or not ctx.state.windfavored:
            return
        if ctx.state.points > 0:
            raise ValueError('wanderer: cannot swap out during Windfavored state')
        end_windfavored(ctx, plunge_window=False)

    def followup_delay(ctx, followup, ordinal: int) -> float:
        if followup.skill.source is not None and followup.skill.source.key == 'c6_extra':
            return float(C6_EXTRA_DELAY_FRAMES)
        return 0.0

    return BattleAdapter(
        normal_count=3,
        resolve_action=resolve_action,
        cooldown_keys={'skill_exit': 'skill', 'windfavored_burst': 'burst'},
        talent_categories=TALENT_CATEGORIES,
        action_params={
            'low_plunge': PLUNGE_PARAMS,
            'normal_attack_1': NORMAL_PARAMS,
            'normal_attack_2': NORMAL_PARAMS,
            'normal_attack_3': NORMAL_PARAMS,
            'windfavored_normal_1': NORMAL_PARAMS,
            'windfavored_normal_2': NORMAL_PARAMS,
            'windfavored_normal_3': NORMAL_PARAMS,
        },
        coordinated_variant=coordinated_variant,
        prepare_inputs=prepare_inputs,
        adjust_timing=adjust_timing,
        state_event=state_event,
        expire_state=expire_state,
        resolved=resolved,
        before_switch=before_switch,
        attack_speed=attack_speed,
        followup_delay=followup_delay,
    )


def execution_is_background(key: str) -> bool:
    return key in ('a4_arrow', 'c6_extra')
