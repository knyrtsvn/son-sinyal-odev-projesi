"""Pencere açmadan normal tuş girişleriyle oyun kurallarını dene."""
import unittest
from son_sinyal import ADIM, BAYRAK, H, KAPI, Oyun


def bas(oyun, tus):
    oyun.bas(tus)
    oyun.tuslar.discard(tus)


class OyunTesti(unittest.TestCase):
    def setUp(self):
        self.o = Oyun()
        bas(self.o, "return")

    def test_uc_sahne(self):
        o = self.o
        # Sabit zaman adımı sayesinde doğru tuşlar aynı rotayı tekrarlar.
        rotalar = [
            [114, 206, 386, 547, 641, 735, 846, 1021, 1099, 1235, 1337, 1405, 1521, 1630, 1740],
            [153, 277, 443, 532, 697, 775, 923, 1135, 1223, 1404, 1495, 1610, 1757, 1850]
        ]
        for no, rota in enumerate(rotalar):
            self.assertEqual(o.no, no)
            o.bas("d")
            o.bas("x")
            for _ in range(120*30):
                if rota and o.x >= rota[0] and (o.yerde or o.tolerans > 0):
                    bas(o, "space")
                    rota.pop(0)
                o.guncelle(ADIM)
                if o.durum != "oyun":
                    break
            self.assertEqual(o.durum, "gecis")
            self.assertEqual(o.toplanan, {0, 1, 2})
            bas(o, "return")
        self.assertEqual(o.no, 2)
        o.bas("x")
        o.bas("d")
        for i in range(120*30):
            if o.x > 213:
                o.tuslar.discard("d")
                o.bas("a")
            if o.x < 37:
                o.tuslar.discard("a")
                o.bas("d")
            if i % 131 == 0:
                bas(o, "space")
            o.guncelle(ADIM)
            if o.durum not in ("oyun", "zafer"):
                break
        self.assertEqual(o.durum, "bitti")
        self.assertGreater(o.can, 0)
        self.assertEqual(o.muhafiz["can"], 0)
        self.assertEqual(o.guc, 2)
        self.assertEqual(o.puan, o.rekor)

    def test_duraklat(self):
        o = self.o
        bas(o, "escape")
        o.guncelle(ADIM)
        self.assertEqual(o.t, 0)
        bas(o, "escape")
        o.guncelle(ADIM)
        self.assertGreater(o.t, 0)

    def test_kapi_ve_bayrak(self):
        o = self.o
        o.x, o.y = KAPI[0]
        o.nesneler()
        self.assertEqual(o.durum, "oyun")
        o.x, o.y = BAYRAK[0]
        o.nesneler()
        self.assertTrue(o.kayit)
        o.y = H + 10
        o.guncelle(ADIM)
        self.assertEqual(o.can, 4)
        self.assertEqual(o.x, BAYRAK[0][0])
        for _ in range(4):
            o.zarar(True)
        self.assertEqual(o.durum, "kayip")
        bas(o, "return")
        self.assertEqual(o.can, 5)
        self.assertEqual(o.deneme, 1)
        self.assertFalse(o.kayit)


if __name__ == "__main__":
    unittest.main(verbosity=2)
