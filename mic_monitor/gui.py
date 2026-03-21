import wx
import threading
import time
import wx.lib.agw.gradientbutton as GB

from mic_monitor import core
from mic_monitor.audio import DynamicVolumeMonitor

BG      = "#1e1e2e"
SURFACE = "#313244"
FG      = "#cdd6f4"
MUTED   = "#6c7086"
ACCENT  = "#cba6f7"
GREEN   = "#a6e3a1"
RED     = "#f38ba8"
YELLOW  = "#f9e2af"

def col(hex_str):
    return wx.Colour(*bytes.fromhex(hex_str.lstrip("#")))


class LevelMeter(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent, size=(-1, 14))
        self._level = 0.0
        self.SetBackgroundColour(col(SURFACE))
        self.Bind(wx.EVT_PAINT, self._on_paint)

    def set_level(self, v):
        self._level = max(0.0, min(1.0, v))
        wx.CallAfter(self.Refresh)

    def _on_paint(self, _):
        dc = wx.PaintDC(self)
        w, h = self.GetSize()
        dc.SetBrush(wx.Brush(col(SURFACE)))
        dc.SetPen(wx.TRANSPARENT_PEN)
        dc.DrawRectangle(0, 0, w, h)
        fill = int(w * self._level)
        if fill > 0:
            if self._level < 0.6:
                c = col(GREEN)
            elif self._level < 0.85:
                c = col(YELLOW)
            else:
                c = col(RED)
            dc.SetBrush(wx.Brush(c))
            dc.DrawRectangle(0, 0, fill, h)


class SectionLabel(wx.StaticText):
    def __init__(self, parent, label):
        super().__init__(parent, label=label.upper())
        self.SetForegroundColour(col(MUTED))
        f = self.GetFont()
        f.SetPointSize(8)
        f.SetWeight(wx.FONTWEIGHT_BOLD)
        self.SetFont(f)


class MicMonitorFrame(wx.Frame):
    POLL_MS = 2000

    def __init__(self):
        super().__init__(
            None, title="Mic Monitor",
            size=(420, 560),
            style=wx.DEFAULT_FRAME_STYLE & ~(wx.RESIZE_BORDER | wx.MAXIMIZE_BOX),
        )
        self.config = core.load_config()
        self._dv = DynamicVolumeMonitor()
        self._dv.on_level = self._on_dv_level
        self._dv.on_volume = self._on_dv_vol
        self._building = True

        self.SetBackgroundColour(col(BG))
        self.Centre()
        self._build_ui()
        self._building = False
        self._apply_config()

        self._timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._poll, self._timer)
        self._timer.Start(self.POLL_MS)
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Show()

    def _label(self, parent, text, size=10, bold=False, color=FG):
        lbl = wx.StaticText(parent, label=text)
        lbl.SetForegroundColour(col(color))
        f = lbl.GetFont()
        f.SetPointSize(size)
        if bold:
            f.SetWeight(wx.FONTWEIGHT_BOLD)
        lbl.SetFont(f)
        return lbl

    def _divider(self, parent):
        line = wx.Panel(parent, size=(-1, 1))
        line.SetBackgroundColour(col(SURFACE))
        return line

    def _build_ui(self):
        panel = wx.Panel(self)
        panel.SetBackgroundColour(col(BG))
        root = wx.BoxSizer(wx.VERTICAL)
        P = 20

        title = self._label(panel, "🎙  Mic Monitor", size=16, bold=True, color=ACCENT)
        sub   = self._label(panel, "PipeWire sidetone controller", color=MUTED)
        root.Add(title, 0, wx.LEFT | wx.TOP, P)
        root.Add(sub,   0, wx.LEFT | wx.BOTTOM, P)
        root.Add(self._divider(panel), 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(12)

        root.Add(SectionLabel(panel, "Devices"), 0, wx.LEFT, P)
        root.AddSpacer(6)

        mic_row = wx.BoxSizer(wx.HORIZONTAL)
        mic_row.Add(self._label(panel, "Input"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.mic_choice = wx.Choice(panel)
        self.mic_choice.SetForegroundColour(col(FG))
        self.mic_choice.SetBackgroundColour(col(SURFACE))
        mic_row.Add(self.mic_choice, 1, wx.ALIGN_CENTER_VERTICAL)
        root.Add(mic_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(6)

        sink_row = wx.BoxSizer(wx.HORIZONTAL)
        sink_row.Add(self._label(panel, "Output"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.sink_choice = wx.Choice(panel)
        self.sink_choice.SetForegroundColour(col(FG))
        self.sink_choice.SetBackgroundColour(col(SURFACE))
        sink_row.Add(self.sink_choice, 1, wx.ALIGN_CENTER_VERTICAL)
        root.Add(sink_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(14)

        root.Add(self._divider(panel), 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(12)

        root.Add(SectionLabel(panel, "Monitoring"), 0, wx.LEFT, P)
        root.AddSpacer(6)

        mon_row = wx.BoxSizer(wx.HORIZONTAL)
        mon_row.Add(self._label(panel, "Active"), 1, wx.ALIGN_CENTER_VERTICAL)
        self.mon_toggle = wx.ToggleButton(panel, label="OFF", size=(60, 26))
        self._style_toggle(self.mon_toggle, False)
        mon_row.Add(self.mon_toggle, 0, wx.ALIGN_CENTER_VERTICAL)
        root.Add(mon_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(8)

        vol_row = wx.BoxSizer(wx.HORIZONTAL)
        vol_row.Add(self._label(panel, "Volume"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.vol_slider = wx.Slider(panel, value=100, minValue=0, maxValue=150)
        self.vol_val = self._label(panel, "100%", color=ACCENT)
        self.vol_val.SetMinSize((40, -1))
        vol_row.Add(self.vol_slider, 1, wx.ALIGN_CENTER_VERTICAL)
        vol_row.Add(self.vol_val,   0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 8)
        root.Add(vol_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(14)

        root.Add(self._divider(panel), 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(12)

        root.Add(SectionLabel(panel, "Dynamic Volume"), 0, wx.LEFT, P)
        root.AddSpacer(6)

        dv_row = wx.BoxSizer(wx.HORIZONTAL)
        dv_row.Add(self._label(panel, "Follow system audio"), 1, wx.ALIGN_CENTER_VERTICAL)
        self.dv_toggle = wx.ToggleButton(panel, label="OFF", size=(60, 26))
        self._style_toggle(self.dv_toggle, False)
        dv_row.Add(self.dv_toggle, 0, wx.ALIGN_CENTER_VERTICAL)
        root.Add(dv_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(8)

        sens_row = wx.BoxSizer(wx.HORIZONTAL)
        sens_row.Add(self._label(panel, "Sensitivity"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.sens_slider = wx.Slider(panel, value=100, minValue=0, maxValue=200)
        self.sens_val = self._label(panel, "1.0×", color=ACCENT)
        self.sens_val.SetMinSize((40, -1))
        sens_row.Add(self.sens_slider, 1, wx.ALIGN_CENTER_VERTICAL)
        sens_row.Add(self.sens_val,   0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, 8)
        root.Add(sens_row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(8)

        root.Add(self._label(panel, "System Level", color=MUTED), 0, wx.LEFT, P)
        root.AddSpacer(4)
        self.level_meter = LevelMeter(panel)
        root.Add(self.level_meter, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(14)

        root.Add(self._divider(panel), 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(12)

        root.Add(SectionLabel(panel, "Advanced"), 0, wx.LEFT, P)
        root.AddSpacer(6)

        q_row = wx.BoxSizer(wx.HORIZONTAL)
        q_row.Add(self._label(panel, "Quantum"), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        self.q_input = wx.SpinCtrl(panel, value="256", min=32, max=8192, initial=256)
        self.q_input.SetForegroundColour(col(FG))
        self.q_input.SetBackgroundColour(col(SURFACE))
        q_apply = wx.Button(panel, label="Apply", size=(60, 26))
        q_apply.SetForegroundColour(col(BG))
        q_apply.SetBackgroundColour(col(ACCENT))
        q_reset = wx.Button(panel, label="Reset", size=(60, 26))
        q_reset.SetForegroundColour(col(FG))
        q_reset.SetBackgroundColour(col(SURFACE))
        q_row.Add(self.q_input,  0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        q_row.Add(self._label(panel, "samples", color=MUTED), 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 10)
        q_row.Add(q_apply,  0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        q_row.Add(q_reset,  0, wx.ALIGN_CENTER_VERTICAL)
        root.Add(q_row, 0, wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(14)

        root.Add(self._divider(panel), 0, wx.EXPAND | wx.LEFT | wx.RIGHT, P)
        root.AddSpacer(10)

        self.status_lbl = self._label(panel, "● Inactive")
        root.Add(self.status_lbl, 0, wx.LEFT | wx.BOTTOM, P)

        panel.SetSizer(root)

        self.mic_choice.Bind(wx.EVT_CHOICE, self._on_device_change)
        self.sink_choice.Bind(wx.EVT_CHOICE, self._on_device_change)
        self.mon_toggle.Bind(wx.EVT_TOGGLEBUTTON, self._on_mon_toggle)
        self.vol_slider.Bind(wx.EVT_SLIDER, self._on_vol)
        self.dv_toggle.Bind(wx.EVT_TOGGLEBUTTON, self._on_dv_toggle)
        self.sens_slider.Bind(wx.EVT_SLIDER, self._on_sens)
        q_apply.Bind(wx.EVT_BUTTON, self._on_q_apply)
        q_reset.Bind(wx.EVT_BUTTON, self._on_q_reset)

    def _style_toggle(self, btn, active):
        if active:
            btn.SetLabel("ON")
            btn.SetBackgroundColour(col(ACCENT))
            btn.SetForegroundColour(col(BG))
        else:
            btn.SetLabel("OFF")
            btn.SetBackgroundColour(col(SURFACE))
            btn.SetForegroundColour(col(FG))
        btn.Refresh()

    def _apply_config(self):
        sources = core.get_sources()
        sinks   = core.get_sinks()

        self.mic_choice.SetItems(sources)
        self.sink_choice.SetItems(sinks)

        mic  = self.config.get("mic", "")
        sink = self.config.get("sink", "")
        if mic  in sources: self.mic_choice.SetSelection(sources.index(mic))
        if sink in sinks:   self.sink_choice.SetSelection(sinks.index(sink))

        vol = int(self.config.get("volume", 100))
        self.vol_slider.SetValue(vol)
        self.vol_val.SetLabel(f"{vol}%")

        sens = self.config.get("sensitivity", 1.0)
        self.sens_slider.SetValue(int(sens * 100))
        self.sens_val.SetLabel(f"{sens:.1f}×")

        q = core.get_quantum()
        if q: self.q_input.SetValue(q)

        active = core.is_linked(mic, sink)
        self.mon_toggle.SetValue(active)
        self._style_toggle(self.mon_toggle, active)
        self._update_status(active)

        if self.config.get("dynamic_volume") and active:
            self._start_dv()
            self.dv_toggle.SetValue(True)
            self._style_toggle(self.dv_toggle, True)

    def _sel_mic(self):
        items = self.mic_choice.GetItems()
        sel   = self.mic_choice.GetSelection()
        return items[sel] if sel != wx.NOT_FOUND else ""

    def _sel_sink(self):
        items = self.sink_choice.GetItems()
        sel   = self.sink_choice.GetSelection()
        return items[sel] if sel != wx.NOT_FOUND else ""

    def _on_device_change(self, _):
        if self._building:
            return
        self.config["mic"]  = self._sel_mic()
        self.config["sink"] = self._sel_sink()
        core.save_config(self.config)

    def _on_mon_toggle(self, _):
        active = self.mon_toggle.GetValue()
        self._style_toggle(self.mon_toggle, active)
        mic  = self._sel_mic()
        sink = self._sel_sink()
        self.config["mic"]  = mic
        self.config["sink"] = sink

        def do():
            if active:
                core.link_devices(mic, sink)
                core.systemctl("start")
            else:
                core.unlink_devices(mic, sink)
                core.systemctl("stop")
                self._stop_dv()
            wx.CallAfter(self._poll_now)

        threading.Thread(target=do, daemon=True).start()

    def _on_vol(self, _):
        vol = self.vol_slider.GetValue()
        self.vol_val.SetLabel(f"{vol}%")
        self.config["volume"] = vol
        core.save_config(self.config)
        mic = self._sel_mic()
        if mic:
            core.set_volume(mic, vol)
        self._dv.update_params(vol, self.config.get("sensitivity", 1.0))

    def _on_dv_toggle(self, _):
        active = self.dv_toggle.GetValue()
        self._style_toggle(self.dv_toggle, active)
        self.config["dynamic_volume"] = active
        core.save_config(self.config)
        if active:
            self._start_dv()
        else:
            self._stop_dv()
            core.set_volume(self._sel_mic(), self.config.get("volume", 100))
            self.level_meter.set_level(0)

    def _on_sens(self, _):
        sens = self.sens_slider.GetValue() / 100.0
        self.sens_val.SetLabel(f"{sens:.1f}×")
        self.config["sensitivity"] = sens
        core.save_config(self.config)
        self._dv.update_params(self.config.get("volume", 100), sens)

    def _on_q_apply(self, _):
        q = self.q_input.GetValue()
        self.config["quantum"] = q
        core.save_config(self.config)
        core.set_quantum(q)

    def _on_q_reset(self, _):
        self.q_input.SetValue(1024)
        self.config["quantum"] = 0
        core.save_config(self.config)
        core.set_quantum(0)

    def _start_dv(self):
        sink = self._sel_sink()
        mic  = self._sel_mic()
        if not sink or not mic:
            return
        monitor = f"{sink}.monitor"
        self._dv.start(monitor, mic,
                       self.config.get("volume", 100),
                       self.config.get("sensitivity", 1.0))

    def _stop_dv(self):
        self._dv.stop()

    def _on_dv_level(self, level):
        wx.CallAfter(self.level_meter.set_level, level)

    def _on_dv_vol(self, vol):
        wx.CallAfter(self.vol_val.SetLabel, f"{vol}%")

    def _poll(self, _):
        self._poll_now()

    def _poll_now(self):
        active = core.is_linked(self._sel_mic(), self._sel_sink())
        self.mon_toggle.SetValue(active)
        self._style_toggle(self.mon_toggle, active)
        self._update_status(active)

    def _update_status(self, active):
        if active:
            self.status_lbl.SetLabel("● Active – monitoring mic")
            self.status_lbl.SetForegroundColour(col(GREEN))
        else:
            self.status_lbl.SetLabel("● Inactive")
            self.status_lbl.SetForegroundColour(col(RED))
        self.status_lbl.Refresh()

    def _on_close(self, _):
        self._timer.Stop()
        self._stop_dv()
        self.Destroy()


def main():
    app = wx.App(False)
    MicMonitorFrame()
    app.MainLoop()
