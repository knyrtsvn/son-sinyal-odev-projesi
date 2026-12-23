# -*- coding: utf-8 -*-
"""son-sinyal ödev projesi
GitHub hesabı: @knyrtsvn

Üç sahneli platform oyunu. Başlatmak için: py son_sinyal.py
Grafikler bu dosyada üretilir. Harici resim, ses veya pip paketi gerekmez.
"""

import math
import random
import struct
import sys
import time
import zlib
from functools import lru_cache
from math import sin, cos, pi, hypot

try:
    import tkinter as tk
except ImportError:
    raise SystemExit("Python kurulumunda Tcl/Tk and IDLE bileşenini etkinleştir.")

PROJE_ADI = "son-sinyal ödev projesi"
GITHUB_KULLANICISI = "knyrtsvn"

W, H = 400, 225
BEYAZ, SARI, MAVI, KIRMIZI = "#fff5dc", "#ffcb56", "#63fbec", "#ff6176"
KOYU, SOLUK = "#101329", "#b7c4e2"
ADLAR = ("Güneş Vadisi", "Kristal Geçit", "Yörünge Kalesi")
HEDEFLER = ("3 çekirdeği topla", "3 röleyi çalıştır", "Muhafızı yen")
RENK = (SARI, MAVI, "#ff8299")
SINIR = (1960, 2050, 400)
ADIM = 1 / 120
MUHAFIZ_CAN = 74


def sinir(x, alt, ust):
    return max(alt, min(ust, x))


# --- Haritalar ---------------------------------------------------------------
# Sabit platformlar (sol, üst, genişlik). Kısa platformlar havada asılıdır.
ZEMIN = [
    [(0, 182, 240), (148, 147, 77), (281, 174, 141), (337, 130, 68),
     (461, 159, 107), (608, 179, 153), (664, 139, 80), (786, 113, 73),
     (808, 180, 100), (949, 169, 153), (1039, 130, 76), (1153, 151, 106),
     (1299, 181, 179), (1340, 140, 77), (1455, 110, 86),
     (1553, 163, 107), (1696, 142, 90), (1809, 178, 151)],
    [(0, 182, 165), (215, 150, 83), (334, 176, 122), (486, 136, 74),
     (606, 165, 104), (820, 152, 124), (995, 176, 150),
     (1184, 135, 80), (1308, 173, 128), (1537, 146, 106),
     (1680, 178, 90), (1810, 140, 72), (1920, 177, 130)],
    [(0, 188, 400), (24, 146, 77), (130, 112, 73), (226, 149, 68)]
]
# Hareketli platformun merkez yolu ve hızı (x, y, genişlik, dx, dy, hız).
ASANSOR = [[], [(742, 154, 59, 27, 15, 1.6), (1460, 154, 61, 28, -23, 1.75)], []]
GOREV = [[(187, 129), (822, 95), (1499, 92)],
         [(524, 136), (1225, 135), (1846, 140)], []]
KAPI = [(1924, 178), (2014, 177), None]
BAYRAK = [(984, 169), (1025, 176), None]
# Devriye dronları (x, y, hareket yarıçapı).
DRON = [[(342, 105, 44), (545, 126, 47), (908, 120, 53), (1195, 105, 42),
         (1372, 103, 54), (1650, 104, 41), (1834, 122, 45)],
        [(388, 117, 40), (632, 106, 39), (881, 93, 52), (1137, 102, 51),
         (1380, 108, 38), (1613, 92, 37), (1773, 106, 58), (1956, 109, 48)], []]
# Lazerler düzenli aralıklarla kapanır. Sarı noktalı çizgi hazırlık uyarısıdır.
LAZER = [(406, 176), (912, 152), (1397, 173), (1721, 178)]


# --- Standart kütüphaneyle küçük piksel çizimleri --------------------------
# Önce mantıksal piksellere çizilir, sonra sonuç Tk tarafından büyütülür.
@lru_cache(None)
def boya(kod):
    return bytes.fromhex(kod.lstrip("#")) + b"\xff"


def karistir(a, b, oran):
    return "#" + "".join("%02x" % round(x+(y-x)*oran)
                          for x, y in zip(boya(a)[:3], boya(b)[:3]))


class Resim:
    def __init__(self, en, boy):
        self.w, self.h = en, boy
        self.satir = [bytearray(en*4) for _ in range(boy)]

    def nokta(self, x, y, renk):
        x, y = round(x), round(y)
        if 0 <= x < self.w and 0 <= y < self.h:
            self.satir[y][4*x:4*x+4] = boya(renk)

    def kutu(self, x, y, en, boy, renk):
        x1, x2 = max(0, int(x)), min(self.w, int(x+en))
        y1, y2 = max(0, int(y)), min(self.h, int(y+boy))
        if x2 > x1 and y2 > y1:
            c = boya(renk) * (x2-x1)
            for j in range(y1, y2):
                self.satir[j][x1*4:x2*4] = c

    def cizgi(self, x, y, xx, yy, renk):
        n = max(1, round(max(abs(xx-x), abs(yy-y))))
        for k in range(n+1):
            self.nokta(x+(xx-x)*k/n, y+(yy-y)*k/n, renk)

    def oval(self, x, y, rx, ry, renk):
        for v in range(-ry, ry+1):
            yatay = round(rx*math.sqrt(max(0, 1-(v/ry)**2)))
            self.kutu(x-yatay, y+v, 2*yatay+1, 1, renk)

    def gorsel(self, kat):
        # PNG satırlarına filtresiz veri yaz. Saydamlık dört kanalda korunur.
        def blok(tip, veri):
            return (struct.pack(">I", len(veri)) + tip + veri +
                    struct.pack(">I", zlib.crc32(tip+veri)))
        veri = b"".join(b"\0"+s for s in self.satir)
        bas = struct.pack(">2I5B", self.w, self.h, 8, 6, 0, 0, 0)
        png = (b"\x89PNG\r\n\x1a\n" + blok(b"IHDR", bas) +
               blok(b"IDAT", zlib.compress(veri, 1)) + blok(b"IEND", b""))
        resim = tk.PhotoImage(data=png, format="png")
        return resim.zoom(kat, kat) if kat != 1 else resim


# Her vadi kendi gökyüzüne, atmosferine ve kaya renklerine sahip.
PALET = [
    ("#2a225a", "#c15383", "#ffac69", "#ffe8a0", "#c35d6d", "#863e68", "#4e2c58"),
    ("#051235", "#164480", "#16889e", "#6beedc", "#1c6984", "#214772", "#192e58"),
    ("#140f31", "#502157", "#be385d", "#ffa263", "#9e2e5c", "#64204b", "#351739")
]


def ufuk(no):
    r = random.Random(780+no)
    f = Resim(W, H)
    ust, orta, alt, isik, dag, uzak, yakin = PALET[no]
    sx, sy = [(292, 83), (278, 71), (203, 87)][no]
    for y in range(H):
        a = min(1, y/133)
        c = karistir(ust, orta, a*2) if a < .5 else karistir(orta, alt, 2*a-1)
        f.kutu(0, y, W, 1, c)
    for _ in range(185):
        x, y = r.randrange(W), r.randrange(104)
        f.nokta(x, y, r.choice([isik, "#ceb9df", "#b0a3ca"]))
        if r.random() < .045:
            f.kutu(x-1, y, 3, 1, isik)
            f.kutu(x, y-1, 1, 3, isik)
    # Gezegenin ışık halesi, arkadaki halkalar ve ön taraftaki ışık çizgileri.
    cap = (35, 33, 40)[no]
    for c in range(10, 0, -1):
        f.oval(sx, sy, cap+c*2, cap+c*2, karistir(orta, alt, 1-c*.066))
    for on in [False, True]:
        if on:
            for v in range(-cap, cap+1):
                w = round(math.sqrt(cap**2-v**2))
                renk = karistir(isik, alt, (v+cap)/(2*cap))
                if no == 2:
                    renk = karistir("#25122d", "#571939", (v+cap)/(2*cap))
                elif v in (6, 10, 13, 14, 22, 24, 25, 28):
                    renk = karistir(renk, orta, .35)
                f.kutu(sx-w, sy+v, 2*w+1, 1, renk)
            if no == 1:
                for _ in range(13):
                    f.oval(sx+r.randint(-17, 17), sy+r.randint(-22, 20),
                           r.randint(2, 6), r.randint(1, 3), "#4dd1ce")
            if no == 2:
                for i in range(360):
                    f.nokta(sx+cos(i*pi/180)*cap, sy+sin(i*pi/180)*cap, isik)
        for t in range(480):
            a = t*pi/480+(0 if on else pi)
            for j, co in [(0, isik), (1, isik), (2, alt), (5, isik)]:
                u = (78+j)*cos(a)
                v = 10*sin(a)-.26*u+j*.4
                f.nokta(sx+u, sy+v, co)
    # Yatay bulut katmanları.
    for i in range(42):
        x, y = r.randint(-30, 390), r.randint(48, 131)
        c = karistir(orta, alt, sinir((y-35)/99, .05, .94))
        f.kutu(x, y, r.randint(18, 70), 1, c)
        for j in range(r.randint(1, 5)):
            f.kutu(x+r.randint(-6, 36), y-r.randint(1, 4), r.randint(8, 32), 2, c)
    for k, taban in enumerate([141, 156, 177]):
        renk = [dag, uzak, yakin][k]
        kenar = karistir(renk, isik, .25)
        x, y = -10, taban
        while x < W:
            dx = r.randint(14, 44)
            yy = taban - r.randint(7, 54 if k != 2 else 42)
            for j in range(dx):
                dy = round(y + (yy-y)*j/dx + r.randint(0, 2))
                f.kutu(x+j, dy, 1, H-dy, renk)
                if yy < y:
                    f.kutu(x+j, dy, 1, r.randint(1, 6), kenar)
            x += dx
            y = yy
    return f


def siluet(no):
    # Bu katman kameradan daha yavaş kayar ve kendini tekrarlar.
    f = Resim(480, H)
    r = random.Random(149+no)
    c = ["#342449", "#102348", "#291733"][no]
    c2 = ["#533058", "#16335a", "#452047"][no]
    renk = RENK[no]
    for x in range(0, f.w, 4):
        y = round(177+6*sin(x*.049)+8*cos(x*.09))+r.randrange(6)
        f.kutu(x, y, 4, H-y, c)
    for x in range(0, 480, 11):
        h, w = r.randrange(12, 43), r.randrange(9, 26)
        f.kutu(x, 193-h, w, h, c)
        f.kutu(x, 193-h, w, 2, c2)
        for y in range(196-h, 190, 5):
            for a in range(1, w-2, 4):
                if r.random() < .36:
                    f.kutu(x+a, y, 2, 1, renk if r.random() < .33 else c2)
    if no == 1:
        for x in range(1, 479, 17):
            h = r.randint(25, 81)
            for j in range(h):
                w = min(j//3, 10)
                xx = x+int(j*.19)
                f.kutu(xx-w, 183-h+j, 2*w+1, 1, c2)
                f.kutu(xx-w, 183-h+j, w, 1, c)
                f.kutu(xx+w, 183-h+j, 1, 1, "#227f96")
            f.kutu(x, 0, 13, r.randrange(13, 38), c)
            for j in range(22):
                f.kutu(x+j//4, 23+j, 12-j//2, 1, c)
    else:
        for x, y in [(31, 96), (119, 132), (233, 112), (364, 99), (450, 124)]:
            f.kutu(x-5, y+12, 11, 70, c)
            f.kutu(x-3, y-3, 7, 27, c)
            f.kutu(x-9, y+8, 19, 3, c)
            f.kutu(x, y-13, 1, 15, c)
            f.kutu(x-1, y-15, 3, 2, renk)
            for i in range(4):
                f.kutu(x+2, y+i*4, 1, 2, renk)
            for j in range(88):
                f.nokta(x+j, y+9+21*sin(j*pi/88)+j*.12, c)
            if no == 0:
                f.oval(x-7, y+3, 8, 3, c)
                f.cizgi(x-14, y+2, x-20, y-6, c)
                f.nokta(x-20, y-7, renk)
            else:
                f.kutu(x-14, y+19, 29, 3, c)
                f.kutu(x-7, y+23, 15, 40, c)
    return f


def platform_ciz(f, x, y, w, no, ucan=False):
    r = random.Random(500*x+3*y+no)
    renk, isik, tas, golge = [
        ("#48cc9e", "#affdb3", "#332340", "#211931"),
        ("#3be1ec", "#b6fff6", "#1b3664", "#0c183b"),
        ("#ff685d", "#ffc998", "#442444", "#1c1634")][no]
    if ucan:
        renk, isik = "#ffab40", "#fff1aa"
    h = (13 if ucan else 18) if y < 157 or ucan else H-y
    f.kutu(x, y, w, h, golge)
    f.kutu(x, y+4, w, h-6, tas)
    for j in range(x+2, x+w-3, 12):
        f.kutu(j, y+7, 9, 2, golge)
        f.kutu(j, y+10, 3, 2, golge)
        f.kutu(j+6, y+10, 2, 1, renk)
        for v in range(y+15, y+h-4, 7):
            f.kutu(j, v, r.randint(3, 11), 5, golge)
    f.kutu(x, y, w, 4, renk)
    f.kutu(x, y, w, 1, isik)
    for j in range(x+2, x+w-3, 4):
        f.kutu(j, y+2, 2, r.randint(1, 4), renk)
        if no == 0 and not ucan:
            if r.random() < .48:
                f.kutu(j, y-2, 1, 2, renk)
                f.nokta(j+1, y-3, r.choice([SARI, isik, "#ff8167"]))
            if r.random() < .16:
                for v in range(r.randint(4, 21)):
                    f.kutu(j+int(sin(v/3)*2), y+5+v, 1+int(v%4==2), 1, "#229883")
        if no == 1 and not ucan and r.random() < .22:
            for v in range(r.randint(3, 10)):
                f.kutu(j, y+h+v, 3-v//4, 1, "#287696")


def arazi(no):
    f = Resim(SINIR[no], H)
    for x, y, w in ZEMIN[no]:
        platform_ciz(f, x, y, w, no)
    return f

# --- Karakterler ------------------------------------------------------------
PILOT = [
    "          yy        ",
    "          oo        ",
    "         kk         ",
    "      kkkkkkkkk     ",
    "     kwwwwwwwwwk    ",
    "    kwwwwwwwwwwwk   ",
    "   kswskkkkkkkkkk   ",
    "   kywkbddddddddk   ",
    "   koskbddttddttk   ",
    "   ksskbddttddttk   ",
    "    ksskddddddddk   ",
    "     ksskkkkkkkk    ",
    "   koooyyyyyyyk     ",
    "  kbbkoooooook      ",
    "  ktbkwwwwwskkk     ",
    "  kbkwskttskwwwkkk  ",
    "   kksskkkksbbsswtk ",
    "     kbbbbbbkkkkkk  ",
    "      kkkkkk        "
]
AVCI = [
    "   yy             yy   ",
    "   oo             oo   ",
    "   kkk  sssssss  kkk   ",
    "  kssskwwwwwwwwwksssk  ",
    "kkssbbsssssssssssbbsskk",
    "kbbbbkkkkkkkkkkkkkbbbbk",
    " ksskkbbrrrrrrrbbkkssk ",
    " kbbkbbrrwwwwwrrbbkbbk ",
    "  rrkkbbrrrrrrrbbkkrr  ",
    "  oo kkbbdddddbbkk oo  ",
    "       kkkkkkkkk       ",
    "         yy yy         "
]
PAINT = {"k": "#100f29", "b": "#384170", "s": "#8197c0", "d": "#112442",
         "t": "#4dfff1", "y": "#ffd756", "o": "#ff6a3a", "w": "#fff8df", "r": KIRMIZI}


def karakter(yon, adim):
    f = Resim(26, 24)
    for j, satir in enumerate(PILOT):
        for i, harf in enumerate(satir):
            if harf in PAINT:
                f.nokta(i+3, j, PAINT[harf])
    for i, dx in enumerate([8, 14]):
        dx += [-1, 1][i] * [0, 2, -1, 2][adim]
        y = 18 - (2 if (adim == 2 and i == 1) or (adim == 3 and not i) else 0)
        f.kutu(dx, y, 5, 5, PAINT["k"])
        f.kutu(dx+1, y+1, 3, 2, PAINT["s"])
        f.kutu(dx, y+2, 6, 3, PAINT["k"])
        f.kutu(dx+1, y+2, 4, 2, PAINT["w"])
    if yon == -1:
        f.satir = [bytearray(b"".join(a[j:j+4] for j in range(len(a)-4, -1, -4)))
                   for a in f.satir]
    return f


def avci():
    f = Resim(23, 12)
    for y, line in enumerate(AVCI):
        for x, c in enumerate(line):
            if c in PAINT:
                f.nokta(x, y, PAINT[c])
    return f


def muhafiz():
    f = Resim(94, 76)
    k, lac, metal, acik = "#120e28", "#272343", "#57587a", "#d2b4c3"
    for d in (-1, 1):
        def parca(x, y, w, h, c):
            f.kutu(47+x if d == 1 else 47-x-w, y, w, h, c)
        for j in range(38):
            en = max(4, 16-abs(12-j)//2)
            parca(27+j//8, 19+j, en, 1, k)
            parca(29+j//8, 20+j, en-4, 1, metal if j < 7 else lac)
        for j in range(4):
            parca(34+j, 33+j*4, 7, 2, KIRMIZI if j < 3 else acik)
        parca(32, 54, 11, 11, k)
        parca(33, 60, 9, 4, metal)
        parca(34, 65, 7, 3, KIRMIZI)
        parca(35, 68, 5, 3, SARI)
        parca(17, 43, 9, 19, k)
        for j in range(4):
            parca(18, 49+j*3, 6, 2, metal)
        for j in range(26):
            x = 29-j//2
            parca(x, j+1, 4+j//5, 1, k)
            parca(x+1, j+1, 2+j//6, 1, KIRMIZI if j < 8 else acik)
    for n, c in [(29, k), (26, metal), (23, lac), (20, k), (17, "#9b2a51"), (15, k)]:
        f.oval(47, 36, n, n, c)
    for i in range(12):
        a = i*pi/6
        f.kutu(round(46+24*cos(a)), round(35+24*sin(a)), 3, 3, acik)
    for d in (-1, 1):
        for j in range(16):
            x = 47 if d > 0 else 46-(14+j)
            f.kutu(x, j+6, 14+j, 1, k if j < 2 or j > 13 else acik if j < 6 else metal)
        for j in range(19):
            f.kutu(47+d*j-1, 20-j//3, 3, 3, k)
            f.kutu(47+d*j-1, 19-j//3, 3, 1, KIRMIZI)
    f.kutu(43, 4, 9, 10, k)
    f.kutu(45, 6, 5, 6, SARI)
    return f


# --- Kısa ses efektleri ------------------------------------------------------
# Windows'ta üretilen sesler ayrı iş parçacığında çalınır. Sessiz mod da çalışır.
class Ses:
    def __init__(self):
        self.acik = sys.platform == "win32"
        self.hazir = False
        if self.acik:
            try:
                import winsound
                import queue
                import threading
                self.kuyruk = queue.Queue(maxsize=3)
                self.hazir = True
                threading.Thread(target=self.cal, daemon=True).start()
            except ImportError:
                self.acik = False

    def cal(self):
        import io
        import wave
        import winsound
        notalar = {"zipla": (340, 525), "pil": (784, 1047, 1319), "vur": (165, 90, 62),
                   "bitir": (523, 659, 784, 1047, 1319, 1568), "ates": (710, 290),
                   "atil": (380, 175), "kontrol": (525, 784, 1047), "yenil": (330, 247, 165, 82)}
        kayit = {}
        while True:
            ad = self.kuyruk.get()
            if not self.acik:
                continue
            if ad not in kayit:
                n = 340 if ad == "ates" else 1150 if ad in ("bitir", "yenil") else 660
                cikti = io.BytesIO()
                with wave.open(cikti, "wb") as wav:
                    wav.setparams((1, 1, 16000, 0, "NONE", ""))
                    for hz in notalar[ad]:
                        wav.writeframes(bytes(int(128+min(1, i/80)*(1-i/n)*21*(
                            sin(i*hz*pi/8000)+.25*sin(i*hz*pi/4000))) for i in range(n)))
                kayit[ad] = cikti.getvalue()
            try:
                winsound.PlaySound(kayit[ad], winsound.SND_MEMORY | winsound.SND_NODEFAULT)
            except (RuntimeError, OSError):
                self.acik = self.hazir = False
                return

    def ver(self, ad):
        if self.acik and self.hazir and not self.kuyruk.full():
            self.kuyruk.put_nowait(ad)


# --- Simülasyon -------------------------------------------------------------
# Oyun sınıfı pencere veya çizim koduna ihtiyaç duymaz.
class Oyun:
    def __init__(self, ses=lambda ad: None):
        self.ses = ses
        self.tuslar = set()
        self.r = random.Random(42)
        self.rekor = 0
        self.yeni()
        self.durum = "menu"

    def yeni(self):
        self.puan = self.sure = self.deneme = 0
        self.sahne(0)

    def sahne(self, no):
        self.no = no
        self.onceki = self.puan
        self.durum = "oyun"
        self.tuslar.clear()
        self.t = self.kamera = self.sars = 0
        self.can = 5
        self.nokta = (44, ZEMIN[no][0][1])
        self.kayit = False
        self.toplanan = set()
        self.bonus = []
        self.kalpler = []
        for i, (x, y, w) in enumerate(ZEMIN[no]):
            if no != 2 and w > 72 and y > 130 and (i != 0 or no == 0):
                for j in range(3):
                    bx = x + w*.43 + 13*j
                    if not any(abs(bx-a) < 22 and abs(y-15-b) < 28 for a, b in GOREV[no]):
                        if no != 1 or all(abs(bx-lx) > 6 for lx, ly in LAZER):
                            self.bonus.append((bx, y-16))
        self.kalpler = [[(704, 122), (1745, 125)], [(859, 135), (1580, 129)],
                        [(158, 95)]][no].copy()
        self.dronlar = [dict(x=x, y=y, x0=x, y0=y, alan=w, can=2+no,
                             bekle=1.5+i*.22, id=i, darbe=0)
                        for i, (x, y, w) in enumerate(DRON[no])]
        self.oyuncu_mermi = []
        self.dusman_mermi = []
        self.efekt = []
        self.iz = []
        self.uyari = []
        self.muhafiz = {"x": 312, "y": 96, "can": MUHAFIZ_CAN, "darbe": 0}
        self.final = 0
        self.ates_sayac = 1.45
        self.isin_sayac = 3.45
        self.guc = 1
        self.platformlar = self.hareketli(0)
        self.yerles()
        self.bilgi, self.bilgi_sure = "", 0

    def yerles(self):
        self.x, self.y = self.nokta
        self.dx = self.dy = 0
        self.yerde = True
        self.binilen = None
        self.yon = 1
        self.ziplama = 2
        self.tolerans = .10
        self.istek = self.hizli = self.soguma = self.silah = 0
        self.koruma = .8

    def duyur(self, yazi, sure=1.6):
        self.bilgi, self.bilgi_sure = yazi, sure

    def hareketli(self, t):
        return [(x+dx*sin(v*t), y+dy*sin(v*t), w)
                for x, y, w, dx, dy, v in ASANSOR[self.no]]

    def bas(self, tus):
        if tus in self.tuslar:
            return
        self.tuslar.add(tus)
        if self.durum == "menu":
            if tus == "return":
                self.yeni()
                self.ses("kontrol")
            return
        if tus == "q" and self.durum in ("bekle", "bitti", "kayip", "gecis"):
            self.durum = "menu"
            self.tuslar.clear()
            return
        if tus in ("p", "escape"):
            if self.durum in ("bekle", "oyun"):
                self.durum = "bekle" if self.durum == "oyun" else "oyun"
                self.tuslar.clear()
            return
        if tus == "r" and self.durum in ("bekle", "oyun", "kayip"):
            self.deneme += 1
            self.puan = self.onceki
            self.sahne(self.no)
            return
        if tus == "return":
            if self.durum == "gecis":
                self.sahne(self.no+1)
            elif self.durum == "bitti":
                self.yeni()
            elif self.durum == "kayip":
                self.bas("r")
            elif self.durum == "bekle":
                self.durum = "oyun"
                self.tuslar.clear()
            return
        if self.durum != "oyun":
            return
        if tus in ("space", "up", "w"):
            self.istek = .12
        if tus in ("k", "shift_l", "shift_r") and self.soguma <= 0:
            if self.tuslar & {"a", "left"}:
                self.yon = -1
            elif self.tuslar & {"d", "right"}:
                self.yon = 1
            self.hizli, self.soguma = .145, 1.1
            self.dy = 0
            self.ses("atil")

    def patla(self, x, y, renk, adet=12, hiz=62):
        for _ in range(adet):
            a, v = self.r.random()*pi*2, self.r.uniform(15, hiz)
            self.efekt.append((x, y, v*cos(a), v*sin(a)-18,
                               self.r.uniform(.15, .59), renk, self.r.choice([1, 2, 2, 3])))

    def zarar(self, dustu=False):
        if (not dustu and (self.koruma > 0 or self.hizli > 0)) or self.durum != "oyun":
            return
        self.sars = .16
        self.can -= 1
        self.patla(self.x, self.y-10, KIRMIZI)
        if self.can <= 0:
            self.durum = "kayip"
            self.ses("yenil")
            return
        self.ses("vur")
        if dustu:
            self.yerles()
            self.kamera = sinir(self.x-128, 0, SINIR[self.no]-W)
            self.dusman_mermi.clear()
            self.oyuncu_mermi.clear()
            self.iz.clear()
            self.duyur("Kontrol noktasına döndün" if self.kayit else "Başlangıca döndün")
        self.koruma = 1.45

    def bitir(self):
        self.durum = "bitti" if self.no == 2 else "gecis"
        self.puan += 500 + self.can*50
        if self.no == 2:
            self.rekor = max(self.rekor, self.puan)
        self.ses("bitir")
        self.tuslar.clear()

    def fizik(self, dt):
        onceki = self.platformlar
        self.platformlar = self.hareketli(self.t)
        if self.binilen is not None:
            i = self.binilen
            self.x += self.platformlar[i][0]-onceki[i][0]
            self.y = self.platformlar[i][1]
        sag = bool(self.tuslar & {"d", "right"})
        sol = bool(self.tuslar & {"a", "left"})
        isaret = int(sag)-int(sol)
        if isaret and self.hizli <= 0:
            self.yon = isaret
        if self.yerde:
            self.tolerans = .10
            self.ziplama = 2
        else:
            self.tolerans -= dt
            if self.tolerans <= 0:
                self.ziplama = min(1, self.ziplama)
        # Tam kenarda geç basılan veya yere değmeden az önce girilen zıplamayı da algıla.
        if self.istek > 0 and self.ziplama > 0 and self.hizli <= 0:
            self.dy = -237 if self.ziplama == 2 else -216
            self.ziplama -= 1
            self.istek = self.tolerans = 0
            self.patla(self.x, self.y-2, MAVI, 7, 43)
            self.ses("zipla")
        self.istek -= dt
        eski_y = self.y
        if self.hizli > 0:
            self.dx = self.yon*349
            self.dy = 0
            if not self.iz or self.iz[-1][2] < .127:
                self.iz.append((self.x, self.y, .16, self.yon))
        else:
            self.dx += sinir(isaret*111-self.dx, -1290*dt, 1290*dt)
            self.dy = min(315, self.dy+607*dt)
        self.x = sinir(self.x+self.dx*dt, 8, SINIR[self.no]-8)
        self.y += self.dy*dt
        if self.y < 37:
            self.y, self.dy = 37, max(self.dy, 0)
        # Tek yönlü zeminler: yalnızca yukarıdan aşağı kesişmede üzerine inilir.
        self.yerde, self.binilen = False, None
        sabit = ZEMIN[self.no]
        if self.dy >= 0:
            for i, (x, y, w) in enumerate(sabit+self.platformlar):
                if x-5 <= self.x <= x+w+5 and eski_y <= y+.6 and self.y >= y:
                    if not self.yerde and self.dy > 174:
                        self.patla(self.x, y-2, SOLUK, 5, 28)
                    self.y, self.dy, self.yerde = y, 0, True
                    if i >= len(sabit):
                        self.binilen = i-len(sabit)
        if self.y > H+8:
            self.zarar(True)
        hedef = sinir(self.x-130, 0, SINIR[self.no]-W)
        self.kamera += (hedef-self.kamera)*min(dt*7.8, 1)

    def nesneler(self):
        no = self.no
        for liste, kalp in [(self.bonus, False), (self.kalpler, True)]:
            for x, y in liste[:]:
                if abs(self.x-x) <= 11 and abs(self.y-11-y) <= 14:
                    if kalp and self.can == 5:
                        continue
                    liste.remove((x, y))
                    self.patla(x, y, KIRMIZI if kalp else SARI, 6)
                    if kalp:
                        self.can += 1
                    self.puan += 25
                    self.ses("pil")
        if no == 2:
            return
        for i, (x, y) in enumerate(GOREV[no]):
            if i in self.toplanan:
                continue
            temas = abs(self.x-x) <= 14 and abs(self.y-11-y) <= 16
            if no == 1:
                temas = abs(self.x-x) <= 12 and abs(self.y-y) < 2 and self.yerde
            if temas:
                self.toplanan.add(i)
                self.puan += 200
                self.patla(x, y-5, RENK[no], 21, 86)
                self.ses("kontrol")
                self.duyur("Çıkış açıldı!" if len(self.toplanan) == 3 else
                           ("Çekirdek alındı" if no == 0 else "Röle çalışıyor"), 1.25)
        bx, by = BAYRAK[no]
        if not self.kayit and abs(self.x-bx) < 16 and abs(self.y-by) < 15:
            self.kayit = True
            self.nokta = (bx, by)
            self.can = min(5, self.can+1)
            self.ses("kontrol")
            self.duyur("Kontrol noktası kaydedildi")
        kx, ky = KAPI[no]
        if abs(self.x-kx) < 17 and abs(self.y-ky) < 25:
            if len(self.toplanan) == 3:
                self.bitir()
            else:
                self.duyur("Kapı kilitli. Oku takip et.", .6)

    def lazer_zamani(self, i):
        return (self.t + i*.53) % 2.9

    def dusman_atesi(self, x, y, hiz, aci=0, boy=3):
        yon = math.atan2(self.y-11-y, self.x-x)+aci
        self.dusman_mermi.append((x, y, hiz*cos(yon), hiz*sin(yon), boy))

    def dusmanlar(self, dt):
        if self.no == 1:
            for i, (x, y) in enumerate(LAZER):
                if self.lazer_zamani(i) < 1.05 and abs(self.x-x) < 7 and abs(self.y-11-(y-32)) < 42:
                    self.zarar()
        for d in self.dronlar:
            i = d["id"]
            d["x"] = d["x0"]+d["alan"]*sin(1.62*self.t+i)
            d["y"] = d["y0"]+9*sin(2.4*self.t+i)
            d["darbe"] -= dt
            if abs(self.x-d["x"]) > 175:
                continue
            d["bekle"] -= dt
            if d["bekle"] < 0:
                self.dusman_atesi(d["x"], d["y"], 65+self.no*17)
                d["bekle"] = 2.4-.36*self.no
            if abs(d["x"]-self.x) < 14 and abs(d["y"]-self.y+10) < 14:
                self.zarar()
        if self.no == 2:
            self.boss(dt)

    def boss(self, dt):
        b = self.muhafiz
        if self.guc == 1 and b["can"] <= MUHAFIZ_CAN//2:
            self.guc = 2
            self.duyur("İkinci evre! Işınlardan kaç.", 1.8)
            self.patla(b["x"], b["y"], KIRMIZI, 45, 120)
            self.sars = .18
        b["x"] = 312 + 27*sin(self.t*1.14)
        b["y"] = 95 + 28*sin(self.t*1.56)
        b["darbe"] -= dt
        self.ates_sayac -= dt
        self.isin_sayac -= dt
        if self.ates_sayac <= 0:
            for a in (-.27, 0, .27) if self.guc == 2 else (-.23, 0, .23):
                self.dusman_atesi(b["x"], b["y"], 90+self.guc*12, a, 4)
            self.ates_sayac = 1.86 if self.guc == 1 else 1.47
        if self.isin_sayac <= 0:
            self.uyari.append([self.x, 1.32])
            if self.guc == 2:
                self.uyari.append([self.x+78 if self.x < 192 else self.x-78, 1.32])
            self.isin_sayac = 3.16 if self.guc == 1 else 2.5
        for l in self.uyari[:]:
            l[1] -= dt
            if 0 < l[1] < .44 and abs(self.x-l[0]) <= 13:
                self.zarar()
            if l[1] <= 0:
                self.uyari.remove(l)
        if hypot(b["x"]-self.x, b["y"]-self.y+11) < 33:
            self.zarar()

    def savas(self, dt):
        hedefler = [self.muhafiz] if self.no == 2 else self.dronlar
        if self.tuslar & {"j", "x", "mouse"} and self.silah <= 0:
            self.silah = .188
            x, y = self.x, self.y-9
            yakin = [d for d in hedefler if self.no == 2 or
                     (abs(d["x"]-x) < 198 and -12 < d["x"]-self.kamera < W+12)]
            if yakin:
                h = min(yakin, key=lambda d: hypot(d["x"]-x, d["y"]-y))
                vx, vy = h["x"]-x, h["y"]-y
                if abs(vx) > 1 and not self.hizli:
                    self.yon = 1 if vx > 0 else -1
            else:
                vx, vy = self.yon, 0
            katsayi = 340/max(1, hypot(vx, vy))
            self.oyuncu_mermi.append((x, y, vx*katsayi, vy*katsayi, 0))
            self.ses("ates")
        kalan = []
        for x, y, vx, vy, yas in self.oyuncu_mermi:
            x, y = x+vx*dt, y+vy*dt
            if yas > 1.3:
                continue
            for h in hedefler:
                if hypot(x-h["x"], y-h["y"]) < (31 if self.no == 2 else 13):
                    h["can"] -= 1
                    h["darbe"] = .085
                    self.patla(x, y, MAVI, 4)
                    if h["can"] <= 0:
                        if self.no == 2:
                            self.puan += 1250
                            self.durum = "zafer"
                            self.uyari.clear()
                            self.oyuncu_mermi.clear()
                            self.dusman_mermi.clear()
                            self.ses("vur")
                            return
                        self.puan += 125
                        self.patla(h["x"], h["y"], SARI, 20, 90)
                        self.dronlar.remove(h)
                    break
            else:
                kalan.append((x, y, vx, vy, yas+dt))
        self.oyuncu_mermi = kalan
        kalan = []
        for x, y, vx, vy, r in self.dusman_mermi:
            x, y = x+vx*dt, y+vy*dt
            if abs(x-self.x) < 5+r and abs(y-self.y+11) < 8+r:
                self.zarar()
            elif -14 < y < H+10 and -55 < x-self.kamera < W+55:
                kalan.append((x, y, vx, vy, r))
        self.dusman_mermi = kalan

    def patlama_sahnesi(self, dt):
        # Son isabette kahramanı durdur, muhafızın gövdesini parçala.
        eski = self.final
        self.final += dt
        b = self.muhafiz
        if int(eski*9) != int(self.final*9) and self.final < .85:
            self.patla(b["x"]+self.r.randint(-29, 29), b["y"]+self.r.randint(-23, 24),
                       self.r.choice([SARI, MAVI, KIRMIZI, BEYAZ]), 18, 95)
        self.parcaciklar(dt)
        if self.final > 1.14:
            self.bitir()

    def guncelle(self, dt):
        if self.durum == "zafer":
            self.patlama_sahnesi(dt)
            return
        if self.durum != "oyun":
            return
        self.t += dt
        self.sure += dt
        for k in ("hizli", "soguma", "silah", "koruma", "bilgi_sure", "sars"):
            setattr(self, k, max(0, getattr(self, k)-dt))
        self.fizik(dt)
        if self.durum == "oyun":
            self.nesneler()
        if self.durum == "oyun":
            self.dusmanlar(dt)
        if self.durum == "oyun":
            self.savas(dt)
        self.parcaciklar(dt)

    def parcaciklar(self, dt):
        self.iz = [(x, y, kalan-dt, d) for x, y, kalan, d in self.iz if kalan > dt]
        self.efekt = [(x+vx*dt, y+vy*dt, vx, vy+180*dt, kalan-dt, c, n)
                      for x, y, vx, vy, kalan, c, n in self.efekt if kalan > dt]

# --- Pencere, çizim ve giriş ------------------------------------------------
HARF = {
    "S": ("11111","10000","10000","11111","00001","00001","11111"),
    "O": ("11111","10001","10001","10001","10001","10001","11111"),
    "N": ("10001","11001","11001","10101","10011","10011","10001"),
    "İ": ("111","010","010","010","010","010","111"),
    "Y": ("10001","10001","01010","00100","00100","00100","00100"),
    "A": ("01110","11011","10001","11111","10001","10001","10001"),
    "L": ("10000","10000","10000","10000","10000","10000","11111")
}


def logo():
    f = Resim(195, 94)
    for y, metin, renk, alt in [(3, "SON", "#fffde4", "#ffdfab"),
                                (54, "SİNYAL", "#fff285", "#ff9934")]:
        for dy, yan, c in [(5, 2, "#17112f"), (2, 2, "#201333"), (3, 0, "#bc473b"), (0, 0, None)]:
            x = 3
            for harf in metin:
                matris = HARF[harf]
                for v, satir in enumerate(matris):
                    for u, d in enumerate(satir):
                        if d == "1":
                            f.kutu(x+u*5-yan, y+v*5+dy-yan, 5+2*yan, 5+2*yan,
                                   c or karistir(renk, alt, v/6))
                if harf == "İ":
                    f.kutu(x+5-yan, y+dy-7-yan, 5+2*yan, 4+2*yan, c or renk)
                x += len(matris[0])*5+5
    return f


def zaman(saniye):
    return f"{int(saniye)//60:02d}:{int(saniye)%60:02d}"


class Ekran:
    def __init__(self, kok):
        self.kok = kok
        kok.title(PROJE_ADI)
        kok.configure(bg=KOYU)
        self.k = max(1, min(4, (kok.winfo_screenwidth()-24)//W,
                            (kok.winfo_screenheight()-88)//H))
        kok.resizable(False, False)
        self.a = tk.Canvas(kok, width=W*self.k, height=H*self.k, bg=KOYU,
                           highlightthickness=0, borderwidth=0)
        self.a.pack()
        self.ses = Ses()
        self.g = Oyun(self.ses.ver)
        self.resim = {}
        self.son = -1
        self.anim = 0
        self.alanlar = []
        self.imlec = None
        self.birikim = 0
        self.bekleyen = {}
        self.hazirla()
        self.sahne_cizimleri(0)
        kok.bind("<KeyPress>", self.bas)
        kok.bind("<KeyRelease>", self.birak)
        kok.bind("<FocusOut>", self.odak)
        self.a.bind("<ButtonPress-1>", self.tik)
        kok.bind("<ButtonRelease-1>", lambda e: self.g.tuslar.discard("mouse"))
        self.a.bind("<Motion>", self.uzerinde)
        self.a.focus_set()
        self.once = time.perf_counter()
        self.dongu()

    def hazirla(self):
        self.resim["logo"] = logo().gorsel(self.k)
        self.resim["dron"] = avci().gorsel(self.k)
        self.resim["boss"] = muhafiz().gorsel(self.k)
        for yon in [-1, 1]:
            for i in range(4):
                self.resim[yon, i] = karakter(yon, i).gorsel(self.k)
        self.resim["buyuk"] = karakter(1, 0).gorsel(self.k*3)
        tas = Resim(157, 63)
        platform_ciz(tas, 0, 12, 157, 0)
        self.resim["tepe"] = tas.gorsel(self.k)
        for i, (_, _, w, _, _, _) in enumerate(ASANSOR[1]):
            a = Resim(w, 15)
            platform_ciz(a, 0, 0, w, 1, True)
            self.resim["asansor", i] = a.gorsel(self.k)

    def sahne_cizimleri(self, no):
        if self.son != no:
            self.resim["ufuk"] = ufuk(no).gorsel(self.k)
            self.resim["siluet"] = siluet(no).gorsel(self.k)
            self.resim["arazi"] = arazi(no).gorsel(self.k)
            self.son = no

    def bas(self, e):
        key = e.keysym.lower()
        if key == "kp_enter":
            key = "return"
        sayac = self.bekleyen.pop(key, None)
        if sayac:
            self.kok.after_cancel(sayac)
        if key == "m" and key not in self.g.tuslar:
            if self.ses.hazir:
                self.ses.acik = not self.ses.acik
                self.ses.ver("pil")
        self.g.bas(key)

    def birak(self, e):
        key = e.keysym.lower()
        if key == "kp_enter":
            key = "return"
        def sil():
            self.bekleyen.pop(key, None)
            self.g.tuslar.discard(key)
        if key not in self.bekleyen:
            self.bekleyen[key] = self.kok.after_idle(sil)

    def odak(self, e):
        if e.widget == self.kok:
            self.g.tuslar.clear()
            if self.g.durum == "oyun":
                self.g.durum = "bekle"

    def buton_bul(self, e):
        for x, y, w, h, key in self.alanlar:
            if x <= e.x/self.k <= x+w and y <= e.y/self.k <= y+h:
                return key

    def uzerinde(self, e):
        yeni = "hand2" if self.buton_bul(e) else ""
        if self.imlec != yeni:
            self.a.configure(cursor=yeni)
            self.imlec = yeni

    def tik(self, e):
        self.a.focus_set()
        key = self.buton_bul(e)
        if key == "m":
            self.ses.acik = not self.ses.acik
            self.ses.ver("pil")
        elif key:
            self.g.bas(key)
            self.g.tuslar.discard(key)
        elif self.g.durum == "oyun":
            self.g.bas("mouse")

    def res(self, ad, x, y):
        self.a.create_image(round(x*self.k), round(y*self.k),
                            image=self.resim[ad], anchor="nw")

    def kutu(self, x, y, w, h, renk):
        k = self.k
        self.a.create_rectangle(round(x*k), round(y*k), round((x+w)*k), round((y+h)*k),
                                fill=renk, outline="")

    def ciz(self, x, y, xx, yy, renk, en=1):
        k = self.k
        self.a.create_line(round(x*k), round(y*k), round(xx*k), round(yy*k),
                           width=max(1, round(en*k)), fill=renk)

    def yazi(self, x, y, txt, boy=5.2, c=BEYAZ, hiza="center", kalin=True):
        self.a.create_text(round(x*self.k), round(y*self.k), text=txt, fill=c, anchor=hiza,
                           font=("Segoe UI", -max(7, round(boy*self.k)), "bold" if kalin else "normal"))

    def levha(self, x, y, w, h, renk=KOYU, k=2):
        self.kutu(x+k, y, w-2*k, h, renk)
        self.kutu(x, y+k, w, h-2*k, renk)

    def kalp(self, x, y, renk):
        for i, (a, b) in enumerate([(1, 3), (0, 4), (0, 4), (0, 4), (1, 3), (2, 2), (3, 1)]):
            self.kutu(x+a, y+i, b, 1, renk)
            self.kutu(x+8-a-b, y+i, b, 1, renk)
        if renk == KIRMIZI:
            self.kutu(x+1, y+1, 2, 1, "#ffd0ac")

    def pirlanta(self, x, y, r, c):
        x, y = round(x), round(y)
        for v in range(-r, r+1):
            n = r-abs(v)
            self.kutu(x-n, y+v, 2*n+1, 1, c)

    def gok(self, no, kamera, t):
        self.sahne_cizimleri(no)
        self.res("ufuk", 0, 0)
        for i in range(7):
            x = (i*66+50-3*t)%W
            y = 31+(i*79)%61
            if sin(t*3.6+i*4) > .36:
                self.kutu(x, y-1, 1, 3, BEYAZ)
                self.kutu(x-1, y, 3, 1, BEYAZ)
        x = (t*87+136)%620
        self.ciz(W-x, 6+x*.31, W-x+17, 1+x*.31, "#f7b7ab", .55)
        self.kutu(W-x, 6+x*.31, 2, 1, BEYAZ)
        u = -((kamera*.32)%480)
        self.res("siluet", u, 0)
        if u < -80:
            self.res("siluet", u+480, 0)
        for i in range(26):
            x = (13+i*67+4*t-kamera*.5)%W
            y = 38+(i*31-t*10)%170
            self.kutu(x, y, 1 if i%4 else 2, 1, RENK[no])

    def dugme(self, x, y, w, etiket, key="return", tus="ENTER"):
        h = 19
        self.levha(x, y+2, w, h, "#ab5334")
        self.levha(x, y, w, h, SARI)
        self.kutu(x+2, y, w-4, 1, "#fff2ae")
        self.yazi(x+8, y+9.5, etiket, 6.4, KOYU, "w")
        self.levha(x+w-31, y+4, 26, 11, KOYU, 1)
        self.yazi(x+w-18, y+9.5, tus, 4.55, BEYAZ)
        self.alanlar.append((x, y, w, h+2, key))

    def atki(self, x, y, yon, boy, t):
        for i in range(11):
            dy = sin(t*7-i*.47)*2-i*.21
            self.kutu(x-(6+i)*boy*yon, y+dy*boy, boy*1.15, boy*3, "#ff6437")
            self.kutu(x-(6+i)*boy*yon, y+dy*boy, boy*1.15, boy, SARI)

    def menu(self):
        t = self.anim
        self.gok(0, 26*t, t)
        self.res("tepe", 243, 162)
        self.atki(301, 144, 1, 3, t)
        self.res("buyuk", 262, 105)
        for j in range(3):
            self.kutu(25+j*4, 21-j*3, 2, 3+j*3, MAVI)
        self.yazi(41, 20, PROJE_ADI, 6.6, BEYAZ, "w")
        self.yazi(378, 20, f"@{GITHUB_KULLANICISI}", 5.7, BEYAZ, "e")
        self.res("logo", 22, 28)
        self.levha(23, 124, 149, 13, KOYU, 1)
        self.yazi(29, 130.5, "Son vericiyi bul. Sinyali geri getir.", 6, BEYAZ, "w")
        self.dugme(24, 148, 118, "OYUNA BAŞLA")
        if self.g.rekor:
            self.yazi(25, 181, "OTURUM REKORU   "+str(self.g.rekor), 5.3, SARI, "w")
        else:
            self.yazi(25, 181, "01   VADİ      /      02   GEÇİT      /      03   KALE", 5.0, BEYAZ, "w")
        self.alt()

    def alt(self):
        self.kutu(0, 206, W, 19, "#0d1024")
        self.kutu(0, 206, W, .65, "#463862")
        for x, tus, islev, uzun in [
            (10, "A D", "Hareket", 18), (70, "BOŞLUK", "Çift zıpla", 31),
            (148, "X", "Ateş", 12), (192, "SHIFT", "Atıl", 23),
            (242, "R", "Tekrar", 12), (293, "ESC", "Duraklat", 18)
        ]:
            self.levha(x, 211, uzun, 10, "#292c4b", 1)
            self.yazi(x+uzun/2, 216, tus, 4.65, MAVI)
            self.yazi(x+uzun+3, 216, islev, 5.0, BEYAZ, "w", False)
        if self.ses.hazir:
            self.yazi(391, 216, "M  "+("Ses açık" if self.ses.acik else "Sessiz"),
                      4.8, SARI, "e")
            self.alanlar.append((354, 206, 46, 19, "m"))

    def kapi(self, x, y, acik):
        c = MAVI if acik else "#ff7b69"
        self.kutu(x-19, y-37, 38, 37, "#17152d")
        self.levha(x-21, y-42, 42, 12, "#3a3857")
        self.kutu(x-18, y-39, 36, 2, c)
        for d in (-1, 1):
            self.kutu(x+d*16-2, y-34, 5, 34, "#646380")
            self.kutu(x+d*12-1, y-31, 2, 31, c)
        if acik:
            self.kutu(x-10, y-31, 21, 31, "#175373")
            for j in range(5):
                self.kutu(x-10, y-1-(j*6+self.g.t*26)%31, 20, 1, MAVI)
            self.ciz(x-4, y-20, x+3, y-15, BEYAZ, 2)
            self.ciz(x+3, y-15, x-4, y-10, BEYAZ, 2)
        else:
            for j in range(5):
                self.kutu(x-11, y-30+j*6, 22, 5, "#3a3552")
            self.levha(x-6, y-23, 12, 14, KOYU, 1)
            self.kutu(x-4, y-17, 8, 6, SARI)
            self.kutu(x-3, y-21, 6, 4, SARI)
            self.kutu(x-1, y-20, 2, 3, KOYU)

    def dunya(self):
        g = self.g
        no, t, cam = g.no, g.t, self.cam
        self.gok(no, cam, t)
        self.kutu(0, 200, 400, 7, ["#bf4351", "#137faf", "#a03458"][no])
        for i in range(20):
            self.kutu(i*20, 200+2*sin(i+t*5), 21, 2, RENK[no])
        self.res("arazi", -cam, 0)
        for i, (x, y, w) in enumerate(g.platformlar):
            u = x-cam
            if -w < u < W:
                self.res(("asansor", i), u, y)
                for a in (7, w-14):
                    self.kutu(u+a, y+13, 7, 4+2*sin(27*t), MAVI)
                    self.kutu(u+a+2, y+13, 3, 3, BEYAZ)
        if no < 2:
            x, y = KAPI[no]
            if x-cam < W+21:
                self.kapi(x-cam, y, len(g.toplanan) == 3)
            x, y = BAYRAK[no]
            if -14 < x-cam < W+14:
                self.kutu(x-cam-1, y-29, 2, 29, KOYU)
                self.kutu(x-cam+1, y-28, 13, 8, MAVI if g.kayit else SARI)
                self.kutu(x-cam-4, y-3, 9, 3, BEYAZ)
            for i, (x, y) in enumerate(GOREV[no]):
                u = x-cam
                if not -16 < u < W+16:
                    continue
                if no == 0 and i not in g.toplanan:
                    v = y+sin(t*3+i)*2
                    self.pirlanta(u, v, 9, "#582344")
                    self.pirlanta(u, v, 7, "#f4772c")
                    self.pirlanta(u, v, 5, SARI)
                    self.pirlanta(u, v, 3, BEYAZ)
                    for j in range(4):
                        self.kutu(u+11*cos(2*t+j*pi/2), v+11*sin(2*t+j*pi/2), 1.4, 1.4, BEYAZ)
                if no == 1:
                    c = MAVI if i in g.toplanan else SARI
                    self.kutu(u-12, y-4, 24, 5, KOYU)
                    self.kutu(u-10, y-5 if i not in g.toplanan else y-2, 20, 3, c)
                    if i not in g.toplanan:
                        v = y-18+sin(t*4)*1.5
                        self.ciz(u-5, v, u, v+4, c, 2)
                        self.ciz(u, v+4, u+5, v, c, 2)
                        self.yazi(u, v-7, "RÖLE", 5, BEYAZ)
                    else:
                        self.ciz(u-4, y-13, u-1, y-10, c, 2)
                        self.ciz(u-1, y-10, u+5, y-17, c, 2)
        if no == 1:
            for i, (x, y) in enumerate(LAZER):
                u, v = x-cam, g.lazer_zamani(i)
                if not -10 < u < W+10:
                    continue
                aktif = v < 1.05
                c = KIRMIZI if aktif else SARI if v > 2.3 else MAVI
                for j in (y-66, y-3):
                    self.kutu(u-6, j-1, 12, 6, KOYU)
                    self.kutu(u-4, j, 8, 3, c)
                if aktif:
                    self.kutu(u-2, y-61, 5, 59, KIRMIZI)
                    self.kutu(u, y-61, 1, 59, BEYAZ)
                elif v > 2.3:
                    for j in range(7):
                        self.kutu(u, y-58+j*8, 1, 4, SARI)
        for x, y in g.bonus:
            if -5 < x-cam < W+5:
                u, v = x-cam, y+sin(t*4+x*.08)*2
                self.kutu(u-2, v-3, 5, 7, "#af572c")
                self.kutu(u-2, v-3, 4, 6, SARI)
                self.kutu(u-1, v-2, 1, 4, BEYAZ)
        for x, y in g.kalpler:
            if -9 < x-cam < W+9:
                self.levha(x-cam-7, y-7, 14, 14)
                self.kalp(x-cam-3.5, y-3, KIRMIZI)
        for d in g.dronlar:
            u, v = d["x"]-cam, d["y"]
            if -15 <= u <= W+15:
                for a in (u-8, u+9):
                    self.kutu(a-1, v+2, 2, 5+sin(24*t), SARI)
                self.res("dron", u-11, v-6)
                if d["darbe"] > 0 or d["bekle"] < .27:
                    self.kutu(u-5, v, 11, 2, BEYAZ)
                if d["can"] < 2+no:
                    self.kutu(u-6, v-9, 12, 1.6, KOYU)
                    self.kutu(u-6, v-9, 12*d["can"]/(2+no), 1.6, KIRMIZI)
        if no == 2 and g.final < .62:
            self.dev()
        self.pilot()
        for x, y, vx, vy, yas in g.oyuncu_mermi:
            self.ciz(x-cam, y, x-cam-vx*.036, y-vy*.036, MAVI, 2)
            self.kutu(x-cam-1.6, y-1.6, 3.2, 3.2, BEYAZ)
        for x, y, vx, vy, r in g.dusman_mermi:
            self.pirlanta(x-cam, y, r+1, "#9e1c4d")
            self.pirlanta(x-cam, y, r, "#ff405e")
            self.pirlanta(x-cam, y, r-2, BEYAZ)
        for x, y, vx, vy, kalan, c, n in g.efekt:
            self.kutu(x-cam, y, n, n, c)
        self.hud()

    def dev(self):
        g = self.g
        b = g.muhafiz
        x, y = b["x"]-self.cam, b["y"]
        if g.final:
            x += 3*sin(g.final*115)
            y += 2*sin(g.final*178)
        for a, sure in g.uyari:
            a -= self.cam
            if sure > .44:
                for j in range(31, 190, 7):
                    self.kutu(a-1, j, 2, 4, SARI)
                self.levha(a-7, 42, 14, 14, "#980f47")
                self.yazi(a, 49, "!", 10)
            else:
                self.kutu(a-10, 31, 20, 158, "#bb275d")
                self.kutu(a-6, 31, 12, 158, KIRMIZI)
                self.kutu(a-2, 31, 4, 158, BEYAZ)
        for d in [-1, 1]:
            self.kutu(x+37*d-3, y+33, 6, 12+4*sin(g.t*29), "#fd5d3d")
            self.kutu(x+37*d-1, y+33, 2, 8+3*sin(g.t*37), SARI)
        self.res("boss", x-47, y-36)
        c = KIRMIZI if g.guc == 1 else SARI
        self.pirlanta(x, y+2, 12, BEYAZ if b["darbe"] > 0 else c)
        self.pirlanta(x, y+2, 8, "#651735")
        u = x+sinir((g.x-b["x"])/40, -4, 4)
        self.pirlanta(u, y+2, 4, BEYAZ if g.ates_sayac < .31 else c)

    def pilot(self):
        g = self.g
        x, y = g.x-self.cam, g.y
        for i, j, kalan, d in g.iz:
            self.kutu(i-self.cam-6, j-15, 11, 10, MAVI if kalan > .113 else "#2a738f")
        if g.koruma > 0 and int(g.t*15)%2 and g.t > .8:
            for a in (-11, 10):
                self.kutu(x+a, y-17, 2, 10, MAVI)
        a = int(g.t*11)%2 if abs(g.dx) > 12 else 0
        if not g.yerde:
            a = 3 if g.dy < 0 else 2
            if g.dy < 0:
                for u in (-4, 2):
                    self.kutu(x+u, y-2, 3, 4+sin(g.t*36)*2, MAVI)
        if g.yerde and not a:
            y += min(0, round(sin(g.t*4)))
        self.atki(x, y-11, g.yon, 1, g.t)
        self.res((g.yon, a), x-13, y-23)
        if g.silah > .13:
            self.kutu(x+g.yon*10-1, y-9, 3, 2, MAVI)

    def hud(self):
        g = self.g
        no = g.no
        self.levha(7, 6, 83, 24)
        for i in range(5):
            self.kalp(13+i*10, 11, KIRMIZI if i < g.can else "#47324d")
        self.yazi(84, 15, "CAN", 4.5, SOLUK, "e")
        self.kutu(13, 22, 49, 3, "#323451")
        self.kutu(13, 22, 49*(1-g.soguma/1.1), 3, MAVI if not g.soguma else "#5591bf")
        self.yazi(84, 23, "ATIL", 4.3, MAVI, "e")
        self.levha(310, 6, 83, 24)
        self.yazi(317, 13, "PUAN", 4.5, SOLUK, "w")
        self.yazi(386, 13, f"{g.puan:06d}", 6.5, SARI, "e")
        self.yazi(317, 23, "SÜRE", 4.5, SOLUK, "w")
        self.yazi(386, 23, zaman(g.sure), 5.3, BEYAZ, "e")

        self.levha(127, 6, 146, 24)
        self.yazi(135, 13, f"0{no+1} / 03", 5.15, RENK[no], "w")
        self.yazi(265, 13, ADLAR[no] if no != 2 else "Muhafız   /   Evre "+str(g.guc), 6.1, BEYAZ, "e")
        if no == 2:
            self.kutu(135, 21, 130, 4, "#4f2441")
            self.kutu(135, 21, 130*max(0, g.muhafiz["can"])/MUHAFIZ_CAN, 4, KIRMIZI)
        else:
            acik = len(g.toplanan) == 3
            self.yazi(135, 23, "Çıkışa ulaş" if acik else HEDEFLER[no],
                      5.15, MAVI if acik else SOLUK, "w")
            for i in range(3):
                self.pirlanta(241+i*10, 22, 3, RENK[no] if i in g.toplanan else "#454361")
            kalan = [p for i, p in enumerate(GOREV[no]) if i not in g.toplanan]
            hx, hy = min(kalan, key=lambda p: abs(p[0]-g.x)) if kalan else KAPI[no]
            a = hx-self.cam
            if a < 0 or a > 398:
                d = 1 if a > 398 else -1
                u, v = (384 if d == 1 else 16), min(152, hy-9)
                self.levha(u-8, v-8, 16, 16)
                c = MAVI if acik else SARI
                self.ciz(u-2*d, v-4, u+3*d, v, c, 1.8)
                self.ciz(u+3*d, v, u-2*d, v+4, c, 1.8)
        if g.bilgi_sure > 0:
            self.levha(127, 184, 146, 15)
            self.yazi(200, 191, g.bilgi, 5.4, SARI)
        elif g.t < (4.8 if no == 0 else 4):
            yardim = ["İki kez zıpla. X tuşunu basılı tutarak ateş et.",
                      "Sarı düğmelere bas. Kırmızı lazerlerin sönmesini bekle.",
                      "X ile ateş et. Sarı çizgiden uzaklaş."][no]
            self.levha(100, 184, 200, 15)
            self.yazi(200, 191, yardim, 5.25, BEYAZ)
        self.alt()

    def sonuc(self):
        g = self.g
        # Sonuç paneli açıkken fizik ve oyun saati durur.
        durum = g.durum
        bas, alt, btn, c = {
            "bekle": ("Oyun duraklatıldı", HEDEFLER[g.no], "DEVAM ET", MAVI),
            "gecis": ("Sahne tamamlandı", "Sonraki durak  •  "+ADLAR[min(2, g.no+1)], "SONRAKİ SAHNE", SARI),
            "kayip": ("Sinyal kesildi", "Aynı sahneden tekrar başlayabilirsin.", "TEKRAR DENE", KIRMIZI),
            "bitti": ("Sinyal geri geldi!", "Muhafızı yendin. Üç istasyon da çevrim içi.", "YENİ OYUN", MAVI)
        }[durum]
        self.levha(76, 41, 248, 141, "#06091b", 5)
        self.levha(76, 38, 248, 141, c, 5)
        self.levha(77, 39, 246, 139, KOYU, 5)
        self.yazi(200, 53, f"{PROJE_ADI}    /    SAHNE 0{g.no+1}    •    {ADLAR[g.no]}", 5.1, c)
        self.yazi(200, 72, bas, 13.3)
        self.yazi(200, 89, alt, 5.8, SOLUK)
        self.kutu(98, 101, 204, .5, "#393252")
        for x, ad, deger in [(127,"PUAN",g.puan), (200,"SÜRE",zaman(g.sure)),
                             (273,"TEKRAR",g.deneme)]:
            self.yazi(x, 110, ad, 4.5, SOLUK)
            self.yazi(x, 121, str(deger), 7.7, BEYAZ)
        self.dugme(135, 134, 130, btn)
        self.yazi(200, 166, "Q    Ana menü", 5.4, SOLUK)
        self.alanlar.append((165, 158, 70, 16, "q"))

    def cizim(self):
        self.a.delete("all")
        self.alanlar.clear()
        if self.g.durum == "oyun" and self.imlec == "hand2":
            self.a.configure(cursor="")
            self.imlec = ""
        if self.g.durum == "menu":
            self.menu()
        else:
            titresim = sin(self.g.t*130)*self.g.sars*12 if self.g.durum == "oyun" else 0
            self.cam = round(self.g.kamera+titresim)
            self.dunya()
            if self.g.durum not in ("oyun", "zafer"):
                self.sonuc()

    def dongu(self):
        simdi = time.perf_counter()
        dt = min(.075, simdi-self.once)
        self.once = simdi
        self.anim += dt
        self.birikim += dt
        while self.birikim >= ADIM:
            self.g.guncelle(ADIM)
            self.birikim -= ADIM
        self.cizim()
        # Gecikme arttığında hareket hızı değil çizilen kare sayısı düşer.
        ms = int((time.perf_counter()-simdi)*1000)
        self.kok.after(max(3, 16-ms), self.dongu)


def baslat():
    kok = tk.Tk()
    Ekran(kok)
    kok.mainloop()


if __name__ == "__main__":
    baslat()
