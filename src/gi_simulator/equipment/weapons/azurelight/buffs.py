"""Pure construction of Azurelight's two independent stat bonuses."""
from gi_simulator.models import Buff


def skill_attack_bonus(amount, name):
    return Buff(name=f'{name}·战技后攻击加成', attack_percent=amount)


def zero_energy_bonus(attack, crit_damage, name):
    return Buff(name=f'{name}·零能量加成', attack_percent=attack, crit_damage=crit_damage)
