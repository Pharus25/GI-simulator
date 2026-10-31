"""Runtime-selected, validated extension payloads with complete serialization."""
from typing import Annotated
from collections.abc import Mapping
from pydantic import BeforeValidator, SerializeAsAny
from .base import StrictModel
from gi_simulator.extensions.registry import character_registration, equipment_registration, resolve
from gi_simulator.catalog.references import resolve_character_id, CharacterMap


def validate_payload(registration, field, payload):
    model = resolve(getattr(registration, field))
    if model is None:
        raise ValueError(f'{registration.key} does not declare {field}')
    if not isinstance(model, type) or not issubclass(model, StrictModel):
        raise ValueError('Registered payload models must inherit StrictModel')
    if isinstance(payload, StrictModel):
        if type(payload) is not model:
            raise ValueError(f'Payload model does not match {registration.key}.{field}')
        payload = payload.model_dump()
    return model.model_validate(payload).model_copy(deep=True)


def owner_id(value):
    return resolve_character_id(value)


def checked_mapping(value):
    if not isinstance(value, Mapping):
        raise ValueError('Extension payloads must be mappings')
    return value


def character_map(value, field):
    value = checked_mapping(value)
    result = {}
    for raw_identity, payload in value.items():
        identity = owner_id(raw_identity)
        if identity in result:
            raise ValueError('Duplicate character source')
        registration = character_registration(identity)
        checked = validate_payload(registration, field, payload)
        if hasattr(checked, 'source_id') and checked.source_id != identity:
            raise ValueError('Character payload source does not match its owner')
        result[identity] = checked
    return result


def equipment_map(value, field):
    return {key: validate_payload(equipment_registration(key), field, payload)
            for key, payload in checked_mapping(value).items()}


def equipment_owners(value, field):
    result = {}
    for owner, entries in checked_mapping(value).items():
        identity = owner_id(owner)
        if identity in result:
            raise ValueError('Duplicate equipment owner')
        result[identity] = equipment_map(entries, field)
    return result


CharacterState = StrictModel
CharacterStates = Annotated[dict[int, SerializeAsAny[StrictModel]], BeforeValidator(lambda v: character_map(v, 'state_model'))]
CharacterInputs = Annotated[dict[int, SerializeAsAny[StrictModel]], BeforeValidator(lambda v: character_map(v, 'input_model'))]
CharacterHitInputs = Annotated[dict[int, SerializeAsAny[StrictModel]], BeforeValidator(lambda v: character_map(v, 'hit_input_model'))]
CharacterReports = Annotated[dict[int, SerializeAsAny[StrictModel]], BeforeValidator(lambda v: character_map(v, 'report_model'))]
EquipmentStates = Annotated[dict[str, SerializeAsAny[StrictModel]], BeforeValidator(lambda v: equipment_map(v, 'state_model'))]
EquipmentInputs = Annotated[dict[int, dict[str, SerializeAsAny[StrictModel]]], BeforeValidator(lambda v: equipment_owners(v, 'input_model'))]
EquipmentHitInputs = Annotated[dict[int, dict[str, SerializeAsAny[StrictModel]]], BeforeValidator(lambda v: equipment_owners(v, 'hit_input_model'))]


def require_equipped(request, owner, key):
    member = next((m for m in request.party if m.character.id == owner), None)
    if member is None:
        raise ValueError('Equipment source must belong to the party')
    registration = equipment_registration(key)
    if (registration.kind == 'weapon' and (member.weapon is None or member.weapon.key != registration.key)) or (
            registration.kind == 'artifact' and (member.artifacts is None or registration.key not in member.artifacts.sets)):
        raise ValueError('Equipment payload does not match equipped item')


def normalize_extensions(request):
    """Normalize only the engine-owned copy after boundary validation."""
    from pydantic import TypeAdapter
    from .health import HealthState
    from gi_simulator.equipment.models import EquipmentState
    for field, schema in (('character_states', CharacterStates), ('character_inputs', CharacterInputs),
                          ('equipment_inputs', EquipmentInputs),
                          ('health_states', CharacterMap[HealthState]),
                          ('equipment_states', CharacterMap[EquipmentState])):
        object.__setattr__(request, field, TypeAdapter(schema).validate_python(getattr(request, field)))
    for context in request.hit_contexts or []:
        object.__setattr__(context, 'character_inputs', TypeAdapter(CharacterHitInputs).validate_python(context.character_inputs))
        object.__setattr__(context, 'equipment_inputs', TypeAdapter(EquipmentHitInputs).validate_python(context.equipment_inputs))
    if request.followup is not None:
        object.__setattr__(request.followup, 'character_inputs',
                           TypeAdapter(CharacterInputs).validate_python(request.followup.character_inputs))
