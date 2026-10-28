"""Equipment effects with lazy exports so state models can load independently."""
from importlib import import_module

__all__ = ['current_energy', 'collect_buffs', 'collect_weapon_buffs', 'on_cast',
           'after_damage', 'after_healing', 'on_switch', 'EquipmentEffects']


def __getattr__(name):
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = 'common' if name == 'current_energy' else 'types' if name == 'EquipmentEffects' else 'runtime'
    value = getattr(import_module(f"{__name__}.{module}"), name)
    globals()[name] = value
    return value
