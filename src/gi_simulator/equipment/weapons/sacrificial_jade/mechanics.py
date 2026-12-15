"""遗祀玉珑：后台 5 秒获得生命与精通增益，前台 10 秒失去。"""
from gi_simulator.models import Buff
from ...explanation import collected
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (hp_percent, elemental_mastery) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            hp_percent=hp_percent,
            elemental_mastery=elemental_mastery,
        ),
        SOURCE, 'jade', owner_id=context.character.id,
    )]


def set_active_in_place(state, active):
    state.active = active


def grant_sacrificial_jade(request, source_id, *, explanation=None):
    """显式接口：装备者在后台满 5 秒获得增益；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: set_active_in_place(s, True),
        label='Sacrificial Jade', explanation=explanation,
    )


def expire_sacrificial_jade(request, source_id, *, explanation=None):
    """显式接口：装备者在场满 10 秒失去增益；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: set_active_in_place(s, False),
        label='Sacrificial Jade', explanation=explanation,
    )


class SacrificialJade(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
