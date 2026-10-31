"""Resolve public character references without reading assets during import."""
from collections.abc import Mapping
import json
import re
from typing import Annotated, TypeVar

from pydantic import BeforeValidator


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
    from .registry import characters
    matches = [r.character_id for r in characters().values() if r.key.casefold() == key]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError(f'Ambiguous character key: {character}')
    if not re.fullmatch(r'[a-z][a-z0-9_]*', key):
        raise ValueError(f'Unknown character key: {character}')
    from .asset_paths import genshindb_directory
    root = genshindb_directory()
    path = root / 'ChineseSimplified' / 'characters' / f'{key}.json'
    try:
        record = json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError as exc:
        if not root.is_dir():
            raise FileNotFoundError(
                f'Missing character assets {root}; run python scripts/update_game_data.py --skip-enka'
            ) from exc
        raise ValueError(f'Unknown character key: {character}') from exc
    identity = record.get('id') if isinstance(record, dict) else None
    if type(identity) is not int or identity <= 0:
        raise ValueError(f'Invalid character ID in {path}')
    return identity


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
