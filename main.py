"""StickmanCode Alive - buat karakter, lalu HIDUPKAN."""
import json
import math
import os
import shutil

from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.text import Label as TeksInti
from kivy.graphics import Color, Ellipse, Line, PopMatrix, PushMatrix, Rectangle, Rotate
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.utils import platform

from otak import SAPAAN, SIFAT, Otak
from psd_loader import baca_psd
from suara import buat_suara

FOLDER = os.path.dirname(os.path.abspath(__file__))
BAGIAN = ("kaki_kiri", "kaki_kanan", "badan", "kepala", "tangan_kiri", "tangan_kanan")
MAKS = 6
KODE_PILIH = 77

TUTORIAL = """CARA MEMBUAT STICKMAN PSD BISA BERGERAK (RIG)

1. Buka aplikasi gambar yang bisa menyimpan PSD (contoh: ibisPaint X, Krita, Photopea).

2. Buat kanvas tinggi 600 dan lebar 400, latar transparan.

3. Buat 6 layer, namanya harus persis:
   kepala
   badan
   tangan_kiri
   tangan_kanan
   kaki_kiri
   kaki_kanan

4. Gambar satu bagian di satu layer. Wajah digambar di layer kepala.

5. Titik sendi = tengah atas gambar di layer itu.
   Jadi gambar tangan LURUS KE BAWAH dari bahu,
   dan kaki LURUS KE BAWAH dari pinggul.

6. Kiri dan kanan dilihat dari layar (kiri = sebelah kiri kamu).

7. Jangan pakai folder, mask, atau efek layer. Gabungkan dulu.

8. Simpan sebagai PSD (RGB 8-bit).

9. Di aplikasi ini: pilih gender, tekan MASUKKAN PSD, pilih file kamu.

10. Tekan HIDUPKAN! Tangan dan kaki bergerak sendiri.

Kepala dan badan ikut naik turun, tidak berputar."""


def nama_psd(gender):
    return "stickwoman.psd" if gender == "Perempuan" else "stickman.psd"


def muat_psd(gender, folder_user):
    """PSD pilihan user didahulukan, lalu yang dibawa APK."""
    for folder in (folder_user, os.path.join(FOLDER, "karakter")):
        path = os.path.join(folder, nama_psd(gender))
        if os.path.exists(path):
            break
    else:
        return None
    try:
        _, tinggi, layers = baca_psd(path)
        hasil = {}
        for bagian in BAGIAN:
            if bagian in layers:
                x, y, w, h, rgba = layers[bagian]
                tex = Texture.create(size=(w, h), colorfmt="rgba")
                tex.blit_buffer(rgba, colorfmt="rgba", bufferfmt="ubyte")
                tex.flip_vertical()
                hasil[bagian] = (x, y, w, h, tex)
        if not hasil:
            return None
        kiri = min(v[0] for v in hasil.values())
        kanan = max(v[0] + v[2] for v in hasil.values())
        dasar = max(v[1] + v[3] for v in hasil.values())
        return {"bagian": hasil, "tengah": (kiri + kanan) / 2, "dasar": dasar, "tinggi": tinggi}
    except Exception as e:  # PSD rusak: pakai gambar garis
        print("PSD gagal dibaca:", e)
        return None


def teks(isi, ukuran):
    t = TeksInti(text=isi, font_size=ukuran, color=(0, 0, 0, 1))
    t.refresh()
    return t.texture


class Karakter(Widget):
    def __init__(self, nama, gender, sifat, folder_suara, **kw):
        super().__init__(size_hint=(None, None), size=(dp(120), dp(200)), **kw)
        self.nama, self.gender, self.otak = nama, gender, Otak(sifat)
        self.psd = muat_psd(gender, folder_suara)
        self.pegang, self.vy, self.bicara, self.sisa_bicara = None, 0, "", 0
        file_suara = os.path.join(folder_suara, "%s_%s.wav" % (gender, self.otak.sifat))
        self.suara = SoundLoader.load(buat_suara(file_suara, gender, self.otak.sifat))

    def ngomong(self, kata=None):
        self.bicara = kata or SAPAAN[self.otak.sifat].format(nama=self.nama)
        self.sisa_bicara = 2.5
        if self.suara:
            self.suara.stop()
            self.suara.play()

    def update(self, dt, lebar, lantai):
        if self.pegang is None:
            if self.otak.pikir(dt) and self.otak.aksi in ("lambai", "lompat"):
                self.ngomong()
            if self.y > lantai:               # jatuh
                self.vy -= dp(900) * dt
            self.y = max(lantai, self.y + self.vy * dt)
            if self.y == lantai:
                self.vy = 0
                self.x += dp(self.otak.kecepatan) * dt
            if self.x <= 0:
                self.x, self.otak.arah = 0, 1
            elif self.right >= lebar:
                self.right, self.otak.arah = lebar, -1
        else:
            self.otak.waktu += dt
        self.sisa_bicara -= dt
        self.gambar()

    def gambar(self):
        pose = self.otak.pose()
        cx, y = self.center_x, self.y + dp(pose["naik"])
        self.canvas.clear()
        with self.canvas:
            if self.psd:
                self.gambar_psd(cx, y, pose)
            else:
                self.gambar_garis(cx, y, pose)
            self.tulis(self.nama, cx, self.y - dp(22), sp(15))
            if self.otak.aksi == "tidur" and self.pegang is None:
                self.tulis("z z z", cx + dp(40), y + dp(190), sp(18))
            elif self.sisa_bicara > 0:
                self.tulis(self.bicara, cx, y + dp(205), sp(15))

    def tulis(self, isi, cx, y, ukuran):
        tex = teks(isi, ukuran)
        w, h = tex.size
        x = max(0, min(cx - w / 2, (self.parent.width if self.parent else 10 ** 6) - w))
        Color(1, 1, 1, 0.9)
        Rectangle(pos=(x - dp(4), y), size=(w + dp(8), h))
        Color(1, 1, 1, 1)
        Rectangle(texture=tex, pos=(x, y), size=(w, h))

    def gambar_garis(self, cx, y, pose):
        def titik(px, py):
            return cx + dp(px), y + dp(py)

        def anggota(nama, px, py, panjang):
            a = math.radians(pose[nama])
            Line(points=[*titik(px, py), *titik(px + panjang * math.sin(a),
                                                py - panjang * math.cos(a))], width=dp(3))

        Color(0.1, 0.1, 0.15)
        anggota("kaki_kiri", 0, 70, 70)
        anggota("kaki_kanan", 0, 70, 70)
        Line(points=[*titik(0, 70), *titik(0, 140)], width=dp(3))
        anggota("tangan_kiri", 0, 130, 55)
        anggota("tangan_kanan", 0, 130, 55)
        Line(circle=(*titik(0, 165), dp(25)), width=dp(3))
        for mata in (-9, 9):
            if self.otak.aksi == "tidur":
                Line(points=[*titik(mata - 4, 170), *titik(mata + 4, 170)], width=dp(1.5))
            else:
                Ellipse(pos=titik(mata - 3, 167), size=(dp(6), dp(6)))
        Line(points=[*titik(-9, 155), *titik(0, 151), *titik(9, 155)], width=dp(1.5))
        if self.gender == "Perempuan":
            Color(0.9, 0.25, 0.55)
            Line(points=[*titik(0, 108), *titik(-24, 65), *titik(24, 65)], close=True, width=dp(3))
            Line(points=[*titik(20, 182), *titik(40, 170), *titik(34, 145)], width=dp(5))
            Ellipse(pos=titik(14, 177), size=(dp(13), dp(13)))

    def gambar_psd(self, cx, y, pose):
        p = self.psd
        s = dp(200) / p["tinggi"]
        for nama in BAGIAN:
            if nama not in p["bagian"]:
                continue
            px, atas, w, h, tex = p["bagian"][nama]
            kiri = cx + (px - p["tengah"]) * s
            bawah = y + (p["dasar"] - atas - h) * s
            PushMatrix()
            if nama in pose:
                Rotate(angle=pose[nama], origin=(kiri + w * s / 2, bawah + h * s))
            Color(1, 1, 1, 1)
            Rectangle(texture=tex, pos=(kiri, bawah), size=(w * s, h * s))
            PopMatrix()

    # sentuhan jari dan mouse
    def on_touch_down(self, touch):
        if self.pegang is None and self.collide_point(*touch.pos):
            self.pegang = (self.x - touch.x, self.y - touch.y)
            touch.grab(self)
            self.otak.paksa("lompat")
            self.ngomong()
            return True
        return False

    def on_touch_move(self, touch):
        if touch.grab_current is self:
            self.pos = (touch.x + self.pegang[0], touch.y + self.pegang[1])
            return True
        return False

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            self.pegang, self.vy = None, 0
            return True
        return False


class Dunia(Widget):
    def update(self, dt):
        dt = min(dt, 0.05)
        for k in list(self.children):
            k.update(dt, self.width, self.y + dp(30))


class Aplikasi(App):
    title = "StickmanCode Alive"

    def build(self):
        from kivy.core.window import Window
        Window.clearcolor = (0.75, 0.9, 1, 1)
        Window.softinput_mode = "below_target"
        self.berkas = os.path.join(self.user_data_dir, "karakter.json")
        self.data = []
        self.layar = ScreenManager()

        buat = Screen(name="buat")
        kotak = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(12))
        kotak.add_widget(Label(text="StickmanCode Alive", font_size=sp(30), color=(0, 0, 0, 1)))
        self.nama = TextInput(hint_text="Nama karakter", multiline=False, font_size=sp(22),
                              size_hint_y=None, height=dp(56))
        self.gender = Spinner(text="Laki-laki", values=("Laki-laki", "Perempuan"),
                              font_size=sp(20), size_hint_y=None, height=dp(56))
        self.sifat = Spinner(text="Ceria", values=tuple(SIFAT), font_size=sp(20),
                             size_hint_y=None, height=dp(56))
        self.info = Label(text="", font_size=sp(15), color=(0, 0, 0, 1),
                          size_hint_y=None, height=dp(30))
        for w in (self.nama, self.gender, self.sifat,
                  self.tombol("HIDUPKAN!", self.hidupkan),
                  self.tombol("MASUKKAN PSD", self.pilih_psd),
                  self.tombol("Tutorial rig PSD", lambda *_: setattr(self.layar, "current", "tutorial")),
                  self.info,
                  self.tombol("Lihat desktop", lambda *_: setattr(self.layar, "current", "desktop"))):
            kotak.add_widget(w)
        kotak.add_widget(Widget())
        buat.add_widget(kotak)

        desktop = Screen(name="desktop")
        isi = BoxLayout(orientation="vertical")
        self.dunia = Dunia()
        bawah = BoxLayout(size_hint_y=None, height=dp(60))
        bawah.add_widget(self.tombol("+ Buat", lambda *_: setattr(self.layar, "current", "buat")))
        bawah.add_widget(self.tombol("Hapus semua", self.hapus))
        isi.add_widget(self.dunia)
        isi.add_widget(bawah)
        desktop.add_widget(isi)

        tutorial = Screen(name="tutorial")
        isi_tutorial = BoxLayout(orientation="vertical", padding=dp(12))
        gulung = ScrollView()
        tulisan = Label(text=TUTORIAL, font_size=sp(17), color=(0, 0, 0, 1), size_hint_y=None)
        tulisan.bind(width=lambda w, v: setattr(w, "text_size", (v, None)),
                     texture_size=lambda w, v: setattr(w, "height", v[1]))
        gulung.add_widget(tulisan)
        isi_tutorial.add_widget(gulung)
        isi_tutorial.add_widget(self.tombol("Kembali", lambda *_: setattr(self.layar, "current", "buat")))
        tutorial.add_widget(isi_tutorial)

        if platform != "android":     # laptop: seret file PSD ke jendela
            Window.bind(on_drop_file=lambda _w, path, *a: self.pasang_psd(path.decode("utf-8")))

        self.layar.add_widget(buat)
        self.layar.add_widget(tutorial)
        self.layar.add_widget(desktop)
        self.muat()
        Clock.schedule_interval(self.dunia.update, 1 / 30)
        return self.layar

    def tombol(self, isi, aksi):
        return Button(text=isi, font_size=sp(20), size_hint_y=None, height=dp(60), on_release=aksi)

    def pilih_psd(self, *_):
        if platform != "android":
            self.info.text = "Seret file PSD ke jendela ini"
            return
        from android import activity
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        aktivitas = autoclass("org.kivy.android.PythonActivity").mActivity
        niat = Intent(Intent.ACTION_GET_CONTENT)
        niat.setType("*/*")
        activity.unbind(on_activity_result=self.hasil_pilih)
        activity.bind(on_activity_result=self.hasil_pilih)
        aktivitas.startActivityForResult(niat, KODE_PILIH)

    def hasil_pilih(self, kode, hasil, data):
        if kode != KODE_PILIH or hasil != -1 or data is None:   # -1 = RESULT_OK
            return
        from jnius import autoclass
        aktivitas = autoclass("org.kivy.android.PythonActivity").mActivity
        fd = aktivitas.getContentResolver().openFileDescriptor(data.getData(), "r").detachFd()
        sementara = os.path.join(self.user_data_dir, "pilihan.psd")
        with os.fdopen(fd, "rb") as sumber, open(sementara, "wb") as tujuan:
            shutil.copyfileobj(sumber, tujuan)
        Clock.schedule_once(lambda dt: self.pasang_psd(sementara))   # kembali ke thread Kivy

    def pasang_psd(self, path):
        gender = self.gender.text
        try:
            layers = baca_psd(path)[2]
            kurang = [b for b in BAGIAN if b not in layers]
            if kurang:
                self.info.text = "Layer belum ada: " + ", ".join(kurang[:2])
                return
            shutil.copyfile(path, os.path.join(self.user_data_dir, nama_psd(gender)))
        except Exception as e:
            print("PSD ditolak:", e)
            self.info.text = "PSD tidak bisa dibaca. Lihat tutorial."
            return
        self.info.text = "PSD %s siap! Tekan HIDUPKAN" % gender

    def tambah(self, d):
        k = Karakter(d["nama"], d["gender"], d["sifat"], self.user_data_dir)
        k.pos = (dp(20) + len(self.data) * dp(50), dp(300))
        self.data.append(d)
        self.dunia.add_widget(k)
        return k

    def hidupkan(self, *_):
        if len(self.data) >= MAKS:
            self.layar.current = "desktop"
            return
        k = self.tambah({"nama": self.nama.text.strip()[:12] or "Stiki",
                         "gender": self.gender.text, "sifat": self.sifat.text})
        self.simpan()
        self.nama.text = ""
        self.layar.current = "desktop"
        k.ngomong()

    def hapus(self, *_):
        self.dunia.clear_widgets()
        self.data = []
        self.simpan()

    def simpan(self):
        with open(self.berkas, "w", encoding="utf-8") as f:
            json.dump(self.data, f)

    def muat(self):
        try:
            with open(self.berkas, encoding="utf-8") as f:
                for d in json.load(f)[:MAKS]:
                    self.tambah(d)
        except (OSError, ValueError, KeyError):
            pass


if __name__ == "__main__":
    Aplikasi().run()
