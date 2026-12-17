"""旅行者（草）的时间相关特例：战技产球与一命回能、草灯莲生成与锁面板、莲光幻变、突破一/六命同步刷新与切人移除。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import merge_timings
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.actions import ActionEffects, EnergyEvent
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.traveler import NORMAL_COUNT
from .actions import cast_lamp_explode, cast_lamp_tick
from .definition import (
    A1_BUFF_DURATION_FRAMES,
    A1_BUFF_INTERVAL_FRAMES,
    A1_NAME,
    A1_STACK_INTERVAL_FRAMES,
    BURST_FIRST_TICK_FRAME,
    BURST_SPAWN_FRAME,
    BURST_TICK_INTERVAL_FRAMES,
    C1_ENERGY_RESTORE,
    C1_NAME,
    C6_NAME,
    DEFINITION,
    ELECTRO_TICK_INTERVAL_FRAMES,
    HYDRO_TICK_INTERVAL_FRAMES,
    PYRO_EXPLODE_DELAY_FRAMES,
    SKILL_PARTICLES_BASE,
    SKILL_PARTICLES_EXTRA_CHANCE,
    SKILL_PARTICLE_ICD_FRAMES,
    SWIRL_CONTACT_FRAMES,
    TRANSFIG_FIRST_TICK_FRAMES,
)
from .mechanics import (
    add_lotuslight_stacks,
    burst_duration_seconds,
    cons_of,
    record_rule,
    transfig_lamp,
)

TRANSFIG_ELEMENTS = frozenset(('hydro', 'electro', 'pyro'))
TALENT_CATEGORIES = {'lamp_tick': 'burst', 'lamp_explode': 'burst'}


def battle_adapter() -> BattleAdapter:
    lamp = {
        'token': 0,
        'end': 0,
        'snap': None,
        'level': 10,
    }
    skill_c1 = {'ready': False}
    lamp_icd: dict[tuple, tuple[int, int]] = {}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def _pass_lamp_icd(frame: int, execution, skill, index: int) -> bool:
        """草灯莲受击范围与独立 ICD 判定（沿用 hits_cores 范围口径，参考 gcsim LeaLotus.HandleAttack）。"""
        config = execution.timing
        override = config.hit_applications.get(index)
        if override is not None:
            config, _ = merge_timings(('action', config), ('hit', override))
        if config.hits_cores is False:
            return False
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
        last, count = lamp_icd.get(identity, (-10000, 0))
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
        lamp_icd[identity] = (last, count + 1)
        return allowed

    def _pass_swirl_icd(frame: int, source_id: int, element: str) -> bool:
        """扩散范围伤害在 gcsim 中使用 ICDGroupReactionA（3 hits / 2.5s）。"""
        identity = (source_id, f'swirl_{element}')
        last, count = lamp_icd.get(identity, (-10000, 0))
        if frame - last >= 150:
            last, count = frame, 0
        allowed = count % 3 == 0 and count < 24
        lamp_icd[identity] = (last, count + 1)
        return allowed

    def _expire_lamp(ctx, token: int) -> None:
        state = ctx.state
        if token != lamp['token'] or state is None or not state.lamp_active:
            return
        state.lamp_active = False
        state.lamp_transfig = None
        state.lotuslight_stacks = 0
        ctx.log('state_expire', key='travelerdendro.lamp', target_id=None)

    def _trigger_transfig(ctx, token: int, element: str) -> None:
        state = ctx.state
        if token != lamp['token'] or state is None or not state.lamp_active or state.lamp_transfig is not None:
            return
        if not transfig_lamp(state, ctx.member, element):
            return
        ctx.log('travelerdendro_lamp_transfig', element=element)
        snap = lamp['snap']
        burst_level = lamp['level']
        lamp_end = lamp['end']

        if element in ('hydro', 'electro'):
            interval = HYDRO_TICK_INTERVAL_FRAMES if element == 'hydro' else ELECTRO_TICK_INTERVAL_FRAMES

            def fire_transfig():
                if token == lamp['token'] and ctx.state is not None and ctx.state.lamp_active:
                    ctx.start_action(cast_lamp_tick(level=burst_level, level_mode='final'), snapshot=snap)

            # gcsim 在幻变时刻以剩余 s.Duration 排定后续攻击（至原存在时间结束为止）。
            for frame in range(ctx.frame + TRANSFIG_FIRST_TICK_FRAMES, lamp_end + 1, interval):
                ctx.schedule(frame, fire_transfig)
            return

        if element == 'pyro':
            def explode():
                if token != lamp['token'] or ctx.state is None or not ctx.state.lamp_active:
                    return
                ctx.start_action(cast_lamp_explode(level=burst_level, level_mode='final'), snapshot=snap)
                _expire_lamp(ctx, token)

            ctx.schedule(ctx.frame + PYRO_EXPLODE_DELAY_FRAMES, explode)

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner or execution.background:
            return
        key = getattr(execution.action, 'key', '')
        state = ctx.state
        if state is None:
            return

        if key == 'skill':
            skill_c1['ready'] = cons_of(ctx.member) >= 1
            return

        if key == 'burst':
            lamp['token'] += 1
            token = lamp['token']
            req = ctx.world.model_copy(update={'action': execution.action, 'caster_index': ctx.index})
            burst_level = DEFINITION.action_level(req, 'combat3')
            duration_frames = round(burst_duration_seconds(ctx.member, burst_level) * 60)
            spawn_frame = execution.start + BURST_SPAWN_FRAME
            lamp_end = spawn_frame + duration_frames

            def spawn_lamp():
                if token != lamp['token'] or ctx.state is None:
                    return
                # gcsim 在第 54 帧 newLeaLotusLamp 中先快照面板，再排入第 0 帧的 A1/C6 任务。
                snap = capture_stat_snapshot(ctx.world, ctx.index)
                lamp['end'] = lamp_end
                lamp['snap'] = snap
                lamp['level'] = burst_level
                lamp_icd.clear()

                ctx.state.lamp_active = True
                ctx.state.lamp_transfig = None
                ctx.state.lotuslight_stacks = 0
                ctx.state.a1_target_id = None
                ctx.state.c6_target_id = None
                ctx.log('travelerdendro_lamp_spawn', end_frame=lamp_end)

                def tick_normal():
                    if (
                        token == lamp['token']
                        and ctx.state is not None
                        and ctx.state.lamp_active
                        and ctx.state.lamp_transfig is None
                    ):
                        ctx.start_action(cast_lamp_tick(level=burst_level, level_mode='final'), snapshot=snap)

                for frame in range(
                    execution.start + BURST_FIRST_TICK_FRAME,
                    lamp_end + 1,
                    BURST_TICK_INTERVAL_FRAMES,
                ):
                    ctx.schedule(frame, tick_normal)

                if ctx.member.character.ascension >= 1:
                    def add_stack():
                        if token == lamp['token'] and ctx.state is not None and ctx.state.lamp_active:
                            add_lotuslight_stacks(ctx.state, 1)

                    for delay in range(0, duration_frames + 1, A1_STACK_INTERVAL_FRAMES):
                        ctx.schedule(spawn_frame + delay, add_stack)

                    def refresh_a1():
                        if token != lamp['token'] or ctx.state is None or not ctx.state.lamp_active:
                            return
                        target = ctx.active_id
                        ctx.state.a1_target_id = target
                        ver = ctx.version('a1_buff')

                        def expire_a1():
                            if not ctx.current('a1_buff', ver) or ctx.state is None:
                                return
                            if ctx.state.a1_target_id == target:
                                ctx.state.a1_target_id = None

                        ctx.schedule(ctx.frame + A1_BUFF_DURATION_FRAMES + 1, expire_a1, priority=0)

                    for delay in range(0, duration_frames + 1, A1_BUFF_INTERVAL_FRAMES):
                        ctx.schedule(spawn_frame + delay, refresh_a1)

                if cons_of(ctx.member) >= 6:
                    def refresh_c6():
                        if token != lamp['token'] or ctx.state is None or not ctx.state.lamp_active:
                            return
                        target = ctx.active_id
                        ctx.state.c6_target_id = target
                        ver = ctx.version('c6_buff')

                        def expire_c6():
                            if not ctx.current('c6_buff', ver) or ctx.state is None:
                                return
                            if ctx.state.c6_target_id == target:
                                ctx.state.c6_target_id = None

                        ctx.schedule(ctx.frame + A1_BUFF_DURATION_FRAMES + 1, expire_c6, priority=0)

                    for delay in range(0, duration_frames + 1, A1_BUFF_INTERVAL_FRAMES):
                        ctx.schedule(spawn_frame + delay, refresh_c6)

                ctx.schedule(lamp_end + 1, lambda: _expire_lamp(ctx, token), priority=0)

            ctx.schedule(spawn_frame, spawn_lamp)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key != 'skill':
            return
        if not execution.command.hit:
            return
        if skill_c1['ready']:
            skill_c1['ready'] = False
            ctx.run_effects(
                ActionEffects(energy_events=[EnergyEvent(
                    kind='direct_energy',
                    source_id=ctx.owner,
                    target_id=ctx.owner,
                    amount=C1_ENERGY_RESTORE,
                    reason=C1_NAME,
                )]),
                C1_NAME,
            )
            record_rule('c1', True, f'{C1_NAME}：草缘剑命中恢复元素能量', amount=C1_ENERGY_RESTORE)
        if ctx.ready('particle'):
            ctx.gate('particle', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
            count = SKILL_PARTICLES_BASE + (1 if ctx.random() < SKILL_PARTICLES_EXTRA_CHANCE else 0)
            ctx.particles(count, 'dendro')

    def observe_hit(ctx, execution, skill):
        state = ctx.state
        if state is None or not state.lamp_active or state.lamp_transfig is not None:
            return
        if not execution.command.hit or execution.effects is None:
            return
        element = skill.element.name.lower()
        if element not in TRANSFIG_ELEMENTS:
            return
        index = len(execution.effects.damages) - execution.remaining
        if not _pass_lamp_icd(ctx.frame, execution, skill, index):
            return
        _trigger_transfig(ctx, lamp['token'], element)

    def on_event(ctx, event):
        state = ctx.state
        if getattr(event, 'kind', None) != 'reaction' or event.reaction != Reaction.SWIRL:
            return
        if state is None or not state.lamp_active or state.lamp_transfig is not None:
            return
        element = next((e.name.lower() for e in event.elements if e.name.lower() in TRANSFIG_ELEMENTS), None)
        if element is not None and _pass_swirl_icd(ctx.frame, event.source_id, element):
            token = lamp['token']
            ctx.schedule(ctx.frame + SWIRL_CONTACT_FRAMES, lambda: _trigger_transfig(ctx, token, element))

    def party_switch(ctx, previous, current):
        state = ctx.state
        if state is None:
            return
        if state.a1_target_id == previous:
            state.a1_target_id = None
            ctx.version('a1_buff')
            ctx.log('state_expire', key='travelerdendro.a1', target_id=previous)
        if state.c6_target_id == previous:
            state.c6_target_id = None
            ctx.version('c6_buff')
            ctx.log('state_expire', key='travelerdendro.c6', target_id=previous)

    return BattleAdapter(
        normal_count=NORMAL_COUNT,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        sample_cast=sample_cast,
        resolved=resolved,
        observe_hit=observe_hit,
        on_event=on_event,
        party_switch=party_switch,
    )
