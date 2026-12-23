"""The scenarios of Effect in docs/README.md."""

import time
from datetime import datetime

import pytest

from conftest import TARGETS
from home import wait_for
from test_run import hit, lit, start

FIRST, SECOND, THIRD = TARGETS
COLOR, PLAIN, ROOM = "light.color_lamp", "light.plain_lamp", "light.room"
SLOW, WAITING = "light.slow_lamp", "light.waiting_lamp"
RED = [255, 0, 0]


@pytest.fixture
def lamps(home):
    """Return Home Assistant with a warm white lamp and one that is off."""
    for lamp in (COLOR, PLAIN):
        home.connect(lamp, online=True)
    home.call("light.turn_on", entity_id=COLOR,
              brightness=102, color_temp_kelvin=2700)
    home.call("light.turn_on", entity_id=PLAIN, brightness=50)
    home.call("light.turn_off", entity_id=PLAIN)
    time.sleep(0.3)
    wait_for(lambda: before_run(home))
    home.label(*TARGETS, effects=(COLOR, PLAIN))
    return home


def before_run(home):
    """Tell whether both lamps are as they were before the run."""
    lamp = home.full_state(COLOR)
    look = lamp["attributes"]
    return (
        lamp["state"] == "on"
        and look["brightness"] == 102
        and look["color_mode"] == "color_temp"
        and look["color_temp_kelvin"] == pytest.approx(2700, abs=10)
        and home.state(PLAIN) == "off"
    )


def is_flash(state):
    """Tell whether a lamp shows a hit in this state."""
    look = state["attributes"]
    if state["entity_id"] == COLOR:
        return look.get("rgb_color") == RED and look["brightness"] == 255
    return look.get("brightness") == 255


def moment(state):
    """Return when Home Assistant saw this state."""
    return datetime.fromisoformat(state["last_updated"]).timestamp()


def test_hit_flashes_lights(lamps):
    """EFFECT-001."""
    start(lamps)
    with lamps.watch(FIRST, COLOR, PLAIN) as changes:
        hit(lamps, FIRST)
        time.sleep(1.5)
    shot = next(moment(state) for state in changes
                if state["entity_id"] == FIRST)
    for lamp in (COLOR, PLAIN):
        flash, after = [state for state in changes
                        if state["entity_id"] == lamp]
        assert is_flash(flash)
        assert moment(flash) - shot < 1
        assert moment(after) - moment(flash) == pytest.approx(0.5, abs=0.2)
    assert before_run(lamps)


def test_lights_restored(lamps):
    """EFFECT-002."""
    start(lamps)
    with lamps.watch(SECOND, COLOR) as changes:
        lamps.call("light.turn_off", entity_id=FIRST)
        time.sleep(0.3)
        lamps.call("light.turn_off", entity_id=SECOND)
        time.sleep(1.5)
    second_shot = next(moment(state) for state in changes
                       if state["entity_id"] == SECOND)
    assert is_flash(changes[0])
    assert moment(changes[-1]) - second_shot >= 0.5
    assert before_run(lamps)
    hit(lamps, THIRD)
    wait_for(lambda: lamps.state("sensor.laser_run") == "idle", timeout=1)
    wait_for(lambda: is_flash(lamps.full_state(COLOR)), timeout=1)
    wait_for(lambda: before_run(lamps), timeout=2)


def test_last_hit_during_a_flash(lamps):
    """EFFECT-001, when the run ends while the lamps still flash."""
    start(lamps)
    lamps.call("light.turn_off", entity_id=[FIRST, SECOND])
    wait_for(lambda: is_flash(lamps.full_state(COLOR)))
    lamps.call("light.turn_off", entity_id=COLOR)
    wait_for(lambda: lamps.state(COLOR) == "off")
    lamps.call("light.turn_off", entity_id=THIRD)
    wait_for(lambda: is_flash(lamps.full_state(COLOR)), timeout=1)
    wait_for(lambda: before_run(lamps), timeout=2)


def test_lights_restored_after_cancel(lamps):
    """EFFECT-002, when Cancel is pressed during a flash."""
    start(lamps)
    hit(lamps, FIRST)
    wait_for(lambda: is_flash(lamps.full_state(COLOR)))
    lamps.call("script.laser_cancel")
    wait_for(lambda: before_run(lamps), timeout=2)
    time.sleep(1)
    assert before_run(lamps)


def test_no_effect_lights(lamps):
    """EFFECT-003, also when an earlier run did have effect lights."""
    start(lamps)
    hit(lamps, *TARGETS)
    wait_for(lambda: lamps.state("sensor.laser_run") == "idle")
    time.sleep(1)
    lamps.label(*TARGETS)
    with lamps.watch(COLOR, PLAIN) as changes:
        start(lamps)
        time.sleep(1)
        hit(lamps, *TARGETS)
        wait_for(lambda: lamps.state("sensor.laser_run") == "idle")
        time.sleep(1)
    assert changes == []
    assert float(lamps.state("sensor.laser_last_time")) >= 1


def test_slow_light_restored(lamps):
    """EFFECT-002, with a lamp that reports its state after the flash."""
    lamps.label(*TARGETS, effects=(SLOW,))
    start(lamps)
    hit(lamps, FIRST)
    wait_for(lambda: lamps.state(SLOW) == "on", timeout=4)
    wait_for(lambda: lamps.state(SLOW) == "off", timeout=4)


def test_waiting_light_does_not_hold_up_others(lamps):
    """EFFECT-001, with a lamp that answers only when it is done."""
    lamps.label(*TARGETS, effects=(COLOR, WAITING))
    start(lamps)
    with lamps.watch(COLOR) as changes:
        hit(lamps, FIRST)
        time.sleep(1.5)
    flash, after = changes
    assert is_flash(flash)
    assert moment(after) - moment(flash) == pytest.approx(0.5, abs=0.2)
    wait_for(lambda: lamps.state(WAITING) == "on", timeout=4)
    wait_for(lambda: lamps.state(WAITING) == "off", timeout=5)


def test_next_run_starts_during_a_flash(lamps):
    """EFFECT-002: a lamp that is still red is not remembered as red."""
    lamps.label(*TARGETS, effects=(SLOW,))
    start(lamps)
    hit(lamps, *TARGETS)
    wait_for(lambda: lamps.state("sensor.laser_run") == "idle")
    time.sleep(0.8)
    start(lamps)
    hit(lamps, FIRST)
    time.sleep(6)
    assert lamps.state(SLOW) == "off"


def test_light_offline_at_start(lamps):
    """EFFECT-003: it does not flash in that run, also when it is back."""
    lamps.connect(PLAIN, online=False)
    start(lamps)
    lamps.connect(PLAIN, online=True)
    with lamps.watch(COLOR, PLAIN) as changes:
        hit(lamps, *TARGETS)
        time.sleep(1.5)
    assert {state["entity_id"] for state in changes} == {COLOR}
    assert before_run(lamps)


def test_light_drops_out(lamps):
    """EFFECT-003, with a lamp that goes offline during the run."""
    start(lamps)
    lamps.connect(PLAIN, online=False)
    hit(lamps, FIRST)
    wait_for(lambda: is_flash(lamps.full_state(COLOR)), timeout=1)
    hit(lamps, SECOND, THIRD)
    wait_for(lambda: lamps.state("sensor.laser_run") == "idle", timeout=1)
    lamps.connect(PLAIN, online=True)
    wait_for(lambda: before_run(lamps), timeout=2)


def test_no_flash_outside_run(lamps):
    """EFFECT-004."""
    with lamps.watch(COLOR, PLAIN) as changes:
        lamps.call("light.turn_on", entity_id=FIRST)
        wait_for(lambda: lit(lamps) == [FIRST])
        hit(lamps, FIRST)
        time.sleep(1)
    assert changes == []


def test_no_flash_when_hit_target_drops_out(lamps):
    """EFFECT-001: only a hit flashes the lamps."""
    start(lamps)
    hit(lamps, FIRST)
    time.sleep(1.5)
    with lamps.watch(COLOR, PLAIN) as changes:
        lamps.connect(FIRST, online=False)
        time.sleep(1)
    assert changes == []


def test_no_flash_when_run_is_stopped(lamps):
    """EFFECT-004, when Cancel or the time limit darkens the targets."""
    with lamps.watch(COLOR, PLAIN) as changes:
        start(lamps)
        lamps.call("script.laser_cancel")
        wait_for(lambda: not lit(lamps))
        lamps.pretend("input_number.laser_time_limit", 2 / 60)
        start(lamps)
        wait_for(lambda: not lit(lamps))
        time.sleep(1)
    assert changes == []


def test_group_of_lights(lamps):
    """A labelled group flashes, and each of its lights is restored."""
    lamps.label(*TARGETS, effects=(ROOM,))
    start(lamps)
    hit(lamps, FIRST)
    wait_for(lambda: is_flash(lamps.full_state(COLOR)), timeout=1)
    wait_for(lambda: before_run(lamps), timeout=2)


def test_target_is_no_effect_light(lamps):
    """A light with both labels is only a target."""
    lamps.label(*TARGETS, effects=(FIRST, COLOR))
    start(lamps)
    with lamps.watch(FIRST, COLOR) as changes:
        hit(lamps, FIRST)
        time.sleep(2)
    assert [state["entity_id"] for state in changes] == [FIRST, COLOR, COLOR]
    assert lit(lamps) == [SECOND, THIRD]
