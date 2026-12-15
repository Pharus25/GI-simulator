"""黎明神剑：生命值高于 90% 时提升暴击率。"""
from gi_simulator.models import Buff
from ...explanation import collected, observe
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import HP_RATIO_THRESHOLD, PASSIVE_NAME, SOURCE


def health_ratio(request, identity):
    health = request.health_states.get(identity)
    return 1.0 if health is None else health.current / health.maximum


def collect_passive_buffs(context, request):
    identity = context.character.id
    ratio = health_ratio(request, identity)
    if ratio <= HP_RATIO_THRESHOLD:
        observe(SOURCE, 'crit_rate', owner_id=identity, reason='hp_ratio_not_above_90')
        return []
    meta, _, _, (crit_rate,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', crit_rate=crit_rate),
        SOURCE, 'crit_rate', owner_id=identity,
    )]


class HarbingerOfDawn(EquipmentEffect):
    def party_buffs(self, context, request, index):
        if request.party[index].character.id != context.character.id:
            return []
        return collect_passive_buffs(context, request)
