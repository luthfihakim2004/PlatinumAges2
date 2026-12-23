# MOONDROP Golden Ages 2 – BLE Reverse Engineering Notes

> ⚠️ Experimental. Tested on only one physical unit. Use at your own risk. Back up your EQ settings before making changes.
>
> Injecting certain values into `byte4` (filter type) can produce **extremely loud, explosive sounds** (see [Filter Type](#filter-type-byte-4)).
>
> Do not experiment with unknown filter values while wearing the earbuds.

**Status:** ✅ Verified · 🟡 Suspected / verified by ear · ❓ Untested

## Connection

| Feature | Description |
|---|---|
| Transport | BLE GATT; use the correct **LE address** (`XX:XX:XX:XX:XX:XX`) |
| PUBLIC address | Used for Bluetooth audio (Classic Bluetooth) |
| Protocol | Qualcomm GAIA V3 |
| Service | `00001100-d102-11e1-9b23-00025b00a5a5` |
| CMD (write) | `00001101-d102-11e1-9b23-00025b00a5a5` |
| RESP (notify) | `00001102-d102-11e1-9b23-00025b00a5a5` |

The LE address can be discovered using nRF Connect by scanning for the device name `Moondrop Golden Ages 2`.

The GAIA service UUID is discovered through GATT service enumeration after connecting; it was not present in the captured advertising data.

The official app's connection method has not been conclusively established. An initial observation suggested a possible RFCOMM connection to the PUBLIC address, but this remains unverified. Available third-party GA2 documentation instead identifies BLE GATT as the transport.

## Tested Hardware & Software

| Item | Value |
|---|---|
| Product | MOONDROP Golden Ages 2 |
| Hardware Revision | Unknown |
| Firmware Version | 1.2.0 |
| Firmware Version Source | Official MOONDROP Application |
| Bluetooth Company ID | `0x0642` |
| Registered Company | Bluetrum Technology Co., Ltd. |
| BLE Transport | GATT |
| Host OS | Gentoo Linux |
| Python Version | 3.14.10 |
| BLE Library | Bleak 2.1.1 |
| Test Application | Custom Python BLE Controller |

### Firmware Identification

Firmware version `1.2.0` is displayed by the official MOONDROP application.

The version has not yet been independently retrieved through BLE GATT characteristics.

The standard Device Information Service (`0x180A`) was not discovered during GATT enumeration.

Hardware revision remains unknown.

## BLE Advertising Information

Captured using nRF Connect for Android.

| Field | Value |
|---|---|
| Device Type | LE only |
| Advertising Type | Legacy |
| Company Identifier | `0x0642` |
| Registered Company | Bluetrum Technology Co., Ltd. |
| Complete Local Name | Moondrop Golden Ages 2 |
| Service UUIDs | Not advertised |
| Service Data | Not present |
| Appearance | Not present |

### Raw Advertising Data

```text
03 FF 42 06
17 09 4D 6F 6F 6E 64 72 6F 70 20 47 6F 6C 64 65 6E 20 41 67 65 73 20 32
```

Decoded:
|Length|AD Type|Description|
|---|---|---|
| 03 | FF | Manufacturer Specific Data |
| 17 | 09 | Complete Local Name |

Manufacturer data:

- Company Identifier: `0x0642`
- Registered Company: Bluetrum Technology Co., Ltd.
- No additional manufacturer-spesific payload was observed.

### Additional GATT Services

Discovered using Python + Bleak.

| Service UUID | Characteristic UUID | Properties |
|---|---|---|
| `00001100-d102-11e1-9b23-00025b00a5a5` | `00001101-d102-11e1-9b23-00025b00a5a5` | Write |
| | `00001103-d102-11e1-9b23-00025b00a5a5` | Read, Write Without Response, Notify |
| | `00001102-d102-11e1-9b23-00025b00a5a5` | Read, Notify |
| `0000180f-0000-1000-8000-00805f9b34fb` | `00002a19-0000-1000-8000-00805f9b34fb` | Read, Notify |
| `0000ff10-0000-1000-8000-00805f9b34fb` | `0000fff1-0000-1000-8000-00805f9b34fb` | Write, Notify |
| `0000ff12-0000-1000-8000-00805f9b34fb` | `0000ff14-0000-1000-8000-00805f9b34fb` | Notify |
| | `0000ff13-0000-1000-8000-00805f9b34fb` | Write |
| | `0000ff15-0000-1000-8000-00805f9b34fb` | Read, Write Without Response |

Note: Two instances of the Battery Service (0x180F)
were reported during GATT discovery.

### Standard Battery Service (0x180F)

Two instances of the Battery Service were discovered
with the same UUID but different service handles.

Both expose the Battery Level characteristic (`0x2A19`).

| Instance | Service Handle | Characteristic Handle | Read Result |
|---|---:|---:|---|
| 1 | 1 | 2 | Empty (0 bytes) |
| 2 | 26 | 27 | `2E` (46%) |

Previous read of the second instance returned `33` (51%).

The physical battery component represented by each instance
has not yet been identified.

Both characteristics support `Read` and `Notify`.

### Vendor-Specific GATT Services

#### Service FF12

UUID: `0000ff12-0000-1000-8000-00805f9b34fb`

| Characteristic | Handle | Properties | Read Result |
|---|---:|---|---|
| `FF15` | 15 | Read, Write Without Response | Empty (0 bytes) |
| `FF14` | 12 | Notify | N/A |
| `FF13` | 10 | Write | N/A |

#### Service FF10

UUID: `0000ff10-0000-1000-8000-00805f9b34fb`

| Characteristic | Handle | Properties |
|---|---:|---|
| `FFF1` | 6 | Write, Notify |

The purpose and protocol of these vendor-specific
characteristics remain unknown.

### Device Information

The standard Device Information Service (`0x180A`)
was not found during GATT enumeration.

Firmware version `1.2.0` is reported by the official
MOONDROP application but has not been independently
retrieved through BLE GATT.

Hardware revision remains unknown.

## Packet Format

```text
[vendor 00 1D][command 2B BE][payload]

command = (feature << 9) | (type << 7) | id

type:
  0 = command
  1 = notification
  2 = response
  3 = error

Packet:
  Header:   2 bytes (00 1D)
  Command:  2 bytes (Big-endian)
  Payload:  Variable length

Command field:
  bits 15..9: Feature ID
  bits 8..7:  Message type
  bits 6..0:  Command ID
```

Features reported by the device (`00 1D 00 01`):

`0, 3, 5, 6, 8, 13, 14, 15, 16, 18, 20, 21, 22`

| Feature ID | Function |
| --- | --- |
| 0 | Basic |
| 5 | EQ (presets and custom EQ) |
| 8 | ANC (AudioCuration) |
| 13 | Battery |
| 15 | Gain |

The feature list above reflects observations from the tested unit.

## ANC (Feature 8) ✅

| Operation | TX | RX |
| --- | --- | --- |
| Read | `00 1D 10 03` | `00 1D 11 03 <mode>` |
| Write | `00 1D 10 04 <mode>` | — |

**SET and GET mode codes are different:**

| Mode | SET | GET |
| --- | --- | --- |
| Off | 1 | 0 |
| Noise Cancellation | 2 | 1 |
| Transparency | 4 | 2 |
| Anti-wind | 3 | 3 |

## Battery (Feature 13) ❓

Query:

`00 1D 1A 01 01 02`

The payload requests the left and right earbud battery levels (`1` = left, `2` = right).

The response format has not yet been fully verified.

## Gain (Feature 15) ✅

| Operation | TX | RX | Status |
| --- | --- | --- | --- |
| Read | `00 1D 1E 01` | `00 1D 1F 01 <level>` | ✅ |
| Write | `00 1D 1E 02 <level>` | - | ✅ |

Level codes: **Low = 2, Middle = 1, High = 0** (reversed order).

## EQ Presets (Feature 5) ✅

| Operation | TX | RX |
| --- | --- | --- |
| EQ status | `00 1D 0A 00` | `00 1D 0B 00 01` |
| List presets | `00 1D 0A 01` | `00 1D 0B 01 06 00 01 02 03 04 3F` |
| Active preset | `00 1D 0A 02` | `00 1D 0B 02 <id>` |
| Select preset | `00 1D 0A 03 <id>` | — |
| Custom band count | `00 1D 0A 04` | `00 1D 0B 04 05` |

| ID | Preset |
| --- | --- |
| `00` | Pop |
| `01` | Reference |
| `02` | Monitor |
| `03`, `04` | Unknown ❓ |
| `3F` | Custom (5-band user EQ) |

Preset selections persist across restarts (stored in internal flash memory).

Custom EQ is stored separately from the stock presets. The EQ read command only returns the user-defined custom EQ parameters; stock preset EQ parameters cannot be read through this command.

## Custom EQ

### Response Structure

| Component | Length |
| --- | --- |
| GAIA header | 4 bytes |
| Payload | 39 bytes |
| Complete response | 43 bytes |

### Read ✅

TX:

`00 1D 0A 05 00 04`

Regardless of the requested index range, the device always returns all five bands.

The complete response packet is **43 bytes**:

| Offset | Length | Description |
| --- | --- | --- |
| 0–3 | 4 | `00 1D 0B 05` |
| 4 | 1 | Start band |
| 5 | 1 | End band |
| 6–7 | 2 | Master field (possibly pre-gain) 🟡 |
| 8–42 | 35 | Bands 1–5 (5 × 7 bytes) |

The 39-byte payload excludes the four-byte GAIA packet header.

### Write ✅

```text
00 1D 0A 06 <i> <i> <master:2> <band:7>
```

One band per packet. Total packet length: **15 bytes** (`i = 0..4`).

- **One band per packet is recommended.** A previous multi-band write experiment using a 40-byte packet corrupted the EQ after approximately byte 20, and the corrupted values were also persisted. The exact framing and cause of this behavior still need further investigation. One possible explanation is a default BLE packet-size limitation 🟡.
- No response has been observed after a write command. Always perform a read-back to verify the result.

### Apply & Commit ✅

| Operation | Effect |
| --- | --- |
| Write bands 1–4 | Changes are stored temporarily (live), but are **not yet audible** (not applied). They are lost after a restart if not committed. |
| Select a stock EQ preset, then switch back to Custom | The changes become audible (preview behavior ❓), without being saved to flash. |
| Write band 5 (index 4) | **Commit:** the entire custom EQ configuration is saved to internal flash. |

To save without changing band 5, write band 5 again using its existing values.

Band 5 cannot be previewed independently.

Avoid unnecessary commits. Flash memory has a finite write endurance, although the actual endurance of this device has not been measured 🟡.

### Band Structure (7 bytes)

| Byte | Field | Encoding |
| --- | --- | --- |
| 0–1 | Frequency | UInt16 BE, Hz |
| 2–3 | Q | UInt16 BE / 4096 |
| 4 | Filter type 🟡 | UInt8 |
| 5–6 | Gain | Int16 BE / 60, dB |

Example:

`00 C8 0B 5C 00 00 3C`

Decodes as:

- Frequency: 200 Hz
- Q: 0.710
- Filter type: 0
- Gain: +1 dB

#### Gain Encoding Examples

| Gain | HEX | Gain | HEX |
| --- | --- | --- | --- |
| +1 dB | `00 3C` | -1 dB | `FF C4` |
| +2 dB | `00 78` | -2 dB | `FF 88` |
| +3 dB | `00 B4` | -3 dB | `FF 4C` |

Gain values are not restricted by the official application, and values up to **+10 dB** have been tested.

Be careful about clipping and excessive listening volume.

### Filter Type (Byte 4)

| Value | Observed behavior |
| --- | --- |
| 0 | Peak / standard filter 🟡 |
| 1 | Low-pass 🟡 |
| 2 | High-pass 🟡 |
| 5, 13 | ☠️ **Extremely loud explosive noise. Never use.** |
| Others | Unknown. Do not experiment with earbuds in your ears. |

The filter type identifications for values 0, 1, and 2 are preliminary and should be confirmed through frequency-response measurements.

### Master Field / Pre-gain

This field can be written (using bytes 6–7 of the write packet) and read back.

However, changing its value produced no audible difference in testing, including at -12 dB 🟡.

Do not rely on this field to prevent clipping.

Changing the input gain selection does not modify this field.

Its actual purpose remains unknown.

## LDAC

The custom five-band PEQ remains functional while LDAC is active (verified through listening tests), even though the official application does not allow custom EQ editing in this configuration.

## Methodology and Notes

- **Python + Bleak:** Used for protocol probing and command injection.
- **HCI snoop:** The Bluetooth snoop data extracted from an Android bug report only contained a summarized `btsnooz` representation, with truncated packet payloads.
- **logcat:** Revealed application commands that timed out, including EQ write operations (`feature=0005, command=0006`).
- **blutter:** Analysis failed because the application uses Dart 3.15 beta and the process exhausted available memory (OOM).

## Remaining Work

- [ ] Decode the battery response.
- [ ] Identify presets `03` and `04`.
- [ ] Investigate other filter types (using microphone measurements, **never by listening with the earbuds in your ears**).
- [ ] Explore the combination of `Custom EQ = Monitor + external PEQ` (target: IEF Neutral 2023). Measure Monitor against flat Custom EQ in REW, then fit the difference using five PEQ bands.

## References

- FxxkMoondrop – Protocol adaptation notes for MOONDROP devices.
- [PuddingPods](https://github.com/lingbai-rong/PuddingPods)

### Corrections to FxxkMoondrop Notes

Based on observations from this particular Golden Ages 2 unit:

- GA2 ANC uses **feature 8 (AudioCuration)**, not ANC V2 (feature 32).
- GA2 **does expose gain control (feature 15)** on the tested unit.

These findings may vary across firmware revisions or hardware configurations.
