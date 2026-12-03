# Build Your Own TAR (ustar + pax + GNU)

Pembaca dan penulis arsip TAR dari nol dengan Python — format
arsip mengalir tertua yang masih hidup: header 512 byte per entri
tanpa direktori pusat, checksum yang dihitung atas header itu
sendiri, plus ekstensi yang membuatnya bertahan 40 tahun: awalan
ustar, header pax, nama panjang GNU, dan angka base-256.

Bagian dari seri *build-your-own-x* (build ke-49).

## Isi

- `tarku.py` — implementasinya: `muat(data)` dan `PenulisTar`.
- `uji_irisan1.py` — pembaca inti, arsip dibangun tangan.
- `uji_irisan2.py` — pax, GNU 'L', base-256.
- `uji_irisan3.py` — diferensial dua arah tarfile (stdlib).
- `CATATAN.md` — konsep inti dan temuan.
- `RENCANA.md` — rencana irisan dan pagar selesai.

## Bukti

- **21 cek, semua lulus** — arsip USTAR/PAX/GNU yang ditulis
  tarfile terbaca utuh, arsip tulisan build ini terbaca tarfile,
  dan checksum rusak selalu tertangkap.

## Menjalankan uji

```
python3 uji_irisan1.py
python3 uji_irisan2.py
python3 uji_irisan3.py
```

## Contoh pakai

```
from tarku import PenulisTar, muat

p = PenulisTar()
p.tambah_berkas("halo.txt", b"isi berkas", mtime=1700000000)
p.tambah_direktori("folder")
data = p.selesai()

for e in muat(data):
    print(e.nama, e.jenis, e.ukuran)
```
