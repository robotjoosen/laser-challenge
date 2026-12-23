"""A target light that answers over a slow network and can be offline.

The event fake_target_connection, with entity_id, online and optionally lit,
changes its connection. A service cannot: it does not reach offline entities.
"""

import voluptuous as vol
from homeassistant.components.light import (
    PLATFORM_SCHEMA,
    ColorMode,
    LightEntity,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv

NETWORK_DELAY = 0.1

PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend({vol.Required(CONF_NAME): cv.string})


async def async_setup_platform(
    hass, config, async_add_entities, discovery_info=None
):
    """Add one target."""
    async_add_entities([FakeTarget(config[CONF_NAME])])


class FakeTarget(LightEntity):
    """A light that reports a new state only after the network delay."""

    _attr_should_poll = False
    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes = {ColorMode.ONOFF}

    def __init__(self, name):
        """Start online and dark, like a target that was just plugged in."""
        self._attr_name = name
        self._attr_unique_id = name
        self._attr_is_on = False

    async def async_added_to_hass(self):
        """Listen for changes of the connection."""
        self.async_on_remove(
            self.hass.bus.async_listen(
                "fake_target_connection", self._change_connection
            )
        )

    async def async_turn_on(self, **kwargs):
        """Light the target."""
        self._report_later(True)

    async def async_turn_off(self, **kwargs):
        """Darken the target, as a hit does."""
        self._report_later(False)

    @callback
    def _change_connection(self, event):
        if event.data["entity_id"] != self.entity_id:
            return
        self._attr_available = event.data["online"]
        self._attr_is_on = event.data.get("lit", self._attr_is_on)
        self.async_write_ha_state()

    def _report_later(self, lit):
        def report():
            self._attr_is_on = lit
            self.async_write_ha_state()

        self.hass.loop.call_later(NETWORK_DELAY, report)
