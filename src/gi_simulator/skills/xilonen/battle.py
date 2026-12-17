"""希诺宁的时间相关特例：刃轮巡猎动作映射、夜魂值消耗、采样减抗节奏、战技冷却、产球、退场与六命。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from .definition import (DEFINITION, C1_CONSUMPTION, DRAIN_INTERVAL, DRAIN_PER_TICK, SAMPLER_INTERVAL, SAMPLER_LINGER,
                         RHYTHM_FIRST, RHYTHM_LAST, RHYTHM_TICKS, PARTICLE_GATE_FRAMES, PARTICLES, SAMPLER_NAME,
                         C6_NAME, C6_HEAL_INTERVAL, C6_HEALS, DASH_NIGHTSOUL, DASH_JUMP_NIGHTSOUL)
from .mechanics import EXPIRY_KEYS, c6_heal, can_use_nightsoul, exit_blessing, expire_in_place, grant_c6, sampler_effects, samplers


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def normal_count(state):
    """刃轮巡猎四段，普通状态的普攻三段（连段按此循环）。"""
    return 4 if can_use_nightsoul(state) else 3


def resolve_action(state, key):
    """夜魂加持期间普攻改为刃轮巡猎（四段）、战技改为结束加持；普通状态只有三段，第四次普攻重新从第一段开始。

    夜魂值为 0 的加持（等当前普攻结束才退出）中，普攻已是普通的普攻（gcsim canUseNightsoul）。"""
    if key.startswith('normal_attack_'):
        n = int(key.rsplit('_', 1)[1])
        if can_use_nightsoul(state):
            return f'roller_attack_{n}'
        if state is not None and state.blessing:
            # gcsim Attack：加持仍在但不能使用时先退出加持（普攻连段归零），这一下是第一段普攻。
            return 'normal_attack_1'
        return 'normal_attack_1' if n == 4 else key
    if key == 'skill' and state is not None and state.blessing:
        return 'skill_exit'
    return key


BLESSING_TIMINGS = ('plunge_collision', 'high_plunge')


def timing_key(state, key):
    """夜魂加持中的高空下落使用 gcsim 的 skillHighPlungeFrames（命中帧不变，下坠期间伤害提前到第 33 帧）。"""
    if can_use_nightsoul(state) and key in BLESSING_TIMINGS:
        return f'blessing_{key}'
    return key


def adjust_timing(ctx, key, previous, timing, origins):
    """转化采样至少两枚时爆发只有一次伤害（「欢兴」）；记下冲刺中的跳跃（gcsim 消耗夜魂值，见 prepare_inputs）。"""
    if key == 'jump' and previous == 'dash':
        ctx.gate('dash_jump', 1, inclusive=False)
    if key == 'burst' and origins.get('hit_frames') == 'builtin' and samplers(ctx.world)[0] >= 2:
        timing.hit_frames = timing.hit_frames[:1]


def apply_shred(ctx, elements):
    if elements:
        ctx.run_effects(ActionEffects(applied_effects=sampler_effects(ctx.world, elements, SAMPLER_LINGER)),
                        SAMPLER_NAME)


def report_consumption(ctx, amount):
    """把夜魂值消耗通知全队（如玛薇卡转化为战意）。"""
    from gi_simulator.skills.nightsoul import emit_consumed
    emit_consumed(ctx, amount)


def end_blessing(ctx, normal_step=0):
    """退出夜魂加持：战技进入冷却，普攻连段重置（gcsim exitNightsoul 把 NormalCounter 置 0；
    ``normal_step=1``：退出后接着打出的第一段普攻已计入连段）。"""
    if exit_blessing(ctx.world):
        ctx.version('blessing')
        ctx.cooldown('skill', ctx.frame + round(DEFINITION.named_parameter('skill_cooldown', ctx.state.skill_level) * 60))
        if ctx.active_id == ctx.owner:
            ctx.set_normal_step(normal_step)


def consume(ctx, amount):
    """消耗夜魂值（一命降低 30%）；永夜的祝福期间不消耗（gcsim reduceNightsoulPoints）。"""
    state = ctx.state
    if state.c6:
        return
    before = state.nightsoul
    state.nightsoul = max(0.0, before - amount * (1 - C1_CONSUMPTION / 100 if _cons(ctx) >= 1 else 1))
    report_consumption(ctx, before - state.nightsoul)


def is_attack(key):
    return key.startswith(('roller_attack_', 'normal_attack_')) or key in ('plunge_collision', 'low_plunge', 'high_plunge')


def attacking(ctx):
    """希诺宁正在场上进行普攻或下落攻击（gcsim 的 NormalAttackState / PlungeAttackState）。"""
    fg = ctx.foreground
    return (fg is not None and fg.actor == ctx.owner and ctx.active_id == ctx.owner and not ctx.swapping
            and ctx.frame < fg.end and is_attack(fg.key))


def must_exit(state):
    return state.blessing and (state.blessing_expiring or not can_use_nightsoul(state))


def exit_after_attack(ctx):
    """普攻 / 下落攻击期间不退出夜魂加持：动画结束时退出；若先开始了下一个动作，由 prepare_inputs 处理。

    动画结束排在同一帧开始的下一个动作之前（gcsim 先回到 Idle 再执行排队的动作），下一段普攻因此从第一段开始。"""
    start, end = ctx.foreground.start, ctx.foreground.end

    def check():
        fg = ctx.foreground
        if fg is not None and fg.start == start and fg.actor == ctx.owner and must_exit(ctx.state):
            end_blessing(ctx)
    ctx.schedule(end, check, priority=0)


def start_blessing(ctx):
    """夜魂加持：每 6 帧消耗 0.5 点夜魂值（一命 -30%），耗尽时结束；期间每 18 帧施加岩元素采样减抗。"""
    version = ctx.version('blessing')
    converted, elements = samplers(ctx.world)
    geo = 'geo' in elements and converted < 3 and _cons(ctx) < 2

    def alive():
        return ctx.current('blessing', version) and ctx.state.blessing

    def drain():
        if not alive():
            return
        if ctx.state.c6:
            # 六命永夜的祝福：夜魂值不下降，夜魂值为 0 时加持也不结束（gcsim reduceNightsoulPoints）。
            ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)
            return
        consume(ctx, DRAIN_PER_TICK)
        if ctx.state.nightsoul < .001:
            # gcsim reduceNightsoulPoints：普攻与下落攻击期间不退出，之后每次消耗时再检查。
            if not attacking(ctx):
                end_blessing(ctx)
                return
            exit_after_attack(ctx)
        ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)

    def geo_sampler():
        if not alive() or ctx.state.samplers:
            return
        apply_shred(ctx, {'geo'})
        ctx.schedule(ctx.frame + SAMPLER_INTERVAL, geo_sampler)

    ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)
    if geo:
        geo_sampler()


def start_samplers(ctx):
    """全部采样激活 15 秒：每 18 帧施加对应元素减抗（二命时岩元素另行常驻）。"""
    version = ctx.version('samplers')
    _, elements = samplers(ctx.world)
    elements = {e for e in elements if not (e == 'geo' and _cons(ctx) >= 2)}

    def tick():
        if not ctx.current('samplers', version) or not ctx.state.samplers:
            return
        apply_shred(ctx, elements)
        ctx.schedule(ctx.frame + SAMPLER_INTERVAL, tick)
    tick()


def _skill_level(ctx):
    from gi_simulator.skills import team_skill_bonus
    base = ctx.member.talents.skill if ctx.member.talents is not None else 10
    return DEFINITION.talent_level('combat2', base, _cons(ctx), 'base', team_bonus=team_skill_bonus(ctx.world))


def initialize(ctx, supplied):
    """二命：岩元素采样始终激活（施放战技之前的减抗也按希诺宁的战技等级，gcsim TalentLvlSkill）。"""
    if _cons(ctx) < 2 or 'geo' not in samplers(ctx.world)[1]:
        return
    if not supplied:
        ctx.state.skill_level = _skill_level(ctx)

    def tick():
        apply_shred(ctx, {'geo'})
        ctx.schedule(ctx.frame + SAMPLER_INTERVAL, tick)
    ctx.schedule(ctx.frame, tick)


# 六命：夜魂加持中的希诺宁在场上开始这些动作时获得永夜的祝福。gcsim 只监听普通攻击、冲刺与下落攻击
# （OnAttack / OnDash / OnPlunge，在动作开始前发出）；本地描述还包括腾跃，按本地描述也在跳跃时触发。
C6_TRIGGERS = ('dash', 'jump', 'plunge_collision', 'low_plunge', 'high_plunge')


def prepare_inputs(ctx, execution):
    # 只在希诺宁自己的前台动作开始时（第一次 activate，效果尚未生成）处理。
    if execution.background or execution.actor != ctx.owner or execution.effects is not None or ctx.state is None:
        return
    key = getattr(execution.action, 'key', '')
    if key in C6_TRIGGERS or key.startswith('roller_attack_'):
        trigger_c6(ctx)
    state = ctx.state
    cost = DASH_NIGHTSOUL if key == 'dash' else DASH_JUMP_NIGHTSOUL if key == 'jump' and not ctx.ready('dash_jump') else 0
    if cost and can_use_nightsoul(state):
        consume(ctx, cost)
    if key == 'skill_exit' or not must_exit(state):
        return
    if can_use_nightsoul(state):
        # 时间限制已到：gcsim 先按夜魂加持执行这个动作，状态切换时才退出。
        ctx.schedule(execution.start + execution.timing.effect_frame,
                     lambda: must_exit(ctx.state) and end_blessing(ctx), priority=2)
    else:
        end_blessing(ctx, 1 if key == 'normal_attack_1' else 0)


def trigger_c6(ctx):
    effects = ActionEffects()
    if not grant_c6(ctx.world, effects):
        return
    ctx.run_effects(effects, C6_NAME)
    version = ctx.version('c6')
    for n in range(1, C6_HEALS + 1):
        # gcsim 用核心任务队列排定三次治疗，届时永夜的祝福已结束（或夜魂加持已结束）则不治疗。
        ctx.schedule(ctx.frame + round(n * C6_HEAL_INTERVAL * 60),
                     lambda: ctx.current('c6', version) and ctx.state.c6
                     and ctx.run_effects(ActionEffects(healings=[c6_heal()]), C6_NAME))


def state_event(ctx, event):
    if event.key == 'xilonen.blessing' and event.operation == 'refresh':
        start_blessing(ctx)
    elif event.key == 'xilonen.samplers' and event.operation == 'refresh':
        start_samplers(ctx)
    elif event.key == 'xilonen.blessing' and event.operation == 'clear':
        ctx.version('blessing')
        ctx.cooldown('skill', ctx.frame + round(DEFINITION.named_parameter('skill_cooldown', ctx.state.skill_level) * 60))
    return False


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'xilonen.rhythm':
        period.first = RHYTHM_FIRST
        period.interval = (RHYTHM_LAST - RHYTHM_FIRST) / (RHYTHM_TICKS - 1)
        period.count = RHYTHM_TICKS


def resolved(ctx, execution, skill):
    source = skill.source
    if (source is not None and source.character_id == ctx.owner and source.key == 'skill'
            and ctx.ready('particles')):
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(PARTICLES, 'geo')


def before_switch(ctx):
    if ctx.state is not None and ctx.state.blessing and ctx.active_id == ctx.owner:
        end_blessing(ctx)
        ctx.invalidate_state('xilonen.blessing')


def expire_state(ctx, key, target):
    name = key.removeprefix('xilonen.')
    if not key.startswith('xilonen.') or name not in EXPIRY_KEYS:
        return False
    if name == 'blessing':
        if attacking(ctx):
            ctx.state.blessing_expiring = True
            exit_after_attack(ctx)
        else:
            end_blessing(ctx)
        return True
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, normal_count_for=normal_count, resolve_action=resolve_action, adjust_timing=adjust_timing, timing_key=timing_key,
                         state_event=state_event, configure_period=configure_period, resolved=resolved,
                         prepare_inputs=prepare_inputs,
                         initialize=initialize, before_switch=before_switch, expire_state=expire_state,
                         cooldown_keys={'skill_exit': 'skill_exit'},
                         talent_categories={**{f'roller_attack_{n}': 'normal' for n in range(1, 5)},
                                            'skill_exit': 'skill', 'rhythm_heal': 'burst'})
