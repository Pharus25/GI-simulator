"""玛薇卡的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, MAVUIKA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class MavuikaState(OwnedCharacterState):
    """``blessing`` / ``nightsoul`` / ``form``：夜魂加持、夜魂值与诸火武装形态；``spirit``：战意（默认上限 200，gcsim）；
    ``crucible`` / ``burst_spirit``：死生之炉与施放时的战意；``a4_steps``：「基扬戈兹」剩余比例（/20）；
    ``a1``：炎花献礼；``spirit_ready``：普攻获取战意的限频。"""
    owner: ClassVar[CharacterIdentity] = MAVUIKA
    source_id: CharacterId = MAVUIKA.character_id
    blessing: bool = Field(default=False, strict=True)
    nightsoul: float = Field(default=0, ge=0, le=120, allow_inf_nan=False)
    form: Literal['ring', 'bike'] = 'ring'
    spirit: float = Field(default=200, ge=0, le=200, allow_inf_nan=False)
    crucible: bool = Field(default=False, strict=True)
    burst_spirit: float = Field(default=0, ge=0, le=200, allow_inf_nan=False)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    a4_steps: int = Field(default=0, ge=0, le=20, strict=True)
    a1: bool = Field(default=False, strict=True)
    spirit_ready: bool = Field(default=True, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    # 按帧战斗为下一次驰轮车重击动作排好的命中（循环 / 终结，可为空），结算后复位；None 时按单次命中结算。
    charge_hits: list[Literal['cyclic', 'final']] | None = None
    # 按帧战斗为下一次燔天之时设置：夜魂值、死生之炉与「基扬戈兹」由适配器按施放后的帧施加，结算后复位。
    burst_deferred: bool = Field(default=False, strict=True)
