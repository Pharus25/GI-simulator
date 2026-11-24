"""达达利亚的持久状态；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, TARTAGLIA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class TartagliaState(OwnedCharacterState):
    """``melee``：近战状态（魔王武装·狂澜）；``skill_level``：进入近战状态时的战技最终等级（近战普攻、重击与
    断流·斩按它结算）；``attack_level``：最近一次普攻天赋动作的最终等级（四命断流·闪使用，未出手时按 10 级）；
    ``riptide``：敌人处于断流（单目标）；``flash_icd`` / ``slash_icd``：断流·闪 / 斩的触发间隔中；
    ``melee_burst``：本次近战状态中已施放尽灭水光（六命回到远程状态时清除战技冷却）。"""
    owner: ClassVar[CharacterIdentity] = TARTAGLIA
    source_id: CharacterId = TARTAGLIA.character_id
    melee: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    attack_level: int | None = Field(default=None, ge=1, le=15, strict=True)
    riptide: bool = Field(default=False, strict=True)
    flash_icd: bool = Field(default=False, strict=True)
    slash_icd: bool = Field(default=False, strict=True)
    melee_burst: bool = Field(default=False, strict=True)
