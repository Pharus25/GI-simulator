"""迪卢克的时间相关特例：逆焰之刃按段解析与连续施放、产球与四命计时、黎明锁面板、二命与六命攻速、状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .definition import (BURST_PARAMS, BURST_SLASH_FRAME, BURST_DOT_INTERVAL, BURST_EXPLOSION_FRAME, SKILL_STAGE_KEYS, SKILL_PARTICLE_GATE_FRAMES, SKILL_DOUBLE_PARTICLE_CHANCE, BURST_SNAPSHOT_FRAME,
                         C2_ATTACK_SPEED, C4_DELAY_FRAMES, C4_DURATION, C6_ATTACK_SPEED)
from .mechanics import ID, NORMAL_ATTACKS, EXPIRY_KEYS, activate_c4_in_place, burst_hits, expire_in_place, record_rule

SKILL_COMPONENTS = ('skill_1', 'skill_2', 'skill_3')


def resolve_action(state, key):
    """逆焰之刃：连续施放窗口内的 ``skill`` 解析为第二、三段（各自的帧数据，不受冷却限制，gcsim 同）。"""
    if key == 'skill' and state is not None and state.skill_stage:
        return SKILL_STAGE_KEYS[state.skill_stage]
    return key


def adjust_timing(ctx, key, previous, timing, origins):
    """黎明：按 ``burst[dot=N,explosion=0|1]`` 取火之鸟的命中帧。"""
    if key == 'burst' and origins.get('hit_frames') == 'builtin':
        dot, explosion = burst_hits(ctx.action_params)
        timing.hit_frames = [float(BURST_SLASH_FRAME), *(float(BURST_SLASH_FRAME - 1 + BURST_DOT_INTERVAL * i)
                                                          for i in range(1, dot + 1)),
                             *([float(BURST_EXPLOSION_FRAME)] if explosion else [])]


def keep_combo(state, key):
    """六命：逆焰之刃不重置普通攻击段数。"""
    return key == 'skill' and state is not None and state.skill_keeps_combo


def prepare_inputs(ctx, execution):
    """记录迪卢克上一前台动作是否为普通攻击（六命攻速按施放时的角色状态判断，gcsim 同）。"""
    if execution.actor != ctx.owner or execution.background or ctx.state is None:
        return
    ctx.state.last_normal = getattr(execution.action, 'key', '') in NORMAL_ATTACKS


def before_switch(ctx):
    if ctx.state is not None:
        ctx.state.last_normal = False


def sample_cast(ctx, execution):
    if getattr(execution.action, 'key', '') == 'burst':
        # gcsim 在第 100 帧（火之鸟出手）为斩击、持续伤害与爆裂锁定面板。
        ctx.schedule(execution.start + BURST_SNAPSHOT_FRAME, lambda: ctx.freeze_stats(execution))


def resolved(ctx, execution, skill):
    """逆焰之刃命中：1 个火元素微粒，33% 几率 2 个（0.3 秒一次）；四命在命中 2 秒后开启下一段的增伤。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key not in SKILL_COMPONENTS:
        return
    if ctx.ready('particles'):
        ctx.gate('particles', SKILL_PARTICLE_GATE_FRAMES)
        ctx.particles(2 if ctx.random() < SKILL_DOUBLE_PARTICLE_CHANCE else 1, 'pyro')
    if constellation_level(ctx.member.character, ctx.member.constellation) >= 4:
        def activate():
            if activate_c4_in_place(ctx.world):
                ctx.state_event(StateEvent(source_id=ID, key='diluc.c4', operation='refresh', duration=C4_DURATION))
        ctx.schedule(ctx.frame + C4_DELAY_FRAMES, activate)


def attack_speed(ctx):
    """二命每层攻速 +5%；六命：逆焰之刃后的普攻在上一动作也是普攻时攻速 +30%（gcsim 在普攻施放时按角色状态判断）。"""
    state = ctx.state
    if state is None:
        return 0
    cons = constellation_level(ctx.member.character, ctx.member.constellation)
    speed = C2_ATTACK_SPEED / 100 * state.c2_stacks if cons >= 2 else 0
    if cons >= 6 and state.c6_hits and state.last_normal:
        speed += C6_ATTACK_SPEED / 100
        record_rule('c6', True, '逆焰之刃后的普通攻击攻速提升', speed=C6_ATTACK_SPEED)
    return speed


def expire_state(ctx, key, target):
    name = key.removeprefix('diluc.')
    if not key.startswith('diluc.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, resolve_action=resolve_action, keep_combo=keep_combo, adjust_timing=adjust_timing,
                         action_params={'burst': BURST_PARAMS},
                         cooldown_keys={'skill_2': 'skill_followup', 'skill_3': 'skill_followup'},
                         prepare_inputs=prepare_inputs, before_switch=before_switch, sample_cast=sample_cast,
                         resolved=resolved, attack_speed=attack_speed, expire_state=expire_state)
