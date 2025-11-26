# Invisilights Home Assistant Integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![GitHub release](https://img.shields.io/github/release/rwh85/hass-invisilights.svg)](https://github.com/rwh85/hass-invisilights/releases)
[![License](https://img.shields.io/github/license/rwh85/hass-invisilights.svg)](LICENSE)

A Home Assistant custom integration for Invisilights permanent outdoor LED lighting controllers.

This integration was created by reverse-engineering the proprietary Invisilights protocol through packet capture and analysis. It provides local control of Invisilights controllers without requiring cloud connectivity.

## Features

- ✅ **Power Control** - Turn lights ON/OFF
- ✅ **Brightness Control** - Adjust brightness 0-100%
- ✅ **RGB Color Control** - Set any color
- ✅ **Local Control** - No cloud dependency, works entirely on your local network
- ✅ **Fast Response** - Direct TCP communication over WiFi
- ✅ **Home Assistant Integration** - Full support for automations, scenes, and scripts

## Compatibility

- **Device**: Invisilights 24V LED Controllers
- **Home Assistant**: 2023.1.0 or newer
- **Network**: TCP port 5577

## Installation

### HACS (Recommended)

1. Open HACS in Home Assistant
2. Go to "Integrations"
3. Click the three dots in the top right corner
4. Select "Custom repositories"
5. Add this repository URL: `https://github.com/rwh85/hass-invisilights`
6. Category: Integration
7. Click "Add"
8. Find "Invisilights" in the integration list and click "Download"
9. Restart Home Assistant

### Manual Installation

1. Copy the `custom_components/invisilights` directory to your Home Assistant `config/custom_components/` directory
2. Restart Home Assistant

## Configuration

Add the following to your `configuration.yaml`:

```yaml
light:
  - platform: invisilights
    host: 192.168.1.100  # IP address of your Invisilights controller
    name: "Outdoor Lights"  # Optional, defaults to "Invisilights"
    port: 5577  # Optional, defaults to 5577
```

### Finding Your Controller's IP Address

1. Open the Invisilights mobile app
2. Go to device settings
3. Note the IP address, or check your router's DHCP client list
4. **Recommended**: Set a static IP or DHCP reservation for the controller

### Example Configuration

```yaml
light:
  - platform: invisilights
    host: 192.168.1.100
    name: "Front Yard Lights"

  - platform: invisilights
    host: 192.168.1.101
    name: "Backyard Lights"
```

## Usage

### Basic Control

```yaml
# Turn on
service: light.turn_on
target:
  entity_id: light.outdoor_lights

# Turn off
service: light.turn_off
target:
  entity_id: light.outdoor_lights

# Set brightness
service: light.turn_on
target:
  entity_id: light.outdoor_lights
data:
  brightness: 128  # 0-255

# Set color
service: light.turn_on
target:
  entity_id: light.outdoor_lights
data:
  rgb_color: [255, 0, 0]  # Red

# Set color and brightness
service: light.turn_on
target:
  entity_id: light.outdoor_lights
data:
  rgb_color: [0, 0, 255]  # Blue
  brightness: 200
```

### Automation Example

```yaml
automation:
  - alias: "Holiday Lights at Sunset"
    trigger:
      - platform: sun
        event: sunset
    action:
      - service: light.turn_on
        target:
          entity_id: light.outdoor_lights
        data:
          rgb_color: [255, 0, 0]  # Red
          brightness: 255
```

## Technical Details

### Reverse-Engineered Protocol

This integration uses a modified Magic Home WiFi protocol with a custom wrapper format:

- **Port**: TCP 5577
- **Packet Format**: All commands use a wrapped format with magic header `b0 b1 b2 b3`
- **Control Method**: 20 software segments control the LED strip
- **State Management**: Device does not reliably report state; integration maintains state locally

### Protocol Commands

| Command | Wrapped Payload | Description |
|---------|-----------------|-------------|
| Power ON | `71 23` | Turn lights on |
| Power OFF | `71 24` | Turn lights off |
| Set Color | `e1 22 ...` | Set RGB color (20 segments) |
| Set Brightness | `e0 01 ...` | Set brightness level |
| Status Query | `ea 81 8a 8b` | Query device status |

All commands are wrapped with:
```
[b0 b1 b2 b3] [packet_id] [seq] [subseq] [length] [payload] [checksum]
```

### Key Discovery

Through packet analysis, we discovered that the device:
- Does NOT accurately report power state (always shows ON)
- Does NOT accurately report RGB color values
- Does NOT accurately report brightness levels

Therefore, this integration maintains **all state locally** and only uses status queries to verify device availability.

For detailed protocol documentation, see [CLAUDE.md](CLAUDE.md)

## Known Limitations

1. **Color Encoding**: RGB to device color encoding is approximated and may not produce exact color matches
2. **Segment-Based**: Cannot address individual LEDs, only 20 segments
3. **Built-in Effects**: The device's built-in effects from the mobile app are not supported
4. **Multi-Zone**: If your controller has multiple outputs configured, all zones receive the same color
5. **State Reporting**: Device does not accurately report current state; integration maintains state locally

## Troubleshooting

### Integration Doesn't Load

- Check Home Assistant logs: **Settings → System → Logs**
- Verify the `custom_components/invisilights` directory structure
- Ensure `configuration.yaml` syntax is correct
- Restart Home Assistant after installation

### Commands Not Working

1. **Verify network connectivity**:
   ```bash
   ping YOUR_CONTROLLER_IP
   ```

2. **Check port is open**:
   ```bash
   nc -zv YOUR_CONTROLLER_IP 5577
   ```

3. **Check Home Assistant logs** for error messages

### Colors Don't Match

The RGB to device color encoding is approximate. Different colors may not match exactly. This is a known limitation of the reverse-engineered protocol.

### Device Shows as Unavailable

- Ensure the controller is powered on and connected to WiFi
- Check that the IP address hasn't changed
- Verify port 5577 is not blocked by a firewall

## Debug Logging

To enable debug logging, add to `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.invisilights: debug
```

## Contributing

Contributions are welcome! If you discover protocol improvements or additional commands:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

### Protocol Research

To help improve color encoding or discover new features:

1. Capture network traffic while using the official app:
   ```bash
   sudo tcpdump -i any -w capture.pcap host YOUR_CONTROLLER_IP
   ```
2. Analyze packets to identify command patterns
3. Document findings and share in an issue or PR

## Support

- **Issues**: [GitHub Issues](https://github.com/rwh85/hass-invisilights/issues)
- **Discussions**: [GitHub Discussions](https://github.com/rwh85/hass-invisilights/discussions)

## License

MIT License - see [LICENSE](LICENSE) file for details

## Credits

- **Protocol Reverse Engineering**: Based on packet capture analysis of Invisilights controller
- **Development**: [@rwh85](https://github.com/rwh85)

## Disclaimer

This is an unofficial integration created through reverse engineering. It is not affiliated with, endorsed by, or supported by Invisilights or its parent company. Use at your own risk.

---

**Star this repo** if you find it useful! ⭐
