"""Pure party attack and shield bonus."""
from gi_simulator.models import Buff


def party_skill_hit_bonus(attack, shield):
    return Buff(name='千岩牢固四件套', attack_percent=attack, shield_strength=shield)
