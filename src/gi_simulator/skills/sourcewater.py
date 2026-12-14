"""源水之滴：那维莱特、希格雯与水元素旅行者共用的场上源水之滴。

gcsim 中三人生成的源水之滴是同一种场上物件，谁都能拾取对方生成的（那维莱特的衡平推裁、希格雯的爆发与冲刺、旅行者的冲刺）。
本项目每人在自己的状态里记 ``droplets`` 数量与到期；拾取时先取自己的，不足再依次取其他人的（gcsim 为随机选取）。
不导入具体角色包，按角色 ID 读取状态的 ``droplets`` 字段。
"""
from gi_simulator.catalog.characters import NEUVILLETTE, SIGEWINNE, TRAVELERHYDRO

OWNERS = (NEUVILLETTE.character_id, SIGEWINNE.character_id, TRAVELERHYDRO.character_id)


def _states(character_states, own_id):
    order = [own_id] + [cid for cid in OWNERS if cid != own_id]
    return [s for s in (character_states.get(cid) for cid in order) if s is not None and getattr(s, 'droplets', 0) > 0]


def available_droplets(character_states, own_id) -> int:
    """场上可拾取的源水之滴总数（自己的加其他人的）。"""
    return sum(s.droplets for s in _states(character_states, own_id))


def take_droplets(character_states, own_id, count) -> int:
    """拾取至多 ``count`` 枚：先扣自己的，再扣其他人的；返回实际拾取数。"""
    taken = 0
    for state in _states(character_states, own_id):
        n = min(count - taken, state.droplets)
        state.droplets -= n
        taken += n
        if taken >= count:
            break
    return taken
