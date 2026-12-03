# Catatan — Build 49: TAR (ustar + pax + GNU)

## Konsep inti

- **TAR adalah format mengalir, ZIP adalah format acak.** Tanpa
  direktori pusat, pembaca TAR tidak pernah tahu ada berapa entri
  sampai ia berjalan sampai akhir — dan penulis tidak perlu
  mencari-cari posisi. Harganya: mengganti satu berkas di tengah
  arsip berarti menulis ulang semuanya.
- **Checksum-nya primitif dan disengaja:** jumlah byte header
  dengan bidang checksum sendiri dianggap spasi — cukup untuk
  menangkap header rusak, tidak lebih. Dua varian hidup berdampingan
  (jumlah tak-bertanda dan bertanda, warisan era char bertanda);
  pembaca yang hanya menerima satu akan menolak arsip tua yang sah.
- **pax adalah pola evolusi format yang jujur:** daripada mengubah
  header 512 byte yang sudah beku, POSIX menambahkan entri semu
  'x' berisi rekaman `panjang kunci=nilai\n` yang menimpa header
  berikutnya. Setiap rekaman membawa panjangnya sendiri supaya
  parser dapat melompat — dan panjang itu menghitung dirinya
  sendiri, jadi menghitungnya adalah soal titik-tetap.
- **Base-256 menyelundupkan biner ke bidang teks:** bit tinggi
  byte pertama bidang oktal menyala = sisanya bilangan biner
  big-endian. Satu bit bendera memperpanjang umur bidang 12 byte
  dari 8 GB ke nilai yang praktis tak terbatas.

## Temuan

- Potongan nama ustar (prefix 155 + nama 100) hanya sah bila
  putus tepat di garis miring; nama panjang tanpa garis miring
  yang cocok TIDAK punya representasi ustar dan harus naik ke
  pax — penulis yang memaksa akan menghasilkan arsip yang
  dibaca berbeda oleh alat lain.
- GNU tar menulis nama >100 char sebagai entri semu 'L' terpisah,
  POSIX menulisnya sebagai pax 'path' — tiga format wasit
  (USTAR/PAX/GNU) menghasilkan tiga arsip berbeda untuk berkas
  yang sama, dan pembaca build ini menerima ketiganya.
- tarfile menulis direktori tanpa garis miring akhir pada
  beberapa jalur; pembaca tidak boleh mengandalkan nama untuk
  mengenali direktori — typeflag '5' adalah satu-satunya sumber.

## Di luar lingkup

- Kompresi (.tar.gz/.xz) — lapisan di luar formatnya; DEFLATE
  adalah build 23 dan dapat dirangkai di atas bytes arsip ini.
- Ekstraksi ke cakram dengan pertahanan path traversal — API
  build ini berhenti di bytes dan metadata, tidak menyentuh
  sistem berkas.
