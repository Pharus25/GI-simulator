"""Pure switched-in attack bonus."""
from gi_simulator.models import Buff


def inherited_attack_bonus(amount):
    return Buff(name='讨龙英杰谭·传承', attack_percent=amount)
