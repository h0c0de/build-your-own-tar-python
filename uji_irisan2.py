"""Irisan 2: ekstensi — header pax (path/size/mtime pecahan),
nama panjang GNU 'L', dan angka base-256 pada bidang ukuran."""
from tarku import PenulisTar, muat

lulus = 0


def cek(kondisi, pesan):
    global lulus
    assert kondisi, pesan
    lulus += 1
    print("  ok:", pesan)


# Penulis memakai pax untuk nama yang tak muat di potongan ustar
# (tanpa garis miring yang bisa dipotong) dan mtime pecahan.
nama_panjang = "n" * 150 + ".txt"
p = PenulisTar()
p.tambah_berkas(nama_panjang, b"isi nama panjang", mtime=1700000000)
p.tambah_berkas("pecahan.txt", b"t", mtime=1700000000)
entri = muat(p.selesai())
cek(entri[0].nama == nama_panjang, "nama 154 char pulih via pax")
cek(entri[0].isi == b"isi nama panjang", "isi entri pax utuh")

# mtime pecahan hanya bisa lewat pax.
p2 = PenulisTar()
p2._tulis_entri(__import__("tarku").Entri(
    nama="f.txt", ukuran=1, mtime=123.25, jenis="0", isi=b"x"))
e = muat(p2.selesai())[0]
cek(abs(e.mtime - 123.25) < 1e-9, "mtime pecahan pulih via pax")

# GNU 'L': bangun arsip tangan dengan entri nama panjang.
def header(nama, ukuran, jenis):
    h = bytearray(512)
    h[0:len(nama)] = nama
    h[100:108] = b"0000644\0"
    h[124:136] = ("%011o\0" % ukuran).encode()
    h[136:148] = b"00000000000\0"
    h[148:156] = b" " * 8
    h[156:157] = jenis
    h[257:265] = b"ustar\0" + b"00"
    h[148:156] = ("%06o\0 " % sum(h)).encode()
    return bytes(h)


nama_asli = b"direktori/" + b"p" * 130 + b".bin"
isi = b"DATA"
arsip = (header(b"././@LongLink", len(nama_asli), b"L") + nama_asli
         + b"\0" * (-len(nama_asli) % 512)
         + header(nama_asli[:100], len(isi), b"0") + isi
         + b"\0" * (-len(isi) % 512) + b"\0" * 1024)
e = muat(arsip)[0]
cek(e.nama == nama_asli.decode(), "nama GNU 'L' menggantikan header")
cek(e.isi == isi, "isi sesudah 'L' utuh")

# Base-256: bidang ukuran dengan bit tinggi menyala (nilai 70000
# ditulis biner big-endian, bukan oktal).
h = bytearray(header(b"besar.bin", 0, b"0"))
ukuran = 70000
mentah = ukuran.to_bytes(12, "big")
h[124:136] = bytes([mentah[0] | 0x80]) + mentah[1:]
h[148:156] = b" " * 8
h[148:156] = ("%06o\0 " % sum(h)).encode()
isi_besar = b"B" * ukuran
arsip = bytes(h) + isi_besar + b"\0" * (-ukuran % 512) + b"\0" * 1024
e = muat(arsip)[0]
cek(e.ukuran == ukuran and e.isi == isi_besar,
    "ukuran base-256 terbaca (70000 byte)")

print(f"IRISAN 2 LULUS: {lulus} cek")
