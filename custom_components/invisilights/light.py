"""
Support for Invisilights LED controllers.
Based on reverse-engineered protocol.
"""
import logging
import socket
import struct
import time
from typing import Any, Optional

import voluptuous as vol

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
    PLATFORM_SCHEMA,
)
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT
from homeassistant.core import HomeAssistant
import homeassistant.helpers.config_validation as cv
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import ConfigType, DiscoveryInfoType

_LOGGER = logging.getLogger(__name__)

DEFAULT_NAME = "Invisilights"
DEFAULT_PORT = 5577

PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend({
    vol.Required(CONF_HOST): cv.string,
    vol.Optional(CONF_NAME, default=DEFAULT_NAME): cv.string,
    vol.Optional(CONF_PORT, default=DEFAULT_PORT): cv.port,
})


async def async_setup_platform(
    hass: HomeAssistant,
    config: ConfigType,
    async_add_entities: AddEntitiesCallback,
    discovery_info: DiscoveryInfoType | None = None
) -> None:
    """Set up the Invisilights Light platform."""
    host = config[CONF_HOST]
    name = config[CONF_NAME]
    port = config[CONF_PORT]

    light = InvisilibghtsLight(name, host, port)
    async_add_entities([light])


class InvisilibghtsLight(LightEntity):
    """Representation of an Invisilights LED controller."""

    # Protocol constants
    MAGIC_HEADER = b'\xb0\xb1\xb2\xb3'
    PACKET_ID = b'\x00\x01'
    NUM_SEGMENTS = 20

    def __init__(self, name: str, host: str, port: int):
        """Initialize the light."""
        self._name = name
        self._host = host
        self._port = port
        self._is_on = False
        self._brightness = 255
        self._rgb_color = (255, 255, 255)
        self._available = True
        self._socket = None
        self._sequence = 0x02
        self._subseq = 0x10

    @property
    def name(self):
        """Return the display name of this light."""
        return self._name

    @property
    def unique_id(self):
        """Return unique ID for this device."""
        return f"invisilights_{self._host.replace('.', '_')}"

    @property
    def is_on(self):
        """Return true if light is on."""
        return self._is_on

    @property
    def brightness(self):
        """Return the brightness of the light (0-255)."""
        return self._brightness

    @property
    def rgb_color(self):
        """Return the RGB color value [int, int, int]."""
        return self._rgb_color

    @property
    def supported_color_modes(self):
        """Flag supported color modes."""
        return {ColorMode.RGB}

    @property
    def color_mode(self):
        """Return the current color mode."""
        return ColorMode.RGB

    @property
    def available(self):
        """Return True if entity is available."""
        return self._available

    def _build_packet(self, payload: bytes) -> bytes:
        """Build protocol packet with wrapper."""
        self._subseq = (self._subseq + 1) % 256

        packet = self.MAGIC_HEADER
        packet += self.PACKET_ID
        packet += bytes([self._sequence, self._subseq])
        packet += struct.pack('>H', len(payload))
        packet += payload

        checksum = sum(packet) & 0xFF
        packet += bytes([checksum])

        return packet

    def _send_command(self, payload: bytes, expect_response: bool = False) -> Optional[bytes]:
        """Send command to device."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect((self._host, self._port))

            packet = self._build_packet(payload)
            sock.send(packet)
            time.sleep(0.2)

            if expect_response:
                try:
                    response = sock.recv(4096)
                    return response
                except socket.timeout:
                    return None

            return None

        except Exception as e:
            _LOGGER.error(f"Error sending command to {self._host}: {e}")
            return None
        finally:
            try:
                sock.close()
            except:
                pass
            time.sleep(0.3)

    def _rgb_to_segment_encoding(self, r: int, g: int, b: int) -> tuple[int, int]:
        """
        Convert RGB to 2-byte segment encoding.

        This is a best-guess encoding that may need adjustment.
        Based on captured patterns from the Invisilights app.
        """
        # Simple encoding approach
        byte0 = int((r * 0.6 + g * 0.4))
        byte1 = int((b * 0.6 + g * 0.4))

        return (min(255, byte0), min(255, byte1))

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Instruct the light to turn on."""
        await self.hass.async_add_executor_job(lambda: self._turn_on(**kwargs))

    def _turn_on(self, **kwargs: Any) -> None:
        """Turn on the light (sync version)."""
        try:
            # Check if we're setting color or brightness
            has_color = ATTR_RGB_COLOR in kwargs
            has_brightness = ATTR_BRIGHTNESS in kwargs

            # Update stored values
            if has_color:
                self._rgb_color = kwargs[ATTR_RGB_COLOR]
            if has_brightness:
                self._brightness = kwargs[ATTR_BRIGHTNESS]

            # Always send power ON command first
            self._send_command(b'\x71\x23')

            # Always restore brightness and color to ensure lights are visible
            # This is necessary because the device doesn't restore last state on power on
            r, g, b = self._rgb_color
            byte0, byte1 = self._rgb_to_segment_encoding(r, g, b)

            # Send color command
            payload = b'\xe1\x22\x00\x00\x00\x00\x14'
            for _ in range(self.NUM_SEGMENTS):
                payload += bytes([byte0, byte1, 0x64, 0x00, 0x64])
            self._send_command(payload)

            # Send brightness command
            brightness_byte = self._brightness
            payload = b'\xe0\x01\x00\xb1\x00\x00\x00\x00'
            payload += bytes([brightness_byte])
            payload += b'\x00\x00\x14\x00\x00'
            self._send_command(payload)

            self._is_on = True
            self._available = True
            # Give device time to process commands before next status query
            time.sleep(0.5)

        except Exception as e:
            _LOGGER.error(f"Error turning on Invisilights: {e}")
            self._available = False

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Instruct the light to turn off."""
        await self.hass.async_add_executor_job(lambda: self._turn_off())

    def _turn_off(self) -> None:
        """Turn off the light (sync version)."""
        try:
            self._send_command(b'\x71\x24')
            self._is_on = False
            self._available = True
            # Give device time to process command before next status query
            time.sleep(0.5)
        except Exception as e:
            _LOGGER.error(f"Error turning off Invisilights: {e}")
            self._available = False

    async def async_update(self) -> None:
        """Fetch new state data for this light."""
        await self.hass.async_add_executor_job(lambda: self._update())

    def _update(self) -> None:
        """Fetch state from the device (sync version)."""
        try:
            response = self._send_command(b'\xea\x81\x8a\x8b', expect_response=True)

            if response and len(response) >= 28:
                # Parse wrapped response
                if response[0:4] == self.MAGIC_HEADER:
                    payload_len = struct.unpack('>H', response[8:10])[0]
                    payload = response[10:10+payload_len]

                    if len(payload) >= 14:
                        # NOTE: Do NOT read ANY state from the device status response
                        # The device does not accurately report back:
                        # - Power state (payload[1]) - always reports 0x81 (ON) even when OFF
                        # - RGB color (payload[6:9]) - does not reflect colors set via e1 22 command
                        # - Brightness (payload[5]) - does not reflect brightness set via e0 01 command
                        #
                        # Instead, maintain ALL state locally based on what we set
                        # The status query is only useful to confirm the device is reachable

                        self._available = True

        except Exception as e:
            _LOGGER.debug(f"Error updating Invisilights status: {e}")
            # Don't mark unavailable on update errors
