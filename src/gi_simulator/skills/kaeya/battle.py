"""凯亚的时间相关特例：爆发周期（C6 额外冰棱与返能）、战技产球（含突破四冻结额外产球）与四命冷却到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from .definition import (
    A4_EXTRA_PARTICLES,
    A4_NAME,
    BASE_ICICLE_COUNT,
    BURST_BASE_TICKS,
    BURST_C6_ENERGY_FRAME,
    BURST_C6_TICKS,
    BURST_FIRST_HIT_FRAME,
    BURST_ROTATION_FRAMES,
    C6_ICICLE_COUNT,
    C6_NAME,
    SKILL_TRIPLE_PARTICLE_CHANCE,
)
from .mechanics import EXPIRY_KEYS, c6_energy_event, expire_in_place, record_rule


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def configure_period(ctx, execution, effect, period):
    if effect.effect_id != 'kaeya.burst':
        return
    c6 = _cons(ctx) >= 6
    icicles = C6_ICICLE_COUNT if c6 else BASE_ICICLE_COUNT
    period.first = BURST_FIRST_HIT_FRAME
    period.interval = BURST_ROTATION_FRAMES / icicles
    period.count = BURST_C6_TICKS if c6 else BURST_BASE_TICKS


def sample_cast(ctx, execution):
    if getattr(execution.action, 'key', '') == 'burst' and _cons(ctx) >= 6:
        # gcsim：消耗能量在第 51 帧，六命返还 15 点能量在第 52 帧。
        ctx.schedule(
            execution.start + BURST_C6_ENERGY_FRAME,
            lambda: ctx.run_effects(ActionEffects(energy_events=[c6_energy_event()]), C6_NAME),
        )
        record_rule('c6', True, f'{C6_NAME}：预约爆发返还元素能量')


def expire_state(ctx, key, target):
    name = key.removeprefix('kaeya.')
    if not key.startswith('kaeya.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key != 'skill':
            return
        count = 3 if ctx.random() < SKILL_TRIPLE_PARTICLE_CHANCE else 2
        ctx.particles(count, 'cryo')
        if ctx.member.character.ascension >= 4:
            # gcsim 在战技命中回调中判断敌人是否冻结，含本次命中造成的冻结；本次命中的附着在 resolved
            # 之后才提交，所以排到同帧稍后判断。单目标每次战技至多 1 个。
            def a4():
                if 'frozen' in ctx.enemy_auras:
                    ctx.particles(A4_EXTRA_PARTICLES, 'cryo')
                    record_rule('a4', True, f'{A4_NAME}：冻结敌人额外产生 {A4_EXTRA_PARTICLES} 个冰元素微粒')
            ctx.schedule(ctx.frame, a4)

    return BattleAdapter(
        normal_count=5,
        configure_period=configure_period,
        sample_cast=sample_cast,
        resolved=resolved,
        expire_state=expire_state,
    )
