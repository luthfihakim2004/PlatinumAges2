# MOONDROP Golden Ages 2 – EQ BLE Report

## Informasi

- Device: MOONDROP Golden Ages 2
- Interface: Bluetooth Low Energy (BLE)
- EQ Bands: 5
- Characteristic CMD: `00001101-d102-11e1-9b23-00025b00a5a5`
- Characteristic RESP: `00001102-d102-11e1-9b23-00025b00a5a5`
- EQ Read Command: `001d0a050000 - 001d0a050404` (format `00 1D 0A 05 <start> <end>`)
- EQ Write Command: `00 1D 0A 06 <i> <i> <master:2> <band:7>`

## Struktur Paket Response

Panjang paket response EQ adalah 43 byte:

| Offset | Length | Description |
| --- | --- | --- |
| 0–3 | 4 | Response identifier: 00 1D 0B 05 |
| 4–7 | 4 | Header + Master field |
| 8–14 | 7 | Band 1 (index 0) |
| 15–21 | 7 | Band 2 (index 1) |
| 22–28 | 7 | Band 3 (index 2) | 
| 29–35 | 7 | Band 4 (index 3) |
| 36–42 | 7 | Band 5 (index 4) |

*Masing-masing band menggunakan struktur data sepanjang 7 byte.*

## Struktur Paket Write

| Offset | Length | Description |
| --- | --- | --- |
| 0–1 | 2 | Vendor ID: `00 1D` |
| 2–3 | 2 | PDU Command |
| 4 | 1 | Start band index |
| 5 | 1 | End band index |
| 6-7 | 2 | Master field (From offset 6-7 packet RESP)  | 
| 8-14 | 7 | Encoded band data |

- **1 band/packet**: Dari pengujian, write ke banyak band (multi-band write) menyebabkan konfigurasi EQ error
- **Commit/Save behaviour**: Write ke band 1-4 hanya memodifikasi EQ (live preview?) tanpa menyimpan perubahan. Sedangkan write ke band 5 (index 4) memicu '`commit`' yang menyimpan EQ aktif ke flash.

## Struktur Data EQ Band

Sejauh yg diketahui:

| Byte | Length | Field | Encoding |
| --- | --- | --- | --- |
| 0–1 | 2 | Frequency | UInt16 Big Endian |
| 2–3 | 2 | Q Factor | UInt16 Big Endian |
| 4 | 1 | Unknown / Reserved | UInt8 |
| 5–6 | 2 | Gain | Int16 Big Endian |

 ### Frequency

Formula:

```
frequency = UInt16(bytes[0:2])

````
Ex:

| HEX | Frequency |
| --- | --- |
| 00 64 | 100 Hz |
| 00 C8 | 200 Hz | 
| 02 76 | 630 Hz |
| 0D E8 | 3560 Hz |
| 4E 20 | 20000 Hz |

### Q Factor

Formula:

```
Q = UInt16(bytes[2:4]) / 4096

```

Ex:

| Raw HEX | Raw Decimal | Q |
| --- | --- | --- |
| 10 00 | 4096 | 1.000 |
| 0B 5C | 2908 | 0.710 | 
| 0B 4F | 2895 | 0.707 |

### Gain

Formula:

```
Gain = Int16(bytes[5:7], signed=True) / 60

```

*Menggunakan skala 60 unit per dB, representasi dlm signed 16-bit integer.*

Example utk gain positif:

| Gain UI | Raw HEX | Raw Decimal |
| --- | --- | --- |
| 0 dB	| 00 00	| 0 |
| +1 dB	| 00 3C	| 60 |
| +2 dB	| 00 78	| 120 |
| +3 dB	| 00 B4	| 180 |

Example utk gain negatif:

| Gain UI | Raw HEX | Signed Decimal |
| --- | --- | --- |
| -1 dB | FF C4 | -60 |
| -2 dB | FF 88 | -120 |
| -3 dB | FF 4C | -180 |

## Contoh

- Band : 2
- Frequency: 200 Hz
- Q: 0.710

| Gain Setting | Raw HEX |
| --- | --- |
| 0 dB | 00 C8 0B 5C 00 00 00 |
| +1 dB | 00 C8 0B 5C 00 00 3C |
| +3 dB | 00 C8 0B 5C 00 00 B4 |

## Contoh Implementasi

Decoder gain:

```
gain_raw = int.from_bytes(
    b[5:7],
    "big",
    signed=True
)

gain = gain_raw / 60.0
```

Decoder Q:

```
q_raw = int.from_bytes(b[2:4], "big")
q = q_raw / 4096.0
```

Decoder frequency:

```
freq = int.from_bytes(b[0:2], "big")
```

## More works

- Fungsi byte ke-4 pada setiap band (filter type, flag, atau parameter internal DSP?)
- Fungsi byte pada offset 4-7 pada paket RESP(?)
- User defined EQ terpisah dari stock EQ preset(?)
