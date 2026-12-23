"""Fixtures: one Home Assistant, brought back to a known state per test."""

import os

import pytest

from home import EFFECT_LABEL, LABEL, Home, wait_for

TARGETS = ("light.target_1", "light.target_2", "light.target_3")


@pytest.fixture(scope="session")
def started_home():
    """Return a Home Assistant that runs, with a user and the label."""
    home = Home(os.environ["HOME_ASSISTANT"])
    home.wait_until_up()
    home.log_in()
    home.wait_until_started()
    home.command(*(
        {"type": "config/label_registry/create", "name": name}
        for name in (LABEL, EFFECT_LABEL)
    ))
    return home


@pytest.fixture(scope="session")
def first_settings(started_home):
    """Return the settings of a new installation, before a test sets them."""
    return {
        name: float(started_home.state(f"input_number.laser_{name}"))
        for name in ("countdown", "time_limit")
    }


@pytest.fixture
def home(started_home, first_settings):
    """Return Home Assistant with no run, no best time and 3 dark targets."""
    home = started_home
    home.call("script.laser_cancel")
    home.call("script.laser_new_course")
    for target in TARGETS:
        home.connect(target, online=True, lit=False)
    home.label(*TARGETS)
    home.call("input_number.set_value",
              entity_id="input_number.laser_countdown", value=1)
    home.call("input_number.set_value",
              entity_id="input_number.laser_time_limit", value=10)
    wait_for(lambda: home.state("sensor.laser_best_time") == "unavailable")
    wait_for(lambda: home.state("sensor.laser_run") == "idle")
    return home
