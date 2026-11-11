"""Pure normal or burst bonus; qualification belongs to mechanics."""
from gi_simulator.models import Buff


def zero_energy_damage_bonus(kind, amount):
    label = {'normal': '普攻', 'burst': '爆发'}[kind]
    return Buff(name=f'深廊终曲4件·{label}', damage_bonus=amount, damage_types=[kind])
