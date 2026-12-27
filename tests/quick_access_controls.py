"""Ladder preview controls shared by the touch tests."""
from mobile import expect, loc, tap


def apply_access():
    tap('#qAccessApply')
    expect(loc('#qAccessDialog')).to_have_count(0)


def add_ladder():
    tap('[data-part=ladder]')
    apply_access()


def move_ladder(target):
    loc('#qAccessBay').select_option(index=target)
    tap('#qAccessMove')
    apply_access()
