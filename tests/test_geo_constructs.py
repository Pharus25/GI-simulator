"""共用的岩元素创造物上限：最多 3 个，超出时摧毁最早的一个。"""
from types import SimpleNamespace

from gi_simulator.battle.constructs import ConstructRegistry


def registry():
    calls, queue = [], []
    battle = SimpleNamespace(frame=0, world=SimpleNamespace(), log=lambda *a, **k: None,
                             schedule=lambda frame, fn, priority=0: queue.append((frame, fn)),
                             bindings=SimpleNamespace(party=lambda hook, *args: calls.append((hook, *args))))
    return ConstructRegistry(battle), battle, calls, queue


def test_fourth_limited_construct_destroys_the_oldest():
    reg, battle, calls, _ = registry()
    gone = []
    for n, owner in enumerate((1, 2, 1, 3)):
        reg.spawn(owner, f'c{n}', 600, lambda n=n: gone.append(n))
    assert gone == [0] and [c.key for c in reg.active] == ['c1', 'c2', 'c3']
    assert battle.world.geo_constructs == 3
    assert calls[-1] == ('on_construct', 3, 'c3')


def test_unlimited_constructs_do_not_count_and_same_key_is_replaced():
    reg, battle, _, _ = registry()
    gone = []
    for n in range(4):
        reg.spawn(1, f'wall{n}', 900, limited=False)
    for n in range(3):
        reg.spawn(2, f'c{n}', 600, lambda n=n: gone.append(n))
    reg.spawn(2, 'c0', 600, lambda: gone.append('new'))
    assert gone == [] and [c.key for c in reg.active][-3:] == ['c1', 'c2', 'c0']
    reg.spawn(3, 'x', 600)
    assert gone == [1] and battle.world.geo_constructs == 7


def test_expiry_only_removes_its_own_construct():
    reg, battle, _, queue = registry()
    reg.spawn(1, 'a', 10)
    battle.frame = 5
    reg.spawn(1, 'a', 10)
    battle.frame = 10
    queue[0][1]()
    assert len(reg.active) == 1
    battle.frame = 15
    queue[1][1]()
    assert reg.active == [] and battle.world.geo_constructs == 0
