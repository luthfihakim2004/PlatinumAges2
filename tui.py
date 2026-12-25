#!/usr/bin/env python3
"""MOONDROP Golden Ages 2 controller. Needs: textual, bleak."""
import asyncio
import json
import time

from bleak import BleakClient
from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.widgets import Button, DataTable, Footer, Header, Input, Label, Static

ADDR = "[LE Address]"
CMD = "00001101-d102-11e1-9b23-00025b00a5a5"
RESP = "00001102-d102-11e1-9b23-00025b00a5a5"

# feature IDs
EQ, AC, BATT, GAIN = 5, 8, 13, 15
# amp gain level codes (read from the device: order is reversed)
GAINS = {"Low": 2, "Middle": 1, "High": 0}
# name: (SET code, GET code)
ANC = {"Off": (1, 0), "NC": (2, 1), "Transparency": (4, 2), "Anti-wind": (3, 3)}
PRESETS = {"Pop": 0x00, "Reference": 0x01, "Monitor": 0x02, "Custom": 0x3F}
# byte4 (filter type). NEVER add values: 5 and 13 caused explosive noise.
TYPES = {0: "Peak", 1: "Low-pass?", 2: "High-pass?"}
LIMITS = {"freq": (20, 20000), "q": (0.25, 10), "gain": (-12, 10)}


def decode(b):
    return {
        "freq": int.from_bytes(b[0:2], "big"),
        "q": round(int.from_bytes(b[2:4], "big") / 4096, 4),
        "byte4": b[4],
        "gain": round(int.from_bytes(b[5:7], "big", signed=True) / 60, 2),
    }


def encode(v):
    return (
        round(v["freq"]).to_bytes(2, "big")
        + round(v["q"] * 4096).to_bytes(2, "big")
        + bytes([v["byte4"]])
        + round(v["gain"] * 60).to_bytes(2, "big", signed=True)
    )


class GA2(App):
    TITLE = "GA2 Control"
    CSS = """
    Horizontal { height: auto; margin-bottom: 1; }
    Label { width: 8; padding-top: 1; }
    Button { margin-right: 1; min-width: 10; }
    Input { width: 16; margin-right: 1; }
    DataTable { height: 8; }
    #status { padding: 0 1; margin-bottom: 1; }
    """
    BINDINGS = [
        ("p", "preview", "Preview"),
        ("s", "save", "Save"),
        ("r", "revert", "Revert"),
        ("b", "backup", "Backup"),
        ("f5", "reload", "Reload"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self):
        super().__init__()
        self.client = BleakClient(ADDR)
        self.rx = asyncio.Queue()
        self.ble_lock = asyncio.Lock()
        self.ready = False
        self.preset = self.anc = self.level = None
        self.battery = "?"
        self.master = b""
        self.saved, self.live, self.staged = [], [], []

    def compose(self) -> ComposeResult:
        yield Header()
        yield Static("Connecting...", id="status")
        with Horizontal():
            yield Label("ANC")
            for i, name in enumerate(ANC):
                yield Button(name, id=f"anc-{i}")
        with Horizontal():
            yield Label("Preset")
            for i, name in enumerate(PRESETS):
                yield Button(name, id=f"pre-{i}")
        with Horizontal():
            yield Label("Gain")
            for i, name in enumerate(GAINS):
                yield Button(name, id=f"gn-{i}")
        yield DataTable(cursor_type="row")
        with Horizontal():
            yield Input(placeholder="freq Hz", id="freq")
            yield Input(placeholder="Q", id="q")
            yield Input(placeholder="gain dB", id="gain")
            yield Button("Stage edit", id="stage")
            yield Button("Cycle type", id="type")
        yield Footer()

    def on_mount(self):
        self.query_one(DataTable).add_columns("Band", "Type", "Freq", "Q", "Gain", "State")
        self.guard(self.connect())

    async def on_unmount(self):
        if self.client.is_connected:
            await self.client.disconnect()

    # ---------- BLE ----------
    def guard(self, coro):
        """Run one BLE operation at a time and report errors."""
        async def run():
            async with self.ble_lock:
                try:
                    await coro
                except Exception as e:
                    self.notify(f"{type(e).__name__}: {e}", severity="error", timeout=8)
                self.redraw()
        self.run_worker(run())

    async def send(self, feature, command, payload=b""):
        head = bytes([0, 0x1D]) + (feature << 9 | command).to_bytes(2, "big")
        await self.client.write_gatt_char(CMD, head + payload)

    async def ask(self, feature, command, payload=b""):
        while not self.rx.empty():
            self.rx.get_nowait()
        await self.send(feature, command, payload)
        ok = (feature << 9 | 0x100 | command).to_bytes(2, "big")
        err = (feature << 9 | 0x180 | command).to_bytes(2, "big")
        async with asyncio.timeout(5):
            while True:
                r = await self.rx.get()
                if r[2:4] == err:
                    raise RuntimeError("Device error: " + r.hex(" "))
                if r[2:4] == ok:
                    return r[4:]

    async def read_eq(self):
        p = await self.ask(EQ, 5, b"\x00\x04")
        if len(p) != 39:
            raise RuntimeError(f"Bad EQ reply ({len(p)} bytes)")
        self.master = p[2:4]
        return [p[4 + i * 7: 11 + i * 7] for i in range(5)]

    async def write_band(self, i, band):
        # One band per packet. Writing band 5 also saves to flash.
        self.check_safe([band])
        await self.send(EQ, 6, bytes([i, i]) + self.master + band)
        await asyncio.sleep(0.5)

    def check_safe(self, bands):
        if any(b[4] not in TYPES for b in bands):
            raise RuntimeError("Unsafe filter type. Keep earbuds out and "
                               "restore with: peq-test.py load backup.json")

    async def read_state(self):
        self.preset = (await self.ask(EQ, 2))[0]
        self.anc = (await self.ask(AC, 3))[0]
        self.level = (await self.ask(GAIN, 1))[0]
        try:
            p = await self.ask(BATT, 1, b"\x01\x02")
            if len(p) == 4 and p[0] == 1 and p[2] == 2:
                self.battery = f"L {p[1]}%  R {p[3]}%"
            else:
                self.battery = "raw " + p.hex(" ")
        except (TimeoutError, RuntimeError):
            self.battery = "?"

    async def connect(self):
        await self.client.connect()
        await self.client.start_notify(RESP, lambda _, d: self.rx.put_nowait(bytes(d)))
        await self.read_state()
        self.live = await self.read_eq()
        self.saved, self.staged = list(self.live), list(self.live)
        self.ready = True
        if any(b[4] not in TYPES for b in self.live):
            self.notify("UNSAFE filter type on device! Take the earbuds out.",
                        severity="error", timeout=30)
        else:
            self.write_backup()

    async def reload(self):
        await self.read_state()
        self.live = await self.read_eq()
        self.staged = list(self.live)

    # ---------- display ----------
    def redraw(self):
        if not self.ready:
            return
        anc = next((n for n, (_, g) in ANC.items() if g == self.anc), "?")
        pre = next((n for n, v in PRESETS.items() if v == self.preset), f"{self.preset:02x}")
        link = "Connected" if self.client.is_connected else "DISCONNECTED"
        self.query_one("#status", Static).update(
            f"{link} | Battery {self.battery} | ANC {anc} | "
            f"Preset {pre}")
        for i, name in enumerate(ANC):
            self.query_one(f"#anc-{i}", Button).variant = "primary" if name == anc else "default"
        for i, name in enumerate(PRESETS):
            self.query_one(f"#pre-{i}", Button).variant = "primary" if name == pre else "default"
        for i, code in enumerate(GAINS.values()):
            self.query_one(f"#gn-{i}", Button).variant = "primary" if code == self.level else "default"
        table = self.query_one(DataTable)
        row = table.cursor_row
        table.clear()
        for i, band in enumerate(self.staged):
            v = decode(band)
            state = ("staged" if band != self.live[i]
                     else "unsaved" if band != self.saved[i] else "")
            table.add_row(str(i + 1), TYPES.get(v["byte4"], f"UNSAFE {v['byte4']}"), str(v["freq"]), f"{v['q']:.3f}",
                          f"{v['gain']:+.1f}", state)
        table.move_cursor(row=row)

    def on_data_table_row_highlighted(self, event):
        if self.ready and 0 <= event.cursor_row < len(self.staged):
            v = decode(self.staged[event.cursor_row])
            for key in LIMITS:
                self.query_one(f"#{key}", Input).value = f"{v[key]:g}"

    # ---------- input ----------
    def on_button_pressed(self, event):
        bid = event.button.id
        if not self.ready:
            return
        if bid == "stage":
            self.stage()
        elif bid == "type":
            self.cycle_type()
        elif bid.startswith("gn-"):
            code = list(GAINS.values())[int(bid[3:])]
            if self.level is not None and code < self.level:
                self.notify("Higher gain: check your volume", severity="warning")
            self.guard(self.change(GAIN, 2, code))
        elif bid.startswith("anc-"):
            code = list(ANC.values())[int(bid[4:])][0]
            self.guard(self.change(AC, 4, code))
        else:
            code = list(PRESETS.values())[int(bid[4:])]
            if code == PRESETS["Custom"] and any(b[4] not in TYPES for b in self.live):
                self.notify("Custom has an unsafe filter type", severity="error")
                return
            self.guard(self.change(EQ, 3, code))

    async def change(self, feature, command, code):
        await self.send(feature, command, bytes([code]))
        await asyncio.sleep(0.5)
        await self.read_state()

    def on_input_submitted(self):
        self.stage()

    def can_edit(self):
        if self.ready and self.preset == PRESETS["Custom"]:
            return True
        self.notify("Select the Custom preset first", severity="warning")
        return False

    def cycle_type(self):
        if not self.can_edit():
            return
        i = self.query_one(DataTable).cursor_row
        v = decode(self.staged[i])
        v["byte4"] = (v["byte4"] + 1) % 3 if v["byte4"] in TYPES else 0
        self.staged[i] = encode(v)
        self.redraw()

    def stage(self):
        if not self.can_edit():
            return
        i = self.query_one(DataTable).cursor_row
        old = decode(self.staged[i])
        v = dict(old)
        try:
            for key, (lo, hi) in LIMITS.items():
                text = self.query_one(f"#{key}", Input).value
                if text == f"{old[key]:g}":
                    continue  # untouched values are kept exactly
                v[key] = float(text)
                if not lo <= v[key] <= hi:
                    raise ValueError(f"{key} must be {lo} to {hi}")
        except ValueError as e:
            self.notify(str(e), severity="error")
            return
        if v["gain"] > 3:
            self.notify("Large boost: may clip and get very loud. Lower the volume.",
                        severity="warning", timeout=8)
        self.staged[i] = encode(v)
        self.redraw()

    # ---------- EQ actions ----------
    async def apply(self, commit):
        target = list(self.staged)
        self.check_safe(target)  # before anything is written
        for i in range(4):
            if target[i] != self.live[i]:
                await self.write_band(i, target[i])
        if commit:
            await self.write_band(4, target[4])
        else:
            # Unsaved values only become audible after re-selecting Custom
            for pid in (PRESETS["Monitor"], PRESETS["Custom"]):
                await self.send(EQ, 3, bytes([pid]))
                await asyncio.sleep(0.5)
        now = await self.read_eq()
        expected = target if commit else target[:4] + [self.live[4]]
        self.live = now
        if now != expected:
            self.staged = list(now)
            raise RuntimeError("Readback mismatch. Check the EQ before listening!")
        if commit:
            self.saved = list(now)
            self.notify("Saved to earbuds")
        else:
            self.notify("Previewing bands 1-4 (not saved)")
            if target[4] != now[4]:
                self.notify("Band 5 only applies on Save", severity="warning")

    def action_preview(self):
        if self.can_edit():
            self.guard(self.apply(commit=False))

    def action_save(self):
        if self.can_edit():
            self.guard(self.apply(commit=True))

    def action_revert(self):
        if self.can_edit():
            self.staged = list(self.saved)
            self.guard(self.apply(commit=True))

    def write_backup(self):
        name = time.strftime("ga2-backup-%Y%m%d-%H%M%S.json")
        with open(name, "w") as f:
            json.dump([decode(b) for b in self.live], f, indent=2)
        self.notify(f"Backup: {name}")

    def action_backup(self):
        if self.ready:
            self.write_backup()

    def action_reload(self):
        if self.ready:
            self.guard(self.reload())


if __name__ == "__main__":
    GA2().run()
