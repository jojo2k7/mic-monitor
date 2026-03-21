import subprocess
import re
import json
import os

CONFIG_PATH = os.path.expanduser("~/.config/mic-monitor.json")

DEFAULT_CONFIG = {
    "mic": "",
    "sink": "",
    "volume": 100,
    "dynamic_volume": False,
    "sensitivity": 1.0,
    "quantum": 0,
}


def run(args):
    return subprocess.run(args, capture_output=True, text=True)


def load_config():
    try:
        with open(CONFIG_PATH) as f:
            data = json.load(f)
            return {**DEFAULT_CONFIG, **data}
    except Exception:
        return dict(DEFAULT_CONFIG)


def save_config(config):
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2)


def get_sources():
    result = run(["pactl", "list", "short", "sources"])
    sources = []
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            name = parts[1]
            if not name.endswith(".monitor"):
                sources.append(name)
    return sources


def get_sinks():
    result = run(["pactl", "list", "short", "sinks"])
    sinks = []
    for line in result.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2:
            sinks.append(parts[1])
    return sinks


def get_source_ports(source):
    result = run(["pw-link", "-o"])
    ports = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if line.startswith(f"{source}:"):
            ports.append(line.split(":", 1)[1])
    return ports


def get_sink_ports(sink):
    result = run(["pw-link", "-i"])
    ports = []
    for line in result.stdout.splitlines():
        line = line.strip()
        if line.startswith(f"{sink}:"):
            ports.append(line.split(":", 1)[1])
    return ports


def link_devices(mic, sink):
    src_ports = get_source_ports(mic)
    snk_ports = get_sink_ports(sink)
    if not src_ports or not snk_ports:
        return False
    capture = src_ports[0]
    for play in snk_ports:
        run(["pw-link", f"{mic}:{capture}", f"{sink}:{play}"])
    return True


def unlink_devices(mic, sink):
    src_ports = get_source_ports(mic)
    snk_ports = get_sink_ports(sink)
    if not src_ports or not snk_ports:
        return
    capture = src_ports[0]
    for play in snk_ports:
        run(["pw-link", "-d", f"{mic}:{capture}", f"{sink}:{play}"])


def is_linked(mic, sink):
    if not mic:
        return False
    result = run(["pw-link", "-l"])
    return mic in result.stdout


def set_volume(source, vol):
    run(["pactl", "set-source-volume", source, f"{int(vol)}%"])


def get_quantum():
    result = run(["pw-metadata", "-n", "settings"])
    for line in result.stdout.splitlines():
        if "clock.force-quantum" in line:
            m = re.search(r"value:'(\d+)'", line)
            if m:
                return int(m.group(1))
    return 0


def set_quantum(q):
    run(["pw-metadata", "-n", "settings", "0", "clock.force-quantum", str(q)])


def systemctl(action):
    run(["systemctl", "--user", action, "mic-monitor"])
