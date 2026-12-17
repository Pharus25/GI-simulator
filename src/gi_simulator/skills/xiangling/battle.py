"""香菱的时间相关特例：锅巴喷火次数与产球、辣椒拾取（可延迟）、旋火轮跳数、二命内爆延迟与状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from .definition import (A4_MAX_DELAY_FRAMES, C2_DELAY, GUOBA_TICKS, GUOBA_SPAWN_FRAME, GUOBA_LIFETIME_FRAMES,
                         SKILL_PARAMS, pyronado_ticks)
from .mechanics import EXPIRY_KEYS, expire_in_place, pick_up_chili

# gcsim：锅巴每次喷火命中产生 1 个火元素微粒，1 秒内只产一次。
PARTICLE_GATE_FRAMES = 60


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def configure_period(ctx, execution, effect, period):
    if period.count is not None:
        return
    if effect.effect_id == 'xiangling.guoba':
        period.count = GUOBA_TICKS
    elif effect.effect_id == 'xiangling.pyronado':
        period.count = pyronado_ticks(effect.duration)


def sample_cast(ctx, execution):
    if getattr(execution.action, 'key', '') != 'skill':
        return
    version = ctx.version('guoba')
    delay = min(max(getattr(execution.action, 'params', {}).get('a4_delay', 0), 0), A4_MAX_DELAY_FRAMES)

    def pick_up():
        ctx.run_effects(pick_up_chili(ctx.world), '绝云朝天椒')

    def chili():
        if not ctx.current('guoba', version):
            return
        if delay:
            ctx.schedule(ctx.frame + delay, pick_up)
        else:
            pick_up()
    ctx.schedule(execution.start + GUOBA_SPAWN_FRAME + GUOBA_LIFETIME_FRAMES, chili)


def resolved(ctx, execution, skill):
    source = skill.source
    if source is not None and source.character_id == ctx.owner and source.key == 'guoba' and ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(1, 'pyro')


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return C2_DELAY * 60 if key == 'c2_implosion' else None


def expire_period(ctx, key):
    # 旋火轮在最后一次伤害之后结束（结束时刻由周期效果管理）。
    if key == 'xiangling.pyronado':
        expire_in_place(ctx.world, 'pyronado')


def expire_state(ctx, key, target):
    name = key.removeprefix('xiangling.')
    if not key.startswith('xiangling.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, configure_period=configure_period, sample_cast=sample_cast,
                         resolved=resolved, followup_delay=followup_delay, expire_state=expire_state,
                         expire_period=expire_period, action_params={'skill': SKILL_PARAMS})
