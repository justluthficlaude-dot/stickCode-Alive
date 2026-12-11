"""Suara karakter dibuat sendiri (WAV), tanpa file rekaman."""
import math
import os
import random
import struct
import wave

RATE = 22050


def buat_suara(path, gender, sifat):
    """Tulis ocehan lucu: beberapa suku kata bernada naik-turun."""
    dasar = 520 if gender == "Perempuan" else 300
    tempo = {"Ceria": 0.09, "Pemalu": 0.14, "Pemberani": 0.08, "Santai": 0.18}.get(sifat, 0.1)
    keras = 0.25 if sifat == "Pemalu" else 0.5
    acak = random.Random(gender + sifat)
    data = bytearray()
    for _ in range(5):
        nada = dasar * acak.uniform(0.85, 1.35)
        n = int(RATE * tempo)
        fase = 0.0
        for i in range(n):
            k = i / n
            fase += 2 * math.pi * nada * (1 + 0.15 * math.sin(math.pi * k)) / RATE
            v = (math.sin(fase) + 0.3 * math.sin(2 * fase)) / 1.3
            data += struct.pack("<h", int(32767 * keras * v * math.sin(math.pi * k)))
        data += b"\x00\x00" * int(RATE * 0.03)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(data))
    return os.path.abspath(path)
