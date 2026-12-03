"""Irisan 3: diferensial dua arah vs tarfile (stdlib) — format
USTAR, PAX, dan GNU dari wasit kubaca; arsipku dibaca wasit."""
import io
import tarfile

from tarku import PenulisTar, muat

lulus = 0


def cek(kondisi, pesan):
    global lulus
    assert kondisi, pesan
    lulus += 1
    print("  ok:", pesan)


BERKAS_UJI = [
    ("biasa.txt", b"isi berkas biasa", 0o644, 1600000000),
    ("kosong.bin", b"", 0o600, 0),
    ("dir/sub/dalam.txt", b"x" * 5000, 0o640, 1700000001),
    ("nama dengan spasi & é.txt", "unicode ✓".encode(), 0o644, 42),
]

# 1. Wasit menulis (3 format), aku membaca.
for fmt, nama_fmt in ((tarfile.USTAR_FORMAT, "USTAR"),
                      (tarfile.PAX_FORMAT, "PAX"),
                      (tarfile.GNU_FORMAT, "GNU")):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=fmt) as tf:
        for nama, isi, mode, mtime in BERKAS_UJI:
            info = tarfile.TarInfo(nama)
            info.size = len(isi)
            info.mode = mode
            info.mtime = mtime
            tf.addfile(info, io.BytesIO(isi))
        info = tarfile.TarInfo("dir/")
        info.type = tarfile.DIRTYPE
        tf.addfile(info)
    entri = muat(buf.getvalue())
    berkas = {e.nama: e for e in entri if e.berkas}
    ok = all(berkas[n].isi == i and berkas[n].mode == m
             for n, i, m, _ in BERKAS_UJI)
    cek(ok and any(e.direktori for e in entri),
        f"arsip {nama_fmt} wasit terbaca utuh ({len(entri)} entri)")

# 2. Aku menulis, wasit membaca.
p = PenulisTar()
for nama, isi, mode, mtime in BERKAS_UJI:
    p.tambah_berkas(nama, isi, mode=mode, mtime=mtime)
p.tambah_direktori("dir")
p.tambah_tautan("jalan-pintas", "biasa.txt")
data = p.selesai()
with tarfile.open(fileobj=io.BytesIO(data), mode="r") as tf:
    anggota = {m.name: m for m in tf.getmembers()}
    ok = True
    for nama, isi, mode, _ in BERKAS_UJI:
        ok = ok and tf.extractfile(anggota[nama]).read() == isi
        ok = ok and anggota[nama].mode == mode
    cek(ok, "arsipku terbaca tarfile: isi + mode identik")
    cek(anggota["jalan-pintas"].issym() and
        anggota["jalan-pintas"].linkname == "biasa.txt",
        "symlink terbaca wasit")
    cek(anggota["dir"].isdir(), "direktori terbaca wasit")

# 3. Putaran penuh dua lapis: aku -> wasit -> aku.
p2 = PenulisTar()
p2.tambah_berkas("putaran.txt", b"bolak-balik", mtime=1700000002)
data2 = p2.selesai()
with tarfile.open(fileobj=io.BytesIO(data2), mode="r") as tf:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as keluar:
        for m in tf.getmembers():
            keluar.addfile(m, tf.extractfile(m))
e = muat(buf.getvalue())[0]
cek(e.nama == "putaran.txt" and e.isi == b"bolak-balik",
    "putaran aku->wasit->aku utuh")

print(f"IRISAN 3 LULUS: {lulus} cek")
