"""Pembaca + penulis arsip TAR dari nol — build 49 seri
build-your-own-x.

Formatnya (POSIX ustar + ekstensi praktik):
    arsip  = (header 512B + data terpadding 512B)* + blok nol
    header = nama/mode/uid/gid/ukuran/mtime sebagai teks oktal,
             satu byte typeflag, dan checksum yang dihitung atas
             header itu sendiri dengan bidang checksum dianggap
             berisi spasi.

Ekstensi yang didukung baca: awalan ustar (prefix), header pax
per-berkas ('x') dan global ('g'), nama panjang GNU ('L'/'K'),
dan angka biner base-256 (bit tinggi byte pertama menyala).
Penulis menghasilkan ustar murni bila muat, dan mendahului entri
dengan header pax bila nama/ukuran membutuhkannya.
"""

import math
from dataclasses import dataclass, field

__all__ = ["GalatTar", "Entri", "muat", "PenulisTar"]

_BLOK = 512
_REKAM = 10240  # faktor blocking lazim: 20 blok


class GalatTar(ValueError):
    """Arsip rusak: checksum, potongan, atau format tak dikenal."""


@dataclass
class Entri:
    nama: str
    ukuran: int = 0
    mode: int = 0o644
    mtime: float = 0
    jenis: str = "0"  # '0' berkas, '5' direktori, '2'/'1' tautan
    tautan: str = ""
    uid: int = 0
    gid: int = 0
    uname: str = ""
    gname: str = ""
    isi: bytes = b""
    pax: dict = field(default_factory=dict)

    @property
    def berkas(self):
        return self.jenis in ("0", "\0")

    @property
    def direktori(self):
        return self.jenis == "5"


def _teks(mentah):
    return mentah.split(b"\0", 1)[0].decode("utf-8", "surrogateescape")


def _oktal(mentah, nama):
    """Bidang numerik: oktal ASCII, atau base-256 bila bit tinggi
    byte pertama menyala (ekstensi GNU untuk nilai besar)."""
    if mentah and mentah[0] & 0x80:
        nilai = mentah[0] & 0x7F
        for b in mentah[1:]:
            nilai = nilai * 256 + b
        return nilai
    s = mentah.split(b"\0", 1)[0].strip()
    if not s:
        return 0
    try:
        return int(s, 8)
    except ValueError:
        raise GalatTar(f"bidang {nama} bukan oktal sah: {s!r}")


def _cek_checksum(header):
    tersimpan_raw = header[148:156]
    try:
        tersimpan = int(
            tersimpan_raw.split(b"\0", 1)[0].strip() or b"0", 8)
    except ValueError:
        raise GalatTar("bidang checksum rusak")
    badan = header[:148] + b" " * 8 + header[156:]
    tak_bertanda = sum(badan)
    bertanda = sum(b if b < 128 else b - 256 for b in badan)
    if tersimpan not in (tak_bertanda, bertanda):
        raise GalatTar(
            f"checksum header tak cocok: tersimpan {tersimpan}, "
            f"hitung {tak_bertanda}/{bertanda}")


def _parse_pax(data):
    """Rekaman pax: '<panjang> <kunci>=<nilai>\n' berurutan."""
    hasil = {}
    pos = 0
    while pos < len(data):
        spasi = data.index(b" ", pos)
        panjang = int(data[pos:spasi])
        rekaman = data[pos:pos + panjang]
        kunci, _, nilai = rekaman[len(str(panjang)) + 1:-1] \
            .partition(b"=")
        hasil[_teks(kunci)] = _teks(nilai)
        pos += panjang
    return hasil


def muat(data):
    """-> list[Entri] dari bytes arsip tar (tak terkompresi)."""
    data = bytes(data)
    if len(data) % _BLOK:
        raise GalatTar("panjang arsip bukan kelipatan 512")
    entri = []
    global_pax = {}
    nama_panjang = None
    tautan_panjang = None
    pax_berikut = None
    pos = 0
    while pos + _BLOK <= len(data):
        header = data[pos:pos + _BLOK]
        pos += _BLOK
        if header == b"\0" * _BLOK:
            break
        _cek_checksum(header)
        ukuran = _oktal(header[124:136], "size")
        jenis = chr(header[156])
        mentah_isi = data[pos:pos + ukuran]
        if len(mentah_isi) < ukuran:
            raise GalatTar("data entri terpotong")
        pos += -(-ukuran // _BLOK) * _BLOK

        if jenis == "x":
            pax_berikut = _parse_pax(mentah_isi)
            continue
        if jenis == "g":
            global_pax = _parse_pax(mentah_isi)
            continue
        if jenis == "L":
            nama_panjang = _teks(mentah_isi)
            continue
        if jenis == "K":
            tautan_panjang = _teks(mentah_isi)
            continue

        nama = _teks(header[0:100])
        if header[257:263] == b"ustar\0" or \
                header[257:262] == b"ustar":
            awalan = _teks(header[345:500])
            if awalan:
                nama = awalan + "/" + nama
        e = Entri(
            nama=nama_panjang or nama,
            ukuran=ukuran,
            mode=_oktal(header[100:108], "mode"),
            mtime=_oktal(header[136:148], "mtime"),
            jenis=jenis,
            tautan=tautan_panjang or _teks(header[157:257]),
            uid=_oktal(header[108:116], "uid"),
            gid=_oktal(header[116:124], "gid"),
            uname=_teks(header[265:297]),
            gname=_teks(header[297:329]),
            isi=mentah_isi if jenis in ("0", "\0") else b"",
            pax=dict(global_pax, **(pax_berikut or {})),
        )
        # Timpaan pax mengalahkan header.
        p = e.pax
        if "path" in p:
            e.nama = p["path"]
        if "linkpath" in p:
            e.tautan = p["linkpath"]
        if "size" in p:
            e.ukuran = int(p["size"])
        if "mtime" in p:
            e.mtime = float(p["mtime"])
        if "uid" in p:
            e.uid = int(p["uid"])
        if "gid" in p:
            e.gid = int(p["gid"])
        if "uname" in p:
            e.uname = p["uname"]
        if "gname" in p:
            e.gname = p["gname"]
        entri.append(e)
        nama_panjang = tautan_panjang = pax_berikut = None
    return entri


# ----------------------------------------------------------------
# Penulis

def _bidang_oktal(nilai, lebar):
    s = ("%0*o" % (lebar - 1, nilai)).encode()
    if len(s) > lebar - 1:
        raise GalatTar("nilai terlalu besar untuk bidang oktal")
    return s + b"\0"


def _bidang_teks(teks, lebar):
    mentah = teks.encode("utf-8", "surrogateescape")
    if len(mentah) > lebar:
        raise GalatTar("teks terlalu panjang untuk bidangnya")
    return mentah + b"\0" * (lebar - len(mentah))


def _rekaman_pax(kunci, nilai):
    isi = f" {kunci}={nilai}\n".encode()
    panjang = len(isi) + len(str(len(isi)))
    while len(str(panjang)) + len(isi) != panjang:
        panjang = len(str(panjang)) + len(isi)
    return str(panjang).encode() + isi


class PenulisTar:
    """Menulis arsip ustar; otomatis mendahului header pax bila
    nama melebihi potongan awalan ustar atau ukuran/mtime tak
    muat di oktal."""

    def __init__(self):
        self._buf = bytearray()

    def _tulis_entri(self, e, paksa_pax=None):
        pax = dict(paksa_pax or {})
        nama_mentah = e.nama.encode("utf-8", "surrogateescape")
        nama, awalan = e.nama, ""
        if len(nama_mentah) > 100:
            # Coba potong awalan ustar di garis miring terakhir
            # yang muat; gagal -> pax.
            potong = e.nama.rfind("/", 0, 156)
            if potong > 0 and len(e.nama[potong + 1:].encode(
                    "utf-8", "surrogateescape")) <= 100:
                awalan, nama = e.nama[:potong], e.nama[potong + 1:]
            else:
                pax["path"] = e.nama
                nama = e.nama[:100]
        if len(e.tautan.encode("utf-8", "surrogateescape")) > 100:
            pax["linkpath"] = e.tautan
        if e.ukuran >= 8 ** 11:
            pax["size"] = str(e.ukuran)
        if float(e.mtime) != int(e.mtime) or e.mtime >= 8 ** 11:
            pax["mtime"] = repr(float(e.mtime))
        if pax:
            data_pax = b"".join(
                _rekaman_pax(k, v) for k, v in sorted(pax.items()))
            self._tulis_entri(Entri(
                nama="./PaxHeaders/x", ukuran=len(data_pax),
                mode=0o644, mtime=int(e.mtime), jenis="x",
                isi=data_pax))
        header = bytearray(_BLOK)
        header[0:100] = _bidang_teks(nama, 100)
        header[100:108] = _bidang_oktal(e.mode, 8)
        header[108:116] = _bidang_oktal(e.uid, 8)
        header[116:124] = _bidang_oktal(e.gid, 8)
        header[124:136] = _bidang_oktal(
            0 if "size" in pax else e.ukuran, 12)
        header[136:148] = _bidang_oktal(
            0 if "mtime" in pax else int(e.mtime), 12)
        header[148:156] = b" " * 8
        header[156:157] = (e.jenis or "0").encode()
        header[157:257] = _bidang_teks(
            "" if "linkpath" in pax else e.tautan, 100)
        header[257:265] = b"ustar\0" + b"00"
        header[265:297] = _bidang_teks(e.uname, 32)
        header[297:329] = _bidang_teks(e.gname, 32)
        header[329:337] = _bidang_oktal(0, 8)
        header[337:345] = _bidang_oktal(0, 8)
        header[345:500] = _bidang_teks(awalan, 155)
        jumlah = sum(header)
        header[148:156] = ("%06o\0 " % jumlah).encode()
        self._buf += header
        if e.berkas or e.jenis == "x":
            self._buf += e.isi
            sisa = -len(e.isi) % _BLOK
            self._buf += b"\0" * sisa

    def tambah_berkas(self, nama, isi, mode=0o644, mtime=0, **kw):
        self._tulis_entri(Entri(nama=nama, ukuran=len(isi), mode=mode,
                                 mtime=mtime, jenis="0", isi=bytes(isi),
                                 **kw))

    def tambah_direktori(self, nama, mode=0o755, mtime=0):
        if not nama.endswith("/"):
            nama += "/"
        self._tulis_entri(Entri(nama=nama, mode=mode, mtime=mtime,
                                 jenis="5"))

    def tambah_tautan(self, nama, sasaran, keras=False, mtime=0):
        self._tulis_entri(Entri(nama=nama, mtime=mtime,
                                 jenis="1" if keras else "2",
                                 tautan=sasaran))

    def selesai(self):
        """-> bytes arsip utuh (dua blok nol + padding rekam)."""
        keluar = bytes(self._buf) + b"\0" * (2 * _BLOK)
        keluar += b"\0" * (-len(keluar) % _REKAM)
        return keluar
