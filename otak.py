"""Otak karakter: sifat, keputusan, dan gerakan. Tidak butuh Kivy."""
import math
import random

# aksi: bobot peluang. "cepat" = kecepatan jalan.
SIFAT = {
    "Ceria":     {"cepat": 1.3, "aksi": {"jalan": 3, "lompat": 3, "lambai": 3, "diam": 1, "tidur": 0}},
    "Pemalu":    {"cepat": 0.7, "aksi": {"jalan": 2, "lompat": 0, "lambai": 1, "diam": 5, "tidur": 1}},
    "Pemberani": {"cepat": 1.6, "aksi": {"jalan": 5, "lompat": 3, "lambai": 1, "diam": 1, "tidur": 0}},
    "Santai":    {"cepat": 0.5, "aksi": {"jalan": 2, "lompat": 0, "lambai": 1, "diam": 3, "tidur": 4}},
}

SAPAAN = {
    "Ceria": "Halo! Aku {nama}! Ayo main!",
    "Pemalu": "H-halo... aku {nama}...",
    "Pemberani": "Aku {nama}! Siap berpetualang!",
    "Santai": "Hoaam... aku {nama}.",
}


class Otak:
    def __init__(self, sifat):
        self.sifat = sifat if sifat in SIFAT else "Ceria"
        self.aksi = "lambai"
        self.sisa = 2.0
        self.arah = random.choice([-1, 1])
        self.waktu = 0.0

    def pikir(self, dt):
        """Majukan waktu. Mengembalikan True kalau aksi berganti."""
        self.waktu += dt
        self.sisa -= dt
        if self.sisa > 0:
            return False
        bobot = SIFAT[self.sifat]["aksi"]
        self.aksi = random.choices(list(bobot), weights=list(bobot.values()))[0]
        self.sisa = random.uniform(1.5, 4.0)
        self.arah = random.choice([-1, 1])
        return True

    def paksa(self, aksi, lama=1.5):
        self.aksi, self.sisa = aksi, lama

    @property
    def kecepatan(self):
        return 90 * SIFAT[self.sifat]["cepat"] * self.arah if self.aksi == "jalan" else 0

    def pose(self):
        """Sudut (derajat, 0 = menggantung ke bawah) dan naik-turun badan."""
        t = self.waktu
        p = {"tangan_kiri": -25, "tangan_kanan": 25, "kaki_kiri": -15,
             "kaki_kanan": 15, "naik": math.sin(t * 2) * 2}
        if self.aksi == "jalan":
            a = math.sin(t * 8) * 30
            p.update(tangan_kiri=a, tangan_kanan=-a, kaki_kiri=-a, kaki_kanan=a)
        elif self.aksi == "lambai":
            p["tangan_kanan"] = 145 + math.sin(t * 10) * 25
        elif self.aksi == "lompat":
            p.update(tangan_kiri=-140, tangan_kanan=140, naik=abs(math.sin(t * 5)) * 40)
        elif self.aksi == "tidur":
            p.update(tangan_kiri=-8, tangan_kanan=8, naik=math.sin(t) * 3)
        return p
