# mic-monitor

PipeWire sidetone controller for Linux. Hear yourself through your headphones with dynamic volume adaptation, per-device selection, and quantum control — all from a clean GUI.

## Features

- **Sidetone** – routes any microphone directly to any output via `pw-link`
- **Dynamic Volume** – automatically adjusts mic monitor volume based on system audio level
- **Device Selection** – choose input and output from dropdowns, no config file editing
- **Quantum Control** – change PipeWire buffer size live for lower latency
- **Systemd Integration** – auto-starts on login, survives reboots
- **Level Meter** – real-time system audio level visualization

## Requirements

- PipeWire + pipewire-pulse
- Python 3.x
- wxPython (`python-wxpython`)

## Installation

### Manual

```bash
git clone https://github.com/YOUR_USERNAME/mic-monitor
cd mic-monitor
bash install.sh
```

### AUR (after publishing)

```bash
paru -S mic-monitor
```

## Usage

```bash
mic-monitor-gui
```

The systemd service starts automatically on login. You can also control it manually:

```bash
systemctl --user start mic-monitor
systemctl --user stop mic-monitor
systemctl --user status mic-monitor
```

## Dynamic Volume

When enabled, the mic monitor volume follows system audio in real time:
- Quiet system → mic at base volume
- Loud system → mic boosts up to +50% (scaled by sensitivity)

This ensures you can always hear yourself regardless of what's playing.

## Quantum / Latency

| Quantum | Latency @ 48kHz |
|---------|----------------|
| 1024    | ~21ms (default) |
| 512     | ~10ms |
| 256     | ~5ms |
| 128     | ~2.7ms |
| 64      | ~1.3ms |

Lower values = less latency, higher CPU usage. 256 is recommended for most setups.

## License

MIT
