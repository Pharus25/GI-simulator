"""爱诺的时间相关特例：水弹节奏与次数、二命延迟与状态到期；伤害规则留在 mechanics。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import GLEAM_BULLET_INTERVAL, BULLET_INTERVAL, C2_DELAY_FRAMES, bullet_count
from .mechanics import EXPIRY_KEYS, expire_in_place


def configure_period(ctx, execution, effect, period):
    if effect.effect_id != 'aino.duck':
        return
    interval = GLEAM_BULLET_INTERVAL if effect.action.key == 'gleam_bullet_tick' else BULLET_INTERVAL
    period.interval, period.count = interval, bullet_count(interval)


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return C2_DELAY_FRAMES if key == 'c2_bullet' else None


def expire_period(ctx, key):
    if key == 'aino.duck':
        expire_in_place(ctx.world, 'duck')


def expire_state(ctx, key, target):
    name = key.removeprefix('aino.')
    if not key.startswith('aino.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=3, configure_period=configure_period, followup_delay=followup_delay,
                         expire_period=expire_period, expire_state=expire_state)
