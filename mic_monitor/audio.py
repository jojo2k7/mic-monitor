import subprocess
import threading
import struct
import math
import time


class DynamicVolumeMonitor:
    CHUNK_SAMPLES = 4800
    RATE = 48000
    SMOOTH = 0.15

    def __init__(self):
        self._thread = None
        self._stop = threading.Event()
        self.sink_monitor = ""
        self.mic_source = ""
        self.base_volume = 100
        self.sensitivity = 1.0
        self.on_level = None
        self.on_volume = None
        self._current_vol = 100.0

    def start(self, sink_monitor, mic_source, base_volume, sensitivity):
        self.stop()
        self.sink_monitor = sink_monitor
        self.mic_source = mic_source
        self.base_volume = base_volume
        self.sensitivity = sensitivity
        self._current_vol = float(base_volume)
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None

    def update_params(self, base_volume, sensitivity):
        self.base_volume = base_volume
        self.sensitivity = sensitivity

    def _loop(self):
        cmd = [
            "pw-record",
            "--target", self.sink_monitor,
            "--format", "s16",
            "--rate", str(self.RATE),
            "--channels", "1",
            "-",
        ]
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                bufsize=0,
            )
        except FileNotFoundError:
            return

        chunk_bytes = self.CHUNK_SAMPLES * 2

        try:
            while not self._stop.is_set():
                data = proc.stdout.read(chunk_bytes)
                if not data or len(data) < 2:
                    time.sleep(0.05)
                    continue

                n = len(data) // 2
                samples = struct.unpack_from(f"{n}h", data)
                rms = math.sqrt(sum(s * s for s in samples) / n) / 32768.0
                rms = max(rms, 1e-9)

                rms_db = 20 * math.log10(rms)
                normalized = max(0.0, min(1.0, (rms_db + 60) / 60))

                max_boost = 50 * self.sensitivity
                target = self.base_volume + normalized * max_boost
                target = min(150.0, max(0.0, target))

                self._current_vol += self.SMOOTH * (target - self._current_vol)

                subprocess.run(
                    ["pactl", "set-source-volume", self.mic_source,
                     f"{int(self._current_vol)}%"],
                    capture_output=True,
                )

                if self.on_level:
                    self.on_level(normalized)
                if self.on_volume:
                    self.on_volume(int(self._current_vol))
        finally:
            try:
                proc.terminate()
                proc.wait(timeout=1)
            except Exception:
                pass
