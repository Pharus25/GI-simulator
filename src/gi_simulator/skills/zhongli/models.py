"""钟离的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, ZHONGLI
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class ZhongliState(OwnedCharacterState):
    """``steles``：存在的岩脊数；``next_stele``：下一块岩脊使用的槽位（一命两块交替替换）；``skill_level``：共鸣等级。"""
    owner: ClassVar[CharacterIdentity] = ZHONGLI
    source_id: CharacterId = ZHONGLI.character_id
    steles: int = Field(default=0, ge=0, le=2, strict=True)
    next_stele: int = Field(default=0, ge=0, le=1, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    # 按帧战斗置位：长按的玉璋护盾不随动作效果生成，由适配器在同帧两段命中之后单独生成。
    defer_shield: bool = Field(default=False, strict=True)
    # 突破一的坚璧层数（按帧战斗中玉璋护盾受击时叠加，护盾消失时清零）。
    fortify_stacks: int = Field(default=0, ge=0, le=5, strict=True)


class ZhongliInputs(StrictModel):
    """原岩共鸣时与岩脊共鸣的其他岩元素创造物数（按帧战斗在共鸣时清点），每个额外造成一次共鸣伤害。"""
    resonating: int = Field(default=0, ge=0, le=20, strict=True)
