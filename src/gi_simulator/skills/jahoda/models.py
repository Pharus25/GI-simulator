"""雅珂达的持久状态与显式输入；无时钟，装填、清空与猫猫球的时间由按帧适配器推进。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, JAHODA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState

AbsorbElement = Literal['pyro', 'hydro', 'electro', 'cryo']


class JahodaState(OwnedCharacterState):
    """雅珂达状态。

    ``pursuit``：处于掠影追袭（再次施放战技会清空秘藏瓶）；``flask_element`` / ``flask_gauge``：呼噜噜秘藏瓶吸收的
    元素与装填量（0~100）；``meowballs``：秘藏瓶装满后正在发射软绒绒猫猫球（月兆·满辉）。
    """
    owner: ClassVar[CharacterIdentity] = JAHODA
    source_id: CharacterId = JAHODA.character_id
    pursuit: bool = Field(default=False, strict=True)
    flask_element: AbsorbElement | None = None
    flask_gauge: int = Field(default=0, ge=0, le=100, strict=True)
    meowballs: bool = Field(default=False, strict=True)


class JahodaInputs(StrictModel):
    """显式接口：``absorb`` 为装填秘藏瓶的元素，``filled`` 为施放战技后秘藏瓶是否装满（需要 ``absorb``）。
    ``robot_attack``：协调器伤害使用的攻击力（gcsim 在协调器吸收元素时按当时的攻击力固定，其余属性按命中时）；
    None 为命中时的攻击力。``defer``：施放战技时只重置状态，装填与清空由按帧适配器安排（gcsim）。"""
    absorb: AbsorbElement | None = None
    filled: bool = Field(default=False, strict=True)
    robot_attack: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    defer: bool = Field(default=False, strict=True)
