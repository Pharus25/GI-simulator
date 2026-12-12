"""秘星典谕的持久状态模型；不含时钟。"""
from pydantic import Field, model_validator
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class StarSealedEdictState(StrictModel):
    """``active``：「晶质调合」是否生效；``stacks``：「炬中法度」层数，只在「晶质调合」期间存在。"""
    active: bool = Field(default=False, strict=True)
    stacks: int = Field(default=0, ge=0, le=MAX_STACKS, strict=True)

    @model_validator(mode='after')
    def check_stacks(self):
        if self.stacks and not self.active:
            raise ValueError('Star-Sealed Edict stacks require the active window')
        return self
