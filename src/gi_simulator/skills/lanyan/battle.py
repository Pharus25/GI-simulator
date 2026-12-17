"""蓝砚的时间相关特例：长按、突进接触与腾跃、护盾唤出、翦月环（普攻或战技键位）与一命帧、产球、二命恢复护盾与六命次数。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from .definition import (C1_RING_HIT_FRAMES, C2_INTERVAL, C2_NAME, C6_CHARGES, DETECT_FRAME, LEAP_BACK_FRAMES,
                         SHIELD_AFTER_DETECT_FRAMES, SHIELD_NAME, SKILL_MAX_HOLD_FRAMES, SKILL_PARAMS,
                         SKILL_PARTICLES)
from .mechanics import RING_KEYS, SHIELD_KEY, cons_of, dash_contact, restore_shield, shield_event
from .models import LanyanInputs

RING_ABSORBED_ICD_GROUP = 'lanyan.ring_absorbed'


def resolve_action(state, key):
    """腾跃期间点按普攻或战技抛出翦月环（gcsim：不消耗战技次数，普攻段数不推进）。"""
    if state is not None and state.leap_back and (key.startswith('normal_attack_') or key == 'skill'):
        return 'ring'
    return key


def hold_frames(params):
    """长按帧数（gcsim ``skill[hold=N]``，负数按 0、至多 610 帧）；0 为点按。"""
    return min(max(params.get('hold', 0), 0), SKILL_MAX_HOLD_FRAMES)


def _shift_hold(timing, origins, frames):
    """长按：时长、冷却开始与衔接帧整体推迟（gcsim 在各帧上加长按帧数）。"""
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames += frames
    if timing.cooldown_start_frame is not None:
        timing.cooldown_start_frame += frames
    for transition, value in list(timing.transition_frames.items()):
        if origins.get(f'transition_frames.{transition}') == 'builtin':
            timing.transition_frames[transition] = value + frames


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'skill':
        hold = hold_frames(ctx.action_params)
        if hold:
            _shift_hold(timing, origins, hold)
        return
    adjust_ring(ctx, key, timing, origins)


def adjust_ring(ctx, key, timing, origins):
    """翦月环的命中段：突破一转化后每段追加转化元素伤害（独立附着冷却组），一命转化后再加一枚（38/64/90 帧）。
    按段排列，与 ``mechanics.ring_damages`` 的顺序一致（一命每段的帧不晚于本体下一段，因此命中帧单调不减）。"""
    state = ctx.state
    if key != 'ring' or state is None or origins.get('hit_frames') != 'builtin':
        return
    absorbed = state.absorbed is not None and ctx.member.character.ascension >= 1
    rings = [list(timing.hit_frames)]
    if absorbed and cons_of(ctx.member) >= 1:
        rings.append(list(C1_RING_HIT_FRAMES))
    frames, applications = [], {}
    for hit in range(len(rings[0])):
        for ring in rings:
            frame = ring[hit]
            frames.append(frame)
            if absorbed:
                applications[len(frames)] = AttachmentConfig(icd_group=RING_ABSORBED_ICD_GROUP)
                frames.append(frame)
    timing.hit_frames = frames
    timing.hit_applications = {**applications, **timing.hit_applications}


def battle_adapter():
    # 每场战斗独立：腾跃的版本（新的战技或翦月环使旧的到期任务失效）与本次战技是否已产球。
    timers = {'leap': 0, 'particles': False}

    def prepare_inputs(ctx, execution):
        if execution.actor == ctx.owner and getattr(execution.action, 'key', '') == 'skill':
            ctx.world.character_inputs[ctx.owner] = LanyanInputs(defer_contact=True)

    def contact(ctx, token):
        """突进第 7 帧接触敌人：腾跃 66 帧并检查突破一的元素转化（以角色为中心，也会吸收角色自身的元素）；
        11 帧后唤出护盾。"""
        state = ctx.state
        if token != timers['leap'] or state is None:
            return
        dash_contact(state, ctx.member, ctx.absorbable_elements_around_player)

        def land():
            if token == timers['leap'] and ctx.state.leap_back:
                ctx.state.leap_back = False
                ctx.log('lanyan_leap_end')

        def shield():
            effects = ActionEffects()
            shield_event(ctx.world, effects, ctx.state)
            ctx.run_effects(effects, SHIELD_NAME)

        ctx.schedule(ctx.frame + LEAP_BACK_FRAMES, land)
        ctx.schedule(ctx.frame + SHIELD_AFTER_DETECT_FRAMES, shield)

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner:
            return
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            timers['leap'] += 1
            timers['particles'] = False
            token = timers['leap']
            hold = hold_frames(getattr(execution.action, 'params', {}))
            ctx.schedule(ctx.frame + DETECT_FRAME + hold, lambda: contact(ctx, token))
        elif key == 'ring':
            timers['leap'] += 1

    def resolved(ctx, execution, skill):
        """翦月环本次战技首次命中：3 个风元素微粒。"""
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key not in RING_KEYS or timers['particles']:
            return
        timers['particles'] = True
        ctx.particles(SKILL_PARTICLES, 'anemo')

    def observe_hit(ctx, execution, skill):
        """二命：凤缕护盾存在时，当前场上角色的普通攻击命中恢复护盾（每 2 秒至多一次）。"""
        if (ctx.state is None or cons_of(ctx.member) < 2 or execution.actor != ctx.active_id
                or skill.damage_type != 'normal'):
            return
        current = ctx.shield(SHIELD_KEY)
        if current is None or not ctx.ready('c2'):
            return
        ctx.gate('c2', C2_INTERVAL * 60, inclusive=True)
        effects = ActionEffects()
        restore_shield(ctx.world, effects, ctx.state, current, current.expires - ctx.frame)
        ctx.run_effects(effects, C2_NAME)

    def charges(ctx, key):
        return C6_CHARGES if key == 'skill' and cons_of(ctx.member) >= 6 else 1

    return BattleAdapter(normal_count=4, resolve_action=resolve_action, adjust_timing=adjust_timing,
                         action_params={'skill': SKILL_PARAMS},
                         uncounted_keys=frozenset({'ring'}), talent_categories={'ring': 'skill'},
                         prepare_inputs=prepare_inputs, sample_cast=sample_cast, resolved=resolved,
                         observe_hit=observe_hit, charges=charges)
