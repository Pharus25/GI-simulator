"""温迪的时间相关特例：高天之歌点按/长按锁面板与产球、风神之诗第 104 帧锁面板与 20/15 跳元素转化、突破四回能、一命分裂箭与四命吃球增伤。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .definition import (DEFINITION, ABSORB_ELEMENTS, C4_NAME, C4_DURATION, DEFAULT_TRAVEL,
                         SKILL_TAP_PARTICLES, SKILL_HOLD_PARTICLES, SKILL_HOLD_HITMARK, SKILL_HOLD_DURATION,
                         SKILL_HOLD_COOLDOWN_FRAMES, SKILL_HOLD_COOLDOWN_START, SKILL_HOLD_PLUNGE_CANCEL,
                         AIM_PHYS_HITMARK, AIM_PHYS_DURATION, BURST_SNAPSHOT_FRAME, BURST_FIRST_TICK,
                         BURST_TICK_INTERVAL, BURST_ANEMO_TICKS, BURST_ABSORB_TICKS, BURST_ABSORB_START,
                         BURST_ABSORB_INTERVAL, BURST_ABSORB_MAX_CHECKS, BURST_A4_FRAME,
                         NORMAL_PARAMS, AIM_PARAMS, SKILL_PARAMS)
from .mechanics import (ID, NORMALS, EXPIRY_KEYS, ELEMENT_MAP, a4_energy_events, absorb_in_place,
                        expire_in_place, parse_hold, parse_travel, record_rule)

ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
    'skill': SKILL_PARAMS,
}
TALENT_CATEGORIES = {'aimed_shot': 'normal', 'burst_dot': 'burst', 'burst_absorb': 'burst'}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _talent_level(ctx, slot: str) -> int:
    attr = {'combat1': 'normal', 'combat2': 'skill', 'combat3': 'burst'}[slot]
    base = getattr(ctx.member.talents, attr) if ctx.member.talents is not None else 10
    return DEFINITION.talent_level(slot, base, _cons(ctx), 'base')


def battle_adapter():
    burst_snap = None

    def adjust_timing(ctx, key, previous, timing, origins):
        params = ctx.action_params
        if key in NORMALS:
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
        elif key in ('aimed_shot', 'charged_attack'):
            travel = parse_travel(params)
            if key == 'charged_attack' and not parse_hold(params, default=1):
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [float(AIM_PHYS_HITMARK + travel)]
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = float(AIM_PHYS_DURATION)
                timing.transition_frames = {
                    'dash': float(AIM_PHYS_HITMARK),
                    'jump': float(AIM_PHYS_HITMARK),
                }
            else:
                delta = travel - DEFAULT_TRAVEL
                if delta and origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [f + delta for f in timing.hit_frames]
            if _cons(ctx) >= 1 and origins.get('hit_frames') == 'builtin':
                h = timing.hit_frames[0]
                timing.hit_frames = [h, h, h]
        elif key == 'skill' and parse_hold(params, default=0):
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(SKILL_HOLD_HITMARK)]
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(SKILL_HOLD_DURATION)
            timing.cooldown_frames = float(SKILL_HOLD_COOLDOWN_FRAMES)
            timing.cooldown_start_frame = float(SKILL_HOLD_COOLDOWN_START)
            timing.transition_frames = {'plunge': float(SKILL_HOLD_PLUNGE_CANCEL)}
        elif key == 'burst_absorb' and ctx.state is not None and ctx.state.burst_absorb is not None:
            timing.icd_group = f'venti.burst_{ctx.state.burst_absorb}'

    def sample_cast(ctx, execution):
        nonlocal burst_snap
        key = getattr(execution.action, 'key', '')
        if key in ('skill', 'skill_hold'):
            # gcsim：高天之歌点按与长按均在第 0 帧锁面板。
            ctx.freeze_stats(execution)
            return
        if key in ('aimed_shot', 'charged_attack'):
            # gcsim：瞄准射击在放箭帧（15 / 86 帧）锁面板，飞行 travel 帧后命中。
            params = getattr(execution.action, 'params', {})
            release = AIM_PHYS_HITMARK if (key == 'aimed_shot' or not parse_hold(params, default=1)) else 86
            ctx.schedule(execution.start + release, lambda: ctx.freeze_stats(execution), priority=0)
            return
        if key != 'burst':
            return
        version = ctx.version('burst')
        start = execution.start
        burst_level = _talent_level(ctx, 'combat3')
        dot_skill = DEFINITION.damage('burst_dot', burst_level, 'final')
        burst_snap = None

        def take_snapshot():
            nonlocal burst_snap
            if not ctx.current('burst', version):
                return
            burst_snap = ctx.freeze_stats(execution)

        ctx.schedule(start + BURST_SNAPSHOT_FRAME, take_snapshot, priority=0)

        for i in range(BURST_ANEMO_TICKS):
            def fire_anemo():
                if not ctx.current('burst', version):
                    return
                ctx.start_action(dot_skill, snapshot=burst_snap)
            ctx.schedule(start + BURST_FIRST_TICK + BURST_TICK_INTERVAL * i, fire_anemo)

        def check_absorb(count):
            if not ctx.current('burst', version) or count >= BURST_ABSORB_MAX_CHECKS:
                return
            present = ctx.absorbable_elements
            elem = next((e for e in ABSORB_ELEMENTS if e in present), None)
            if elem is not None and ctx.state is not None and absorb_in_place(ctx.state, elem):
                abs_skill = DEFINITION.damage('burst_absorb', burst_level, 'final').model_copy(
                    update={'element': ELEMENT_MAP[elem]})
                for i in range(BURST_ABSORB_TICKS):
                    def fire_absorb(s=abs_skill):
                        if not ctx.current('burst', version):
                            return
                        ctx.start_action(s, snapshot=burst_snap)
                    ctx.schedule(ctx.frame + BURST_TICK_INTERVAL * i, fire_absorb)
                return
            ctx.schedule(ctx.frame + BURST_ABSORB_INTERVAL, lambda: check_absorb(count + 1))

        ctx.schedule(start + BURST_ABSORB_START, lambda: check_absorb(0))

        def finish_burst():
            if not ctx.current('burst', version):
                return
            if ctx.member.character.ascension >= 4:
                events = a4_energy_events(ctx.world)
                if events:
                    ctx.run_effects(ActionEffects(energy_events=events), '暴风之眼')
            expire_in_place(ctx.world, 'burst')

        ctx.schedule(start + BURST_A4_FRAME, finish_burst, priority=0)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key == 'skill':
            ctx.particles(SKILL_TAP_PARTICLES, 'anemo')
        elif source.key == 'skill_hold':
            ctx.particles(SKILL_HOLD_PARTICLES, 'anemo')

    def on_particles(ctx, count, element):
        if _cons(ctx) < 4 or ctx.active_id != ctx.owner or ctx.state is None:
            return
        ctx.state.c4_active = True
        ctx.state_event(StateEvent(source_id=ID, key='venti.c4', operation='refresh', duration=C4_DURATION))
        record_rule('c4', True, f'{C4_NAME}：获取元素微粒，风元素伤害提升', duration=C4_DURATION)

    def state_event(ctx, event):
        if event.source_id == ID and event.key == 'venti.burst':
            # 暴风之眼持续至第 574 帧（突破四结算时结束，gcsim 480+94）。
            return True
        return False

    def expire_state(ctx, key, target):
        name = key.removeprefix('venti.')
        if not key.startswith('venti.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=6, action_params=ACTION_PARAMS, talent_categories=TALENT_CATEGORIES,
                         adjust_timing=adjust_timing, sample_cast=sample_cast, resolved=resolved,
                         on_particles=on_particles, state_event=state_event, expire_state=expire_state)
