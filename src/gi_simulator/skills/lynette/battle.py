"""琳妮特的时间相关特例：战技长按与流涌之刃、命中治疗与 4 秒扣血、惊奇猫猫盒周期/元素转化/彩练术弹、C2/C4/C6。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import merge_timings
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from .definition import (
    ABSORB_PRIORITY,
    BURST_ABSORB_INTERVAL_FRAMES,
    BURST_FIRST_TICK_FRAME,
    BURST_SPAWN_FRAME,
    BURST_SWIRL_CONTACT_FRAMES,
    BURST_TICK_INTERVAL_FRAMES,
    BURST_VIVID_INTERVAL_FRAMES,
    C4_SKILL_CHARGES,
    C6_DURATION,
    DEFINITION,
    SKILL_ALIGNED_ICD_FRAMES,
    SKILL_DRAIN_INTERVAL_FRAMES,
    SKILL_DRAIN_TICKS,
    SKILL_HOLD_END_ALIGNED_HITMARK,
    SKILL_HOLD_END_C6_START,
    SKILL_HOLD_END_HITMARK,
    SKILL_HOLD_OFFSET_FRAMES,
    SKILL_PARAMS,
    SKILL_PARTICLES,
    SKILL_PARTICLE_ICD_FRAMES,
    SKILL_PRESS_ALIGNED_HITMARK,
    SKILL_PRESS_C6_START,
    SKILL_PRESS_HITMARK,
    SKILL_NAME,
)
from .mechanics import (
    EXPIRY_KEYS,
    ID,
    absorb_box,
    apply_skill_drain,
    cons_of,
    expire_in_place,
    make_skill_heal,
    parse_hold_param,
    record_rule,
)

ABSORB_ELEMENTS = frozenset(ABSORB_PRIORITY)
TALENT_CATEGORIES = {'surging_blade': 'skill', 'bogglecat_tick': 'burst', 'vivid_shot': 'burst'}


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'skill':
        hold = parse_hold_param(ctx.action_params)
        if hold <= 0:
            return
        delay = float(hold + SKILL_HOLD_OFFSET_FRAMES)
        if origins.get('duration_frames') == 'builtin':
            timing.duration_frames = delay + 41.0
        if origins.get('hit_frames') == 'builtin':
            timing.hit_frames = [delay + float(SKILL_HOLD_END_HITMARK)]
        if origins.get('cooldown_start_frame') in (None, 'builtin'):
            timing.cooldown_start_frame = delay + 14.0
        hold_transitions = {
            'normal': delay + 29.0,
            'charged': delay + 41.0,
            'skill': delay + 29.0,
            'burst': delay + 29.0,
            'dash': delay + 28.0,
            'jump': delay + 31.0,
            'swap': delay + 27.0,
        }
        for target, val in hold_transitions.items():
            if origins.get(f'transition_frames.{target}') in (None, 'builtin'):
                timing.transition_frames[target] = val
    elif key == 'vivid_shot' and cons_of(ctx.member) >= 2:
        if origins.get('hit_frames') == 'builtin' and len(timing.hit_frames) == 1:
            travel = timing.hit_frames[0]
            timing.hit_frames = [travel, travel]
            timing.hit_snapshot_frames = {0: 0.0, 1: 0.0}


def expire_state(ctx, key, target):
    name = key.removeprefix('lynette.')
    if not key.startswith('lynette.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter() -> BattleAdapter:
    timers = {'box': 0, 'box_end': 0}
    done_skill_execs: dict[int, object] = {}
    box_icd: dict[tuple, tuple[int, int]] = {}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def charges(ctx, key: str) -> int:
        if key == 'skill' and cons_of(ctx.member) >= 4:
            return C4_SKILL_CHARGES
        return 1

    def _pass_box_icd(frame: int, execution, skill, index: int) -> bool:
        """盒子自身受击 ICD 判定（对应 gcsim BogglecatBox.HandleAttack 的 WillApplyEle）。"""
        config = execution.timing
        override = config.hit_applications.get(index)
        if override is not None:
            config, _ = merge_timings(('action', config), ('hit', override))
        if skill.reaction_damage:
            units = override.aura_units if override is not None and override.aura_units is not None else 0
        else:
            units = 1 if config.aura_units is None else config.aura_units
        if units <= 0:
            return False
        group = config.icd_group or (
            'normal' if skill.damage_type == 'normal' else getattr(execution.action, 'key', skill.name)
        )
        identity = (execution.actor, group)
        last, count = box_icd.get(identity, (-10000, 0))
        interval = config.icd_frames if config.icd_frames is not None else 150
        if frame - last >= interval:
            last, count = frame, 0
        sequence = config.icd_sequence
        if sequence is not None:
            allowed = count < len(sequence) and sequence[count] > 0
        else:
            allowed = count % (config.icd_hits or 3) == 0
            if config.icd_hits is None and count >= 24:
                allowed = False
        box_icd[identity] = (last, count + 1)
        return allowed

    def _trigger_absorb(ctx, token: int, element: str) -> None:
        state = ctx.state
        if token != timers['box'] or state is None or not state.box_active or state.box_absorbed is not None:
            return
        if not absorb_box(state, ctx.member, element):
            return
        ctx.log('lynette_box_absorb', element=element)
        box_end = timers['box_end']

        def fire_vivid():
            if token == timers['box'] and ctx.state is not None and ctx.state.box_active:
                ctx.start_action('vivid_shot')

        for frame in range(ctx.frame + BURST_VIVID_INTERVAL_FRAMES, box_end + 1, BURST_VIVID_INTERVAL_FRAMES):
            ctx.schedule(frame, fire_vivid)

    def _absorb_check(ctx, token: int) -> None:
        state = ctx.state
        if token != timers['box'] or state is None or not state.box_active or state.box_absorbed is not None:
            return
        if ctx.frame > timers['box_end']:
            return
        present = ctx.absorbable_elements
        element = next((e for e in ABSORB_PRIORITY if e in present), None)
        if element is not None:
            _trigger_absorb(ctx, token, element)
            return
        nxt = ctx.frame + BURST_ABSORB_INTERVAL_FRAMES
        if nxt <= timers['box_end']:
            ctx.schedule(nxt, lambda: _absorb_check(ctx, token))

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner or execution.background:
            return
        key = getattr(execution.action, 'key', '')
        state = ctx.state
        if state is None:
            return

        if key == 'skill':
            hold = parse_hold_param(getattr(execution.action, 'params', {}))
            if hold > 0:
                delay = hold + SKILL_HOLD_OFFSET_FRAMES
                hitmark = delay + SKILL_HOLD_END_HITMARK
                aligned_hitmark = delay + SKILL_HOLD_END_ALIGNED_HITMARK
                c6_start = delay + SKILL_HOLD_END_C6_START
            else:
                hitmark = SKILL_PRESS_HITMARK
                aligned_hitmark = SKILL_PRESS_ALIGNED_HITMARK
                c6_start = SKILL_PRESS_C6_START

            if cons_of(ctx.member) >= 6:
                def activate_c6():
                    if ctx.state is None:
                        return
                    ctx.state.c6_active = True
                    c6_ver = ctx.version('c6')
                    ctx.log('lynette_c6_start', duration=C6_DURATION)

                    def expire_c6():
                        if not ctx.current('c6', c6_ver):
                            return
                        expire_in_place(ctx.world, 'c6')
                        ctx.log('state_expire', key='lynette.c6', target_id=None)

                    ctx.schedule(ctx.frame + round(C6_DURATION * 60), expire_c6, priority=0)

                ctx.schedule(execution.start + c6_start, activate_c6)

            def check_aligned():
                if not ctx.ready('aligned'):
                    return
                # gcsim AddStatus，StatusIsActive 判断。
                ctx.gate('aligned', SKILL_ALIGNED_ICD_FRAMES, inclusive=True)
                delay_frames = aligned_hitmark - hitmark
                if delay_frames <= 0:
                    ctx.start_action('surging_blade')
                else:
                    ctx.schedule(ctx.frame + delay_frames, lambda: ctx.start_action('surging_blade'))

            ctx.schedule(execution.start + hitmark, check_aligned)
            return

        if key == 'burst':
            timers['box'] += 1
            token = timers['box']
            req = ctx.world.model_copy(update={'action': execution.action, 'caster_index': ctx.index})
            burst_level = DEFINITION.action_level(req, 'combat3')
            duration_frames = round(DEFINITION.named_parameter('burst_duration', burst_level) * 60)
            spawn_frame = execution.start + BURST_SPAWN_FRAME
            box_end = spawn_frame + duration_frames
            timers['box_end'] = box_end

            def spawn_box():
                if token != timers['box'] or ctx.state is None:
                    return
                ctx.state.box_active = True
                ctx.state.box_absorbed = None
                ctx.state.a4_active = False
                box_icd.clear()
                ctx.log('lynette_box_spawn', end_frame=box_end)

                def tick_box():
                    if token == timers['box'] and ctx.state is not None and ctx.state.box_active:
                        ctx.start_action('bogglecat_tick')

                # 同 gcsim 在盒子出现时一次排好全部跳伤，使同帧命中时先于之后才排入的队友攻击结算。
                for frame in range(execution.start + BURST_FIRST_TICK_FRAME, box_end + 1, BURST_TICK_INTERVAL_FRAMES):
                    ctx.schedule(frame, tick_box)
                first_check = ctx.frame + BURST_ABSORB_INTERVAL_FRAMES
                if first_check <= box_end:
                    ctx.schedule(first_check, lambda: _absorb_check(ctx, token))

                def expire_box():
                    if token != timers['box'] or ctx.state is None:
                        return
                    expire_in_place(ctx.world, 'box')
                    ctx.log('state_expire', key='lynette.box', target_id=None)

                ctx.schedule(box_end, expire_box, priority=2)

            ctx.schedule(spawn_frame, spawn_box)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key != 'skill_thrust':
            return
        if not execution.command.hit:
            return
        if ctx.ready('particle'):
            ctx.gate('particle', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
            ctx.particles(SKILL_PARTICLES, 'anemo')
        if done_skill_execs.get(id(execution)) is execution:
            return
        done_skill_execs[id(execution)] = execution
        req = ctx.world.model_copy(update={'action': execution.action, 'caster_index': ctx.index})
        skill_level = DEFINITION.action_level(req, 'combat2')
        ctx.run_effects(ActionEffects(healings=[make_skill_heal(skill_level)]), SKILL_NAME)

        # 战技命中后第 1~4 秒各自独立扣血 6% 当前生命值（不设互斥版本，多次施放独立计时）。
        for sec in range(1, SKILL_DRAIN_TICKS + 1):
            def do_drain():
                effects = ActionEffects()
                events = apply_skill_drain(ctx.world, effects, skill_level)
                for he in events:
                    ctx.log('health', **he.model_dump(exclude={'source_id'}))
                if effects.state_events or effects.energy_events or effects.applied_effects:
                    ctx.run_effects(effects, SKILL_NAME)

            ctx.schedule(ctx.frame + sec * SKILL_DRAIN_INTERVAL_FRAMES, do_drain)

    def observe_hit(ctx, execution, skill):
        """默认几何下盒子与敌人重叠，我方有元素量且通过 ICD 的冰/火/水/雷攻击命中敌人即视为命中盒子并立即转化。"""
        state = ctx.state
        if state is None or not state.box_active or state.box_absorbed is not None:
            return
        if not execution.command.hit or execution.effects is None:
            return
        element = skill.element.name.lower()
        if element not in ABSORB_ELEMENTS:
            return
        index = len(execution.effects.damages) - execution.remaining
        if not _pass_box_icd(ctx.frame, execution, skill, index):
            return
        _trigger_absorb(ctx, timers['box'], element)

    def on_event(ctx, event):
        """扩散的范围伤害带元素量，5 帧后命中盒子并使其转化（gcsim queueSwirl 的 aoe 段；水扩散无伤害但同样附着）。"""
        state = ctx.state
        if getattr(event, 'kind', None) != 'reaction' or event.reaction != Reaction.SWIRL:
            return
        if state is None or not state.box_active or state.box_absorbed is not None:
            return
        element = next((e.name.lower() for e in event.elements if e.name.lower() in ABSORB_ELEMENTS), None)
        if element is not None:
            token = timers['box']
            ctx.schedule(ctx.frame + BURST_SWIRL_CONTACT_FRAMES, lambda: _trigger_absorb(ctx, token, element))

    return BattleAdapter(
        normal_count=4,
        talent_categories=TALENT_CATEGORIES,
        action_params={'skill': SKILL_PARAMS},
        charges=charges,
        adjust_timing=adjust_timing,
        initialize=initialize,
        sample_cast=sample_cast,
        resolved=resolved,
        observe_hit=observe_hit,
        on_event=on_event,
        expire_state=expire_state,
    )
