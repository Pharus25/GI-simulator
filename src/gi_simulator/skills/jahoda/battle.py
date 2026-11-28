"""雅珂达的时间相关特例：掠影追袭的装填与清空、战技动作的持续与冷却、猫猫球、协调器的吸收与攻击、治疗、产球与回能。
伤害与治疗规则留在 mechanics，由这里启动的后台动作结算。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import EnergyEvent
from .definition import (
    BURST_FRAMES, C4_ENERGY, C4_NAME, DEFINITION, FILL_AMOUNT, FILL_INTERVAL_FRAMES, FILL_WEAK_AMOUNT,
    FIRST_FILL_FRAMES, FIRST_HEAL_FRAMES, FIRST_MEOWBALL_FRAMES, FLASK_MAX, FULL_DRAIN_DELAY_FRAMES,
    HEAL_INTERVAL_FRAMES, MEOWBALL_COST, MEOWBALL_INTERVAL_FRAMES, MEOWBALL_NAME, PARTICLE_GATE_FRAMES,
    PURSUIT_FRAMES, ROBOT_ABSORB_INTERVAL_FRAMES, ROBOT_FIRST_ABSORB_FRAMES, ROBOT_FIRST_HIT_FRAMES,
    SKILL_PARTICLES, SKILL_WINDUP_FRAMES, C1_CHANCE,
)
from .mechanics import (FLASK_KEYS, absorb_element, cons_of, gleam, record_rule, robot_count, robot_interval)
from .models import JahodaInputs

MEOWBALL_COUNT = FLASK_MAX // MEOWBALL_COST


def resolve_action(state, key):
    """掠影追袭期间再次施放战技：清空秘藏瓶（不进入新的战技）。"""
    if state is not None and state.pursuit and key == 'skill':
        return 'skill_recast'
    return key


def battle_adapter():
    # 每场战斗独立：战技 / 猫猫球 / 爆发的版本（新的施放使旧的定时任务失效）、本次战技的施放帧与清空帧、
    # 猫猫球与爆发的到期帧。
    timers = {'skill': 0, 'meow': 0, 'burst': 0, 'cast': None, 'drain': None, 'meow_end': 0, 'burst_end': 0}

    def energy(ctx, amount, reason):
        ctx.run_effects(ActionEffects(energy_events=[EnergyEvent(
            kind='direct_energy', source_id=ctx.owner, target_id=ctx.owner, amount=amount, reason=reason)]), reason)

    # ---- 奇策·财富分配方案 ----------------------------------------------------------------

    def start_pursuit(ctx, token):
        if token != timers['skill']:
            return
        ctx.state.pursuit = True
        ctx.log('jahoda_pursuit_start')
        ctx.schedule(ctx.frame + FIRST_FILL_FRAMES, lambda: fill(ctx, token))
        ctx.schedule(ctx.frame + PURSUIT_FRAMES, lambda: drain(ctx, token))

    def fill(ctx, token):
        """每 30 帧检查附近敌人的元素：已吸收的元素（或首次吸收）装填 20 点，其他元素 10 点；装满后 4 帧清空。"""
        state = ctx.state
        if token != timers['skill'] or not state.pursuit:
            return
        element = absorb_element(ctx.absorbable_elements, state.flask_element)
        if element is not None:
            amount = FILL_AMOUNT if state.flask_element in (None, element) else FILL_WEAK_AMOUNT
            if state.flask_element is None:
                state.flask_element = element
            previous = state.flask_gauge
            state.flask_gauge = min(FLASK_MAX, previous + amount)
            ctx.log('jahoda_flask_fill', element=element, absorbed=state.flask_element, amount=amount,
                    previous=previous, gauge=state.flask_gauge)
            if state.flask_gauge >= FLASK_MAX:
                ctx.schedule(ctx.frame + FULL_DRAIN_DELAY_FRAMES, lambda: drain(ctx, token))
        ctx.schedule(ctx.frame + FILL_INTERVAL_FRAMES, lambda: fill(ctx, token))

    def drain(ctx, token):
        """清空秘藏瓶：退出掠影追袭并进入冷却；装满时造成更高的伤害，月兆·满辉时开始发射猫猫球。"""
        state = ctx.state
        if token != timers['skill'] or not state.pursuit:
            return
        state.pursuit = False
        timers['skill'] += 1
        timers['drain'] = ctx.frame
        # 冷却不随等级变化（validation 核对）；gcsim 自清空起算 15 秒加 30 帧前摇。
        cooldown = DEFINITION.named_parameter('skill_cooldown', 10) * 60 + SKILL_WINDUP_FRAMES
        ctx.start_cooldown('skill', cooldown)
        filled = state.flask_gauge >= FLASK_MAX
        ctx.log('jahoda_flask_drain', filled=filled, element=state.flask_element, gauge=state.flask_gauge)
        if not filled:
            ctx.start_action('flask_unfilled')
            return
        ctx.start_action('flask_filled')
        if gleam(ctx.world):
            timers['meow'] += 1
            meow = timers['meow']
            timers['meow_end'] = ctx.frame + FIRST_MEOWBALL_FRAMES + (MEOWBALL_COUNT - 1) * MEOWBALL_INTERVAL_FRAMES
            ctx.schedule(ctx.frame + FIRST_MEOWBALL_FRAMES, lambda: meowball(ctx, meow))

    def meowball(ctx, meow):
        """每 116 帧发射一枚猫猫球，消耗 10 点装填量；耗尽、到期或再次施放战技时停止。"""
        state = ctx.state
        if meow != timers['meow']:
            return
        if ctx.frame > timers['meow_end'] or state.flask_gauge <= 0:
            state.meowballs = False
            return
        state.flask_gauge = max(0, state.flask_gauge - MEOWBALL_COST)
        ctx.freeze_stats(ctx.start_action('meowball'))
        ctx.schedule(ctx.frame + MEOWBALL_INTERVAL_FRAMES, lambda: meowball(ctx, meow))

    # ---- 秘器·猎人的七道具 ----------------------------------------------------------------

    def heal(ctx, token):
        if token == timers['burst']:
            ctx.start_action('robot_heal')

    def absorb(ctx, token):
        """协调器检查角色周围敌人的元素：吸收后 41 帧开始攻击；没有时每攻击间隔的三分之一重试。四命吸收时回能。"""
        if token != timers['burst'] or ctx.frame > timers['burst_end']:
            return
        interval = robot_interval(ctx.world, ctx.member)
        element = absorb_element(ctx.absorbable_elements)
        if element is None:
            ctx.schedule(ctx.frame + interval // 3, lambda: absorb(ctx, token))
            return
        ctx.log('jahoda_robot_absorb', element=element)
        if cons_of(ctx.member) >= 4:
            record_rule('c4', True, '协调器发生元素转化，回复元素能量', element=element, energy=C4_ENERGY)
            energy(ctx, C4_ENERGY, C4_NAME)
        # gcsim 在吸收时按雅珂达当时的攻击力固定协调器伤害值（FlatDmg），其余属性按每次攻击时。
        attack = resolve_member_stats(ctx.world, ctx.index)['attack']
        ctx.schedule(ctx.frame + ROBOT_FIRST_HIT_FRAMES, lambda: robot_attack(ctx, token, element, interval, attack))

    def robot_attack(ctx, token, element, interval, attack):
        if token != timers['burst'] or ctx.frame > timers['burst_end']:
            return
        ctx.start_action(f'robot_{element}', inputs={ctx.owner: JahodaInputs(robot_attack=attack)})
        ctx.schedule(ctx.frame + interval, lambda: robot_attack(ctx, token, element, interval, attack))

    # ---- 适配器回调 ----------------------------------------------------------------------

    def prepare_inputs(ctx, execution):
        if execution.actor == ctx.owner and getattr(execution.action, 'key', '') == 'skill':
            ctx.world.character_inputs[ctx.owner] = JahodaInputs(defer=True)

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner or execution.background:
            return
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            # 新的战技停止发射猫猫球（gcsim 重置秘藏瓶与猫猫球）；第 30 帧进入掠影追袭。
            timers['skill'] += 1
            timers['meow'] += 1
            timers['cast'], timers['drain'] = execution.start, None
            token = timers['skill']
            ctx.schedule(ctx.frame + SKILL_WINDUP_FRAMES, lambda: start_pursuit(ctx, token))
        elif key == 'skill_recast':
            token = timers['skill']
            ctx.schedule(ctx.frame, lambda: drain(ctx, token))
        elif key == 'burst':
            timers['burst'] += 1
            token = timers['burst']
            timers['burst_end'] = ctx.frame + BURST_FRAMES
            for offset in range(0, BURST_FRAMES - FIRST_HEAL_FRAMES, HEAL_INTERVAL_FRAMES):
                ctx.schedule(ctx.frame + FIRST_HEAL_FRAMES + offset, lambda: heal(ctx, token))
            if gleam(ctx.world):
                for robot in range(robot_count(ctx.world, ctx.member)):
                    ctx.schedule(ctx.frame + ROBOT_FIRST_ABSORB_FRAMES + ROBOT_ABSORB_INTERVAL_FRAMES * robot,
                                 lambda: absorb(ctx, token))

    def hold_action(ctx, execution, next_category):
        """掠影追袭期间战技动作持续（再次施放战技在第 42 帧衔接）；清空后按下一动作的衔接帧结束（gcsim）。"""
        if execution.actor != ctx.owner or getattr(execution.action, 'key', '') != 'skill' \
                or execution.start != timers['cast']:
            return None
        timing = execution.timing
        if timers['drain'] is None:
            return None if next_category == 'skill' else ctx.frame + 1
        if next_category == 'skill':
            return timers['drain'] + timing.duration_frames
        return timers['drain'] + timing.transition_frames.get(next_category, timing.duration_frames)

    def resolved(ctx, execution, skill):
        """秘藏瓶的伤害产生 4 个风元素微粒（0.5 秒一次）；猫猫球命中回复 2 点能量（3.5 秒一次），一命 50% 弹跳。"""
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key in FLASK_KEYS:
            if ctx.ready('particles'):
                ctx.gate('particles', PARTICLE_GATE_FRAMES)
                ctx.particles(SKILL_PARTICLES, 'anemo')
        elif source.key == 'meowball':
            if ctx.ready('meowball_energy'):
                interval = DEFINITION.named_parameter('meowball_energy_interval', 10)
                ctx.gate('meowball_energy', round(interval * 60))
                energy(ctx, DEFINITION.named_parameter('meowball_energy', 10), MEOWBALL_NAME)
            if cons_of(ctx.member) >= 1 and ctx.random() >= C1_CHANCE / 100:
                record_rule('c1', True, '猫猫球弹跳', element=ctx.state.flask_element)
                ctx.schedule(ctx.frame, lambda: ctx.freeze_stats(ctx.start_action('meowball_c1')))

    return BattleAdapter(normal_count=3, resolve_action=resolve_action, talent_categories={'aimed_shot': 'normal'},
                         prepare_inputs=prepare_inputs, sample_cast=sample_cast, hold_action=hold_action,
                         resolved=resolved)
