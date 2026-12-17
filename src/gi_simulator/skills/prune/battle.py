"""布伦妮的时间相关特例：战技扩散判定与重新施放、战技产球、寻猎模式与饵铃的时序、突破一誓锤、一命回能、四命弹跳、
六命的场上角色检查与状态到期；伤害与加成规则留在 mechanics，由这里启动的后台动作结算。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import EnergyEvent, ReactionEvent
from .definition import (DEFINITION, A1_DELAY_FRAMES, A1_GATE_FRAMES, BELL_FIRST_FRAMES, BELL_INTERVAL_FRAMES,
                         BURST_NAME, C1_ENERGY, C1_GATE_FRAMES, C1_NAME, C4_DELAY_FRAMES, C4_GATE_FRAMES,
                         C6_TICK_FRAMES, C6_WINDOW_FRAMES, HUNT_DELAY_FRAMES, PARTICLE_GATE_FRAMES, SKILL_NAME,
                         SKILL_PARTICLES, SKILL_SWIRL_GATE_FRAMES)
from .mechanics import (EXPIRY_KEYS, RICOCHETS, cons_of, convert_element, converted_action, expire_in_place,
                        open_recast, record_rule, start_hunt)
from .models import PruneInputs


def resolve_action(state, key):
    """重新施放窗口内再次施放战技：咚锵锵·裁魔之惩（不受战技冷却限制）。"""
    if state is not None and state.recast is not None and key == 'skill':
        return 'skill_recast'
    return key


def battle_adapter():
    # 每场战斗独立：爆发与六命窗口的版本、六命窗口的结束帧。扩散事件按其 skill_key 对应到触发它的攻击
    # （gcsim 的反应事件携带攻击信息）。
    timers = {'burst': 0, 'c6': 0, 'c6_end': -1}

    def begin_hunt(ctx, token, level):
        if token != timers['burst']:
            return
        effects = ActionEffects()
        start_hunt(ctx.state, ctx.member, effects, level)
        ctx.run_effects(effects, BURST_NAME)

    def bell(ctx, token):
        """寻猎期间每 117 帧诱巫饵铃攻击一次。"""
        if token != timers['burst'] or not ctx.state.hunt:
            return
        ctx.start_action('bell')
        ctx.schedule(ctx.frame + BELL_INTERVAL_FRAMES, lambda: bell(ctx, token))

    def prepare_inputs(ctx, execution):
        if execution.actor != ctx.owner:
            return
        current = ctx.world.character_inputs.get(ctx.owner)
        ctx.world.character_inputs[ctx.owner] = (PruneInputs(defer=True) if current is None
                                                 else current.model_copy(update={'defer': True}))

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner or execution.background or getattr(execution.action, 'key', '') != 'burst':
            return
        timers['burst'] += 1
        token = timers['burst']
        level = DEFINITION.action_level(ctx.world, 'combat3')
        ctx.schedule(ctx.frame + HUNT_DELAY_FRAMES, lambda: begin_hunt(ctx, token, level))
        ctx.schedule(ctx.frame + BELL_FIRST_FRAMES, lambda: bell(ctx, token))

    def resolved(ctx, execution, skill):
        """战技命中产球；元素转化后的誓锤命中时一命回能、四命弹跳（沿用本次命中时的攻击属性）。"""
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key == 'skill_press' and ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
            ctx.particles(SKILL_PARTICLES, 'anemo')
        action = converted_action(skill)
        if action is None:
            return
        level = cons_of(ctx.member)
        if level >= 1 and ctx.ready('c1'):
            ctx.gate('c1', C1_GATE_FRAMES, inclusive=True)
            record_rule('c1', True, '狩灾誓锤命中，恢复元素能量', energy=C1_ENERGY)
            ctx.run_effects(ActionEffects(energy_events=[EnergyEvent(
                kind='direct_energy', source_id=ctx.owner, target_id=ctx.owner, amount=C1_ENERGY, reason=C1_NAME)]),
                C1_NAME)
        if action in RICOCHETS and level >= 4 and ctx.ready('c4'):
            from gi_simulator.engine.snapshots import capture_stat_snapshot
            ctx.gate('c4', C4_GATE_FRAMES, inclusive=True)
            element = source.key.rsplit('_', 1)[1]
            snapshot = capture_stat_snapshot(ctx.world, ctx.index)
            record_rule('c4', True, '狩灾誓锤弹起', element=element, hammer=action)
            ctx.schedule(ctx.frame + C4_DELAY_FRAMES, lambda: ctx.start_action(
                RICOCHETS[action], inputs={ctx.owner: PruneInputs(element=element)}, snapshot=snapshot))

    def c6_tick(ctx, token):
        """六命：窗口内每 30 帧检查当前场上角色是否处于振铃鼓舞。

        gcsim internal/characters/prune/cons.go:173,206,220（AddStatus 330 帧 + StatusIsActive）：
        窗口到期当帧仍有效（ctx.frame <= c6_end），超过到期帧后在下一次 30 帧检查时移除。"""
        if token != timers['c6']:
            return
        state = ctx.state
        if ctx.frame > timers['c6_end']:
            state.c6_holder = None
            return
        active = ctx.world.active_index
        state.c6_holder = active if active != ctx.index and state.rally else None
        ctx.schedule(ctx.frame + C6_TICK_FRAMES, lambda: c6_tick(ctx, token))

    def on_event(ctx, event):
        if not isinstance(event, ReactionEvent):
            return
        state = ctx.state
        if (event.source_id != ctx.owner and not event.ongoing and state.rally and cons_of(ctx.member) >= 6):
            timers['c6'] += 1
            timers['c6_end'] = ctx.frame + C6_WINDOW_FRAMES
            c6_tick(ctx, timers['c6'])
        element = convert_element(event)
        if event.source_id != ctx.owner or element is None:
            return
        if event.skill_key == 'skill_press' and ctx.ready('skill_swirl'):
            ctx.gate('skill_swirl', SKILL_SWIRL_GATE_FRAMES, inclusive=True)
            effects = ActionEffects()
            open_recast(state, effects, element, f'{SKILL_NAME}触发{event.reaction.value}')
            ctx.run_effects(effects, SKILL_NAME)
        elif event.skill_key == 'bell' and ctx.member.character.ascension >= 1 and ctx.ready('a1'):
            ctx.gate('a1', A1_GATE_FRAMES, inclusive=True)
            record_rule('a1', True, '诱巫饵铃触发扩散，狩灾誓锤砸下', element=element, reaction=event.reaction.value)
            ctx.schedule(ctx.frame + A1_DELAY_FRAMES, lambda: ctx.start_action(
                'hammer', inputs={ctx.owner: PruneInputs(element=element)}))

    def expire_state(ctx, key, target):
        name = key.removeprefix('prune.')
        if not key.startswith('prune.') or name not in EXPIRY_KEYS:
            return False
        # 六命场上角色加成由检查任务在窗口结束后的下一次检查时移除。
        expire_in_place(ctx.world, name, keep_holder=True)
        return True

    return BattleAdapter(normal_count=3, resolve_action=resolve_action, prepare_inputs=prepare_inputs,
                         sample_cast=sample_cast, resolved=resolved, on_event=on_event, expire_state=expire_state)
