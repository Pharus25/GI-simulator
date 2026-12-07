"""罗莎莉亚的时间相关特例：一命普攻攻速、二命冰枪跳数与状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import normal_attack_ongoing
from gi_simulator.models.constellations import constellation_level
from .definition import BURST_TICKS, C1_ATK_SPEED, C2_EXTRA_TICKS, SKILL_PARAMS
from .mechanics import EXPIRY_KEYS, expire_in_place, parse_skill_params

ACTION_PARAMS = {
    'skill': SKILL_PARAMS,
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'skill':
        parse_skill_params(ctx.action_params)


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'rosaria.lance' and period.count is None:
        period.count = BURST_TICKS + (C2_EXTRA_TICKS if _cons(ctx) >= 2 else 0)


def attack_speed(ctx) -> float:
    """一命攻速：gcsim 只在普通攻击状态中生效，即在上一段普攻动画内开始的下一段普攻（首段不加速）。"""
    state = ctx.state
    if state is not None and state.c1_speed_active and normal_attack_ongoing(ctx) and ctx.foreground.actor == ctx.owner:
        return C1_ATK_SPEED
    return 0.0


def expire_state(ctx, key, target) -> bool:
    name = key.removeprefix('rosaria.')
    if not key.startswith('rosaria.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter() -> BattleAdapter:
    return BattleAdapter(
        normal_count=5,
        action_params=ACTION_PARAMS,
        adjust_timing=adjust_timing,
        configure_period=configure_period,
        attack_speed=attack_speed,
        expire_state=expire_state,
    )
