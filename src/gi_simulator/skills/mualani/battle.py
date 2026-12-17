"""玛拉妮的时间相关特例：夜魂加持动作映射、夜魂值消耗、冲浪中获得浪势充能、豚豚球拾取、产球与退场。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import PLAIN_WALK
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent
from .definition import (DEFINITION, MOMENTUM_ICD, DRAIN_START, DRAIN_INTERVAL, DRAIN_PER_TICK, C2_NIGHTSOUL, C2_TICK,
                         C4_ENERGY, C4_NAME, PARTICLE_COUNTS)
from gi_simulator.skills.nightsoul import emit_generated
from .mechanics import (EXPIRY_KEYS, MOMENTUM_MAX, is_surf, consume_nightsoul, exit_blessing, expire_in_place,
                        gain_momentum, generate_nightsoul, record_rule)

# gcsim internal/characters/mualani/skill.go:146-210：OnTick 排入 0 延迟攻击，surfingCB 在下一帧（+1）
# 叠层并给敌人加 42 帧（0.7 秒）momentumIcdKey，StatusIsActive 在到期当帧仍有效（+1），故两次接触间隔 42 + 2 = 44 帧。
CONTACT_INTERVAL = round(MOMENTUM_ICD * 60) + 2
BITE_COOLDOWN = 'shark_bite'


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def resolve_action(state, key):
    """夜魂加持期间：普攻为鲨鲨撕咬（3 层浪势充能时为巨浪鲨鲨撕咬），战技为结束加持，冲刺 / 跳跃 / 行走为冲浪动作。"""
    if state is None or not state.blessing:
        return key
    if key.startswith('normal_attack_'):
        return 'surging_bite' if state.momentum >= MOMENTUM_MAX else 'shark_bite'
    if PLAIN_WALK.fullmatch(key):
        return f'surf_{key}'
    return {'skill': 'skill_exit', 'dash': 'surf_dash', 'jump': 'surf_jump'}.get(key, key)


def battle_adapter():
    window = {'version': None, 'end': 0, 'ready': 0}
    particles = {'done': False}

    def run(ctx, effects, name):
        if effects.emitted_events or effects.state_events or effects.energy_events:
            ctx.run_effects(effects, name)

    def end_blessing(ctx):
        """结束夜魂加持：战技进入冷却，鲨鲨撕咬冷却重置（gcsim）。"""
        exit_blessing(ctx.world)
        ctx.version('blessing')
        ctx.version('surf')
        ctx.cooldown('skill', ctx.frame + round(DEFINITION.named_parameter('skill_cooldown', ctx.state.skill_level) * 60))
        ctx.reset_cooldown(BITE_COOLDOWN)

    def start_drain(ctx):
        version = ctx.version('blessing')
        particles['done'] = False

        def drain():
            if not ctx.current('blessing', version) or not ctx.state.blessing:
                return
            effects = ActionEffects()
            consume_nightsoul(ctx.state, effects, DRAIN_PER_TICK)
            run(ctx, effects, '夜魂值消耗')
            if ctx.current('blessing', version) and ctx.state.blessing:
                ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)
        ctx.schedule(ctx.frame + DRAIN_START, drain)

    def surf(ctx, execution):
        """冲浪冲刺 / 跳跃 / 行走：下一帧起到动画结束或下一动作开始，接触敌人时获得 1 层浪势充能。

        gcsim：接触判定在每帧末尾，命中回调延到下一帧开头才叠层并开始同一敌人 0.7 秒的限制，因此层数在接触后
        一帧生效（同帧开始的下一动作读不到），同一敌人两次接触相隔 44 帧。"""
        version = ctx.version('surf')
        window['end'] = execution.start + execution.timing.duration_frames

        def check():
            if not ctx.current('surf', version) or not ctx.state.blessing or ctx.frame >= window['end']:
                return
            if ctx.frame < window['ready']:
                ctx.schedule(window['ready'], check)
                return
            window['ready'] = ctx.frame + CONTACT_INTERVAL
            ctx.schedule(ctx.frame + 1, lambda: gain_momentum(ctx.state))
            ctx.schedule(window['ready'], check)
        ctx.schedule(ctx.frame + 1, check)

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if is_surf(key):
            surf(ctx, execution)
        else:
            ctx.version('surf')

    def state_event(ctx, event):
        if event.key != 'mualani.blessing':
            return False
        if event.operation == 'activate':
            start_drain(ctx)
            return True
        if event.operation == 'clear':
            end_blessing(ctx)
            return True
        return False

    def resolved(ctx, execution, skill):
        """首次鲨鲨撕咬命中产 4 或 5 个水元素微粒（每次夜魂加持一次）。"""
        source = skill.source
        if (source is None or source.character_id != ctx.owner or source.key != 'shark_bite' or particles['done']
                or not ctx.state.blessing):
            return
        particles['done'] = True
        ctx.particles(PARTICLE_COUNTS[ctx.random() >= .5], 'hydro')

    def c2_regen(ctx):
        version = ctx.version('blessing_regen')
        def tick(n):
            if not ctx.current('blessing_regen', version):
                return
            if ctx.state.blessing:
                emit_generated(ctx, generate_nightsoul(ctx.state, 1))
            if n < C2_NIGHTSOUL:
                ctx.schedule(ctx.frame + C2_TICK, lambda: tick(n + 1))
        ctx.schedule(ctx.frame + C2_TICK, lambda: tick(1))

    def expire_state(ctx, key, target):
        name = key.removeprefix('mualani.')
        if not key.startswith('mualani.') or name not in EXPIRY_KEYS:
            return False
        effects = ActionEffects()
        was_blessing = ctx.state.blessing and ctx.state.puffer_pending > 0
        extra = expire_in_place(ctx.world, name, effects, c2_immediate=False)
        if name == 'puffer':
            if extra:
                c2_regen(ctx)
            if was_blessing and _cons(ctx) >= 4:
                effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ctx.owner, target_id=ctx.owner,
                                                         amount=C4_ENERGY, reason=C4_NAME))
                record_rule('c4', True, '拾取豚豚球恢复元素能量', energy=C4_ENERGY)
            run(ctx, effects, '豚豚球')
        return True

    def configure_period(ctx, execution, effect, period):
        if effect.effect_id == 'mualani.missile':
            period.count = 1  # 首跳帧见 timings.json periods

    def before_switch(ctx):
        if ctx.state is not None and ctx.state.blessing and ctx.active_id == ctx.owner:
            end_blessing(ctx)

    return BattleAdapter(normal_count=3, resolve_action=resolve_action, sample_cast=sample_cast,
                         state_event=state_event, resolved=resolved, configure_period=configure_period, expire_state=expire_state,
                         before_switch=before_switch,
                         cooldown_keys={'surging_bite': BITE_COOLDOWN, 'shark_bite': BITE_COOLDOWN},
                         talent_categories={'shark_bite': 'normal', 'surging_bite': 'normal', 'skill_exit': 'skill', 'missile': 'burst'})
