"""登场时用战斗随机数选择主题曲，并安排十秒与三十秒到期（gcsim 同：只在切人登场时触发）。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.events import StateEvent
from .definition import THEMES, THEME_DURATION, COOLDOWN, THEME_KEY, COOLDOWN_KEY
from .mechanics import debut_in_place, expire_in_place


def after_switch(ctx):
    state = ctx.equipment_state()
    if not state.ready:
        return
    theme = THEMES[min(len(THEMES) - 1, int(ctx.random() * len(THEMES)))]
    debut_in_place(state, theme)
    ctx.log('weapon_effect', effect='widsith.theme', theme=theme)
    ctx.state_event(StateEvent(source_id=ctx.owner, key=THEME_KEY, operation='refresh', duration=THEME_DURATION))
    ctx.state_event(StateEvent(source_id=ctx.owner, key=COOLDOWN_KEY, operation='refresh', duration=COOLDOWN))


def expire_state(ctx, key, target):
    if key not in (THEME_KEY, COOLDOWN_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(after_switch=after_switch, expire_state=expire_state)
