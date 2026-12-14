"""场上的岩元素创造物：全队共用 3 个上限，超出时最早的一个被摧毁（gcsim ``construct.Handler``）。

各角色仍自行管理造物的伤害与持续时间，只在创造时登记（``ctx.spawn_construct``），并提供被顶掉时的处理。
不计入上限的造物（岩潮叠嶂的岩嶂、月笼）只供计数岩造物的效果读取。"""
from dataclasses import dataclass
from typing import Callable

MAX_CONSTRUCTS = 3


@dataclass(eq=False)
class Construct:
    owner: int
    key: str
    expires: int
    limited: bool
    destroy: Callable[[], None] | None


class ConstructRegistry:
    def __init__(self, battle):
        self.battle = battle
        self.active: list[Construct] = []

    def _sync(self):
        object.__setattr__(self.battle.world, 'geo_constructs', len(self.active))

    def _remove(self, construct, reason):
        if construct not in self.active:
            return False
        self.active.remove(construct)
        self._sync()
        self.battle.log('geo_construct', construct.owner, construct=construct.key, operation=reason)
        return True

    def spawn(self, owner, key, frames, destroy=None, limited=True):
        """登记一个造物；同一来源的同名造物被替换（不调用其 ``destroy``，由角色自己处理），排到最后。"""
        b = self.battle
        self.remove(owner, key, 'replace')
        construct = Construct(owner, key, b.frame + int(frames), limited, destroy)
        self.active.append(construct)
        self._sync()
        b.log('geo_construct', owner, construct=key, operation='create', expires=construct.expires)
        # 到期的后续处理由角色自己的计时负责，这里只更新计数。
        b.schedule(construct.expires, lambda: self._remove(construct, 'expire'), priority=0)
        limited_active = [c for c in self.active if c.limited]
        for oldest in limited_active[:max(0, len(limited_active) - MAX_CONSTRUCTS)]:
            if self._remove(oldest, 'destroy') and oldest.destroy is not None:
                oldest.destroy()
        b.bindings.party('on_construct', owner, key)

    def remove(self, owner, key, reason='remove'):
        for construct in [c for c in self.active if (c.owner, c.key) == (owner, key)]:
            self._remove(construct, reason)
