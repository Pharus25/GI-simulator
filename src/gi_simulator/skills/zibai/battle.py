"""兹白的时间相关特例：形态动作映射、时隙浮光积攒（每秒、普攻命中、月结晶）、产球、四命普攻段数、离场与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from .definition import (PARTICLE_CHANCE, PARTICLE_GATE_FRAMES, RADIANCE_LUNAR, RADIANCE_LUNAR_GATE_FRAMES,
                         RADIANCE_NORMAL_GATE_FRAMES, RADIANCE_NORMAL_HIT, RADIANCE_TICK, RADIANCE_TICK_FRAMES)
from .mechanics import (EXPIRY_KEYS, PARTICLE_KEYS, RADIANCE_HIT_KEYS, add_radiance, expire_in_place, gleam,
                        leave_field_in_place)

TALENT_CATEGORIES = {
    **{f'phase_normal_attack_{i}': 'normal' for i in range(1, 5)},
    'phase_charged_attack': 'normal', 'skill_stride': 'skill',
}


def resolve_action(state, key):
    """月转时隙：普攻、重击转为模式攻击，元素战技替换为灵驹飞踏。"""
    if state is not None and state.phase_shift:
        if key.startswith('normal_attack') or key == 'charged_attack':
            return 'phase_' + key
        if key == 'skill':
            return 'skill_stride'
    return key


def keep_combo(state, key):
    """四命：月转时隙中其他动作不重置普攻段数（gcsim ResetNormalCounter）。"""
    return state is not None and state.keep_combo


def adjust_timing(ctx, key, previous, timing, origins):
    """模式第四段的额外月结晶伤害只在满辉时出现（施放时判断）。"""
    if key == 'phase_normal_attack_4' and origins.get('hit_frames') == 'builtin' and not gleam(ctx.world):
        timing.hit_frames = list(timing.hit_frames[:1])


def expire_state(ctx, key, target):
    name = key.removeprefix('zibai.')
    if not key.startswith('zibai.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    # 每场战斗独立：每秒积攒的计时版本（进入新的模式或离场使旧计时失效）。
    ticker = {'version': 0}

    def tick(ctx, version):
        """月转时隙中每 6 帧获得 1 点时隙浮光（gcsim，自进入模式的那一帧起）。"""
        state = ctx.state
        if version != ticker['version'] or state is None or not state.phase_shift:
            return
        add_radiance(state, ctx.member, RADIANCE_TICK, '每秒积攒')
        ctx.schedule(ctx.frame + RADIANCE_TICK_FRAMES, lambda: tick(ctx, version))

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner:
            return
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            # 进入模式发生在本动作的施放效果中：同一帧稍后开始计时。
            ticker['version'] += 1
            version = ticker['version']
            ctx.schedule(ctx.frame, lambda: tick(ctx, version))
        elif key == 'skill_stride':
            # 施放灵驹飞踏重置月结晶积攒的冷却。
            ctx.gate('lunar_radiance', 0, inclusive=False)

    def resolved(ctx, execution, skill):
        """模式普攻（含第四段额外伤害）命中：5 点时隙浮光（0.5 秒一次）；模式普攻与灵驹飞踏命中：67% 概率产球。"""
        source = skill.source
        if source is None or source.character_id != ctx.owner or ctx.state is None:
            return
        if source.key in RADIANCE_HIT_KEYS and ctx.ready('normal_radiance'):
            ctx.gate('normal_radiance', RADIANCE_NORMAL_GATE_FRAMES, inclusive=True)
            add_radiance(ctx.state, ctx.member, RADIANCE_NORMAL_HIT, '普攻命中')
        if source.key in PARTICLE_KEYS and ctx.ready('particles') and ctx.random() <= PARTICLE_CHANCE:
            ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
            ctx.particles(1, 'geo')

    def on_event(ctx, event):
        """队伍触发月结晶：月转时隙中获得 35 点时隙浮光（4 秒一次）。"""
        state = ctx.state
        if (not isinstance(event, ReactionEvent) or event.reaction != Reaction.LUNAR_CRYSTALLIZE or state is None
                or not state.phase_shift or not ctx.ready('lunar_radiance')):
            return
        ctx.gate('lunar_radiance', RADIANCE_LUNAR_GATE_FRAMES, inclusive=True)
        add_radiance(state, ctx.member, RADIANCE_LUNAR, '队伍触发月结晶')

    def before_switch(ctx):
        state = ctx.state
        if state is None or not (state.phase_shift or state.splendor):
            return
        leave_field_in_place(ctx.world)
        ticker['version'] += 1
        ctx.invalidate_state('zibai.phase')
        ctx.invalidate_state('zibai.splendor')

    return BattleAdapter(normal_count=4, talent_categories=TALENT_CATEGORIES, resolve_action=resolve_action,
                         keep_combo=keep_combo, adjust_timing=adjust_timing, sample_cast=sample_cast,
                         resolved=resolved, on_event=on_event, before_switch=before_switch,
                         expire_state=expire_state)
