"""欧洛伦的时间相关特例：超音灵眼的攻击节奏、显象超感的命中延迟、六命各层独立计时与状态到期（参考 gcsim）。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from .definition import (HYPERSENSE_DELAY, OCULUS_INTERVAL, C4_OCULUS_INTERVAL, OCULUS_FRAMES, C6_DURATION,
                         C6_MAX_STACKS)
from .mechanics import EXPIRY_KEYS, expire_in_place, record_rule

C6_FRAMES = round(C6_DURATION * 60)


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def configure_period(ctx, execution, effect, period):
    """超音灵眼自施放起每 60 帧（四命 45 帧）攻击一次；gcsim 的灵眼状态在到期帧仍有效，9 秒到期当帧仍攻击（共 9 次，四命 12 次）。"""
    if effect.effect_id != 'ororon.oculus':
        return
    interval = C4_OCULUS_INTERVAL if _cons(ctx) >= 4 else OCULUS_INTERVAL
    period.first = period.interval = interval
    period.count = OCULUS_FRAMES // interval


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return HYPERSENSE_DELAY if key in ('hypersense', 'c6_hypersense') else None


def battle_adapter():
    c6 = {'expiry': []}

    def sync_c6(ctx):
        c6['expiry'] = [f for f in c6['expiry'] if f > ctx.frame]
        ctx.state.c6_stacks = len(c6['expiry'])

    def state_event(ctx, event):
        """六命各层独立 9 秒；层数已满时替换最早的一层（gcsim 同）。"""
        if event.key != 'ororon.c6' or event.operation != 'refresh':
            return False
        c6['expiry'] = [f for f in c6['expiry'] if f > ctx.frame][-(C6_MAX_STACKS - 1):] + [ctx.frame + C6_FRAMES]
        ctx.state.c6_stacks = len(c6['expiry'])
        ctx.schedule(ctx.frame + C6_FRAMES, lambda: sync_c6(ctx))
        return True

    def expire_state(ctx, key, target):
        name = key.removeprefix('ororon.')
        if not key.startswith('ororon.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        if name == 'blessing':
            record_rule('blessing_end', True, '夜魂加持结束')
        return True

    return BattleAdapter(normal_count=3, configure_period=configure_period, followup_delay=followup_delay,
                         state_event=state_event, expire_state=expire_state,
                         talent_categories={'soundwave': 'burst', 'aimed_shot': 'normal'})
