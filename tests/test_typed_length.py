"""The typed length of the segment being drawn (the core's value box)."""
from __future__ import annotations

import pytest

from test_livepath import (V, Qt, click, ctx, motor, window)  # noqa: F401
from test_arcs import key_press


def type_text(win, text):
    keys = {",": Qt.Key_Comma, ".": Qt.Key_Period, "-": Qt.Key_Minus,
            ";": Qt.Key_Semicolon}
    for ch in text:
        k = keys.get(ch, getattr(Qt, f"Key_{ch.upper()}", Qt.Key_unknown)
                     if not ch.isdigit() else getattr(Qt, f"Key_{ch}"))
        key_press(win, k, ch)


def setup(win, panel):
    panel.draw.click()
    tool = panel.tool
    click(win, tool, 0, 0)
    tool.on_hover(ctx(win, 1, 0.01))
    return tool, win.viewport


def test_a_typed_length_with_decimal_comma_or_point(window):  # noqa: F811
    win, panel = window
    tool, vp = setup(win, panel)
    type_text(win, "2,5")
    assert vp._value_buffer == "2,5"            # seen while it is typed
    key_press(win, Qt.Key_Return, "\r")
    assert vp._value_buffer == ""
    assert len(tool.points) == 2
    end = tool.points[-1]
    assert end.length() == pytest.approx(2.5, abs=1e-4)
    assert end.y() / end.x() == pytest.approx(0.01, abs=1e-4)  # cursor's way
    tool.on_hover(ctx(win, 3, 0))
    type_text(win, "1.5")
    key_press(win, Qt.Key_Return, "\r")
    assert (tool.points[-1] - end).length() == pytest.approx(1.5, abs=1e-4)


def test_units_of_the_document_and_negative(window):  # noqa: F811
    win, panel = window
    tool, vp = setup(win, panel)
    type_text(win, "30cm")
    key_press(win, Qt.Key_Return, "\r")
    assert tool.points[-1].length() == pytest.approx(0.3, abs=1e-4)
    tool.on_hover(ctx(win, 5, 0))
    type_text(win, "-1")
    key_press(win, Qt.Key_Return, "\r")
    assert tool.points[-1].x() == pytest.approx(0.3 - 1.0, abs=1e-3)


def test_backspace_and_escape_act_on_the_typed_text_first(window):  # noqa: F811
    win, panel = window
    tool, vp = setup(win, panel)
    type_text(win, "25")
    key_press(win, Qt.Key_Backspace, "\b")
    assert vp._value_buffer == "2" and len(tool.points) == 1
    key_press(win, Qt.Key_Escape)
    assert vp._value_buffer == ""
    assert len(tool.points) == 1                 # the trace is still there
    key_press(win, Qt.Key_Escape)
    assert not tool.points                        # now it is cancelled


def test_chained_typed_lengths_without_moving_the_cursor(window):  # noqa: F811
    win, panel = window
    tool, vp = setup(win, panel)
    before = len(vp.scene.groups)
    undo = len(vp.history.undo_stack)
    for text in ("2", "3", "1"):
        type_text(win, text)
        key_press(win, Qt.Key_Return, "\r")
    assert len(tool.points) == 4
    assert tool.points[-1].length() == pytest.approx(6.0, abs=1e-3)
    assert tool.value_label()[0]                  # a zero, ready to be typed
    assert len(vp.history.undo_stack) == undo     # nothing in the model yet
    key_press(win, Qt.Key_Return, "\r")           # Enter alone finishes
    assert len(vp.scene.groups) == before + 1
    assert len(vp.history.undo_stack) == undo + 1  # one trace, one step


def test_no_direction_yet_does_not_break(window):  # noqa: F811
    win, panel = window
    panel.draw.click()
    tool = panel.tool
    click(win, tool, 0, 0)                        # cursor on the first point
    assert tool.on_value(win.viewport, 2.0) is False
    assert len(tool.points) == 1


def test_an_arcs_typed_length_is_its_chord(window):  # noqa: F811
    win, panel = window
    panel.draw.click()
    tool, vp = panel.tool, win.viewport
    click(win, tool, 0, 0)
    key_press(win, Qt.Key_A, "a")
    click(win, tool, 2, 2)                        # the passing point
    tool.on_hover(ctx(win, 3, 0))
    type_text(win, "4")
    key_press(win, Qt.Key_Return, "\r")
    assert [s.kind for s in tool.spans] == ["arc"]
    assert (tool.points[-1] - V(4, 0, 0)).length() < 1e-4
    assert tool.spans[0].radius == pytest.approx(2.0, abs=1e-3)
    assert tool.through is None
