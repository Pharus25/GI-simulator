"""莫娜的时间相关特例：虚实流动替代冲刺（突破一虚影与六命叠层）、重击前摇、战技锁面板与产球、泡影冻结延长与到期破裂、一命延迟与二命追击。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .definition import (DEFINITION, C1_NAME, C2_NAME, C6_NAME, CHARGE_WINDUP_FRAMES, DASH_BASE_HITMARK,
                         DASH_BASE_DURATION, DASH_BASE_TRANSITIONS, SKILL_HOLD_HITS, SKILL_HOLD_DURATION,
                         SKILL_HOLD_TRANSITIONS, SKILL_PARTICLE_BASE, SKILL_PARTICLE_EXTRA_CHANCE,
                         SKILL_PARTICLE_ICD_FRAMES, BURST_EXPLOSION_DELAY, A1_CHECK_FRAMES, A1_EXPLOSION_DELAY,
                         C1_APPLY_DELAY, C2_CHANCE, C2_ICD_FRAMES, C2_CA_DELAY, C6_FIRST_TICK, C6_TICK_INTERVAL,
                         C6_MAX_STACKS, C6_DURATION, DASH_PARAMS, SKILL_PARAMS)
from .mechanics import (ID, NORMALS, EXPIRY_KEYS, c1_effect, expire_in_place, parse_dash_frames, parse_skill_hold,
                        record_rule)
from .models import MonaHitInputs

FOREGROUND_ACTIONS = frozenset((*NORMALS, 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge',
                                'torrent', 'skill', 'skill_hold', 'burst', 'jump'))
ACTION_PARAMS = {'torrent': DASH_PARAMS, 'skill': SKILL_PARAMS}
TALENT_CATEGORIES = {'torrent': 'normal'}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _talent_level(ctx, combat):
    attr = {'combat1': 'normal', 'combat2': 'skill', 'combat3': 'burst'}[combat]
    base = getattr(ctx.member.talents, attr) if ctx.member.talents is not None else 10
    return DEFINITION.talent_level(combat, base, _cons(ctx), 'base')


def resolve_action(state, key):
    """莫娜的冲刺为替代冲刺「虚实流动」。"""
    return 'torrent' if key == 'dash' else key


def battle_adapter():
    swapped = False
    torrent_release = 0

    def prev_action_key(ctx):
        if swapped:
            return None
        fg = ctx.foreground
        if fg is None or fg.actor != ctx.owner or ctx.frame > fg.end:
            return None
        return fg.key

    def adjust_timing(ctx, key, previous, timing, origins):
        nonlocal swapped, torrent_release
        prev = prev_action_key(ctx)
        if key in FOREGROUND_ACTIONS or key.startswith('walk_'):
            swapped = False
        if key == 'charged_attack' and prev is not None:
            # gcsim：非待机/切人动画中衔接重击省去 14 帧前摇。
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames -= CHARGE_WINDUP_FRAMES
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f - CHARGE_WINDUP_FRAMES for f in timing.hit_frames]
            for t in list(timing.transition_frames):
                if origins.get(f'transition_frames.{t}') == 'builtin':
                    timing.transition_frames[t] -= CHARGE_WINDUP_FRAMES
        elif key == 'torrent':
            extra = parse_dash_frames(ctx.action_params)
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(DASH_BASE_DURATION + extra)
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(DASH_BASE_HITMARK + extra)]
            for t, base in DASH_BASE_TRANSITIONS.items():
                if origins.get(f'transition_frames.{t}') == 'builtin':
                    timing.transition_frames[t] = float(base + extra)
            torrent_release = round(timing.transition_frames.get(ctx.next_category, timing.duration_frames))
        elif key == 'skill' and parse_skill_hold(ctx.action_params) == 1:
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(SKILL_HOLD_DURATION)
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(f) for f in SKILL_HOLD_HITS]
            for t, val in SKILL_HOLD_TRANSITIONS.items():
                if origins.get(f'transition_frames.{t}') == 'builtin':
                    timing.transition_frames[t] = float(val)

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if key in ('skill', 'skill_hold'):
            # gcsim：水中幻愿 4 段持续与 1 段爆裂全部在第 0 帧锁面板。
            ctx.freeze_stats(execution)
        elif key == 'torrent':
            version = ctx.version('torrent')
            end_frame = execution.start + torrent_release
            # 突破一：持续虚实流动每满 2 秒（120 帧）生成虚影，2 秒后破裂造成 50% 战技爆裂伤害。
            if ctx.member.character.ascension >= 1:
                skill_level = _talent_level(ctx, 'combat2')

                def check_a1():
                    if not ctx.current('torrent', version) or ctx.active_id != ctx.owner or ctx.frame > end_frame:
                        return
                    ctx.schedule(ctx.frame + A1_EXPLOSION_DELAY,
                                 lambda: ctx.start_action(DEFINITION.damage('a1_explosion', skill_level, 'final')))
                    ctx.schedule(ctx.frame + A1_CHECK_FRAMES, check_a1)
                ctx.schedule(execution.start + A1_CHECK_FRAMES, check_a1)
            # 六命：虚实流动中第 59 帧起每 60 帧叠 1 层（至多 3 层，刷新 8 秒）。
            if _cons(ctx) >= 6:
                def tick_c6():
                    if not ctx.current('torrent', version) or ctx.active_id != ctx.owner or ctx.frame > end_frame:
                        return
                    if ctx.state is not None:
                        ctx.state.c6_stacks = min(ctx.state.c6_stacks + 1, C6_MAX_STACKS)
                        ctx.state_event(StateEvent(source_id=ID, key='mona.c6', operation='refresh',
                                                   duration=C6_DURATION))
                        record_rule('c6', True, f'{C6_NAME}：虚实流动叠层', stacks=ctx.state.c6_stacks)
                    ctx.schedule(ctx.frame + C6_TICK_INTERVAL, tick_c6)
                ctx.schedule(execution.start + C6_FIRST_TICK, tick_c6)

    def _pop_bubble_now(ctx, attacker_id=None):
        """按 gcsim 破泡：清除泡影、开启星异、1 帧后泡影破裂（一命 1 帧后施加）。"""
        if ctx.state is None or not ctx.state.bubble:
            return
        ctx.state.bubble = False
        ctx.state.omen = True
        level = ctx.state.omen_level
        duration = DEFINITION.named_parameter('omen_duration', level)
        ctx.invalidate_state('mona.bubble')
        ctx.state_event(StateEvent(source_id=ID, key='mona.omen', operation='refresh', duration=duration))
        boom = DEFINITION.damage('burst_explosion', level, 'final')
        ctx.schedule(ctx.frame + BURST_EXPLOSION_DELAY, lambda: ctx.start_action(boom))
        if _cons(ctx) >= 1 and attacker_id is not None:
            def grant_c1():
                target_idx = next((i for i, m in enumerate(ctx.world.party) if m.character.id == attacker_id), None)
                if target_idx is not None:
                    ctx.run_effects(ActionEffects(applied_effects=[c1_effect(target_idx)]), C1_NAME)
            ctx.schedule(ctx.frame + C1_APPLY_DELAY, grant_c1, priority=2)

    def _watch_freeze_end(ctx):
        """冻结自然结束时（gcsim Freeze Broken）立即打破泡影并开启星异。"""
        version = ctx.version('freeze_watch')

        def check():
            if not ctx.current('freeze_watch', version) or ctx.state is None or not ctx.state.bubble:
                return
            until = ctx.frozen_until
            if until > ctx.frame:
                ctx.schedule(until, check, priority=0)
            else:
                _pop_bubble_now(ctx)
                record_rule('burst', True, '冻结结束，泡影破裂并开启星异')
        until = ctx.frozen_until
        if until > ctx.frame:
            ctx.schedule(until, check, priority=0)

    def prepare_hit(ctx, execution, hit_context):
        # 命中前读取敌人冻结状态（gcsim：命中前已冻结时泡影不破裂）；一命在按帧战斗中延迟 1 帧生效。
        hit_context.character_inputs[ID] = MonaHitInputs(
            frozen_before='frozen' in ctx.enemy_auras, defer_c1=True)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key == 'skill_explosion' and ctx.ready('particles'):
            ctx.gate('particles', SKILL_PARTICLE_ICD_FRAMES)
            count = SKILL_PARTICLE_BASE + (1 if ctx.random() < SKILL_PARTICLE_EXTRA_CHANCE else 0)
            ctx.particles(count, 'hydro')
        if source.key in NORMALS and _cons(ctx) >= 2:
            if ctx.random() <= C2_CHANCE and ctx.ready('c2'):
                ctx.gate('c2', C2_ICD_FRAMES)
                ca = DEFINITION.damage('charged_attack', _talent_level(ctx, 'combat1'), 'final')
                ctx.schedule(ctx.frame + C2_CA_DELAY, lambda: ctx.start_action(ca))
                record_rule('c2', True, f'{C2_NAME}：普攻命中自动触发重击', delay=C2_CA_DELAY)

    def after_hit(ctx, execution):
        if ctx.state is None:
            return
        if ctx.state.bubble:
            # 冻结可能由本次命中（如泡影初段）刚施加或刷新，排到同帧附着提交后检查冻结结束时刻。
            ctx.schedule(ctx.frame, lambda: _watch_freeze_end(ctx), priority=2)
        # 一命：命中星异敌人（含刚打破泡影的命中）1 帧后施加 8 秒水相关反应增伤（priority=2 晚于同帧泡影破裂）。
        if not execution.command.hit or _cons(ctx) < 1 or not ctx.state.omen:
            return
        if execution.actor == ctx.owner and getattr(execution.action, 'key', '') == 'burst':
            return
        attacker = execution.actor

        def grant_c1():
            target_idx = next((i for i, m in enumerate(ctx.world.party) if m.character.id == attacker), None)
            if target_idx is not None:
                ctx.run_effects(ActionEffects(applied_effects=[c1_effect(target_idx)]), C1_NAME)
        ctx.schedule(ctx.frame + C1_APPLY_DELAY, grant_c1, priority=2)

    def followup_delay(ctx, followup, ordinal):
        source = followup.skill.source
        if source is not None and source.character_id == ID and source.key == 'burst_explosion':
            return BURST_EXPLOSION_DELAY
        return None

    def before_switch(ctx):
        nonlocal swapped
        swapped = True
        ctx.version('torrent')

    def expire_state(ctx, key, target):
        name = key.removeprefix('mona.')
        if not key.startswith('mona.') or name not in EXPIRY_KEYS:
            return False
        if name == 'bubble' and ctx.state is not None and ctx.state.bubble:
            # 泡影 8 秒到期自动破裂：开启星异，1 帧后结算泡影破裂伤害（gcsim aiBreak 同）。
            _pop_bubble_now(ctx, attacker_id=ID)
            record_rule('burst', True, '泡影持续时间结束，自动破裂并开启星异')
            return True
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=4, resolve_action=resolve_action, action_params=ACTION_PARAMS,
                         talent_categories=TALENT_CATEGORIES, adjust_timing=adjust_timing, sample_cast=sample_cast,
                         prepare_hit=prepare_hit, resolved=resolved, after_hit=after_hit,
                         followup_delay=followup_delay, before_switch=before_switch, expire_state=expire_state)
