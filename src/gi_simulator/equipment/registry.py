"""Explicit registrations; data identifiers match the existing equipment loaders."""
from .weapons.symphonist_of_scents import SymphonistOfScents
from .weapons.azurelight import Azurelight
from .artifacts.golden_troupe import GoldenTroupe
from .artifacts.finale_of_deep_galleries import FinaleOfDeepGalleries

WEAPON_EFFECTS = {
    'symphonistofscents': SymphonistOfScents(),
    'azurelight': Azurelight(),
}
# Minimum piece count belongs to registration, not to every hook.
ARTIFACT_EFFECTS = {
    'goldentroupe': (4, GoldenTroupe()),
    'finaleofthedeepgalleries': (4, FinaleOfDeepGalleries()),
}
