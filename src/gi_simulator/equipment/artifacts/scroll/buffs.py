"""Pure reaction-element bonus; each element keeps its own exclusive group."""
from gi_simulator.models import Buff


def reaction_element_bonus(element, amount):
    return Buff(name=f'烬城勇者绘卷·{amount}%', elemental_damage_bonus={element: amount})
