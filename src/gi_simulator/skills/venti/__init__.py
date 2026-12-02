"""温迪公开接口。"""
from .actions import aimed_shot, burst, burst_absorb, burst_dot, charged_attack, normal_attack, plunge_attack, skill
from .definition import CHARACTER_ID, DEFINITION, ENERGY_MAX, MECHANISMS
from .mechanics import a4_energy_events, absorb_element, expire, trigger_c4
from .models import VentiState

__all__ = ['CHARACTER_ID', 'DEFINITION', 'ENERGY_MAX', 'MECHANISMS', 'VentiState',
           'normal_attack', 'aimed_shot', 'charged_attack', 'plunge_attack', 'skill', 'burst',
           'burst_dot', 'burst_absorb', 'absorb_element', 'a4_energy_events', 'trigger_c4', 'expire']
