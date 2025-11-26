"""
The Invisilights LED Controller integration.
"""
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.const import Platform

_LOGGER = logging.getLogger(__name__)

DOMAIN = "invisilights"
PLATFORMS = [Platform.LIGHT]


async def async_setup(hass: HomeAssistant, config: dict):
    """Set up the Invisilights component from configuration.yaml."""
    hass.data.setdefault(DOMAIN, {})

    if DOMAIN in config:
        # Forward the setup to the light platform
        hass.async_create_task(
            hass.helpers.discovery.async_load_platform(
                Platform.LIGHT, DOMAIN, config[DOMAIN], config
            )
        )

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry):
    """Set up Invisilights from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    hass_data = dict(entry.data)
    hass.data[DOMAIN][entry.entry_id] = hass_data

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry):
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok
