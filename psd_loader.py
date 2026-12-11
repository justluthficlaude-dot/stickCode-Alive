"""Pembaca layer PSD sederhana (RGB 8-bit), Python murni."""
import struct


def _packbits(data):
    out, i = bytearray(), 0
    while i < len(data):
        n = data[i]
        i += 1
        if n < 128:
            out += data[i:i + n + 1]
            i += n + 1
        elif n > 128:
            out += data[i:i + 1] * (257 - n)
            i += 1
    return bytes(out)


def baca_psd(path):
    """Hasil: (lebar, tinggi, {nama: (x, y_atas, w, h, rgba)})."""
    with open(path, "rb") as f:
        def baca(fmt):
            return struct.unpack(">" + fmt, f.read(struct.calcsize(">" + fmt)))

        sig, versi, _, _, tinggi, lebar, depth, mode = baca("4sH6sHIIHH")
        if sig != b"8BPS" or versi != 1 or depth != 8 or mode != 3:
            raise ValueError("PSD harus RGB 8-bit")
        f.seek(baca("I")[0], 1)          # color mode data
        f.seek(baca("I")[0], 1)          # image resources
        baca("I")                        # panjang layer & mask
        baca("I")                        # panjang layer info
        jumlah = abs(baca("h")[0])

        info = []
        for _ in range(jumlah):
            atas, kiri, bawah, kanan, nch = baca("iiiiH")
            kanal = [baca("hI") for _ in range(nch)]
            baca("4s4sBBBB")
            extra = baca("I")[0]
            akhir = f.tell() + extra
            f.seek(baca("I")[0], 1)      # mask
            f.seek(baca("I")[0], 1)      # blending ranges
            nama = f.read(baca("B")[0]).decode("latin-1")
            f.seek(akhir)
            info.append((nama, kiri, atas, kanan - kiri, bawah - atas, kanal))

        layers = {}
        for nama, x, y, w, h, kanal in info:
            plane = {}
            for cid, panjang in kanal:
                blok = f.read(panjang)
                if cid < -1 or w <= 0 or h <= 0:
                    continue
                komp = struct.unpack(">H", blok[:2])[0]
                if komp == 0:
                    px = blok[2:]
                elif komp == 1:
                    ukuran = struct.unpack(">%dH" % h, blok[2:2 + 2 * h])
                    pos, baris = 2 + 2 * h, []
                    for u in ukuran:
                        baris.append(_packbits(blok[pos:pos + u]))
                        pos += u
                    px = b"".join(baris)
                else:
                    raise ValueError("Simpan PSD dengan kompresi biasa (RLE)")
                plane[cid] = px
            if w <= 0 or h <= 0:
                continue
            rgba = bytearray(b"\xff") * (w * h * 4)
            for cid, geser in ((0, 0), (1, 1), (2, 2), (-1, 3)):
                if cid in plane:
                    rgba[geser::4] = plane[cid][:w * h]
            layers[nama.strip().lower()] = (x, y, w, h, bytes(rgba))
    return lebar, tinggi, layers
