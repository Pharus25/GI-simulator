"""weapon fleuvecendreferryman: acceptance tests (generated skeleton)."""
import pytest

from gi_simulator.extensions.registry import equipment_registration


def test_registration_and_upstream_data():
    registration = equipment_registration('weapon:fleuvecendreferryman')
    assert registration.key == 'fleuvecendreferryman'
    from gi_simulator import load_weapon
    for refinement in range(1, 6):
        load_weapon('fleuvecendreferryman', refinement=refinement)


@pytest.mark.skip(reason='TODO: 按 EXTENDING.md 第 10 节补充机制验收用例')
def test_mechanics():
    raise NotImplementedError
