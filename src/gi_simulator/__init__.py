"""Public API for the GI Simulator single-hit damage calculator."""

from enka.models.gi import Character
from gi_simulator.artifacts import (
    artifacts_from_stats, artifacts_from_rolls, artifacts_from_enka, fetch_enka_characters,
)

from gi_simulator.data import load_character, load_skill_parameters
from gi_simulator.weapons import load_weapon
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
