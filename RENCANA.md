# Rencana — Build 49: Arsip TAR (ustar + pax + GNU)

Seri build-your-own-x, build ke-49. Panduan = format POSIX ustar
dan ekstensinya yang hidup di praktik: header pax ('x'/'g'),
nama panjang GNU ('L'/'K'), dan angka biner base-256. Lawan dari
ZIP (build 41): tanpa direktori pusat — arsip dibaca mengalir
blok 512 byte demi blok, dan checksum header adalah satu-satunya
penjaga integritasnya.

## Irisan

1. **Pembaca ustar inti** — header 512 byte, checksum terverifikasi
   (jumlah tak-bertanda dan bertanda), bidang oktal, awalan ustar,
   berkas/direktori/tautan.
2. **Ekstensi** — pax per-berkas dan global, nama panjang GNU,
   angka base-256, ukuran besar.
3. **Penulis + diferensial tarfile** — tulis ustar/pax, baca arsip
   tarfile (USTAR/PAX/GNU) dan sebaliknya, isi byte-identik.

## Pagar selesai

- [x] Irisan 1 lulus uji
- [x] Irisan 2 lulus uji
- [x] Irisan 3 lulus uji
- [x] README + CATATAN lengkap
- [x] Total 21 cek (8+6+7), semua lulus
