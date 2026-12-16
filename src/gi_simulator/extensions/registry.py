"""Explicit, lazy extension registrations. Importing this module reads no assets."""
from dataclasses import dataclass
from collections.abc import Mapping
from importlib import import_module
import sys
from typing import Callable, Literal, TYPE_CHECKING
from gi_simulator.catalog.characters import CharacterIdentity

if TYPE_CHECKING:
    from pydantic import BaseModel
    from gi_simulator.skills.definitions import CharacterDefinition
    from gi_simulator.skills.hooks import CharacterHooks
    from gi_simulator.equipment.types import EquipmentEffect
    from gi_simulator.battle.hooks import BattleAdapter


def resolve(reference):
    if isinstance(reference, str):
        module, name = reference.split(':')
        # Called for every hook and payload lookup: read loaded modules directly.
        loaded = sys.modules.get(module)
        return getattr(loaded if loaded is not None else import_module(module), name)
    return reference


@dataclass(frozen=True)
class CharacterRegistration:
    """Implemented combat behavior; data-only characters need no registration."""
    key: str
    character_id: int
    action_loader: str | Callable | None = None
    definition_loader: str | Callable[[], 'CharacterDefinition'] | None = None
    hooks_loader: str | Callable[[], 'CharacterHooks'] | None = None
    state_model: str | type['BaseModel'] | None = None
    input_model: str | type['BaseModel'] | None = None
    hit_input_model: str | type['BaseModel'] | None = None
    report_model: str | type['BaseModel'] | None = None
    validate_data: str | Callable | None = None
    energy_max: float | None = None
    # 'none': the burst uses another resource (for example Skirk's subtlety); energy is always 0.
    energy_resource: Literal['energy', 'none'] = 'energy'
    constellation_id: int | None = None
    mechanisms_loader: str | Callable | None = None
    battle_adapter_loader: str | Callable[[], 'BattleAdapter'] | None = None
    # Extra CombatEvent models (StrictModel with a Literal ``kind``) owned by this character.
    event_models: tuple[str | type['BaseModel'], ...] = ()
    # Action keys, besides 'skill' / 'skill_hold', that cast the Elemental Skill (for example a recast form
    # such as Vesna's Windborne Sword). Equipment reads them through equipment.common.cast_kind.
    skill_casts: tuple[str, ...] = ()
    # Action keys, besides 'dash', that are the character's Sprint or Alternate Sprint (for example Ayaka's Senho).
    # Equipment reads them through equipment.common.is_sprint.
    dash_casts: tuple[str, ...] = ()
    # The character implements its "Revelation" variant (gcsim ``revelation``); members opt in with
    # ``PartyMember.revelation``. Mechanics read the flag from the party member, never from a global.
    revelation: bool = False
    # Versions of the character that share every talent but not the animations (the Traveler's twins), the default first;
    # ``PartyMember.variant`` picks one. Each name is also the upstream character record read for the body type, and
    # ``timings.json`` overrides actions per version under ``variants``.
    variants: tuple[str, ...] = ()
    # The character has an Arkhe (Pneuma / Ousia; gcsim ``HasArkhe``). Equipment reads it through
    # equipment.common.has_arkhe (Sword of Narzissenkreuz).
    arkhe: bool = False

    @classmethod
    def for_character(cls, character: CharacterIdentity, **implementation):
        """Bind lazy combat loaders to a shared character identity."""
        return cls(key=character.key, character_id=character.character_id, **implementation)

    def build_action(self, request):
        builder = resolve(self.action_loader)
        if builder is None:
            raise ValueError(f'Character {self.key} has no action builder')
        return builder(request)

    def definition(self):
        value = resolve(self.definition_loader)
        definition = value() if callable(value) else value
        if definition is not None and (definition.key != self.key or definition.character_id != self.character_id):
            raise ValueError('Character definition does not match its registration')
        return definition

    def hooks(self):
        from gi_simulator.skills.hooks import CharacterHooks
        hooks = resolve(self.hooks_loader)() if self.hooks_loader else CharacterHooks()
        if not isinstance(hooks, CharacterHooks):
            raise ValueError('Character hook loader must return CharacterHooks')
        return hooks


@dataclass(frozen=True)
class WeaponMetadata:
    name: str
    weapon_type: str
    # None for one- and two-star weapons, which have no secondary stat.
    main_stat: str | None
    rarity: int = 5
    # Tells apart weapons that share one Chinese name (the forms of the "Prized Isshin Blade"); the web picker appends it.
    label: str = ''


@dataclass(frozen=True)
class EquipmentRegistration:
    kind: Literal['weapon', 'artifact']
    key: str
    identity: int
    effect_loader: str | Callable[[], 'EquipmentEffect'] | None = None
    state_model: str | type['BaseModel'] | None = None
    input_model: str | type['BaseModel'] | None = None
    hit_input_model: str | type['BaseModel'] | None = None
    min_pieces: int = 0
    metadata: WeaponMetadata | None = None
    passive_validator: str | Callable | None = None
    summary_builder: str | Callable | None = None
    mechanisms_loader: str | Callable | None = None
    artifact_rules_loader: str | Callable | None = None
    # The weapon's passive is a chance roll that ``WeaponBuild.always_proc`` can skip (Favonius, Sacrificial).
    always_proc: bool = False
    battle_adapter_loader: str | Callable[[], 'BattleAdapter'] | None = None

    def rules(self) -> dict:
        """Load the set rules from their canonical definition."""
        value = resolve(self.artifact_rules_loader) if self.artifact_rules_loader else {}
        return value() if callable(value) else value

    @property
    def qualified_key(self):
        return f'{self.kind}:{self.key}'

    def effect(self):
        from gi_simulator.equipment.types import EquipmentEffect
        return resolve(self.effect_loader)() if self.effect_loader else EquipmentEffect()


CHARACTERS: dict[str, CharacterRegistration] = {}
EQUIPMENT: dict[str, EquipmentRegistration] = {}
_initialized = False


def ensure_builtins():
    global _initialized
    if not _initialized:
        _initialized = True
        from .builtins import install
        install()


def register_character(registration: CharacterRegistration):
    ensure_builtins()
    if type(registration.character_id) is not int or registration.character_id <= 0 or not registration.key or ':' in registration.key:
        raise ValueError('Character registration requires a valid key and positive integer ID')
    if registration.key in CHARACTERS or any(r.character_id == registration.character_id for r in CHARACTERS.values()):
        raise ValueError(f'Duplicate character registration: {registration.key}')
    if registration.energy_resource not in ('energy', 'none'):
        raise ValueError("energy_resource must be 'energy' or 'none'")
    if registration.energy_resource == 'none' and registration.energy_max not in (None, 0):
        raise ValueError("energy_resource='none' requires energy_max to be 0 or None")
    CHARACTERS[registration.key] = registration


def register_equipment(registration: EquipmentRegistration):
    ensure_builtins()
    if type(registration.identity) is not int or registration.identity <= 0 or not registration.key or ':' in registration.key:
        raise ValueError('Equipment registration requires a valid key and positive integer ID')
    if registration.kind == 'weapon' and registration.metadata is None:
        raise ValueError('Weapon registration requires metadata')
    if type(registration.min_pieces) is not int or not 0 <= registration.min_pieces <= 5:
        raise ValueError('Artifact trigger count must be in 0..5')
    if registration.kind not in ('weapon', 'artifact'):
        raise ValueError('Equipment kind must be weapon or artifact')
    if registration.qualified_key in EQUIPMENT or any(
            r.kind == registration.kind and r.identity == registration.identity for r in EQUIPMENT.values()):
        raise ValueError(f'Duplicate equipment registration: {registration.qualified_key}')
    EQUIPMENT[registration.qualified_key] = registration


def characters():
    ensure_builtins()
    return CHARACTERS


def equipment():
    ensure_builtins()
    return EQUIPMENT


def character_registration(identity):
    key = str(identity).strip().casefold()
    for registration in characters().values():
        if key in (registration.key.casefold(), str(registration.character_id)):
            return registration
    raise ValueError(f'Unknown character registration: {identity}')


def equipment_registration(key):
    try:
        return equipment()[key]
    except KeyError as exc:
        raise ValueError(f'Unknown equipment registration: {key}') from exc


def character_input(request, identity, *, hit=False):
    entries = request.character_inputs
    if identity in entries:
        from gi_simulator.models.registered import validate_payload
        return validate_payload(character_registration(identity), 'hit_input_model' if hit else 'input_model', entries[identity])
    registration = character_registration(identity)
    model = resolve(registration.hit_input_model if hit else registration.input_model)
    return model() if model else None


def equipment_input(request, identity, key, *, hit=False):
    entries = request.equipment_inputs.get(identity, {})
    if key in entries:
        from gi_simulator.models.registered import validate_payload
        return validate_payload(equipment_registration(key), 'hit_input_model' if hit else 'input_model', entries[key])
    registration = equipment_registration(key)
    model = resolve(registration.hit_input_model if hit else registration.input_model)
    return model() if model else None


class EquipmentCatalog(Mapping):
    """Live data view: late registrations require no cache/schema rebuild."""
    def __init__(self, kind, project):
        self.kind, self.project = kind, project

    def __iter__(self):
        return (r.key for r in equipment().values() if r.kind == self.kind)

    def __len__(self):
        return sum(r.kind == self.kind for r in equipment().values())

    def __getitem__(self, key):
        registration = equipment().get(f'{self.kind}:{key}')
        if registration is None:
            raise KeyError(key)
        return self.project(registration)
