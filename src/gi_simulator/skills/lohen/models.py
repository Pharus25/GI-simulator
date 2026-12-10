"""洛恩的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, LOHEN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class LohenState(OwnedCharacterState):
    """洛恩持久状态。

    ``stance``：``'normal'`` 常态 / ``'qimou'`` 奇谋状态；
    ``joy``：欢悦（0~100）；``will_to_win``：争胜（0~100，一命 0~300）；
    ``etched_casts``：本次奇谋中已施放「镂骨彻心」次数（基础上限 3，六命上限 5）；
    ``a2_targets``：突破四触发冰相关反应获得 15% 攻击力加成的队友 ID 列表；
    ``a3_active``：固有天赋「乘兴」战技等级 +1 状态；
    ``c2_blade_ready``：二命「破邪之刃」待触发；``c2_em_active``：二命队友精通 +200 生效中；
    ``c4_energy_pending``：四命切入奇谋时能量已满、15 秒内爆发后回能 15 点；
    ``will_cd_actors``：当前处于 0.1 秒争胜获取冷却中的队友 ID 列表；
    ``burst_will_snapshot`` / ``burst_in_qimou``：本次爆发施放期间锁定的争胜点数与奇谋标记。
    """

    owner: ClassVar[CharacterIdentity] = LOHEN
    source_id: CharacterId = LOHEN.character_id
    stance: Literal['normal', 'qimou'] = 'normal'
    joy: int = Field(default=0, strict=True, ge=0, le=100)
    will_to_win: int = Field(default=0, strict=True, ge=0, le=300)
    etched_casts: int = Field(default=0, strict=True, ge=0, le=5)
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    a2_targets: list[CharacterId] = Field(default_factory=list)
    a3_active: bool = Field(default=False, strict=True)
    c2_blade_ready: bool = Field(default=False, strict=True)
    c2_em_active: bool = Field(default=False, strict=True)
    c4_energy_pending: bool = Field(default=False, strict=True)
    will_cd_actors: list[CharacterId] = Field(default_factory=list)
    burst_will_snapshot: int = Field(default=0, strict=True, ge=0, le=300)
    burst_in_qimou: bool = Field(default=False, strict=True)
    etched_will_snapshot: int = Field(default=0, strict=True, ge=0, le=300)


class LohenInputs(StrictModel):
    """动作级显式资格；按帧战斗由适配器自动填写。"""

    a3_ready: bool = True
    c2_ready: bool = True
    c6_extend_ready: bool = True


class LohenHitInputs(StrictModel):
    """逐段命中显式资格；按帧战斗由适配器自动填写。"""

    joy_ready: bool = True
