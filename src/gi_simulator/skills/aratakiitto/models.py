"""荒泷一斗的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import ARATAKIITTO, CharacterIdentity
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import A1_MAX_STACKS, MAX_STACKS

SlashKind = Literal['idle', 'saichi', 'left', 'right', 'final']


class AratakiittoState(OwnedCharacterState):
    """荒泷一斗的战斗状态：乱神之怪力、怒目鬼王、阿丑与连续重击状态。"""
    owner: ClassVar[CharacterIdentity] = ARATAKIITTO
    source_id: CharacterId = ARATAKIITTO.character_id
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_STACKS)
    burst_active: bool = False
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    burst_flat_attack: float = Field(default=0.0, ge=0.0)
    c4_pending: bool = False
    ushi_active: bool = False
    slash_state: SlashKind = 'idle'
    a1_stacks: int = Field(default=0, strict=True, ge=0, le=A1_MAX_STACKS)
    battle_managed: bool = False


class AratakiittoInputs(StrictModel):
    """荒泷一斗动作级显式输入：六命 50% 不消耗乱神之怪力与 N1 接爆发预叠层。"""
    c6_preserve_stack: bool = False
    burst_prestack: bool = False
