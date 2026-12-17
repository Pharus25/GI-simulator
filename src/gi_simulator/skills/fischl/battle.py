"""菲谢尔的时间相关特例：奥兹出现与攻击节奏、锁面板、再次召唤、爆发后切人、产球、突破四、一命 / 四命 / 六命。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import watch_normal_attacks
from gi_simulator.models.actions import PeriodicEffect
from gi_simulator.models.constellations import constellation_level
from .definition import (DEFINITION, OZ_NAME, SKILL_SPAWN, SKILL_FIRST_TICK, BURST_FULL_SPAWN, BURST_FULL_FIRST_TICK,
                         BURST_SHORT_FIRST_TICK, OZ_INTERVAL, RECAST_DELAY, RECAST_FIRST_TICK, RECAST_GATE,
                         PARTICLE_CHANCE, PARTICLE_GATE_FRAMES, A4_DELAY, A4_GATE_FRAMES, C6_GATE_FRAMES, C4_HIT)
from .mechanics import NORMALS, a4_triggered, expire_in_place, oz_frames, record_rule

PERIOD = 'fischl.oz'


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def battle_adapter():
    oz = {'first': SKILL_FIRST_TICK, 'end': 0}
    burst = {'pending': None}

    def snapshot(ctx):
        period = ctx.get_period(PERIOD)
        return period['snapshot'] if period is not None else None

    def start_ticks(ctx, first, end):
        """从当前帧起开始奥兹攻击（同时锁定面板），在 ``end`` 帧前结束；新的奥兹替换旧的攻击节奏。"""
        oz['first'], oz['end'] = first, end
        ctx.start_period(PeriodicEffect(
            effect_id=PERIOD, source_id=ctx.owner, name=OZ_NAME, target='enemy',
            # gcsim internal/characters/fischl/skill.go:137-139,174-200：奥兹存在 600/720 帧，在 end 帧由 removeOz 清除；
            # 本项目周期规则含到期当帧，故取 end - 1（减 1.5 避免浮点进位），确保攻击停在 end 帧前。
            duration=(end - ctx.frame - 1.5) / 60,
            action=DEFINITION.action('oz_tick', 10, 'final'), interval=OZ_INTERVAL / 60, snapshot=True))

    def spawn(ctx, first, summon=True):
        if summon:
            ctx.start_action('oz_summon')
        else:
            ctx.gate('recast', RECAST_GATE, inclusive=True)  # 只有战技召唤的奥兹设置再次召唤的间隔（gcsim）
        start_ticks(ctx, first, ctx.frame + oz_frames(ctx.member))

    def burst_spawn(ctx, version, first):
        if burst['pending'] != version:
            return
        burst['pending'] = None
        spawn(ctx, first)
        if _cons(ctx) >= 4:
            ctx.schedule(ctx.frame + 1, lambda: ctx.start_action('c4_heal'))

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        start = execution.start
        if key == 'skill':
            ctx.schedule(start + SKILL_SPAWN, lambda: spawn(ctx, SKILL_FIRST_TICK, summon=False))
        elif key == 'skill_recast':
            if not ctx.ready('recast'):
                raise ValueError('fischl.skill_recast: Oz cannot be recalled yet')
            ctx.gate('recast', RECAST_GATE, inclusive=True)

            def recast():
                if ctx.state.oz and ctx.frame < oz['end']:
                    start_ticks(ctx, RECAST_FIRST_TICK, oz['end'])
            ctx.schedule(start + RECAST_DELAY, recast)
        elif key == 'burst':
            version = start
            burst['pending'] = version
            ctx.schedule(start + BURST_FULL_SPAWN, lambda: burst_spawn(ctx, version, BURST_FULL_FIRST_TICK))

    def before_switch(ctx):
        """爆发动画结束前切人：奥兹在切人完成后一帧出现（gcsim）。"""
        version = burst['pending']
        if version is not None and ctx.active_id == ctx.owner:
            ctx.schedule(ctx.frame + 1, lambda: burst_spawn(ctx, version, BURST_SHORT_FIRST_TICK))

    def configure_period(ctx, execution, effect, period):
        if effect.effect_id == PERIOD:
            period.first, period.interval = oz['first'], OZ_INTERVAL

    def adjust_timing(ctx, key, previous, timing, origins):
        """一命：奥兹不在场时普攻追加一段协同攻击；四命：爆发前追加一段（先于爆发伤害）。"""
        state = ctx.state
        if key in NORMALS and _cons(ctx) >= 1 and state is not None and not state.oz:
            timing.hit_frames = timing.hit_frames * 2
        elif key == 'burst' and _cons(ctx) >= 4 and origins.get('hit_frames') == 'builtin':
            from gi_simulator.models.battle import AttachmentConfig
            timing.hit_frames = [C4_HIT, *timing.hit_frames]
            timing.hit_applications = {0: AttachmentConfig(aura_units=2)}

    def resolved(ctx, execution, skill):
        """奥兹命中时 67% 几率产 1 个雷元素微粒，0.1 秒一次（先进入限频再判定几率，gcsim）。"""
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key != 'oz_tick':
            return
        if ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
            if ctx.random() < PARTICLE_CHANCE:
                ctx.particles(1, 'electro')

    def on_event(ctx, event):
        """突破四：奥兹在场时当前场上角色触发雷元素相关反应，4 帧后降下圣裁之雷（同一角色 0.5 秒一次）。"""
        if not a4_triggered(ctx.world, event):
            return
        gate = f'a4.{ctx.active_id}'
        if not ctx.ready(gate):
            return
        ctx.gate(gate, A4_GATE_FRAMES, inclusive=True)
        record_rule('a4', True, '奥兹在场：触发雷元素相关反应，降下圣裁之雷', reaction=event.reaction.value)
        frozen = snapshot(ctx)
        ctx.schedule(ctx.frame + A4_DELAY, lambda: ctx.start_action('a4', snapshot=frozen))

    def prepare_inputs(ctx, execution):
        """六命：奥兹在场时随当前场上角色的普通攻击协同攻击（使用奥兹的面板）。"""
        if _cons(ctx) < 6:
            return
        watch_normal_attacks(ctx, execution, 'c6', C6_GATE_FRAMES, lambda: bool(ctx.state and ctx.state.oz),
                             lambda: ctx.schedule(ctx.frame, lambda: ctx.start_action('c6', snapshot=snapshot(ctx))),
                             delay_key='yelan', inclusive=False)

    def expire_state(ctx, key, target):
        if key != 'fischl.oz':
            return False
        expire_in_place(ctx.world, 'oz')
        return True

    return BattleAdapter(normal_count=5, sample_cast=sample_cast, before_switch=before_switch,
                         configure_period=configure_period, adjust_timing=adjust_timing, resolved=resolved,
                         on_event=on_event, prepare_inputs=prepare_inputs, expire_state=expire_state,
                         talent_categories={'skill_recast': 'skill', 'oz_summon': 'skill', 'oz_tick': 'skill',
                                            'a4': 'skill', 'c6': 'skill', 'c4_heal': 'burst', 'aimed_shot': 'normal'})

