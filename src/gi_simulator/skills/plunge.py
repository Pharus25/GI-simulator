"""下落攻击的「下坠期间伤害」（碰撞）：所有角色共用 gcsim 的写法 ``low_plunge[collision=1]`` / ``high_plunge[collision=1]``。

碰撞不是独立动作，而是同一次下落途中撞到敌人时，在坠地冲击之前多出的一段伤害。引擎统一处理这个参数：
伤害由 :func:`gi_simulator.skills.resolve_action` 按角色的 ``plunge_collision`` 键（形态动作为 ``<前缀>plunge_collision``，
如 ``pactsworn_plunge_collision``）生成，插在坠地冲击之前；按帧战斗中命中帧取同名键在 ``timings.json`` 里的
``hit_frames[0]``（相对下落动作开始），可由适配器的 ``adjust_timing`` 按该键调整。角色机制不会看到 ``collision`` 参数。
"""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from gi_simulator.models.actions import SkillAction

COLLISION = 'plunge_collision'
PARAM = 'collision'
PLUNGE_SUFFIXES = ('low_plunge', 'high_plunge')


def collision_key(key: str) -> str | None:
    """下落动作键对应的碰撞键（``fiery_low_plunge`` → ``fiery_plunge_collision``）；不是下落动作时返回 None。"""
    for suffix in PLUNGE_SUFFIXES:
        if key.endswith(suffix) and (len(key) == len(suffix) or key[-len(suffix) - 1] == '_'):
            return key[:-len(suffix)] + COLLISION
    return None


def collision_enabled(key: str, params: dict | None) -> bool:
    """下落动作的 ``collision`` 参数是否开启（只接受 0 或 1）。其他动作的同名参数属于角色自己（如玛薇卡驰轮车冲刺），不在这里处理。"""
    if not params or PARAM not in params or collision_key(key) is None:
        return False
    value = params[PARAM]
    if value not in (0, 1) or isinstance(value, bool):
        raise ValueError(f'{key}: {PARAM} must be 0 or 1, got {value!r}')
    return value == 1


def split_collision(action: SkillAction) -> tuple[SkillAction, str | None]:
    """去掉 ``collision`` 参数后的动作，以及要追加的碰撞键（未开启时为 None）。"""
    if PARAM not in action.params or collision_key(action.key) is None:
        return action, None
    enabled = collision_enabled(action.key, action.params)
    params = {name: value for name, value in action.params.items() if name != PARAM}
    return action.model_copy(update={'params': params}), (collision_key(action.key) if enabled else None)
