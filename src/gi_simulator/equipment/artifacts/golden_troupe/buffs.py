"""Pure extra skill bonus while reserve or recently switched in."""
from gi_simulator.models import Buff


def reserve_skill_bonus(amount):
    return Buff(name='黄金剧团后台/登场2秒内', damage_bonus=amount, damage_types=['skill'])
