"""Public APIs for explicit action simulation and mechanism explanations."""

from enka.models.gi import Character
from gi_simulator.equipment.artifacts.builds import (
    build_artifacts,
    artifacts_from_totals,
    artifacts_from_stats,
    artifacts_from_rolls,
)
from gi_simulator.equipment.artifacts.contributions import artifacts_from_contributions
from gi_simulator.integrations.enka import (
    artifacts_from_enka,
    fetch_enka_characters,
    select_enka_character,
)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.catalog.characters import CharacterIdentity, get_character_identity
from gi_simulator.engine.state_access import (
    get_character_state,
    get_equipment_state,
    get_health_state,
    get_character_report,
)
from gi_simulator.data import load_character, load_skill_parameters, clear_data_cache
from gi_simulator.equipment.weapons.builds import load_weapon
from gi_simulator.data.constellations import load_constellations
from gi_simulator.models.constellations import ConstellationResult
from gi_simulator.engine import (
    calculate_damage,
    calculate_healing,
    calculate_action,
    active_buffs,
    apply_effects,
)
from gi_simulator.models import (
    Buff, DamageBreakdown, DamageResult, Element, Enemy, Reaction,
    ScalingStat, SimulationRequest, Skill,
    Healing, HealingRequest, HealingResult, ActionRequest, ActionResult, AppliedEffect,
    PartyMember, PeriodicEffect, SkillAction, StatSnapshot,
    ArtifactBuild, ArtifactPiece,
    WeaponBuild,
)
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.events import StateEvent
from gi_simulator.models.actions import FollowupAction, HitContext
from gi_simulator.engine.effects import apply_action_result, make_followup_request
from gi_simulator.engine.effects import switch_active_member
from gi_simulator.models.health import HealthState, HealthChange, HealthEvent
from gi_simulator.engine.health import initialize_health, apply_health_changes
from gi_simulator.models.events import (
    ReactionEvent,
    NightsoulBurstEvent,
    ShieldEvent,
    ShieldEndEvent,
    EnergyEvent,
    CombatStatus,
)
from gi_simulator.engine.events import record_combat_events
from gi_simulator.models.registered import CharacterState
from gi_simulator.extensions.registry import (
    CharacterRegistration,
    EquipmentRegistration,
    WeaponMetadata,
    register_character,
    register_equipment,
)
from gi_simulator.skills.hooks import CharacterHooks
from gi_simulator.models.registered import (
    CharacterStates,
    CharacterInputs,
    CharacterHitInputs,
    CharacterReports,
    EquipmentInputs,
    EquipmentHitInputs,
)
from gi_simulator.models.events import DamageResolvedEvent, HealingResolvedEvent
from gi_simulator.models.trace import BuffOrigin, TraceEntry, BuffUsage
from gi_simulator.engine.action_log import TraceCollector, format_trace
from gi_simulator.catalog.mechanisms import MechanismInfo, list_mechanisms

__all__ = [
    'CharacterIdentity',
    'get_character_identity',
    'load_constellations',
    'ConstellationResult',
    'WeaponBuild',
    'load_weapon',
    'ArtifactBuild',
    'ArtifactPiece',
    'build_artifacts',
    'artifacts_from_contributions',
    'artifacts_from_totals',
    'artifacts_from_stats',
    'artifacts_from_rolls',
    'artifacts_from_enka',
    'fetch_enka_characters',
    'select_enka_character',
    'resolve_character_id',
    'get_character_state',
    'get_equipment_state',
    'get_health_state',
    'get_character_report',
    'Buff',
    'Character',
    'DamageBreakdown',
    'DamageResult',
    'Element',
    'Enemy',
    'Reaction',
    'ScalingStat',
    'SimulationRequest',
    'Skill',
    'calculate_damage',
    'load_character',
    'load_skill_parameters',
    'clear_data_cache',
    'calculate_healing',
    'calculate_action',
    'active_buffs',
    'apply_effects',
    'Healing',
    'HealingRequest',
    'HealingResult',
    'ActionRequest',
    'ActionResult',
    'AppliedEffect',
    'PartyMember',
    'PeriodicEffect',
    'StatSnapshot',
    'SkillAction',
    'SkirkState',
    'EquipmentState',
    'HitContext',
    'StateEvent',
    'FollowupAction',
    'apply_action_result',
    'make_followup_request',
    'AzurelightState',
    'FinaleState',
    'GoldenTroupeState',
    'switch_active_member',
    'HealthState',
    'HealthChange',
    'HealthEvent',
    'FurinaState',
    'FurinaTriggers',
    'SplendorState',
    'SplendorTriggers',
    'initialize_health',
    'apply_health_changes',
    'expire_furina',
    'expire_splendor',
    'VodyanitsaState',
    'expire_vodyanitsa',
    'ThrillingTalesState',
    'ReactionEvent',
    'NightsoulBurstEvent',
    'ShieldEvent',
    'ShieldEndEvent',
    'VortexEvent',
    'StellarDamageEvent',
    'EnergyEvent',
    'StellarModifier',
    'CombatStatus',
    'record_combat_events',
    'EscoffierState',
    'CharacterState',
    'CharacterRegistration',
    'EquipmentRegistration',
    'WeaponMetadata',
    'register_character',
    'register_equipment',
    'CharacterHooks',
    'CharacterStates',
    'CharacterInputs',
    'CharacterHitInputs',
    'CharacterReports',
    'EquipmentInputs',
    'EquipmentHitInputs',
    'SkirkInputs',
    'SkirkHitInputs',
    'FavoniusInputs',
    'TenacityInputs',
    'DamageResolvedEvent',
    'HealingResolvedEvent',
    'BuffOrigin',
    'BuffUsage',
    'TraceEntry',
    'TraceCollector',
    'format_trace',
    'MechanismInfo',
    'list_mechanisms',
]

from .battle import (BattleRequest, BattleResult, BattleLog, Rotation, Combo, Repeat, Wait, Swap, PickUpCrystallize,
                     ActionCommand, ActionTiming, AttachmentConfig, ScheduledEvent, simulate_battle, validate_battle)
__all__ += ["BattleRequest", "BattleResult", "BattleLog", "Rotation", "Combo", "Repeat", "Wait", "Swap", "PickUpCrystallize",
            "ActionCommand", "ActionTiming", "AttachmentConfig", "ScheduledEvent", "simulate_battle", "validate_battle"]

from .battle import load_battle_config, run_battle_config
__all__ += ['load_battle_config', 'run_battle_config']

from .models.reactions import (ReactionContext, ReactionModifier, ReactionContributor,
    ReactionDamageRequest, ReactionDamageResult, ReactionDamageResolvedEvent, ReactionStateEvent)
from .engine.reactions import calculate_reaction_damage
__all__ += ['ReactionContext', 'ReactionModifier', 'ReactionContributor', 'ReactionDamageRequest',
            'ReactionDamageResult', 'ReactionDamageResolvedEvent', 'ReactionStateEvent', 'calculate_reaction_damage']

# Built-in character/equipment models and helpers stay importable from ``gi_simulator``
# but load on first access, so core modules never import concrete implementations.
# New content does not need an entry here; import it from its own package.
_BUILTIN_EXPORTS = {
    'SkirkState': 'gi_simulator.skills.skirk.models',
    'SkirkInputs': 'gi_simulator.skills.skirk.models',
    'SkirkHitInputs': 'gi_simulator.skills.skirk.models',
    'FurinaState': 'gi_simulator.skills.furina.models',
    'FurinaTriggers': 'gi_simulator.skills.furina.models',
    'expire_furina': 'gi_simulator.skills.furina.mechanics',
    'VodyanitsaState': 'gi_simulator.skills.vodyanitsa.models',
    'VortexEvent': 'gi_simulator.skills.vodyanitsa.models',
    'StellarDamageEvent': 'gi_simulator.skills.vodyanitsa.models',
    'StellarModifier': 'gi_simulator.skills.vodyanitsa.models',
    'expire_vodyanitsa': 'gi_simulator.skills.vodyanitsa.mechanics',
    'EscoffierState': 'gi_simulator.skills.escoffier.models',
    'AzurelightState': 'gi_simulator.equipment.weapons.azurelight.models',
    'SplendorState': 'gi_simulator.equipment.weapons.splendor.models',
    'SplendorTriggers': 'gi_simulator.equipment.weapons.splendor.models',
    'expire_splendor': 'gi_simulator.equipment.weapons.splendor.mechanics',
    'ThrillingTalesState': 'gi_simulator.equipment.weapons.thrilling_tales.models',
    'FavoniusInputs': 'gi_simulator.equipment.weapons.favonius.models',
    'FinaleState': 'gi_simulator.equipment.artifacts.finale_of_deep_galleries.models',
    'GoldenTroupeState': 'gi_simulator.equipment.artifacts.golden_troupe.models',
    'TenacityInputs': 'gi_simulator.equipment.artifacts.tenacity.models',
}


def __getattr__(name):
    module = _BUILTIN_EXPORTS.get(name)
    if module is None:
        raise AttributeError(f'module {__name__!r} has no attribute {name!r}')
    from importlib import import_module
    value = getattr(import_module(module), name)
    globals()[name] = value
    return value


def __dir__():
    return sorted({*globals(), *_BUILTIN_EXPORTS})
