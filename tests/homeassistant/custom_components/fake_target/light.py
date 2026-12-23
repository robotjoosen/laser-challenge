"""A light that answers over a slow network and can be offline.

It is a target, or with color_modes a lamp in the house. The event
fake_target_connection, with entity_id, online and optionally lit, changes its
connection. A service cannot: it does not reach offline entities. With confirms,
a command ends only after the new state is reported, as with some real lights.
"""

import asyncio

import voluptuous as vol
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_COLOR_TEMP_KELVIN,
    ATTR_RGB_COLOR,
    PLATFORM_SCHEMA,
    ColorMode,
    LightEntity,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv

CONF_COLOR_MODES = "color_modes"
CONF_CONFIRMS = "confirms"
CONF_DELAY = "delay"

PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
    {
        vol.Required(CONF_NAME): cv.string,
        vol.Optional(CONF_COLOR_MODES, default=["onoff"]): [
            vol.Coerce(ColorMode)
        ],
        vol.Optional(CONF_CONFIRMS, default=False): cv.boolean,
        vol.Optional(CONF_DELAY, default=0.1): vol.Coerce(float),
    }
)


async def async_setup_platform(
    hass, config, async_add_entities, discovery_info=None
):
    """Add one light."""
    async_add_entities(
        [
            FakeTarget(
                config[CONF_NAME],
                config[CONF_COLOR_MODES],
                config[CONF_CONFIRMS],
                config[CONF_DELAY],
            )
        ]
    )


class FakeTarget(LightEntity):
    """A light that reports a new state only after the network delay."""

    _attr_should_poll = False
    _attr_min_color_temp_kelvin = 2000
    _attr_max_color_temp_kelvin = 6500

    def __init__(self, name, color_modes, confirms, delay):
        """Start online and dark, like a target that was just plugged in."""
        self._confirms = confirms
        self._delay = delay
        self._attr_name = name
        self._attr_unique_id = name
        self._attr_is_on = False
        self._attr_supported_color_modes = set(color_modes)
        self._attr_color_mode = color_modes[0]
        self._attr_brightness = 255
        self._attr_color_temp_kelvin = 4000

    async def async_added_to_hass(self):
        """Listen for changes of the connection."""
        self.async_on_remove(
            self.hass.bus.async_listen(
                "fake_target_connection", self._change_connection
            )
        )

    async def async_turn_on(self, **kwargs):
        """Light it, in the asked color and brightness."""
        await self._report_later(True, kwargs)

    async def async_turn_off(self, **kwargs):
        """Darken it, as a hit does with a target."""
        await self._report_later(False, {})

    @callback
    def _change_connection(self, event):
        if event.data["entity_id"] != self.entity_id:
            return
        self._attr_available = event.data["online"]
        self._attr_is_on = event.data.get("lit", self._attr_is_on)
        self.async_write_ha_state()

    async def _report_later(self, lit, look):
        def report():
            self._attr_is_on = lit
            self._attr_brightness = look.get(
                ATTR_BRIGHTNESS, self._attr_brightness
            )
            if ATTR_RGB_COLOR in look:
                self._attr_color_mode = ColorMode.RGB
                self._attr_rgb_color = look[ATTR_RGB_COLOR]
            if ATTR_COLOR_TEMP_KELVIN in look:
                self._attr_color_mode = ColorMode.COLOR_TEMP
                self._attr_color_temp_kelvin = look[ATTR_COLOR_TEMP_KELVIN]
            self.async_write_ha_state()

        if self._confirms:
            await asyncio.sleep(self._delay)
            report()
        else:
            self.hass.loop.call_later(self._delay, report)
