"""Public API for the GI Simulator single-hit damage calculator."""

from enka.models.gi import Character
from gi_simulator.equipment.artifacts.builds import artifacts_from_stats, artifacts_from_rolls
from gi_simulator.integrations.enka import artifacts_from_enka, fetch_enka_characters

from gi_simulator.data import load_character, load_skill_parameters
from gi_simulator.equipment.weapons.builds import load_weapon
from gi_simulator.data.constellations import load_constellations
from gi_simulator.models.constellations import ConstellationContext, ConstellationResult
from gi_simulator.engine import calculate_damage, calculate_healing, calculate_action, active_buffs, apply_effects
from gi_simulator.models import (
    Buff, DamageBreakdown, DamageResult, Element, Enemy, Reaction,
    ScalingStat, SimulationRequest, Skill,
    Healing, HealingRequest, HealingResult, ActionRequest, ActionResult, AppliedEffect,
    PartyMember, PeriodicEffect, SkillAction,
    ArtifactBuild, ArtifactPiece,
    WeaponBuild,
)

__all__ = [
    "load_constellations", "ConstellationContext", "ConstellationResult",
    "WeaponBuild", "load_weapon",
    "ArtifactBuild", "ArtifactPiece", "artifacts_from_stats", "artifacts_from_rolls",
    "artifacts_from_enka", "fetch_enka_characters",
    "Buff", "Character", "DamageBreakdown", "DamageResult",
    "Element", "Enemy", "Reaction", "ScalingStat", "SimulationRequest", "Skill",
    "calculate_damage", "load_character", "load_skill_parameters",
    "calculate_healing", "calculate_action", "active_buffs", "apply_effects",
    "Healing", "HealingRequest", "HealingResult", "ActionRequest", "ActionResult",
    "AppliedEffect", "PartyMember", "PeriodicEffect", "SkillAction",
]

from gi_simulator.skills.skirk.models import SkirkState
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.combat_state import HitContext, StateEvent
from gi_simulator.models.actions import FollowupAction
__all__ += ["SkirkState", "EquipmentState", "HitContext", "StateEvent", "FollowupAction"]
from gi_simulator.engine.effects import apply_action_result, make_followup_request
__all__ += ["apply_action_result", "make_followup_request"]

from gi_simulator.equipment.models import AzurelightState, FinaleState, GoldenTroupeState
__all__ += ["AzurelightState", "FinaleState", "GoldenTroupeState"]

from gi_simulator.engine.effects import switch_active_member
__all__ += ["switch_active_member"]

from gi_simulator.models.health import HealthState, HealthChange, HealthEvent
from gi_simulator.skills.furina.models import FurinaState, FurinaTriggers
from gi_simulator.equipment.models import SplendorState, SplendorTriggers
from gi_simulator.engine.health import initialize_health, apply_health_changes
from gi_simulator.skills.furina.state import expire_furina
__all__ += ['HealthState', 'HealthChange', 'HealthEvent', 'FurinaState', 'FurinaTriggers', 'SplendorState', 'SplendorTriggers', 'initialize_health', 'apply_health_changes', 'expire_furina']

from gi_simulator.equipment.weapons.splendor import expire_splendor
__all__ += ['expire_splendor']

from gi_simulator.skills.vodyanitsa.models import VodyanitsaState
from gi_simulator.skills.vodyanitsa.state import expire_vodyanitsa
from gi_simulator.equipment.models import ThrillingTalesState
from gi_simulator.models.events import ReactionEvent, NightsoulBurstEvent, VortexEvent, StellarDamageEvent, EnergyEvent, StellarModifier, CombatStatus
from gi_simulator.engine.events import record_combat_events
__all__ += ['VodyanitsaState', 'expire_vodyanitsa', 'ThrillingTalesState', 'ReactionEvent',
            'NightsoulBurstEvent', 'VortexEvent', 'StellarDamageEvent', 'EnergyEvent',
            'StellarModifier', 'CombatStatus', 'record_combat_events']
