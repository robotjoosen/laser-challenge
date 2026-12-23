"""The scenarios of Run in docs/README.md."""

import time

import pytest

from conftest import TARGETS
from home import LABEL, wait_for

FIRST, SECOND, THIRD = TARGETS


def lit(home):
    """Return the targets that are still to be hit."""
    return [target for target in TARGETS if home.state(target) == "on"]


def start(home, targets=TARGETS):
    """Press Start and wait until the targets are lit."""
    home.call("script.turn_on", entity_id="script.laser_run")
    wait_for(lambda: lit(home) == list(targets))


def hit(home, *targets):
    """Hit targets, one after the other."""
    for target in targets:
        home.call("light.turn_off", entity_id=target)
        wait_for(lambda: home.state(target) == "off")


def play(home, seconds):
    """Play a run of about this many seconds and return its time."""
    start(home)
    time.sleep(seconds)
    hit(home, *TARGETS)
    wait_for(lambda: home.state("sensor.laser_run") == "idle")
    return float(home.state("sensor.laser_last_time"))


def test_defaults(started_home):
    """A new installation counts down 5 seconds and stops after 10 minutes."""
    assert float(started_home.state("input_number.laser_countdown")) == 5
    assert float(started_home.state("input_number.laser_time_limit")) == 10


def test_start_lights_online_targets(home):
    """RUN-001."""
    home.call("input_number.set_value",
              entity_id="input_number.laser_countdown", value=5)
    home.call("light.turn_on", entity_id=FIRST)
    wait_for(lambda: lit(home) == [FIRST])
    pressed = time.monotonic()
    home.call("script.turn_on", entity_id="script.laser_run")
    wait_for(lambda: home.state("sensor.laser_run") == "countdown")
    wait_for(lambda: not lit(home), timeout=1)
    wait_for(lambda: lit(home), timeout=6)
    assert time.monotonic() - pressed == pytest.approx(5, abs=0.5)
    wait_for(lambda: lit(home) == list(TARGETS), timeout=0.5)
    wait_for(lambda: home.state("sensor.laser_run") == "running")
    wait_for(lambda: float(home.state("sensor.laser_time")) >= 2)
    assert home.state("sensor.laser_targets_left") == "3"


def test_last_hit_ends_run(home):
    """RUN-002."""
    start(home)
    lights_on = time.monotonic()
    hit(home, FIRST, SECOND)
    wait_for(lambda: home.state("sensor.laser_targets_left") == "1")
    time.sleep(1.3)
    assert home.state("sensor.laser_run") == "running"
    hit(home, THIRD)
    played = time.monotonic() - lights_on
    wait_for(lambda: home.state("sensor.laser_run") == "idle", timeout=1)
    shown = home.state("sensor.laser_last_time")
    assert float(shown) == pytest.approx(played, abs=0.5)
    assert len(shown.split(".")[1]) == 1


def test_best_time(home):
    """RUN-003."""
    play(home, 2.5)
    fastest = play(home, 0.5)
    wait_for(lambda: float(home.state("sensor.laser_best_time")) == fastest)
    home.restart()
    wait_for(lambda: float(home.state("sensor.laser_best_time")) == fastest)
    assert float(home.state("input_number.laser_countdown")) == 1
    assert play(home, 1.5) > fastest
    assert float(home.state("sensor.laser_best_time")) == fastest


def test_restart_ends_run(home):
    """A run does not go on or leave a time after a restart."""
    play(home, 0)
    last = home.state("sensor.laser_last_time")
    start(home)
    home.restart()
    wait_for(lambda: home.state("sensor.laser_run") == "idle")
    assert home.state("script.laser_run") == "off"
    assert home.state("sensor.laser_last_time") == last


def test_new_course(home):
    """RUN-004."""
    play(home, 0)
    wait_for(lambda: home.state("sensor.laser_best_time") != "unavailable")
    home.call("script.laser_new_course")
    wait_for(lambda: home.state("sensor.laser_best_time") == "unavailable")
    slower = play(home, 1)
    wait_for(lambda: float(home.state("sensor.laser_best_time")) == slower)


def test_cancel(home):
    """RUN-005."""
    play(home, 0)
    best = home.state("sensor.laser_best_time")
    last = home.state("sensor.laser_last_time")
    start(home)
    time.sleep(1)
    hit(home, FIRST)
    home.call("script.laser_cancel")
    wait_for(lambda: not lit(home), timeout=1)
    wait_for(lambda: home.state("sensor.laser_run") == "idle")
    time.sleep(1.5)
    assert home.state("script.laser_run") == "off"
    assert home.state("sensor.laser_best_time") == best
    assert home.state("sensor.laser_last_time") == last


def test_cancel_during_countdown(home):
    """RUN-005, before the targets are lit."""
    home.call("script.turn_on", entity_id="script.laser_run")
    wait_for(lambda: home.state("sensor.laser_run") == "countdown")
    home.call("script.laser_cancel")
    time.sleep(1.5)
    assert not lit(home)
    assert home.state("sensor.laser_run") == "idle"


def test_time_limit(home):
    """RUN-006."""
    play(home, 0)
    last = home.state("sensor.laser_last_time")
    best = home.state("sensor.laser_best_time")
    home.pretend("input_number.laser_time_limit", 3 / 60)
    start(home)
    lights_on = time.monotonic()
    hit(home, FIRST)
    wait_for(lambda: not lit(home), timeout=6)
    assert time.monotonic() - lights_on == pytest.approx(3, abs=1)
    wait_for(lambda: home.state("sensor.laser_run") == "idle")
    assert home.state("sensor.laser_last_time") == last
    assert home.state("sensor.laser_best_time") == best


def test_no_targets(home):
    """RUN-007."""
    for target in TARGETS:
        home.connect(target, online=False)
    home.call("script.turn_on", entity_id="script.laser_run")
    wait_for(lambda: home.state("sensor.laser_run") == "no_targets")
    assert home.state("script.laser_run") == "off"


def test_no_targets_after_countdown(home):
    """RUN-007, when the only target drops out during the countdown."""
    home.label(FIRST)
    last = home.state("sensor.laser_last_time")
    home.call("script.turn_on", entity_id="script.laser_run")
    wait_for(lambda: home.state("sensor.laser_run") == "countdown")
    home.connect(FIRST, online=False)
    wait_for(lambda: home.state("sensor.laser_run") == "no_targets")
    assert home.state("sensor.laser_last_time") == last


def test_label_on_something_else(home):
    """Only lights are targets, whatever else has the label."""
    home.command({
        "type": "config/entity_registry/update",
        "entity_id": "automation.set_laser_defaults_once",
        "labels": [LABEL],
    })
    start(home)
    assert home.state("sensor.laser_targets_left") == "3"
    hit(home, *TARGETS)
    wait_for(lambda: home.state("sensor.laser_run") == "idle", timeout=1)


def test_start_twice(home):
    """RUN-008."""
    home.call("script.turn_on", entity_id="script.laser_run")
    time.sleep(0.5)
    home.call("script.turn_on", entity_id="script.laser_run")
    wait_for(lambda: lit(home) == list(TARGETS), timeout=1)
    lights_on = time.monotonic()
    hit(home, FIRST)
    time.sleep(1)
    home.call("script.turn_on", entity_id="script.laser_run")
    time.sleep(1.5)
    assert lit(home) == [SECOND, THIRD]
    hit(home, SECOND, THIRD)
    played = time.monotonic() - lights_on
    wait_for(lambda: home.state("sensor.laser_run") == "idle")
    shown = float(home.state("sensor.laser_last_time"))
    assert shown == pytest.approx(played, abs=0.5)


def test_offline_target(home):
    """RUN-009."""
    home.connect(THIRD, online=False)
    start(home, [FIRST, SECOND])
    home.connect(FIRST, online=False)
    hit(home, SECOND)
    time.sleep(1.5)
    assert home.state("sensor.laser_run") == "running"
    assert home.state("sensor.laser_targets_left") == "1"
    home.connect(FIRST, online=True)
    time.sleep(0.5)
    assert home.state("sensor.laser_run") == "running"
    hit(home, FIRST)
    wait_for(lambda: home.state("sensor.laser_run") == "idle", timeout=1)
