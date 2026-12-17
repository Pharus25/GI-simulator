"""早柚的时间相关特例：战技点按/极短按/长按、元素转化吸收与追加、产球、二命叠层、突破一/四命当帧结算与不倒貉貉周期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.events import EnergyEvent, ReactionEvent
from .definition import (A1_ICD_SECONDS, A1_NAME, BURST_NAME, C2_MAX_STACKS, C4_ENERGY,
                         C4_ICD_SECONDS, C4_NAME, DARUMA_COUNT, DEFINITION, SKILL_ABSORB_INTERVAL,
                         SKILL_ABSORB_START_FRAME, SKILL_FIRST_TICK_FRAME, SKILL_HOLD_CD_BASE,
                         SKILL_HOLD_CD_START_OFFSET, SKILL_HOLD_DASH_OFFSET,
                         SKILL_HOLD_DURATION_OFFSET, SKILL_HOLD_KICK_OFFSET, SKILL_HOLD_SWAP_OFFSET,
                         SKILL_KICK_PARTICLE_GATE, SKILL_PARAMS, SKILL_ROLL_PARTICLE_GATE,
                         SKILL_SHORT_HOLD_CD_START, SKILL_SHORT_HOLD_COOLDOWN,
                         SKILL_SHORT_HOLD_DURATION, SKILL_SHORT_HOLD_KICK_FRAME,
                         SKILL_SHORT_HOLD_SWAP_FRAME, SKILL_TICK_INTERVAL, SWIRL_REACTIONS)
from .mechanics import (EXPIRY_KEYS, ID, KICK_NAMES, WINDWHEEL_ANEMO_NAME, a1_healing, absorb_element,
                        burst_init_healing, cons_of, daruma_actions, expire_in_place,
                        parse_skill_params, record_rule)


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'skill':
        hold, short_hold = parse_skill_params(ctx.action_params)
        if short_hold:
            duration_f = float(SKILL_SHORT_HOLD_DURATION)
            timing.duration_frames = duration_f
            timing.transition_frames = {
                'normal': duration_f, 'charged': duration_f, 'skill': duration_f,
                'burst': duration_f, 'dash': duration_f, 'jump': duration_f,
                'swap': float(SKILL_SHORT_HOLD_SWAP_FRAME),
            }
            timing.hit_frames = [float(SKILL_FIRST_TICK_FRAME), float(SKILL_SHORT_HOLD_KICK_FRAME)]
            timing.cooldown_frames = float(SKILL_SHORT_HOLD_COOLDOWN)
            timing.cooldown_start_frame = float(SKILL_SHORT_HOLD_CD_START)
            timing.hit_applications = {
                0: AttachmentConfig(aura_units=1.0, icd_group='sayu.skill_anemo', icd_frames=150.0, icd_hits=3),
                1: AttachmentConfig(aura_units=1.0, icd_frames=0.0),
            }
        elif hold > 0:
            dot_frames = [float(SKILL_FIRST_TICK_FRAME + i) for i in range(0, hold + 1, SKILL_TICK_INTERVAL)]
            kick_frame = float(SKILL_HOLD_KICK_OFFSET + hold)
            duration_f = float(SKILL_HOLD_DURATION_OFFSET + hold)
            dash_f = float(SKILL_HOLD_DASH_OFFSET + hold)
            swap_f = float(SKILL_HOLD_SWAP_OFFSET + hold)
            timing.duration_frames = duration_f
            timing.transition_frames = {
                'normal': duration_f, 'charged': duration_f, 'skill': duration_f,
                'burst': duration_f, 'dash': dash_f, 'jump': dash_f, 'swap': swap_f,
            }
            timing.hit_frames = [*dot_frames, kick_frame]
            timing.cooldown_frames = float(int(SKILL_HOLD_CD_BASE + hold * 0.5))
            timing.cooldown_start_frame = float(SKILL_HOLD_CD_START_OFFSET + hold)
            timing.hit_applications = {
                **{
                    i: AttachmentConfig(aura_units=1.0, icd_group='sayu.skill_anemo', icd_frames=150.0, icd_hits=3)
                    for i in range(len(dot_frames))
                },
                len(dot_frames): AttachmentConfig(aura_units=1.0, icd_frames=0.0),
            }
    elif key == 'daruma':
        need_attack, _ = daruma_actions(ctx.world)
        timing.hit_frames = [0.0] if need_attack else []


def configure_period(ctx, execution, effect, period):
    if effect.effect_id != 'sayu.daruma':
        return
    if period.count is None:
        period.count = DARUMA_COUNT
    if execution.frozen() is not None:
        effect.stat_snapshot = execution.frozen()


def expire_period(ctx, key):
    if key == 'sayu.daruma':
        expire_in_place(ctx.world, 'daruma')


def expire_state(ctx, key, target):
    name = key.removeprefix('sayu.')
    if not key.startswith('sayu.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    timers = {'skill_token': 0}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def try_absorb(ctx, token: int, count: int, max_count: int):
        state = ctx.state
        if token != timers['skill_token'] or state is None or count >= max_count:
            return
        if absorb_element(state, ctx.absorbable_elements_around_player) is not None:
            return
        if count + 1 < max_count:
            ctx.schedule(ctx.frame + SKILL_ABSORB_INTERVAL, lambda: try_absorb(ctx, token, count + 1, max_count))

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner or ctx.state is None:
            return
        key = getattr(execution.action, 'key', '')
        if key == 'burst':
            req = ctx.world.model_copy(update={'action': execution.action, 'caster_index': ctx.index})
            level = DEFINITION.action_level(req, 'combat3')
            ctx.schedule(ctx.frame, lambda: ctx.run_effects(
                ActionEffects(healings=[burst_init_healing(level)]),
                f'{BURST_NAME}·发动治疗',
                snapshot=execution.frozen(),
            ))
            return
        if key != 'skill':
            return
        timers['skill_token'] += 1
        token = timers['skill_token']
        hold, short_hold = parse_skill_params(getattr(execution.action, 'params', {}))
        if short_hold:
            ctx.state.skill_end_frame = ctx.frame + SKILL_SHORT_HOLD_KICK_FRAME
            ctx.schedule(ctx.frame + SKILL_ABSORB_START_FRAME, lambda: try_absorb(ctx, token, 0, 1))
        elif hold > 0:
            ctx.state.skill_end_frame = ctx.frame + SKILL_HOLD_KICK_OFFSET + hold
            max_checks = hold // SKILL_ABSORB_INTERVAL
            if max_checks > 0:
                ctx.schedule(ctx.frame + SKILL_ABSORB_START_FRAME, lambda: try_absorb(ctx, token, 0, max_checks))
        else:
            ctx.state.skill_end_frame = ctx.frame + 25

    def resolved(ctx, execution, skill):
        source = skill.source
        state = ctx.state
        if source is None or source.character_id != ctx.owner or state is None:
            return
        if source.key == 'skill_windwheel':
            if state.skill_active:
                if ctx.ready('roll_particles'):
                    ctx.gate('roll_particles', SKILL_ROLL_PARTICLE_GATE, inclusive=True)
                    ctx.particles(1, 'anemo')
                if cons_of(ctx.member) >= 2 and state.c2_stacks < C2_MAX_STACKS:
                    state.c2_stacks += 1
                if state.absorbed is not None and ctx.frame <= state.skill_end_frame:
                    ctx.schedule(ctx.frame + 1, lambda: ctx.start_action('skill_windwheel_elemental'))
        elif source.key in ('skill_kick_press', 'skill_kick_hold'):
            if ctx.ready('kick_particles'):
                ctx.gate('kick_particles', SKILL_KICK_PARTICLE_GATE, inclusive=True)
                ctx.particles(2, 'anemo')
            if state.skill_active and state.absorbed is not None and ctx.frame <= state.skill_end_frame:
                ctx.schedule(ctx.frame + 1, lambda: ctx.start_action('skill_kick_elemental'))

    def on_event(ctx, event):
        if (not isinstance(event, ReactionEvent) or event.source_id != ctx.owner
                or event.reaction not in SWIRL_REACTIONS or ctx.active_id != ctx.owner):
            return
        healings = []
        energy_events = []
        if ctx.member.character.ascension >= 1 and ctx.ready('a1_icd'):
            ctx.gate('a1_icd', int(A1_ICD_SECONDS * 60), inclusive=True)
            healings.append(a1_healing())
            record_rule('a1', True, '触发扩散反应，为全队恢复生命值')
        if cons_of(ctx.member) >= 4 and ctx.ready('c4_icd'):
            ctx.gate('c4_icd', int(C4_ICD_SECONDS * 60), inclusive=True)
            energy_events.append(EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY, reason=C4_NAME,
            ))
            record_rule('c4', True, '触发扩散反应，恢复元素能量', energy=C4_ENERGY)
        if healings or energy_events:
            ctx.run_effects(ActionEffects(healings=healings, energy_events=energy_events),
                            A1_NAME if healings else C4_NAME)

    return BattleAdapter(
        normal_count=4,
        action_params={'skill': SKILL_PARAMS},
        talent_categories={
            'skill_windwheel_elemental': 'skill',
            'skill_kick_elemental': 'skill',
            'daruma': 'burst',
        },
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        configure_period=configure_period,
        expire_period=expire_period,
        expire_state=expire_state,
        on_event=on_event,
    )
