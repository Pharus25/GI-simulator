"""多莉的持久状态与显式输入。"""
from typing import ClassVar
from gi_simulator.catalog.characters import CharacterIdentity, DORI
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class DoriState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = DORI
    source_id: CharacterId = DORI.character_id
    jinni_active: bool = False
    c6_infusion: bool = False
    burst_snap_heal_bonus: float | None = None
    battle_managed: bool = False


class DoriInputs(StrictModel):
    trigger_a4: bool = False
    after_sales_hits: int = 0
