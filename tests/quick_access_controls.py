"""Ladder preview controls shared by the touch tests."""
from mobile import expect, loc, tap


def apply_access():
    tap('#qAccessApply')
    expect(loc('#qAccessDialog')).to_have_count(0)


def add_ladder():
    tap('[data-part=ladder]')
    apply_access()


def move_ladder(target):
    tap('#qAccessMove')
    level=loc('[data-source=true]').get_attribute('data-row')
    tap(f'[data-row="{level}"][data-col="{target}"]')
    apply_access()
