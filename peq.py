import asyncio
import json
import sys
from bleak import BleakClient

ADDR = "REDACTED"                      # BLE address
CMD  = "00001101-d102-11e1-9b23-00025b00a5a5"   # CMD endpoint (host -> device)
RESP = "00001102-d102-11e1-9b23-00025b00a5a5"   # Responese endpoint (device -> host notif)

READ_CMD = bytes.fromhex("001d0a050004")        # Vendor ID + PDU + Payload (GAIA v3)
WRITE_DELAY = 0.5
READ_TIMEOUT = 5

USAGE = """peq-test.py show
peq-test.py set BAND [freq=HZ] [q=Q] [gain=DB] [byte4=N] [--preview]
peq-test.py load FILE [--preview]
peq-test.py save FILE      (backup to a JSON file)
peq-test.py commit         (save the live EQ to flash)"""


def decode(b):
    """Unpack the 7-byte BE band record into human-readable values"""
    return {
        "freq": int.from_bytes(b[0:2], "big"),
        "q": round(int.from_bytes(b[2:4], "big") / 4096, 4),
        "byte4": b[4],
        "gain": round(int.from_bytes(b[5:7], "big", signed=True) / 60, 2),
    }


def encode(old, v):
    """Pack band values back to 7 bytes + bound check"""
    new = (
        round(v["freq"]).to_bytes(2, "big")
        + round(v["q"] * 4096).to_bytes(2, "big")
        + bytes([int(v["byte4"])])
        + round(v["gain"] * 60).to_bytes(2, "big", signed=True)
    )
    # Unchanged bands are always accepted; only check edits
    if new != old and not (
        20 <= v["freq"] <= 20000
        and 0.25 <= v["q"] <= 10
        and -12 <= v["gain"] <= 3
    ):
        sys.exit(f"Out of range: {v}")
    return new


def show(bands):
    for i, b in enumerate(bands, 1):
        print(i, decode(b))


async def main(args):
    preview = "--preview" in args
    args = [a for a in args if a != "--preview"]
    needed = {"show": 1, "set": 3, "load": 2, "save": 2, "commit": 1}
    if not args or args[0] not in needed or len(args) < needed[args[0]]:
        sys.exit(USAGE)
    cmd = args[0]

    q = asyncio.Queue()

    async with BleakClient(ADDR) as c:
        # Subscribe to RESP to receive notifications
        await c.start_notify(RESP, lambda _, d: q.put_nowait(bytes(d)))

        async def read():
            while not q.empty():
                q.get_nowait()
            await c.write_gatt_char(CMD, READ_CMD)
            while True:
                r = await asyncio.wait_for(q.get(), READ_TIMEOUT)
                # Skip unrelated notifs
                if r[:4] == bytes.fromhex("001d0b05"):
                    if len(r) != 43:
                        sys.exit(f"Bad reply length: {len(r)}")
                    return r[6:8], [r[8 + i*7 : 15 + i*7] for i in range(5)]

        async def write_band(i, master, band):
            # One band per packet; long writes corrupt the EQ
            tx = bytes([0, 0x1d, 0x0a, 6, i, i]) + master + band
            await c.write_gatt_char(CMD, tx)
            await asyncio.sleep(WRITE_DELAY)

        master, bands = await read()

        if cmd == "show":
            show(bands)
            return

        if cmd == "save":
            with open(args[1], "w") as f:
                json.dump([decode(b) for b in bands], f, indent=2)
            print("Backup written to", args[1])
            return

        if cmd == "commit":
            # Re-writing band 5 (index 4) with its current bytes flushes RAM EQ to flash
            await write_band(4, master, bands[4])
            _, final = await read()
            show(final)
            print("Commit sent" if final == bands else "MISMATCH after commit")
            return

        new = list(bands)

        if cmd == "set":
            i = int(args[1]) - 1
            if not 0 <= i < 5:
                sys.exit("Band must be 1-5")
            v = decode(bands[i])
            for item in args[2:]:
                key, sep, val = item.partition("=")
                if not sep or key not in v:
                    sys.exit(USAGE)
                v[key] = int(val, 0) if key == "byte4" else float(val)
            new[i] = encode(bands[i], v)
        else:
            with open(args[1]) as f:
                profile = json.load(f)
            if len(profile) != 5:
                sys.exit("Profile needs 5 bands")
            new = [encode(b, v) for b, v in zip(bands, profile)]

        if preview and new[4] != bands[4]:
            sys.exit("Band 5 can't be previewed: writing it saves to flash")

        # Bands go in order 1-5, so a changed band 5 is written last
        changed = [i for i in range(5) if new[i] != bands[i]]
        for i in changed:
            await write_band(i, master, new[i])

        # Verify live state before flash commit
        _, current = await read()
        if current != new:
            show(current)
            sys.exit("READBACK MISMATCH, check the EQ before listening")

        if changed and not preview and 4 not in changed:
            await write_band(4, master, new[4])  # commit to flash
            _, current = await read()

        show(current)
        if current != new:
            sys.exit("MISMATCH after commit")
        if not changed:
            print("Nothing to change")
        else:
            print("Live only (not saved)" if preview else "Written and committed")


asyncio.run(main(sys.argv[1:]))
