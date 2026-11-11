"""Pure attack bonus construction."""
from gi_simulator.models import Buff


def passive_attack_bonus(base, off_field_extra, off_field):
    return Buff(name='武器攻击力被动（含当前前后台条件）', attack_percent=base + (off_field_extra if off_field else 0))


def sweet_echo_bonus(amount):
    return Buff(name='甘美回奏', attack_percent=amount)
