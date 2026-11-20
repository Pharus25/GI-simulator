"""流浪乐章：登场时的主题曲；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, THEMES, THEME_NAMES, THEME_KEY, COOLDOWN_KEY


def collect_passive_buffs(context):
    theme = context.state.effect(SOURCE).theme
    if theme is None:
        return []
    meta, _, _, (attack, elemental, mastery) = resolve_weapon_properties(context.weapon)
    values = {'recitative': dict(attack_percent=attack), 'aria': dict(all_elemental_damage_bonus=elemental),
              'interlude': dict(elemental_mastery=mastery)}[theme]
    return [collected(Buff(name=f'{meta["name"]}·{THEME_NAMES[theme]}', **values), SOURCE, 'theme',
                      owner_id=context.character.id)]


def debut_in_place(state, theme):
    """冷却就绪时获得主题曲并进入冷却；返回是否触发。"""
    if theme not in THEMES:
        raise ValueError(f'The Widsith theme must be one of {THEMES}')
    if not state.ready:
        return False
    state.theme, state.ready = theme, False
    return True


def debut(request, source_id, theme, *, explanation=None):
    """显式接口：装备者登场并获得 ``theme``（调用方决定随机结果）；冷却中不触发。返回新请求，调用方负责 10 / 30 秒到期。"""
    def apply(state):
        triggered = debut_in_place(state, theme)
        explain(SOURCE, 'debut', owner_id=source_id, theme=theme, triggered=triggered)
    return update_holder_state(request, source_id, SOURCE, KEY, apply, label='The Widsith', explanation=explanation)


def expire_in_place(state, key):
    if key == THEME_KEY:
        state.theme = None
    elif key == COOLDOWN_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown The Widsith window: {key}')


def expire_widsith(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'theme'（十秒结束）或 'cooldown'（三十秒结束）；返回新请求。"""
    key = {'theme': THEME_KEY, 'cooldown': COOLDOWN_KEY}.get(window, window)
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key), label='The Widsith',
                         explanation=explanation, window=window)


class TheWidsith(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
