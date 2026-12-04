"""瓦雷莎的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, VARESA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class VaresaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = VARESA
    source_id: CharacterId = VARESA.character_id

    blessing: bool = Field(default=False, strict=True)
    nightsoul: float = Field(default=0.0, ge=0.0, le=40.0, allow_inf_nan=False)
    follow_up: bool = Field(default=False, strict=True)
    rainbow_crash: bool = Field(default=False, strict=True)
    apex_drive: bool = Field(default=False, strict=True)
    free_skill: bool = Field(default=False, strict=True)
    exit_ns: bool = Field(default=False, strict=True)
    a4_stacks: int = Field(default=0, strict=True, ge=0, le=2)
    c4_plunge_buff: bool = Field(default=False, strict=True)
    pending_plunge_flat: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)
    battle_managed: bool = Field(default=False, strict=True)
