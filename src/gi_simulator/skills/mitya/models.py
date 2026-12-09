"""米提亚的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, MITYA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class MityaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = MITYA
    source_id: CharacterId = MITYA.character_id
    beacons: int = Field(default=0, strict=True, ge=0, le=5)
    core_mode: Literal['none', 'steady', 'overload'] = 'none'
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    normal_level: int = Field(default=10, strict=True, ge=1, le=15)
    recast_ready: bool = False
    recast_cooldown_ready: bool = True
    a4_crit_stacks: int = Field(default=0, strict=True, ge=0, le=4)
    c1_energy_ready: bool = True
    c4_consumed_count: int = Field(default=0, strict=True, ge=0, le=4)
    radiance: Literal['none', 'stellar_conduct'] = 'none'


class MityaInputs(StrictModel):
    implosion_beacons: int | None = Field(default=None, strict=True, ge=1, le=5)
    c6_refund_rolls: list[bool] = Field(default_factory=list)
