# MOONDROP Golden Ages 2 – Catatan Reverse Engineering BLE

> ⚠️ Eksperimental. Hanya diuji pada satu unit fisik. Gunakan dengan risiko sendiri. Backup pengaturan EQ sebelum melakukan perubahan.
>
> Injeksi nilai tertentu ke `byte4` (tipe filter) dapat menghasilkan **suara yang sangat keras seperti ledakan** (lihat [Tipe Filter](#tipe-filter-byte-4)).
>
> Jangan bereksperimen dengan nilai filter yang tidak dikenal saat sedang memakai TWS/earbud.

**Status:** ✅ Terverifikasi · 🟡 Diduga / diverifikasi melalui pendengaran · ❓ Belum diuji

## Koneksi

| Fitur | Deskripsi |
|---|---|
| Transport | BLE GATT; gunakan **alamat LE** yang sesuai `XX:XX:XX:XX:XX:XX` |
| Alamat PUBLIC | Digunakan untuk audio Bluetooth (Classic Bluetooth) |
| Protokol | Qualcomm GAIA V3 |
| Service | `00001100-d102-11e1-9b23-00025b00a5a5` |
| CMD (write) | `00001101-d102-11e1-9b23-00025b00a5a5` |
| RESP (notify) | `00001102-d102-11e1-9b23-00025b00a5a5` |

Alamat LE dapat ditemukan melalui nRF Connect dengan nama perangkat `Moondrop Golden Ages 2`.

UUID layanan GAIA ditemukan melalui enumerasi layanan GATT setelah connect; UUID tersebut tidak muncul dalam data advertising yang ditangkap.

Metode koneksi aplikasi resmi belum ditetapkan secara definitif. Observasi awal menunjukkan kemungkinan koneksi RFCOMM ke alamat PUBLIC, tetapi masih belum terverifikasi. Dokumentasi pihak ketiga GA2 yang tersedia justru mengidentifikasi BLE GATT sebagai transport.

## Tested Hardware & Software

| Item | Nilai |
|---|---|
| Produk | MOONDROP Golden Ages 2 |
| Revisi Perangkat Keras | Tidak diketahui |
| Versi Firmware | 1.2.0 |
| Sumber Versi Firmware | Aplikasi Resmi MOONDROP |
| Bluetooth Company ID | `0x0642` |
| Perusahaan Terdaftar | Bluetrum Technology Co., Ltd. |
| Transport BLE | GATT |
| Host OS | Gentoo Linux |
| Versi Python | 3.14.10 |
| Library BLE | Bleak 2.1.1 |
| Aplikasi Uji | Custom Python BLE Controller |

### Identifikasi Firmware

Versi firmware `1.2.0` ditampilkan oleh aplikasi resmi MOONDROP.

Versi tersebut belum berhasil diambil secara independen melalui characteristic BLE GATT.

Layanan Device Information standar `0x180A` tidak ditemukan selama enumerasi GATT.

Revisi perangkat keras masih belum diketahui.

## Informasi Advertising BLE

Ditangkap menggunakan nRF Connect untuk Android.

| Field | Nilai |
|---|---|
| Tipe Perangkat | LE only |
| Tipe Advertising | Legacy |
| Company Identifier | `0x0642` |
| Perusahaan Terdaftar | Bluetrum Technology Co., Ltd. |
| Complete Local Name | Moondrop Golden Ages 2 |
| Service UUIDs | Tidak diiklankan |
| Service Data | Tidak ada |
| Appearance | Tidak ada |

### Raw Data Advertising

```text
03 FF 42 06
17 09 4D 6F 6F 6E 64 72 6F 70 20 47 6F 6C 64 65 6E 20 41 67 65 73 20 32
```

Didekode:
|Length|AD Type|Deskripsi|
|---|---|---|
| 03 | FF | Manufacturer Specific Data |
| 17 | 09 | Complete Local Name |

Data manufacturer:

- Company Identifier: `0x0642`
- Perusahaan Terdaftar: Bluetrum Technology Co., Ltd.
- Tidak ada data manufacturer-specific tambahan yang diobservasi.

### Layanan GATT Tambahan

Ditemukan menggunakan Python + Bleak.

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

Catatan: Dua instance dari Battery Service (0x180F)
muncul selama discovery GATT.

### Standard Battery Service (0x180F)

Dua instance dari Battery Service ditemukan
dengan UUID yang sama tetapi service handle berbeda.

Keduanya mengekspos characteristic Battery Level `0x2A19`.

| Instance | Service Handle | Characteristic Handle | Hasil Baca |
|---|---:|---:|---|
| 1 | 1 | 2 | Kosong (0 byte) |
| 2 | 26 | 27 | `2E` (46%) |

Pembacaan sebelumnya pada instance kedua mengembalikan `33` (51%).

Komponen baterai fisik yang direpresentasikan oleh masing-masing instance
belum diidentifikasi.

Kedua characteristic mendukung `Read` dan `Notify`.

### Layanan GATT Vendor-Specific

#### Service FF12

UUID: `0000ff12-0000-1000-8000-00805f9b34fb`

| Characteristic | Handle | Properties | Hasil Baca |
|---|---:|---|---|
| `FF15` | 15 | Read, Write Without Response | Kosong (0 byte) |
| `FF14` | 12 | Notify | N/A |
| `FF13` | 10 | Write | N/A |

#### Service FF10

UUID: `0000ff10-0000-1000-8000-00805f9b34fb`

| Characteristic | Handle | Properties |
|---|---:|---|
| `FFF1` | 6 | Write, Notify |

Tujuan dan protokol dari characteristic vendor-specific ini
masih belum diketahui.

### Informasi Perangkat

Layanan Device Information standar `0x180A`
tidak ditemukan selama enumerasi GATT.

Versi firmware `1.2.0` dilaporkan oleh aplikasi resmi
MOONDROP tetapi belum berhasil diketahui secara independen
melalui BLE GATT.

Versi revisi perangkat keras masih belum diketahui.

## Format Paket

```text
[vendor 00 1D][command 2B BE][payload]

command = (feature << 9) | (type << 7) | id

type:
  0 = command
  1 = notification
  2 = response
  3 = error

Packet:
  Header:   2 byte (00 1D)
  Command:  2 byte (Big-endian)
  Payload:  Panjang variabel

Command field:
  bits 15..9: Feature ID
  bits 8..7:  Message type
  bits 6..0:  Command ID
```

Fitur yang dilaporkan oleh perangkat `00 1D 00 01`):

`0, 3, 5, 6, 8, 13, 14, 15, 16, 18, 20, 21, 22`

| Feature ID | Fungsi |
| --- | --- |
| 0 | Basic |
| 5 | EQ (preset dan custom EQ) |
| 8 | ANC (AudioCuration) |
| 13 | Battery |
| 15 | Gain |

Daftar fitur di atas mencerminkan observasi dari unit yang diuji.

## ANC (Feature 8) ✅

| Operasi | TX | RX |
| --- | --- | --- |
| Read | `00 1D 10 03` | `00 1D 11 03 <mode>` |
| Write | `00 1D 10 04 <mode>` | — |

**Kode mode SET dan GET berbeda:**

| Mode | SET | GET |
| --- | --- | --- |
| Off | 1 | 0 |
| Noise Cancellation | 2 | 1 |
| Transparency | 4 | 2 |
| Anti-wind | 3 | 3 |

## Battery (Feature 13) ❓

Query:

`00 1D 1A 01 01 02`

Payload meminta level baterai earbud kiri dan kanan (`1` = kiri, `2` = kanan).

Format respons belum sepenuhnya terverifikasi.

## Gain (Feature 15) ✅

| Operasi | TX | RX | Status |
| --- | --- | --- | --- |
| Read | `00 1D 1E 01` | `00 1D 1F 01 <level>` | ✅ |
| Write | `00 1D 1E 02 <level>` | - | ✅ |

Kode level: **Low = 2, Middle = 1, High = 0** (urutan terbalik).

## EQ Presets (Feature 5) ✅

| Operasi | TX | RX |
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
| `03`, `04` | Tidak diketahui ❓ |
| `3F` | Custom (5-band user EQ) |

Pemilihan preset persisten setelah restart (disimpan di memori flash internal).

Custom EQ tersimpan secara terpisah dari stock EQ preset bawaan. Read pada EQ hanya mengembalikan parameter custom EQ yang diatur pengguna; parameter EQ preset bawaan tidak dapat dibaca melalui perintah ini.

## Custom EQ

### Struktur Respons

| Komponen | Panjang |
| --- | --- |
| GAIA header | 4 byte |
| Payload | 39 byte |
| Respons lengkap | 43 byte |

### Read ✅

TX:

`00 1D 0A 05 00 04`

Terlepas dari rentang indeks yang diminta, perangkat selalu mengembalikan kelima band.

Paket respons lengkap berukuran **43 byte**:

| Offset | Panjang | Deskripsi |
| --- | --- | --- |
| 0–3 | 4 | `00 1D 0B 05` |
| 4 | 1 | Start band |
| 5 | 1 | End band |
| 6–7 | 2 | Master field (mungkin pre-gain) 🟡 |
| 8–42 | 35 | Band 1–5 (5 × 7 byte) |

Payload 39 byte tidak termasuk header paket GAIA 4 byte.

### Write ✅

```text
00 1D 0A 06 <i> <i> <master:2> <band:7>
```

Satu band per paket. Total panjang paket: **15 byte** (`i = 0..4`).

- **Disarankan satu band per paket**: Eksperimen write multi-band sebelumnya menggunakan paket 40 byte merusak EQ setelah sekitar byte 20, dan nilai yang rusak juga bersifat persisten. Framing yang tepat dan penyebab perilaku ini masih perlu diselidiki lebih lanjut. Kemungkinannya adalah batasan ukuran paket BLE default 🟡.
- Tidak ada respons yang diamati setelah perintah write. Selalu lakukan read-back untuk memverifikasi hasilnya.

### Apply & Commit ✅

| Operasi | Efek |
| --- | --- |
| Write band 1–4 | Perubahan disimpan sementara (live), tetapi **belum terdengar** (belum diterapkan). Perubahan hilang setelah restart jika tidak di-commit. |
| Pilih preset EQ bawaan, lalu kembali ke Custom | Perubahan menjadi terdengar (perilaku preview ❓), tanpa disimpan ke flash. |
| Write band 5 (index 4) | **Commit:** seluruh konfigurasi custom EQ disimpan ke memori flash internal. |

Untuk menyimpan tanpa mengubah band 5, tulis ulang band 5 menggunakan nilai yang sudah ada.

Band 5 tidak dapat di-preview secara independen.

Hindari commit yang tidak perlu. Memori flash memiliki daya tahan tulis terbatas, meskipun daya tahan aktual perangkat ini belum diukur 🟡.

### Struktur Band (7 byte)

| Byte | Field | Encoding |
| --- | --- | --- |
| 0–1 | Frequency | UInt16 BE, Hz |
| 2–3 | Q | UInt16 BE / 4096 |
| 4 | Filter type 🟡 | UInt8 |
| 5–6 | Gain | Int16 BE / 60, dB |

Contoh:

`00 C8 0B 5C 00 00 3C`

Didekode sebagai:

- Frequency: 200 Hz
- Q: 0.710
- Filter type: 0
- Gain: +1 dB

#### Contoh Encoding Gain

| Gain | HEX | Gain | HEX |
| --- | --- | --- | --- |
| +1 dB | `00 3C` | -1 dB | `FF C4` |
| +2 dB | `00 78` | -2 dB | `FF 88` |
| +3 dB | `00 B4` | -3 dB | `FF 4C` |

Nilai gain yang didukung tidak terbatasi oleh aplikasi resmi, pengujian berhasil membuktikan hingga **+10 dB**.

**Hati-hatilah clipping dan volume yang berlebihan!**

### Tipe Filter (Byte 4)

| Nilai | Perilaku yang Diamati |
| --- | --- |
| 0 | Peak / filter standar 🟡 |
| 1 | Low-pass 🟡 |
| 2 | High-pass 🟡 |
| 5, 13 | ☠️ **Suara ledakan sangat keras. Jangan digunakan.** |
| Lainnya | Belum diketahui. Jangan gunakan earbud di telinga saat eksperimen! |

Identifikasi tipe filter untuk nilai 0, 1, dan 2 masih spekulatif dan perlu dikonfirmasi melalui pengukuran respons frekuensi.

### Master Field / Pre-gain

Field ini dapat ditulis (menggunakan byte 6–7 dari paket write) dan dibaca kembali.

Namun, mengubah nilainya tidak menghasilkan perbedaan suara yang terdengar dalam pengujian, termasuk pada -12 dB 🟡.

Jangan mengandalkan field ini untuk mencegah clipping.

Mengubah pilihan input gain tidak memodifikasi field ini.

Tujuan sebenarnya masih belum diketahui.

## LDAC

5 band custom PEQ tetap berfungsi walaupun LDAC aktif (diverifikasi melalui uji pendengaran), meskipun aplikasi resmi tidak mengizinkan pengeditan custom EQ dalam konfigurasi ini.

## Metodologi dan Catatan

- **Python + Bleak:** Digunakan untuk probing protokol dan injeksi perintah.
- **HCI snoop:** Data Bluetooth snoop yang diekstrak dari bug report Android hanya berisi representasi `btsnooz` yang diringkas, dengan payload paket yang terpotong.
- **logcat:** Mengungkap perintah aplikasi yang timeout, termasuk operasi write EQ (`feature=0005, command=0006`).
- **blutter:** Analisis gagal karena aplikasi menggunakan Dart 3.15 beta dan proses kehabisan memori (OOM).

## Remaining Work

- [ ] Decode respons instance baterai.
- [ ] Mengidentifikasi preset `03` dan `04`.
- [ ] Menyelidiki tipe filter lain (menggunakan pengukuran mikrofon, **jangan pernah dengan mendengarkan earbud di telinga**).
- [ ] Mengeksplorasi kombinasi `Custom EQ = Monitor + external PEQ` (target: IEF Neutral 2023). Ukur Monitor terhadap Custom EQ flat di REW, lalu sesuaikan perbedaannya menggunakan lima band PEQ.

## Referensi

- FxxkMoondrop – Catatan adaptasi protokol untuk perangkat MOONDROP.
- [PuddingPods](https://github.com/lingbai-rong/PuddingPods)

### Koreksi terhadap Catatan FxxkMoondrop

Berdasarkan observasi dari unit Golden Ages 2 ini:

- ANC GA2 menggunakan **feature 8 (AudioCuration)**, bukan ANC V2 (feature 32).
- GA2 **mengekspos kontrol gain (feature 15)** pada unit yang diuji.

Temuan ini dapat berbeda antar versi firmware atau revisi perangkat keras.
