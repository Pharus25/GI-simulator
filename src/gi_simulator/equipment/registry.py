"""Lazy views over the explicit equipment catalog."""
from gi_simulator.extensions.registry import EquipmentCatalog


WEAPON_EFFECTS = EquipmentCatalog('weapon', lambda registration: registration.effect())
ARTIFACT_EFFECTS = EquipmentCatalog(
    'artifact', lambda registration: (registration.min_pieces, registration.effect()))
