"""Pure stack-scaled bonuses, including zero-stack identity buffs."""
from gi_simulator.models import Buff


def health_stack_bonus(per_stack, stacks):
    return Buff(name='静水·生命值', hp_percent=per_stack * stacks)


def skill_stack_bonus(per_stack, stacks):
    return Buff(name='静水·战技', damage_bonus=per_stack * stacks, damage_types=['skill'])
