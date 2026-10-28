"""Legacy weapon calculation interfaces backed by the equipment runtime."""
from .builds import weapon_stats


def weapon_buffs(character, build, *, off_field=False, equipment_state=None):
    """Compatibility entry point; combat rules live in equipment/weapons/."""
    from gi_simulator.equipment import collect_weapon_buffs
    return collect_weapon_buffs(character, build, off_field=off_field, equipment_state=equipment_state)


def weapon_modifiers(character, build, *, off_field=False):
    """Legacy Symphonist tuple. Calculators use weapon_stats/weapon_buffs."""
    stats = weapon_stats(character, build)
    buffs = weapon_buffs(character, build, off_field=off_field)
    return stats.get('base_attack', 0), stats.get('crit_damage', 0), sum(b.attack_percent for b in buffs)


def healing_weapon_effects(request, healings):
    """Compatibility entry point for the original healing trigger API."""
    from gi_simulator.equipment import after_healing
    return after_healing(request, healings).applied_effects
