"""Irisan 1: pembaca ustar inti — arsip dibangun tangan per
bidang; checksum baik/buruk; awalan ustar; jenis entri."""
import tarku
from tarku import GalatTar, muat

lulus = 0


def cek(kondisi, pesan):
    global lulus
    assert kondisi, pesan
    lulus += 1
    print("  ok:", pesan)


def header_tangan(nama, isi, jenis=b"0", awalan=b"", mtime=0,
                  mode=0o644):
    h = bytearray(512)
    h[0:len(nama)] = nama
    h[100:108] = ("%07o\0" % mode).encode()
    h[108:116] = b"0000000\0"
    h[116:124] = b"0000000\0"
    h[124:136] = ("%011o\0" % len(isi)).encode()
    h[136:148] = ("%011o\0" % mtime).encode()
    h[148:156] = b" " * 8
    h[156:157] = jenis
    h[257:265] = b"ustar\0" + b"00"
    h[345:345 + len(awalan)] = awalan
    h[148:156] = ("%06o\0 " % sum(h)).encode()
    return bytes(h)


def arsip(*entri):
    keluar = bytearray()
    for h, isi in entri:
        keluar += h + isi + b"\0" * (-len(isi) % 512)
    keluar += b"\0" * 1024
    return bytes(keluar)


isi = b"halo dunia tar"
entri = muat(arsip((header_tangan(b"halo.txt", isi, mtime=1234567),
                     isi)))
cek(len(entri) == 1 and entri[0].nama == "halo.txt", "satu entri")
cek(entri[0].isi == isi, "isi byte-exact")
cek(entri[0].mtime == 1234567 and entri[0].mode == 0o644,
    "mtime + mode terbaca")

# Awalan ustar digabung dengan garis miring.
entri = muat(arsip((header_tangan(b"dalam.txt", b"x",
                                   awalan=b"folder/sub"), b"x")))
cek(entri[0].nama == "folder/sub/dalam.txt", "awalan ustar tergabung")

# Direktori dan tautan simbolik.
entri = muat(arsip(
    (header_tangan(b"dir/", b"", jenis=b"5"), b""),
    (header_tangan(b"jalan", b"", jenis=b"2"), b"")))
cek(entri[0].direktori and entri[1].jenis == "2",
    "direktori + symlink dikenali")

# Checksum rusak ditolak; arsip terpotong ditolak.
mentah = bytearray(arsip((header_tangan(b"a.txt", b"zz"), b"zz")))
mentah[10] ^= 0xFF
try:
    muat(bytes(mentah))
    cek(False, "checksum rusak harus ditolak")
except GalatTar:
    cek(True, "checksum rusak ditolak")
try:
    muat(b"\0" * 100)
    cek(False, "panjang ganjil harus ditolak")
except GalatTar:
    cek(True, "panjang bukan kelipatan 512 ditolak")
cek(muat(b"\0" * 1024) == [], "arsip kosong (blok nol saja) sah")

print(f"IRISAN 1 LULUS: {lulus} cek")
