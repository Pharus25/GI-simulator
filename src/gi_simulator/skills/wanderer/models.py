"""流浪者的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, WANDERER
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState

AbsorbElement = Literal['pyro', 'hydro', 'electro', 'cryo']


class WandererState(OwnedCharacterState):
    """流浪者的战斗持久状态。

    - ``windfavored``：是否处于「优风倾姿」状态。
    - ``points`` / ``max_points``：当前空居力点数（0～120）与本次状态上限（基础 100，吸收水元素后 120）。
    - ``skill_level``：最近一次进入优风倾姿时的战技最终等级，用于计算空居·不生断/刀风界倍率加成。
    - ``a1_elements``：本次优风倾姿已获得的突破一「拾玉得花」元素列表（最多 2 种，四命最多 3 种）。
    - ``a1_electro_ready``：拾玉得花雷元素回能 0.2 秒门控。
    - ``a4_active`` / ``a4_prob`` / ``a4_ready``：突破四「倾落」是否激活、当前概率与 0.1 秒判定门控。
    - ``c6_count`` / ``c6_ready``：六命单次状态已恢复空居力次数（0～5）与 0.2 秒门控。
    - ``plunge_available``：优风倾姿结束后 26 帧内是否可施放低空下落攻击。
    - ``burst_c2_bonus``：二命在优风倾姿下施放元素爆发时记录的增伤百分比（0～200）。
    - ``absorb_elements``：可在简化配置 ``character_states`` 中预设的吸收元素列表，用于非自动吸收场景。
    """
    owner: ClassVar[CharacterIdentity] = WANDERER
    source_id: CharacterId = WANDERER.character_id
    windfavored: bool = Field(default=False, strict=True)
    points: int = Field(default=0, strict=True, ge=0, le=120)
    max_points: int = Field(default=100, strict=True, ge=100, le=120)
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    a1_elements: tuple[AbsorbElement, ...] = Field(default=())
    a1_electro_ready: bool = Field(default=True, strict=True)
    a4_active: bool = Field(default=False, strict=True)
    a4_prob: float = Field(default=0.16, ge=0.0, le=1.0)
    a4_ready: bool = Field(default=True, strict=True)
    c6_count: int = Field(default=0, strict=True, ge=0, le=5)
    c6_ready: bool = Field(default=True, strict=True)
    plunge_available: bool = Field(default=False, strict=True)
    burst_c2_bonus: float = Field(default=0.0, ge=0.0, le=200.0)
    absorb_elements: tuple[AbsorbElement, ...] = Field(default=())


class WandererInputs(StrictModel):
    """流浪者的单次动作输入。

    - ``absorb_elements``：施放战技时接触到的可吸收元素（至多 2 种有效）。
    - ``c4_element``：四命额外随机元素的显式指定。
    - ``trigger_a4``：显式接口中可指定本次普攻/重击是否触发「倾落」。
    - ``battle_managed``：按帧战斗由适配器设为 True，爆发结束与门控计时交由战斗调度器管理。
    """
    absorb_elements: tuple[AbsorbElement, ...] = Field(default=())
    c4_element: AbsorbElement | None = Field(default=None)
    trigger_a4: bool | None = Field(default=None)
    battle_managed: bool = Field(default=False, strict=True)
