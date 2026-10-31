"""Resolve public character references without reading assets during import."""
from collections.abc import Mapping
from typing import Annotated, TypeVar

from pydantic import BeforeValidator
from .characters import BUILTIN_CHARACTERS, get_character_identity


def resolve_character_id(character: str | int) -> int:
    """Accept a positive ID or an English data/registration key (case insensitive).

    Registered keys need no game assets. Other keys read only their local metadata;
    numeric IDs remain usable for external extensions without a local data record.
    """
    if type(character) is int and character > 0:
        return character
    if type(character) is not str:
        raise ValueError('Character identifiers must be positive integers or English character keys')
    key = character.strip().casefold()
    if key.isascii() and key.isdigit():
        if int(key) > 0:
            return int(key)
        raise ValueError('Character IDs must be positive integers')
    if key in BUILTIN_CHARACTERS:
        return BUILTIN_CHARACTERS[key].character_id
    from gi_simulator.extensions.registry import characters
    matches = [r.character_id for r in characters().values() if r.key.casefold() == key]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError(f'Ambiguous character key: {character}')
    return get_character_identity(key).character_id


def normalize_character_mapping(value):
    """Canonicalize owner keys and reject aliases referring to the same owner."""
    if not isinstance(value, Mapping):
        raise ValueError('Character entries must be mappings')
    result = {}
    for character, payload in value.items():
        identity = resolve_character_id(character)
        if identity in result:
            raise ValueError(f'Duplicate character source: {character}')
        result[identity] = payload
    return result


CharacterId = Annotated[int, BeforeValidator(resolve_character_id, json_schema_input_type=int | str)]
_Payload = TypeVar('_Payload')
CharacterMap = Annotated[dict[int, _Payload], BeforeValidator(normalize_character_mapping)]
