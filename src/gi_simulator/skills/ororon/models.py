"""欧洛伦的持久状态；无时钟，到期由调用方（``mechanics.expire_ororon``）或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, ORORON
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import NIGHTSOUL_MAX, A1_HIT_LIMIT, SEAL_LIMIT, C6_MAX_STACKS


class OroronState(OwnedCharacterState):
    """``nightsoul`` / ``blessing``：夜魂值与夜魂加持（显象超感触发时进入，持续 6 秒）。``hypersense_ready``：显象超感
    1.8 秒限频已就绪。``gain_window`` / ``gain_count`` / ``gain_ready``：施放战技后 15 秒内其他角色水 / 雷攻击获得夜魂值的
    窗口、已触发次数与 0.3 秒限频。``seal`` / ``seal_count`` / ``seal_ready``：灵相之印、已恢复次数与 1 秒限频。
    ``night_mark``：敌人身上的夜暝（一命）。``c2_active``：灵式超感（二命）。``c6_stacks``：六命攻击力层数。"""
    owner: ClassVar[CharacterIdentity] = ORORON
    source_id: CharacterId = ORORON.character_id
    nightsoul: float = Field(default=0, ge=0, le=NIGHTSOUL_MAX, allow_inf_nan=False)
    blessing: bool = Field(default=False, strict=True)
    hypersense_ready: bool = Field(default=True, strict=True)
    gain_window: bool = Field(default=False, strict=True)
    gain_count: int = Field(default=0, ge=0, le=A1_HIT_LIMIT, strict=True)
    gain_ready: bool = Field(default=True, strict=True)
    seal: bool = Field(default=False, strict=True)
    seal_count: int = Field(default=0, ge=0, le=SEAL_LIMIT, strict=True)
    seal_ready: bool = Field(default=True, strict=True)
    night_mark: bool = Field(default=False, strict=True)
    c2_active: bool = Field(default=False, strict=True)
    c6_stacks: int = Field(default=0, ge=0, le=C6_MAX_STACKS, strict=True)
