"""温迪的动态状态。"""
from typing import Literal
from gi_simulator.models.base import StrictModel

AbsorbElement = Literal['pyro', 'hydro', 'electro', 'cryo']


class VentiState(StrictModel):
    """温迪的战斗状态。

    ``burst_active``：风神之诗·暴风之眼存在中（8 秒）。
    ``burst_absorb``：暴风之眼本次发生元素转化吸收的元素，未转化时为 ``None``。
    ``c4_active``：四命「自由的凛风」激活中（获取元素微粒或晶球后 10 秒，+25% 风元素伤害加成）。
    """
    burst_active: bool = False
    burst_absorb: AbsorbElement | None = None
    c4_active: bool = False
