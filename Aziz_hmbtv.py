import sys
import os
import random
from abc import ABC, abstractmethod

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QGridLayout, QFrame, QMessageBox,
    QComboBox, QTextEdit, QScrollArea, QProgressBar, QSizePolicy,
    QGraphicsDropShadowEffect
)
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QColor, QFont, QPalette, QLinearGradient, QPainter, QBrush, QPixmap

BETIK_DIZIN = os.path.dirname(os.path.abspath(__file__))
SPORCULAR_DOSYA = os.path.join(BETIK_DIZIN, "sporcular.txt")
RESIMLER_DIZIN = os.path.join(BETIK_DIZIN, "resimler")

def sporcu_resim_yukle(ad, boyut):
    for uzanti in [".jpg", ".jpeg", ".png"]:
        yol = os.path.join(RESIMLER_DIZIN, ad + uzanti)
        if os.path.exists(yol):
            px = QPixmap(yol)
            if not px.isNull():
                return px.scaled(boyut, boyut, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
    return None

class OzelYetenek(ABC):
    def performans_bonusu(self, kart, temel_puan, rakip_kart=None, oyun=None):
        return 0

    def rakip_bonus_carpani(self, kart, rakip_kart=None, oyun=None):
        return 1.0

    def enerji_kaybi_carpani(self, kart, oyun=None):
        return 1.0

    def aciklama(self):
        return "Ozel yetenek yok."


class YetenekYok(OzelYetenek):
    def aciklama(self):
        return "Ozel yetenek yok."


class ClutchPlayer(OzelYetenek):
    def performans_bonusu(self, kart, temel_puan, rakip_kart=None, oyun=None):
        if oyun is not None and oyun.son_3_tur_mu():
            return 10
        return 0

    def aciklama(self):
        return "Son 3 turda +10 bonus."


class Captain(OzelYetenek):
    def aciklama(self):
        return "Ayni branstaki ayni takim kartlarina +5 moral etkisi."


class Legend(OzelYetenek):
    def __init__(self):
        self.kullanildi_mi = False

    def performans_bonusu(self, kart, temel_puan, rakip_kart=None, oyun=None):
        if not self.kullanildi_mi and temel_puan > 0:
            self.kullanildi_mi = True
            return temel_puan
        return 0

    def aciklama(self):
        return "Bir mac boyunca bir kez secilen ozelligin etkisini ikiye katlar."


class Defender(OzelYetenek):
    def rakip_bonus_carpani(self, kart, rakip_kart=None, oyun=None):
        return 0.5

    def aciklama(self):
        return "Rakibin ozel yetenek bonusunu yariya dusurur."


class Veteran(OzelYetenek):
    def enerji_kaybi_carpani(self, kart, oyun=None):
        return 0.5

    def aciklama(self):
        return "Enerji kaybini %50 azaltir."


class Finisher(OzelYetenek):
    def performans_bonusu(self, kart, temel_puan, rakip_kart=None, oyun=None):
        if kart.enerji < 40:
            return 8
        return 0

    def aciklama(self):
        return "Enerjisi dusukken +8 bonus alir."


def yetenek_olustur(yetenek_adi):
    ad = str(yetenek_adi).strip().lower()

    if ad == "legend":
        return Legend()
    elif ad == "captain":
        return Captain()
    elif ad == "clutch player":
        return ClutchPlayer()
    elif ad == "defender":
        return Defender()
    elif ad == "veteran":
        return Veteran()
    elif ad == "finisher":
        return Finisher()
    else:
        return YetenekYok()

class Sporcu(ABC):
    def __init__(self, id, ad, takim, brans, o1, o2, o3, dayaniklilik, enerji,
                 seviye, deneyim, ozel_yetenek, kullanim, kazanma, kaybetme):
        self.id = int(id)
        self.ad = ad
        self.takim = takim
        self.brans = brans

        self.ozellik1 = int(o1)
        self.ozellik2 = int(o2)
        self.ozellik3 = int(o3)

        self.dayaniklilik = int(dayaniklilik)
        self.enerji = int(enerji)
        self.maxEnerji = int(enerji)

        self.seviye = int(seviye)
        self.deneyim = int(deneyim)

        self.ozel_yetenek_adi = ozel_yetenek
        self.ozel_yetenek = yetenek_olustur(ozel_yetenek)

        self.kullanim = int(kullanim)
        self.kazanma = int(kazanma)
        self.kaybetme = int(kaybetme)

        self.kartKullanildiMi = False
        self.seviye_atladi_bu_tur = False

    def sporcuPuaniGoster(self):
        return {
            "ozellik1": self.ozellik1,
            "ozellik2": self.ozellik2,
            "ozellik3": self.ozellik3,
            "enerji": self.enerji,
            "maxEnerji": self.maxEnerji,
            "seviye": self.seviye,
            "deneyim": self.deneyim
        }

    def kartBilgisiYazdir(self):
        return (
            f"ID: {self.id}\n"
            f"Ad: {self.ad}\n"
            f"Takim: {self.takim}\n"
            f"Brans: {self.brans}\n"
            f"Ozellik1: {self.ozellik1}\n"
            f"Ozellik2: {self.ozellik2}\n"
            f"Ozellik3: {self.ozellik3}\n"
            f"Dayaniklilik: {self.dayaniklilik}\n"
            f"Enerji: {self.enerji}/{self.maxEnerji}\n"
            f"Seviye: {self.seviye}\n"
            f"Deneyim: {self.deneyim}\n"
            f"Ozel Yetenek: {self.ozel_yetenek_adi}\n"
            f"Kullanim: {self.kullanim}\n"
            f"Kazanma: {self.kazanma}\n"
            f"Kaybetme: {self.kaybetme}"
        )

    def deneyim_ekle(self, miktar):
        self.deneyim += miktar
        self.seviyeAtlaKontrol()

    def enerji_degistir(self, miktar):
        self.enerji += miktar
        if self.enerji > self.maxEnerji:
            self.enerji = self.maxEnerji
        if self.enerji < 0:
            self.enerji = 0

    def enerjiGuncelle(self, miktar):
        self.enerji_degistir(miktar)

    def seviyeAtlaKontrol(self):
        self.seviye_kontrol_et()

    def seviye_kontrol_et(self):
        eski_seviye = self.seviye
        self.seviye_atladi_bu_tur = False

        if self.kazanma >= 4 or self.deneyim >= 8:
            self.seviye = 3
        elif self.kazanma >= 2 or self.deneyim >= 4:
            self.seviye = 2
        else:
            self.seviye = 1

        if self.seviye > eski_seviye:
            self.seviye_artisi_uygula(eski_seviye, self.seviye)
            self.seviye_atladi_bu_tur = True

    def seviye_artisi_uygula(self, eski_seviye, yeni_seviye):
        artis_sayisi = yeni_seviye - eski_seviye

        for _ in range(artis_sayisi):
            self.ozellik1 += 5
            self.ozellik2 += 5
            self.ozellik3 += 5
            self.maxEnerji += 10
            self.dayaniklilik += 5
            self.enerji += 10

            if self.enerji > self.maxEnerji:
                self.enerji = self.maxEnerji

    def ozelYetenekUygula(self, temel_puan, rakip_kart=None, oyun=None):
        return self.ozel_yetenek_uygula(temel_puan, rakip_kart, oyun)

    def ozel_yetenek_uygula(self, temel_puan, rakip_kart=None, oyun=None):
        bonus = self.ozel_yetenek.performans_bonusu(self, temel_puan, rakip_kart, oyun)

        if rakip_kart is not None:
            carpani = rakip_kart.ozel_yetenek.rakip_bonus_carpani(rakip_kart, self, oyun)
            bonus *= carpani

        bonus = int(bonus)
        self.kartKullanildiMi = bonus > 0
        return bonus

    @abstractmethod
    def performans_hesapla(self, ozellik_no, moral_bonus=0, rakip_kart=None, oyun=None):
        pass


class Futbolcu(Sporcu):
    def penalti(self):
        return self.ozellik1

    def serbestVurus(self):
        return self.ozellik2

    def kaleciKarsiKarsiya(self):
        return self.ozellik3

    def performans_hesapla(self, ozellik_no, moral_bonus=0, rakip_kart=None, oyun=None):
        return guncel_puan_hesapla(self, ozellik_no, moral_bonus, rakip_kart, oyun, ozel_yetenek_dahil=True)


class Basketbolcu(Sporcu):
    def ikilik(self):
        return self.ozellik1

    def ucluk(self):
        return self.ozellik2

    def serbestAtis(self):
        return self.ozellik3

    def performans_hesapla(self, ozellik_no, moral_bonus=0, rakip_kart=None, oyun=None):
        return guncel_puan_hesapla(self, ozellik_no, moral_bonus, rakip_kart, oyun, ozel_yetenek_dahil=True)


class Voleybolcu(Sporcu):
    def servis(self):
        return self.ozellik1

    def blok(self):
        return self.ozellik2

    def smac(self):
        return self.ozellik3

    def performans_hesapla(self, ozellik_no, moral_bonus=0, rakip_kart=None, oyun=None):
        return guncel_puan_hesapla(self, ozellik_no, moral_bonus, rakip_kart, oyun, ozel_yetenek_dahil=True)


class Oyuncu(ABC):
    def __init__(self, oyuncuID, oyuncuAdi):
        self.oyuncuID = oyuncuID
        self.oyuncuAdi = oyuncuAdi
        self.skor = 0
        self.moral = 50
        self.kartListesi = []
        self.galibiyetSerisi = 0
        self.kaybetmeSerisi = 0
        self.son_kaybedilen_brans = None
        self.ayni_brans_kayip_serisi = 0

        self.kazanilan_tur_sayisi = 0
        self.toplam_galibiyet_serisi = 0
        self.ozel_yetenekli_galibiyet = 0
        self.beraberlik_sayisi = 0

    def kart_ekle(self, kart):
        self.kartListesi.append(kart)

    def uygun_kartlar(self, brans):
        return [kart for kart in self.kartListesi if kart.brans == brans and kart.enerji > 0]

    def kalan_canli_kart_var_mi(self):
        return any(kart.enerji > 0 for kart in self.kartListesi)

    def canli_kart_sayisi(self):
        return sum(1 for kart in self.kartListesi if kart.enerji > 0)

    def moral_seviyesi(self):
        if self.moral >= 80:
            return "Yuksek"
        elif self.moral >= 50:
            return "Normal"
        return "Dusuk"

    def moral_bonus_getir(self):
        if self.moral >= 90:
            return 10
        elif self.moral >= 80:
            return 5
        elif self.moral >= 50:
            return 0
        return -5

    def moral_guncelle(self, sonuc, brans):
        if sonuc == "kazandi":
            if self.galibiyetSerisi == 0:
                self.toplam_galibiyet_serisi += 1

            self.galibiyetSerisi += 1
            self.kaybetmeSerisi = 0
            self.ayni_brans_kayip_serisi = 0
            self.son_kaybedilen_brans = None

            if self.galibiyetSerisi == 2:
                self.moral += 10
            elif self.galibiyetSerisi >= 3:
                self.moral += 15

        elif sonuc == "kaybetti":
            self.kaybetmeSerisi += 1
            self.galibiyetSerisi = 0

            if self.kaybetmeSerisi == 2:
                self.moral -= 10

            if self.son_kaybedilen_brans == brans:
                self.ayni_brans_kayip_serisi += 1
            else:
                self.son_kaybedilen_brans = brans
                self.ayni_brans_kayip_serisi = 1

            if self.ayni_brans_kayip_serisi == 2:
                self.moral -= 5

        else:
            self.galibiyetSerisi = 0
            self.kaybetmeSerisi = 0

        self.moral = max(0, min(100, self.moral))

    @abstractmethod
    def kartSec(self, uygun_kartlar, oyunDurumu=None):
        pass


class Kullanici(Oyuncu):
    def kartSec(self, uygun_kartlar, oyunDurumu=None):
        if oyunDurumu is not None:
            return oyunDurumu
        return uygun_kartlar[0] if uygun_kartlar else None


class Bilgisayar(Oyuncu):
    def __init__(self, oyuncuID, oyuncuAdi, strateji):
        super().__init__(oyuncuID, oyuncuAdi)
        self.strateji = strateji

    def kartSec(self, uygun_kartlar, oyunDurumu=None):
        return self.strateji.kartSec(uygun_kartlar, oyunDurumu)


def hesapla_lojik(kart, ozellik_no, moral_bonus=0):
    temel = getattr(kart, f"ozellik{ozellik_no}")

    if kart.enerji <= 0:
        return -1

    ceza = 0
    if 40 <= kart.enerji <= 70:
        ceza = temel * 0.10
    elif 0 < kart.enerji < 40:
        ceza = temel * 0.20

    seviye_bonus = 0
    if kart.seviye == 2:
        seviye_bonus = 5
    elif kart.seviye >= 3:
        seviye_bonus = 10

    return int(temel - ceza + moral_bonus + seviye_bonus)


def guncel_puan_hesapla(kart, ozellik_no, moral_bonus=0, rakip_kart=None, oyun=None, ozel_yetenek_dahil=True):
    kart.kartKullanildiMi = False
    temel_puan = hesapla_lojik(kart, ozellik_no, moral_bonus)

    if temel_puan < 0:
        return -1

    if not ozel_yetenek_dahil:
        return int(temel_puan)

    bonus = kart.ozel_yetenek_uygula(temel_puan, rakip_kart, oyun)
    return int(temel_puan + bonus)


def ortalama_performans_hesapla(kart, oyuncu=None, rakip_kart=None, oyun=None, ayni_brans_kartlari=None):
    moral_bonus = 0
    if oyuncu is not None:
        moral_bonus = kart_moral_bonusu_hesapla(oyuncu, kart, ayni_brans_kartlari)

    p1 = guncel_puan_hesapla(kart, 1, moral_bonus, rakip_kart, oyun, ozel_yetenek_dahil=False)
    p2 = guncel_puan_hesapla(kart, 2, moral_bonus, rakip_kart, oyun, ozel_yetenek_dahil=False)
    p3 = guncel_puan_hesapla(kart, 3, moral_bonus, rakip_kart, oyun, ozel_yetenek_dahil=False)
    return (p1 + p2 + p3) / 3


def kart_moral_bonusu_hesapla(oyuncu, kart, ayni_brans_takim_kartlari=None):
    bonus = oyuncu.moral_bonus_getir()

    if ayni_brans_takim_kartlari:
        for diger in ayni_brans_takim_kartlari:         #ttgzr
            if (
                diger is not kart
                and diger.brans == kart.brans
                and diger.takim == kart.takim
                and isinstance(diger.ozel_yetenek, Captain)
                and diger.enerji > 0  #o
            ):
                bonus += 5
                break

    return bonus


def yedek_ozellik_sirasi(ozellik_no):           #b
    if ozellik_no == 1:
        return [2, 3]
    elif ozellik_no == 2:
        return [1, 3]
    return [1, 2]


def ozel_yetenek_bonus_hesapla_pasif(kart, rakip_kart=None, oyun=None):
    if isinstance(kart.ozel_yetenek, Legend):
        return 0

    bonus = kart.ozel_yetenek.performans_bonusu(kart, 0, rakip_kart, oyun) #tp
    if rakip_kart is not None:
        carpani = rakip_kart.ozel_yetenek.rakip_bonus_carpani(rakip_kart, kart, oyun)
        bonus *= carpani
    return int(bonus)


def enerji_kaybi_uygula(kart, miktar):          #bcrq
    carpan = kart.ozel_yetenek.enerji_kaybi_carpani(kart)
    gercek_kayip = int(round(miktar * carpan))
    kart.enerji_degistir(-gercek_kayip)


def karti_oyundan_cikar(kart):
    return kart.enerji <= 0                 #vqzt


def beraberlik_coz(k_kart, b_kart, ana_ozellik_no, k_moral_bonus=0, b_moral_bonus=0, oyun=None):
    for no in yedek_ozellik_sirasi(ana_ozellik_no):
        k_deger = guncel_puan_hesapla(k_kart, no, k_moral_bonus, b_kart, oyun, ozel_yetenek_dahil=False)
        b_deger = guncel_puan_hesapla(b_kart, no, b_moral_bonus, k_kart, oyun, ozel_yetenek_dahil=False)

        if k_deger > b_deger:       #=
            return "kullanici"
        elif b_deger > k_deger:
            return "bilgisayar"

    k_bonus = ozel_yetenek_bonus_hesapla_pasif(k_kart, b_kart, oyun)
    b_bonus = ozel_yetenek_bonus_hesapla_pasif(b_kart, k_kart, oyun)

    if k_bonus > b_bonus:
        return "kullanici"
    elif b_bonus > k_bonus:
        return "bilgisayar"

    if k_kart.dayaniklilik > b_kart.dayaniklilik:
        return "kullanici"
    elif b_kart.dayaniklilik > k_kart.dayaniklilik:
        return "bilgisayar"

    if k_kart.enerji > b_kart.enerji:
        return "kullanici"
    elif b_kart.enerji > k_kart.enerji:
        return "bilgisayar"

    if k_kart.seviye > b_kart.seviye:
        return "kullanici"
    elif b_kart.seviye > k_kart.seviye:
        return "bilgisayar"

    return "berabere"


def tur_puani_hesapla(kart, sonuc_tipi, seri, oyun=None):
    puan = 0

    if sonuc_tipi == "normal":
        puan = 10
    elif sonuc_tipi == "ozel":
        puan = 15
    elif sonuc_tipi == "hukmen":
        puan = 8
    elif sonuc_tipi == "berabere":
        puan = 0

    if sonuc_tipi != "berabere":
        if kart is not None and kart.enerji < 20: 
            puan += 5

        if kart is not None and getattr(kart, "seviye_atladi_bu_tur", False):
            puan += 5

        if seri >= 5:
            puan += 20
        elif seri >= 3:
            puan += 10

        if kart is not None and isinstance(kart.ozel_yetenek, ClutchPlayer) and kart.kartKullanildiMi:
            puan += 5

    return puan


def tur_sonucu_uygula(kullanici, bilgisayar, k_kart, b_kart, sonuc, brans, #vazvrat    
                      ozel_yetenek_kullanildi=False):
    if sonuc == "kullanici":
        kullanici.kazanilan_tur_sayisi += 1
        if ozel_yetenek_kullanildi:
            kullanici.ozel_yetenekli_galibiyet += 1

        k_kart.kazanma += 1
        b_kart.kaybetme += 1
        k_kart.deneyim_ekle(2)

        enerji_kaybi_uygula(k_kart, 5)
        enerji_kaybi_uygula(b_kart, 10)

        if ozel_yetenek_kullanildi:
            enerji_kaybi_uygula(k_kart, 5)

        kullanici.moral_guncelle("kazandi", brans)
        bilgisayar.moral_guncelle("kaybetti", brans)

    elif sonuc == "bilgisayar":
        bilgisayar.kazanilan_tur_sayisi += 1
        if ozel_yetenek_kullanildi:
            bilgisayar.ozel_yetenekli_galibiyet += 1

        b_kart.kazanma += 1
        k_kart.kaybetme += 1
        b_kart.deneyim_ekle(2)

        enerji_kaybi_uygula(b_kart, 5)
        enerji_kaybi_uygula(k_kart, 10)

        if ozel_yetenek_kullanildi:
            enerji_kaybi_uygula(b_kart, 5)

        bilgisayar.moral_guncelle("kazandi", brans)
        kullanici.moral_guncelle("kaybetti", brans)

    else:
        kullanici.beraberlik_sayisi += 1
        bilgisayar.beraberlik_sayisi += 1

        k_kart.deneyim_ekle(1)
        b_kart.deneyim_ekle(1)

        enerji_kaybi_uygula(k_kart, 3)
        enerji_kaybi_uygula(b_kart, 3)

        kullanici.moral_guncelle("berabere", brans)
        bilgisayar.moral_guncelle("berabere", brans)


def toplam_enerji_hesapla(oyuncu):
    return sum(kart.enerji for kart in oyuncu.kartListesi)


def en_yuksek_seviyeli_kart_sayisi(oyuncu):
    if not oyuncu.kartListesi:
        return 0
    en_yuksek = max(kart.seviye for kart in oyuncu.kartListesi)
    return sum(1 for kart in oyuncu.kartListesi if kart.seviye == en_yuksek)


def final_kazananini_belirle(kullanici, bilgisayar):
    if kullanici.skor > bilgisayar.skor:
        return "Kullanici"
    elif bilgisayar.skor > kullanici.skor:
        return "Bilgisayar"

    if kullanici.kazanilan_tur_sayisi > bilgisayar.kazanilan_tur_sayisi:
        return "Kullanici"
    elif bilgisayar.kazanilan_tur_sayisi > kullanici.kazanilan_tur_sayisi:
        return "Bilgisayar"

    if kullanici.toplam_galibiyet_serisi > bilgisayar.toplam_galibiyet_serisi:
        return "Kullanici"
    elif bilgisayar.toplam_galibiyet_serisi > kullanici.toplam_galibiyet_serisi:
        return "Bilgisayar"

    k_toplam_enerji = toplam_enerji_hesapla(kullanici)
    b_toplam_enerji = toplam_enerji_hesapla(bilgisayar)

    if k_toplam_enerji > b_toplam_enerji:
        return "Kullanici"
    elif b_toplam_enerji > k_toplam_enerji:
        return "Bilgisayar"

    k_en_yuksek_seviye = en_yuksek_seviyeli_kart_sayisi(kullanici)
    b_en_yuksek_seviye = en_yuksek_seviyeli_kart_sayisi(bilgisayar)

    if k_en_yuksek_seviye > b_en_yuksek_seviye:
        return "Kullanici"
    elif b_en_yuksek_seviye > k_en_yuksek_seviye:
        return "Bilgisayar"

    if kullanici.ozel_yetenekli_galibiyet > bilgisayar.ozel_yetenekli_galibiyet:
        return "Kullanici"
    elif bilgisayar.ozel_yetenekli_galibiyet > kullanici.ozel_yetenekli_galibiyet:
        return "Bilgisayar"

    if kullanici.beraberlik_sayisi < bilgisayar.beraberlik_sayisi:
        return "Kullanici"
    elif bilgisayar.beraberlik_sayisi < kullanici.beraberlik_sayisi:
        return "Bilgisayar"

    return "Berabere"

class KartSecmeStratejisi(ABC):
    @abstractmethod
    def kartSec(self, kartlar, oyunDurumu=None):
        pass


class KolayStrateji(KartSecmeStratejisi):
    def kartSec(self, kartlar, oyunDurumu=None):
        if not kartlar:
            return None #yoxdusa
        if random.random() < 0.6:
            return random.choice(kartlar)
        return min(kartlar, key=lambda k: ortalama_performans_hesapla(k)) #asaqi


class OrtaStrateji(KartSecmeStratejisi):
    def kartSec(self, kartlar, oyunDurumu=None):
        if not kartlar:
            return None

        if oyunDurumu is None:
            return max(kartlar, key=lambda k: ortalama_performans_hesapla(k))

        en_iyi = None
        en_iyi_puan = -10**9

        for kart in kartlar:
            moral_bonus = kart_moral_bonusu_hesapla(oyunDurumu.bilgisayar, kart, kartlar)
            ort = ortalama_performans_hesapla(
                kart,
                oyuncu=oyunDurumu.bilgisayar,
                rakip_kart=None,
                oyun=oyunDurumu,
                ayni_brans_kartlari=kartlar
            )
            ort += moral_bonus * 0.05

            if ort > en_iyi_puan:
                en_iyi_puan = ort
                en_iyi = kart

        return en_iyi


class VeriOkuyucu:
    def _varsayilan_degerlerle_tamamla(self, veri):
        if len(veri) == 7:
            brans_tipi = veri[0].strip()
            ad = veri[1].strip()
            takim = veri[2].strip()

            ozellikler = [x.strip() for x in veri[3].split("-")] #yer eliyir
            if len(ozellikler) != 3:
                ozellikler = [x.strip() for x in veri[3].split(";")]
            if len(ozellikler) != 3:
                ozellikler = [x.strip() for x in veri[3].split("/")]

            if len(ozellikler) != 3:
                raise ValueError("Ozellikler alani 3 adet sayi icermelidir. Ornek: 90-85-88")

            dayaniklilik = veri[4].strip()
            enerji = veri[5].strip()
            ozel_yetenek = veri[6].strip()

            return [
                "0",                
                ad,                 
                takim,              
                brans_tipi,         
                ozellikler[0],      
                ozellikler[1],      
                ozellikler[2],      #leziminat
                dayaniklilik,       
                enerji,             
                "1",                
                "0",                
                ozel_yetenek,       
                "0",                
                "0",                
                "0"                 
            ]

        return veri

    def kartlari_oku(self, dosya_adi):
        sporcular_list = []
        gorulen_idler = set()#bt
        otomatik_id = 1

        try:
            with open(dosya_adi, "r", encoding="utf-8") as f:
                for satir_no, satir in enumerate(f, start=1):
                    satir = satir.strip()
                    if not satir:
                        continue

                    veri = [x.strip() for x in satir.split(",")]

                    try:
                        veri = self._varsayilan_degerlerle_tamamla(veri)
                    except Exception as e:
                        print(f"Satir {satir_no}: Minimum format hatasi -> {e}")
                        continue

                    if len(veri) < 15:
                        print(f"Satir {satir_no}: Eksik veri -> {satir}")
                        continue

                    veri = veri[:15] #hmsb

                    try:
                        if veri[0] == "0":
                            while otomatik_id in gorulen_idler:
                                otomatik_id += 1
                            veri[0] = str(otomatik_id)

                        sporcu_id = int(veri[0])

                        if sporcu_id in gorulen_idler:
                            print(f"Satir {satir_no}: Ayni ID tekrar ediyor -> {sporcu_id}")
                            continue
                        gorulen_idler.add(sporcu_id)
                    except ValueError:
                        print(f"Satir {satir_no}: Gecersiz ID -> {satir}")
                        continue

                    brans_tipi = veri[3]

                    try:
                        if brans_tipi == "Futbol": 
                            sporcu = Futbolcu(*veri)
                        elif brans_tipi == "Basketbol":
                            sporcu = Basketbolcu(*veri)
                        elif brans_tipi == "Voleybol":
                            sporcu = Voleybolcu(*veri)
                        else:
                            print(f"Satir {satir_no}: Gecersiz brans -> {satir}")
                            continue

                        sporcular_list.append(sporcu)
                    except Exception as e:
                        print(f"Satir {satir_no}: Veri donusum hatasi -> {e}")

        except FileNotFoundError:
            print(f"Hata: '{dosya_adi}' bulunamadi.")
            return []

        return sporcular_list

class MacIstatistik: 
    def __init__(self):
        self.tur_kayitlari = []

    def tur_kaydet(self, tur_no, brans, kullanici_karti, bilgisayar_karti,
                   sonuc, k_puan, b_puan, kazanilan_puan, kullanici_clutch_kazandi=False, bilgisayar_clutch_kazandi=False ):
        kayit = {
            "tur_no": tur_no,
            "brans": brans,
            "kullanici_karti": kullanici_karti.ad if kullanici_karti else "Yok",
            "bilgisayar_karti": bilgisayar_karti.ad if bilgisayar_karti else "Yok",
            "sonuc": sonuc,
            "kullanici_puan": k_puan,
            "bilgisayar_puan": b_puan,
            "kazanilan_puan": kazanilan_puan,
            "kullanici_clutch_kazandi": kullanici_clutch_kazandi,
            "bilgisayar_clutch_kazandi": bilgisayar_clutch_kazandi
        }
        self.tur_kayitlari.append(kayit)

    def rapor_olustur(self):
        if not self.tur_kayitlari:
            return "Henuz istatistik yok."

        satirlar = ["--- MAC ISTATISTIK RAPORU ---"]
        for kayit in self.tur_kayitlari:
            satirlar.append(
                f"Tur {kayit['tur_no']} | {kayit['brans']} | "
                f"Kullanici: {kayit['kullanici_karti']} ({kayit['kullanici_puan']}) | "
                f"Bilgisayar: {kayit['bilgisayar_karti']} ({kayit['bilgisayar_puan']}) | "
                f"Sonuc: {kayit['sonuc']} | Puan: {kayit['kazanilan_puan']}"
            )
        return "\n".join(satirlar)

class OyunYonetici:
    def __init__(self):
        self.veri_okuyucu = VeriOkuyucu()
        self.strateji = None
        self.istatistik = MacIstatistik()
        self.kullanici = Kullanici(1, "Kullanici")
        self.bilgisayar = None
        self.tur_sirasi = ["Futbol", "Basketbol", "Voleybol"]
        self.tur_sayaci = 0
        self.sonuc_metni = ""
        self.son_ozellik_no = None
        self.clutch_son_3_bonus_uygulandi = False

    def son_3_tur_clutch_bonuslarini_uygula(self): #dalbadal nto
        if self.clutch_son_3_bonus_uygulandi:
            return

        toplam_tur = self.tur_sayaci
        son_uc_baslangic = max(1, toplam_tur - 2) #evel

        for kayit in self.istatistik.tur_kayitlari:
            if kayit["tur_no"] >= son_uc_baslangic:
                if kayit.get("kullanici_clutch_kazandi", False):
                    self.kullanici.skor += 5
                    kayit["kazanilan_puan"] += 5

                if kayit.get("bilgisayar_clutch_kazandi", False):
                    self.bilgisayar.skor += 5
                    kayit["kazanilan_puan"] += 5

        self.clutch_son_3_bonus_uygulandi = True

    def zorluk_ata(self, zorluk):
        if zorluk == "Kolay":
            self.strateji = KolayStrateji()
        else:
            self.strateji = OrtaStrateji()

        self.bilgisayar = Bilgisayar(2, "Bilgisayar", self.strateji)

    def son_3_tur_mu(self):
        k_canli = self.kullanici.canli_kart_sayisi()
        b_canli = self.bilgisayar.canli_kart_sayisi()
        return min(k_canli, b_canli) <= 3

    def mevcut_brans(self):
        return self.tur_sirasi[self.tur_sayaci % 3] #ardicliq

    def oyun_bitti_mi(self):
        for brans in ["Futbol", "Basketbol", "Voleybol"]:
            k_var = any(k.enerji > 0 for k in self.kullanici.kartListesi if k.brans == brans)
            b_var = any(k.enerji > 0 for k in self.bilgisayar.kartListesi if k.brans == brans)
            if not k_var or not b_var:
                return True
        return False

    def oyunu_hazirla(self, dosya_adi, zorluk):#vazvrat
        self.zorluk_ata(zorluk)

        self.istatistik = MacIstatistik()
        self.kullanici = Kullanici(1, "Kullanici")
        self.bilgisayar = Bilgisayar(2, "Bilgisayar", self.strateji)
        self.tur_sayaci = 0
        self.sonuc_metni = ""
        self.son_ozellik_no = None
        self.clutch_son_3_bonus_uygulandi = False

        sporcular_list = self.veri_okuyucu.kartlari_oku(dosya_adi)

        if not sporcular_list:
            self.sonuc_metni = "Dosya okunamadi."
            return False

        branslar = {}
        for sporcu in sporcular_list:
            branslar.setdefault(sporcu.brans, []).append(sporcu) #yerbe yer

        gerekli_branslar = ["Futbol", "Basketbol", "Voleybol"]
        for brans in gerekli_branslar:
            if brans not in branslar or len(branslar[brans]) < 8:
                self.sonuc_metni = f"{brans} icin yeterli kart yok."
                return False

        for brans in gerekli_branslar:
            b_list = branslar[brans]
            b_list.sort(key=lambda k: ortalama_performans_hesapla(k), reverse=True)
            for i, kart in enumerate(b_list[:8]):
                if i % 2 == 0:
                    self.kullanici.kart_ekle(kart)
                else:
                    self.bilgisayar.kart_ekle(kart)

        self.sonuc_metni = "Oyun hazir."
        return True

    def tur_oyna(self, secilen_kart, secilen_ozellik_no=None):
        if self.oyun_bitti_mi():
            self.sonuc_metni = "Oyun zaten bitti."
            return False

        mevcut_brans = self.mevcut_brans()
        kazanilan_puan = 0
        k_puan = 0
        b_puan = 0

        k_uygun = self.kullanici.uygun_kartlar(mevcut_brans)
        b_uygun = self.bilgisayar.uygun_kartlar(mevcut_brans)

        if not k_uygun and not b_uygun: #udacaq q
            self.sonuc_metni = f"Tur {self.tur_sayaci + 1} | {mevcut_brans}: iki tarafta da uygun kart yok, tur atlandi."
            self.istatistik.tur_kaydet(
                self.tur_sayaci + 1, mevcut_brans, None, None,
                "atlandi", 0, 0, 0
            )
            self.tur_sayaci += 1
            return True

        if not k_uygun:
            self.bilgisayar.moral_guncelle("kazandi", mevcut_brans)
            self.kullanici.moral_guncelle("kaybetti", mevcut_brans)

            ek_puan = tur_puani_hesapla(None, "hukmen", self.bilgisayar.galibiyetSerisi, self)
            self.bilgisayar.skor += ek_puan

            self.istatistik.tur_kaydet(
                self.tur_sayaci + 1, mevcut_brans, None, None,
                "bilgisayar_hukmen", 0, 0, ek_puan
            )

            self.sonuc_metni = f"Tur {self.tur_sayaci + 1} | {mevcut_brans}: sende uygun kart yok, bilgisayar hukmen kazandi. +{ek_puan} puan"
            self.tur_sayaci += 1
            return True

        if not b_uygun:
            self.kullanici.moral_guncelle("kazandi", mevcut_brans)
            self.bilgisayar.moral_guncelle("kaybetti", mevcut_brans)

            ek_puan = tur_puani_hesapla(None, "hukmen", self.kullanici.galibiyetSerisi, self)
            self.kullanici.skor += ek_puan

            self.istatistik.tur_kaydet(
                self.tur_sayaci + 1, mevcut_brans, None, None,
                "kullanici_hukmen", 0, 0, ek_puan
            )

            self.sonuc_metni = f"Tur {self.tur_sayaci + 1} | {mevcut_brans}: bilgisayarda uygun kart yok, hukmen kazandin. +{ek_puan} puan"
            self.tur_sayaci += 1
            return True

        if secilen_kart is None:
            self.sonuc_metni = f"Bu tur {mevcut_brans} karti secmelisin."
            return False

        if secilen_kart.brans != mevcut_brans or secilen_kart.enerji <= 0:
            self.sonuc_metni = f"Gecersiz secim. Siradaki brans: {mevcut_brans}"
            return False

        k_kart = secilen_kart
        b_kart = self.bilgisayar.kartSec(b_uygun, self)#str

        k_kart.kullanim += 1
        b_kart.kullanim += 1

        if secilen_ozellik_no in [1, 2, 3]:
            oz_no = secilen_ozellik_no
        else:
            oz_no = random.randint(1, 3)
        self.son_ozellik_no = oz_no

        k_moral_bonus = kart_moral_bonusu_hesapla(self.kullanici, k_kart, k_uygun)
        b_moral_bonus = kart_moral_bonusu_hesapla(self.bilgisayar, b_kart, b_uygun)
        #tur
        k_puan = k_kart.performans_hesapla(oz_no, k_moral_bonus, b_kart, self)
        b_puan = b_kart.performans_hesapla(oz_no, b_moral_bonus, k_kart, self)

        k_clutch_kullanildi = isinstance(k_kart.ozel_yetenek, ClutchPlayer) and k_kart.kartKullanildiMi
        b_clutch_kullanildi = isinstance(b_kart.ozel_yetenek, ClutchPlayer) and b_kart.kartKullanildiMi


        sonuc_satirlari = []
        sonuc_satirlari.append(f"Tur {self.tur_sayaci + 1} | Brans: {mevcut_brans}")
        sonuc_satirlari.append(f"Karsilastirilan ozellik: {ozellik_adi_getir(mevcut_brans, oz_no)}")
        sonuc_satirlari.append(f"Sen: {k_kart.ad} ({k_puan})")
        sonuc_satirlari.append(f"Bilgisayar: {b_kart.ad} ({b_puan})")

        if k_puan > b_puan:# kim qoysa
            seri = self.kullanici.galibiyetSerisi + 1

            if k_kart.kartKullanildiMi:
                alinan_puan = tur_puani_hesapla(k_kart, "ozel", seri, self)
            else:
                alinan_puan = tur_puani_hesapla(k_kart, "normal", seri, self)

            self.kullanici.skor += alinan_puan
            kazanilan_puan = alinan_puan

            self.istatistik.tur_kaydet(
                self.tur_sayaci + 1, mevcut_brans, k_kart, b_kart,
                "kullanici", k_puan, b_puan, kazanilan_puan,
                kullanici_clutch_kazandi=k_clutch_kullanildi,
                bilgisayar_clutch_kazandi=False
            )

            tur_sonucu_uygula(
                self.kullanici, self.bilgisayar, k_kart, b_kart,
                "kullanici", mevcut_brans, k_kart.kartKullanildiMi
            )

            sonuc_satirlari.append(f"Sonuc: Turu kazandin. +{alinan_puan} puan")

        elif b_puan > k_puan:
            seri = self.bilgisayar.galibiyetSerisi + 1

            if b_kart.kartKullanildiMi:
                alinan_puan = tur_puani_hesapla(b_kart, "ozel", seri, self)
            else:
                alinan_puan = tur_puani_hesapla(b_kart, "normal", seri, self)

            self.bilgisayar.skor += alinan_puan
            kazanilan_puan = alinan_puan

            self.istatistik.tur_kaydet(
                self.tur_sayaci + 1, mevcut_brans, k_kart, b_kart,
                "bilgisayar", k_puan, b_puan, kazanilan_puan,
                kullanici_clutch_kazandi=False,
                bilgisayar_clutch_kazandi=b_clutch_kullanildi
            )

            tur_sonucu_uygula(
                self.kullanici, self.bilgisayar, k_kart, b_kart,
                "bilgisayar", mevcut_brans, b_kart.kartKullanildiMi
            )

            sonuc_satirlari.append(f"Sonuc: Bilgisayar kazandi. +{alinan_puan} puan")

        else:
            sonuc = beraberlik_coz(k_kart, b_kart, oz_no, k_moral_bonus, b_moral_bonus, self)
                    #yedek 
            if sonuc == "kullanici":
                seri = self.kullanici.galibiyetSerisi + 1
                if k_kart.kartKullanildiMi:
                    alinan_puan = tur_puani_hesapla(k_kart, "ozel", seri, self)
                else:
                    alinan_puan = tur_puani_hesapla(k_kart, "normal", seri, self)

                self.kullanici.skor += alinan_puan
                kazanilan_puan = alinan_puan

                self.istatistik.tur_kaydet(
                    self.tur_sayaci + 1, mevcut_brans, k_kart, b_kart,
                    "kullanici_yedek_kural", k_puan, b_puan, kazanilan_puan,
                    kullanici_clutch_kazandi=k_clutch_kullanildi,
                    bilgisayar_clutch_kazandi=False
                )

                tur_sonucu_uygula(
                    self.kullanici, self.bilgisayar, k_kart, b_kart,
                    "kullanici", mevcut_brans, k_kart.kartKullanildiMi
                )

                sonuc_satirlari.append(f"Sonuc: Ana ozellik esit, yedek kurallarla sen kazandin. +{alinan_puan} puan")

            elif sonuc == "bilgisayar":
                seri = self.bilgisayar.galibiyetSerisi + 1
                if b_kart.kartKullanildiMi:
                    alinan_puan = tur_puani_hesapla(b_kart, "ozel", seri, self)
                else:
                    alinan_puan = tur_puani_hesapla(b_kart, "normal", seri, self)

                self.bilgisayar.skor += alinan_puan
                kazanilan_puan = alinan_puan

                self.istatistik.tur_kaydet(
                    self.tur_sayaci + 1, mevcut_brans, k_kart, b_kart,
                    "bilgisayar_yedek_kural", k_puan, b_puan, kazanilan_puan,
                    kullanici_clutch_kazandi=False,
                    bilgisayar_clutch_kazandi=b_clutch_kullanildi
                )

                tur_sonucu_uygula(
                    self.kullanici, self.bilgisayar, k_kart, b_kart,
                    "bilgisayar", mevcut_brans, b_kart.kartKullanildiMi
                )

                sonuc_satirlari.append(f"Sonuc: Ana ozellik esit, yedek kurallarla bilgisayar kazandi. +{alinan_puan} puan")

            else:
                tur_sonucu_uygula(
                    self.kullanici, self.bilgisayar, k_kart, b_kart,
                    "berabere", mevcut_brans, False
                )

                self.istatistik.tur_kaydet(
                    self.tur_sayaci + 1, mevcut_brans, k_kart, b_kart,
                    "berabere", k_puan, b_puan, 0,
                    kullanici_clutch_kazandi=False,
                    bilgisayar_clutch_kazandi=False
                )

                sonuc_satirlari.append("Sonuc: Tur tamamen berabere.")

        if karti_oyundan_cikar(k_kart):
            sonuc_satirlari.append(f"{k_kart.ad} oyundan cikti.")#nol olanda
        if karti_oyundan_cikar(b_kart):
            sonuc_satirlari.append(f"{b_kart.ad} oyundan cikti.")

        sonuc_satirlari.append(f"Skor: {self.kullanici.skor} - {self.bilgisayar.skor}")

        self.sonuc_metni = "\n".join(sonuc_satirlari)
        self.tur_sayaci += 1
        return True

    def final_rapor(self):
        self.son_3_tur_clutch_bonuslarini_uygula()
        kazanan = final_kazananini_belirle(self.kullanici, self.bilgisayar)

        return (
            f"Final Skor: {self.kullanici.skor} - {self.bilgisayar.skor}\n"
            f"Kazanilan Tur Sayisi -> Kullanici: {self.kullanici.kazanilan_tur_sayisi}, Bilgisayar: {self.bilgisayar.kazanilan_tur_sayisi}\n"
            f"Toplam Galibiyet Serisi -> Kullanici: {self.kullanici.toplam_galibiyet_serisi}, Bilgisayar: {self.bilgisayar.toplam_galibiyet_serisi}\n"
            f"Kalan Toplam Enerji -> Kullanici: {toplam_enerji_hesapla(self.kullanici)}, Bilgisayar: {toplam_enerji_hesapla(self.bilgisayar)}\n"
            f"En Yuksek Seviyeli Kart Sayisi -> Kullanici: {en_yuksek_seviyeli_kart_sayisi(self.kullanici)}, Bilgisayar: {en_yuksek_seviyeli_kart_sayisi(self.bilgisayar)}\n"
            f"Ozel Yetenekli Galibiyet -> Kullanici: {self.kullanici.ozel_yetenekli_galibiyet}, Bilgisayar: {self.bilgisayar.ozel_yetenekli_galibiyet}\n"
            f"Beraberlik Sayisi -> Kullanici: {self.kullanici.beraberlik_sayisi}, Bilgisayar: {self.bilgisayar.beraberlik_sayisi}\n"
            f"Kazanan: {kazanan}\n\n"
            f"{self.istatistik.rapor_olustur()}"
        )

def ozellik_adi_getir(brans, no):
    if brans == "Futbol":
        return ["Penalti", "Serbest Vurus", "Kaleci Karsi Karsiya"][no - 1]
    elif brans == "Basketbol":
        return ["Ikilik", "Ucluk", "Serbest Atis"][no - 1]
    elif brans == "Voleybol":
        return ["Servis", "Blok", "Smac"][no - 1]
    return f"Ozellik {no}"

def brans_rengi(brans):
    """Her brans icin ana renk ve gradient rengi dondurur."""
    if brans == "Futbol":
        return "#16a34a", "#15803d"   # yesil
    elif brans == "Basketbol":
        return "#ea580c", "#c2410c"   # turuncu
    elif brans == "Voleybol":
        return "#7c3aed", "#6d28d9"   # mor
    return "#2563eb", "#1d4ed8"

def brans_ikonu(brans):
    if brans == "Futbol":    return "⚽"
    if brans == "Basketbol": return "🏀"
    if brans == "Voleybol":  return "🏐"
    return "🃏"

def seviye_yildiz(seviye):
    return "★" * seviye + "☆" * (3 - seviye)




def brans_rengi(brans):
    if brans == "Futbol":    return "#16a34a", "#15803d"
    if brans == "Basketbol": return "#ea580c", "#c2410c"
    if brans == "Voleybol":  return "#7c3aed", "#6d28d9"
    return "#2563eb", "#1d4ed8"

def brans_ikonu(brans):
    if brans == "Futbol":    return "⚽"
    if brans == "Basketbol": return "🏀"
    if brans == "Voleybol":  return "🏐"
    return "🃏"

def seviye_yildiz(seviye):
    return "★" * seviye + "☆" * (3 - seviye)


class KartWidget(QFrame):
    def __init__(self, kart, tiklama_fn=None, gizli=False, secili=False, secilebilir=True):
        super().__init__()
        self.kart = kart
        self.tiklama_fn = tiklama_fn
        self.gizli = gizli
        self.secili = secili
        self.secilebilir = secilebilir

        self.setMinimumWidth(150)
        self.setMaximumWidth(220)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor if (secilebilir and not gizli) else Qt.ArrowCursor)

        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 140))
        self.setGraphicsEffect(shadow)

        self._build()

    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        if self.gizli:
            self._gizli(lay)
        else:
            self._acik(lay)

    def _gizli(self, lay):
        self.setStyleSheet("KartWidget{background:#080e1c;border:1px solid #0f2040;border-radius:14px;}")
        h = QWidget()
        h.setFixedHeight(60)
        h.setStyleSheet("background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #0f172a,stop:1 #0a1628);border-top-left-radius:12px;border-top-right-radius:12px;")
        hl = QVBoxLayout(h)
        hl.addWidget(self._lbl("🂠", "font-size:22px;background:transparent;color:#1e3a5f;", Qt.AlignCenter))
        hl.addWidget(self._lbl("Gizli Kart", "color:#1e3a5f;font-size:10px;background:transparent;", Qt.AlignCenter))
        lay.addWidget(h)
        b = QWidget()
        b.setStyleSheet("background:transparent;")
        bl = QVBoxLayout(b)
        bl.setContentsMargins(10, 10, 10, 10)
        for _ in range(3):
            f = QFrame()
            f.setFixedHeight(8)
            f.setStyleSheet("background:#0a1628;border-radius:4px;")
            bl.addWidget(f)
        bl.addStretch()
        lay.addWidget(b)

    def _acik(self, lay):
        kart = self.kart
        r1, r2 = brans_rengi(kart.brans)
        oz1, oz2, oz3 = self._oz_adlari()

        if self.secili:
            border = "2px solid #fbbf24"
            bg = "#1a1500"
        elif kart.enerji <= 0:
            border = "1px solid #1e293b"
            bg = "#0a0f1e"
        elif not self.secilebilir:
            border = "1px solid #0f2040"
            bg = "#080e1c"
        else:
            border = f"1px solid {r1}88"
            bg = "#0a1220"

        self.setStyleSheet(f"KartWidget{{background:{bg};border:{border};border-radius:14px;}}")

        hdr = QWidget()
        hdr.setFixedHeight(72)
        if kart.enerji <= 0:
            hdr_bg = "qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 #1a1a2e,stop:1 #0f0f1a)"
        else:
            hdr_bg = f"qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {r1},stop:0.6 {r1}cc,stop:1 {r2})"
        hdr.setStyleSheet(f"background:{hdr_bg};border-top-left-radius:12px;border-top-right-radius:12px;")
        hl = QHBoxLayout(hdr)
        hl.setContentsMargins(8, 6, 8, 6)
        hl.setSpacing(6)

        self.av = QLabel()
        self.av.setFixedSize(46, 46)
        self.av.setAlignment(Qt.AlignCenter)
        av_col = "#9ca3af" if kart.enerji <= 0 else "white"
        self.av.setStyleSheet(f"background:rgba(0,0,0,0.25);border-radius:23px;color:{av_col};font-size:20px;font-weight:bold;border:2px solid rgba(255,255,255,0.2);")
        px = sporcu_resim_yukle(kart.ad, 46)
        if px:
            self.av.setPixmap(px)
            self.av.setStyleSheet("border-radius:23px;background:transparent;")
        else:
            self.av.setText(kart.ad[0].upper())

        sag = QVBoxLayout()
        sag.setSpacing(2)
        top = QHBoxLayout(); top.setSpacing(2)
        top.addWidget(self._lbl(brans_ikonu(kart.brans), "font-size:12px;background:transparent;"))
        top.addStretch()
        top.addWidget(self._lbl(seviye_yildiz(kart.seviye), "color:#fde68a;font-size:10px;background:transparent;"))
        sag.addLayout(top)
        sag.addWidget(self._lbl(kart.ad, "color:white;font-size:11px;font-weight:bold;background:transparent;", wrap=True))

        hl.addWidget(self.av)
        hl.addLayout(sag)
        lay.addWidget(hdr)

        body = QWidget()
        body.setStyleSheet("background:transparent;")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(8, 6, 8, 7)
        bl.setSpacing(5)

        bl.addWidget(self._lbl(f"🏟  {kart.takim}", "color:#475569;font-size:10px;background:transparent;"))

        ep = int(kart.enerji / kart.maxEnerji * 100) if kart.maxEnerji else 0
        ec = "#22c55e" if ep > 60 else ("#f59e0b" if ep > 30 else "#ef4444")
        enerji_row = QHBoxLayout(); enerji_row.setSpacing(4)
        enerji_row.addWidget(self._lbl("⚡", "font-size:10px;background:transparent;"))
        enerji_row.addWidget(self._lbl(f"{kart.enerji}/{kart.maxEnerji}", "color:#cbd5e1;font-size:10px;background:transparent;"))
        enerji_row.addStretch()
        enerji_row.addWidget(self._lbl(f"%{ep}", f"color:{ec};font-size:9px;font-weight:bold;background:transparent;"))
        bl.addLayout(enerji_row)

        pb = QProgressBar()
        pb.setRange(0, kart.maxEnerji); pb.setValue(kart.enerji)
        pb.setFixedHeight(5); pb.setTextVisible(False)
        pb.setStyleSheet(f"""
            QProgressBar{{background:#0a1628;border-radius:3px;border:none;}}
            QProgressBar::chunk{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {ec},stop:1 {ec}aa);border-radius:3px;}}
        """)
        bl.addWidget(pb)

        if kart.enerji <= 0:
            bl.addWidget(self._badge("💀  OYUN DIŞI", "#1a0a0a", "#6b7280"))
        elif kart.enerji < 20:
            bl.addWidget(self._badge("🔴  KRİTİK ENERJİ", "#2d0a0a", "#f87171"))

        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background:#0f2040;max-height:1px;")
        bl.addWidget(sep)

        g = QGridLayout(); g.setSpacing(4)
        for i, (ad, val) in enumerate([(oz1, kart.ozellik1),(oz2, kart.ozellik2),(oz3, kart.ozellik3)]):
            f = QFrame()
            f.setStyleSheet(f"background:#060b18;border:1px solid {r1}33;border-radius:6px;")
            fl = QVBoxLayout(f); fl.setContentsMargins(4,3,4,3); fl.setSpacing(0)
            fl.addWidget(self._lbl(ad, "color:#334155;font-size:8px;background:transparent;"))
            fl.addWidget(self._lbl(str(val), f"color:{r1};font-size:14px;font-weight:bold;background:transparent;", align=Qt.AlignCenter))
            g.addWidget(f, i//2, i%2)

        yf = QFrame()
        yf.setStyleSheet(f"background:#060b18;border:1px solid {r1}55;border-radius:6px;")
        yl = QHBoxLayout(yf); yl.setContentsMargins(5,3,5,3); yl.setSpacing(3)
        yl.addWidget(self._lbl("✨", "font-size:9px;background:transparent;"))
        yl.addWidget(self._lbl(kart.ozel_yetenek_adi, f"color:#c4b5fd;font-size:9px;font-weight:bold;background:transparent;"))
        yl.addStretch()
        g.addWidget(yf, 1, 1)
        bl.addLayout(g)

        lay.addWidget(body)

    def _lbl(self, txt, style="", align=None, wrap=False):
        l = QLabel(txt)
        if style: l.setStyleSheet(style)
        if align: l.setAlignment(align)
        if wrap:  l.setWordWrap(True)
        return l

    def _badge(self, txt, bg, fg):
        l = QLabel(txt)
        l.setAlignment(Qt.AlignCenter)
        l.setStyleSheet(f"background:{bg};color:{fg};border-radius:5px;padding:2px 5px;font-size:10px;font-weight:bold;")
        return l

    def _oz_adlari(self):
        b = self.kart.brans
        if b == "Futbol":    return "Penalti","Serbest V.","Kaleci K.K."
        if b == "Basketbol": return "İkilik","Üçlük","Serbest Atış"
        if b == "Voleybol":  return "Servis","Blok","Smaç"
        return "Oz1","Oz2","Oz3"

    def mousePressEvent(self, e):
        if self.tiklama_fn and not self.gizli and self.secilebilir:
            self.tiklama_fn(self.kart)


class TurKayitWidget(QFrame):
    def __init__(self, kayit):
        super().__init__()
        self.setStyleSheet("QFrame{background:#080e1c;border:1px solid #0f2040;border-radius:8px;}")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 6)
        lay.setSpacing(4)

        sonuc = kayit.get("sonuc", "")
        brans = kayit.get("brans", "")
        tur_no = kayit.get("tur_no", "")
        k_ad   = kayit.get("kullanici_karti", "—")
        k_puan = kayit.get("kullanici_puan", 0)
        b_ad   = kayit.get("bilgisayar_karti", "—")
        b_puan = kayit.get("bilgisayar_puan", 0)
        k_kaz  = kayit.get("kazanilan_puan", 0)
        r1, _ = brans_rengi(brans)

        if "kullanici" in sonuc:
            badge_bg, badge_fg, badge_txt = "#052e16", "#4ade80", "✅ SEN"
            self.setStyleSheet("QFrame{background:#080e1c;border:1px solid #14532d;border-radius:8px;}")
        elif "bilgisayar" in sonuc:
            badge_bg, badge_fg, badge_txt = "#450a0a", "#f87171", "❌ PC"
            self.setStyleSheet("QFrame{background:#080e1c;border:1px solid #7f1d1d;border-radius:8px;}")
        elif "berabere" in sonuc:
            badge_bg, badge_fg, badge_txt = "#0c1a3a", "#60a5fa", "🤝 BER"
        elif "atlandi" in sonuc:
            badge_bg, badge_fg, badge_txt = "#0a0f1e", "#475569", "⏭ ATLA"
        elif "hukmen" in sonuc:
            badge_bg, badge_fg, badge_txt = "#1e0a3a", "#a78bfa", "🏳 HÜKM"
        else:
            badge_bg, badge_fg, badge_txt = "#0a0f1e", "#475569", sonuc

        ust = QHBoxLayout(); ust.setSpacing(4)
        ust.addWidget(self._lbl(f"#{tur_no}", "color:#1e3a5f;font-size:9px;font-weight:bold;"))
        ust.addWidget(self._lbl(f"{brans_ikonu(brans)} {brans}", f"color:{r1};font-size:9px;font-weight:bold;"))
        ust.addStretch()
        badge = QLabel(badge_txt)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(f"background:{badge_bg};color:{badge_fg};border-radius:4px;padding:2px 6px;font-size:9px;font-weight:bold;")
        ust.addWidget(badge)
        lay.addLayout(ust)

        alt = QHBoxLayout(); alt.setSpacing(4)
        k_lbl = self._lbl(f"👤 {k_ad}  ({k_puan})", "color:#cbd5e1;font-size:9px;")
        k_lbl.setWordWrap(True)
        b_lbl = self._lbl(f"🤖 {b_ad}  ({b_puan})", "color:#475569;font-size:9px;")
        b_lbl.setWordWrap(True)
        alt.addWidget(k_lbl, 1)
        alt.addWidget(self._lbl("·", "color:#1e3a5f;font-size:9px;"))
        alt.addWidget(b_lbl, 1)
        lay.addLayout(alt)

        if k_kaz > 0 and "kullanici" in sonuc:
            lay.addWidget(self._lbl(f"+{k_kaz} puan", "color:#fbbf24;font-size:9px;font-weight:bold;"))

    def _lbl(self, txt, style=""):
        l = QLabel(txt)
        if style: l.setStyleSheet(style)
        return l


class KartDetayPanel(QWidget):
    def __init__(self):
        super().__init__()
        self.setStyleSheet("background:#060b18;border-radius:12px;")
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(8, 8, 8, 8)
        self._lay.setSpacing(7)
        self._placeholder()

    def _placeholder(self):
        self._temizle()
        w = QWidget()
        w.setStyleSheet("background:#080e1c;border-radius:10px;border:1px dashed #0f2040;")
        wl = QVBoxLayout(w); wl.setContentsMargins(12,20,12,20)
        lbl = QLabel("👆\nBir karta tıkla")
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet("color:#1e3a5f;font-size:13px;background:transparent;")
        wl.addWidget(lbl)
        self._lay.addWidget(w)

    def _temizle(self):
        while self._lay.count():
            item = self._lay.takeAt(0)
            if item.widget(): item.widget().deleteLater()

    def goster(self, kart):
        self._temizle()
        r1, r2 = brans_rengi(kart.brans)
        oz1, oz2, oz3 = self._oz_adlari(kart)

        hdr = QWidget()
        hdr.setFixedHeight(86)
        hdr_bg = f"qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {r1},stop:0.7 {r1}bb,stop:1 {r2})"
        hdr.setStyleSheet(f"background:{hdr_bg};border-radius:10px;")
        hl = QHBoxLayout(hdr); hl.setContentsMargins(10,8,10,8); hl.setSpacing(10)

        self.av = QLabel(kart.ad[0].upper())
        self.av.setFixedSize(60, 60)
        self.av.setAlignment(Qt.AlignCenter)
        self.av.setStyleSheet("background:rgba(0,0,0,0.25);border-radius:30px;color:white;font-size:24px;font-weight:bold;border:2px solid rgba(255,255,255,0.25);")
        px = sporcu_resim_yukle(kart.ad, 60)
        if px:
            self.av.setPixmap(px)
            self.av.setText("")
            self.av.setStyleSheet("border-radius:30px;background:transparent;")

        sag = QVBoxLayout(); sag.setSpacing(2)
        sag.addWidget(self._lbl(kart.ad, "color:white;font-size:14px;font-weight:bold;"))
        sag.addWidget(self._lbl(f"{brans_ikonu(kart.brans)} {kart.brans}  ·  🏟 {kart.takim}", "color:rgba(255,255,255,0.7);font-size:10px;"))
        sag.addWidget(self._lbl(seviye_yildiz(kart.seviye), "color:#fde68a;font-size:13px;"))
        hl.addWidget(self.av)
        hl.addLayout(sag)
        self._lay.addWidget(hdr)

        ep = int(kart.enerji / kart.maxEnerji * 100) if kart.maxEnerji else 0
        ec = "#22c55e" if ep > 60 else ("#f59e0b" if ep > 30 else "#ef4444")
        enerji_row = QHBoxLayout()
        enerji_row.addWidget(self._lbl(f"⚡ Enerji", "color:#64748b;font-size:10px;"))
        enerji_row.addStretch()
        enerji_row.addWidget(self._lbl(f"{kart.enerji}/{kart.maxEnerji}", f"color:{ec};font-size:10px;font-weight:bold;"))
        self._lay.addLayout(enerji_row)
        pb = QProgressBar(); pb.setRange(0, kart.maxEnerji); pb.setValue(kart.enerji)
        pb.setFixedHeight(8); pb.setTextVisible(False)
        pb.setStyleSheet(f"""
            QProgressBar{{background:#0a1628;border-radius:4px;border:none;}}
            QProgressBar::chunk{{background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {ec},stop:1 {ec}88);border-radius:4px;}}
        """)
        self._lay.addWidget(pb)

        g = QGridLayout(); g.setSpacing(5)
        stats = [
            ("🛡  Dayanıklılık", kart.dayaniklilik, r1),
            ("📈  Deneyim",      kart.deneyim,      "#60a5fa"),
            ("✅  Kazanma",      kart.kazanma,       "#4ade80"),
            ("❌  Kaybetme",     kart.kaybetme,      "#f87171"),
        ]
        for i, (ad, val, col) in enumerate(stats):
            f = QFrame(); f.setStyleSheet("background:#080e1c;border:1px solid #0f2040;border-radius:7px;")
            fl = QVBoxLayout(f); fl.setContentsMargins(7,4,7,4); fl.setSpacing(1)
            fl.addWidget(self._lbl(ad, "color:#334155;font-size:9px;"))
            fl.addWidget(self._lbl(str(val), f"color:{col};font-size:15px;font-weight:bold;", Qt.AlignCenter))
            g.addWidget(f, i//2, i%2)
        self._lay.addLayout(g)

        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background:#0f2040;max-height:1px;")
        self._lay.addWidget(sep)
        og = QGridLayout(); og.setSpacing(5)
        for i, (ad, val) in enumerate([(oz1,kart.ozellik1),(oz2,kart.ozellik2),(oz3,kart.ozellik3)]):
            f = QFrame(); f.setStyleSheet(f"background:#080e1c;border:1px solid {r1}33;border-radius:7px;")
            fl = QVBoxLayout(f); fl.setContentsMargins(5,4,5,4); fl.setSpacing(0)
            fl.addWidget(self._lbl(ad, "color:#334155;font-size:9px;"))
            fl.addWidget(self._lbl(str(val), f"color:{r1};font-size:17px;font-weight:bold;", Qt.AlignCenter))
            og.addWidget(f, 0, i)
        self._lay.addLayout(og)

        yf = QFrame(); yf.setStyleSheet(f"background:#080e1c;border:1px solid {r1}44;border-radius:8px;")
        yl = QHBoxLayout(yf); yl.setContentsMargins(8,6,8,6); yl.setSpacing(8)
        yl.addWidget(self._lbl("✨", "font-size:16px;"))
        yv = QVBoxLayout(); yv.setSpacing(1)
        yv.addWidget(self._lbl(kart.ozel_yetenek_adi, "color:#c4b5fd;font-size:11px;font-weight:bold;"))
        yv.addWidget(self._lbl(kart.ozel_yetenek.aciklama(), "color:#475569;font-size:9px;"))
        yl.addLayout(yv)
        self._lay.addWidget(yf)

        self._lay.addStretch()

    def _lbl(self, txt, style="", align=None):
        l = QLabel(txt); l.setWordWrap(True)
        if style: l.setStyleSheet(style)
        if align: l.setAlignment(align)
        return l

    def _badge(self, txt, bg, fg):
        l = QLabel(txt); l.setAlignment(Qt.AlignCenter)
        l.setStyleSheet(f"background:{bg};color:{fg};border-radius:6px;padding:4px 8px;font-size:11px;font-weight:bold;")
        return l

    def _oz_adlari(self, kart):
        b = kart.brans
        if b == "Futbol":    return "Penalti","Serbest V.","Kaleci K.K."
        if b == "Basketbol": return "İkilik","Üçlük","Serbest Atış"
        if b == "Voleybol":  return "Servis","Blok","Smaç"
        return "Oz1","Oz2","Oz3"


class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("⚡ Sporcu Kart Ligi")
        self.resize(1400, 860)
        self.setMinimumSize(1100, 700)

        self.oyun = None
        self.bilgisayar_kartlari_gorunur = False
        self.secilen_kart = None
        self.secilen_ozellik_no = None

        self.setStyleSheet("""
            QMainWindow{background:#060b18;}
            QWidget{color:white;font-family:'Segoe UI',Arial;}
            QScrollArea{background:transparent;border:none;}
            QScrollArea>QWidget>QWidget{background:transparent;}
            QScrollBar:vertical{background:#0f172a;width:5px;border-radius:3px;}
            QScrollBar::handle:vertical{background:#334155;border-radius:3px;min-height:20px;}
            QScrollBar::handle:vertical:hover{background:#4f6272;}
            QScrollBar:horizontal{background:#0f172a;height:5px;border-radius:3px;}
            QScrollBar::handle:horizontal{background:#334155;border-radius:3px;}
            QComboBox{background:#0f172a;color:#e2e8f0;border:1px solid #1e3a5f;border-radius:8px;padding:5px 12px;font-size:12px;}
            QComboBox::drop-down{border:none;width:20px;}
            QComboBox::down-arrow{image:none;border-left:4px solid transparent;border-right:4px solid transparent;border-top:5px solid #64748b;margin-right:6px;}
            QComboBox:hover{border:1px solid #3b82f6;}
            QComboBox QAbstractItemView{background:#0f172a;color:#e2e8f0;border:1px solid #1e3a5f;selection-background-color:#1e3a5f;outline:none;}
        """)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0,0,0,0)
        root.setSpacing(0)

        hdr = QWidget(); hdr.setFixedHeight(64)
        hdr.setStyleSheet("""
            background:qlineargradient(x1:0,y1:0,x2:1,y2:0,
                stop:0 #060b18, stop:0.3 #0d1b3e, stop:0.5 #1a1060, stop:0.7 #0d1b3e, stop:1 #060b18);
            border-bottom:1px solid #1e3a5f;
        """)
        hl = QHBoxLayout(hdr); hl.setContentsMargins(20,0,20,0); hl.setSpacing(0)

        logo_lbl = QLabel("⚡")
        logo_lbl.setStyleSheet("font-size:26px;background:transparent;")
        title_lbl = QLabel(" SPORCU KART LİGİ")
        title_lbl.setStyleSheet("font-size:20px;font-weight:bold;color:white;letter-spacing:3px;background:transparent;")
        hl.addWidget(logo_lbl) 
        hl.addWidget(title_lbl)
        hl.addStretch()

        self.s_tur   = self._stat("TUR","1")
        self.s_brans = self._stat("BRANŞ","-")
        self.s_skor  = self._stat("SKOR","0 — 0")
        self.s_moral = self._stat("MORAL","50 | 50")
        for w in [self.s_tur, self.s_brans, self.s_skor, self.s_moral]:
            hl.addWidget(w); hl.addSpacing(8)
        root.addWidget(hdr)

        ctrl = QWidget(); ctrl.setFixedHeight(54)
        ctrl.setStyleSheet("background:#080e1c;border-bottom:1px solid #0f2040;")
        cl = QHBoxLayout(ctrl); cl.setContentsMargins(16,0,16,0); cl.setSpacing(10)

        cl.addWidget(self._lbl("Zorluk:","color:#64748b;font-size:12px;"))
        self.cmb_zorluk = QComboBox(); self.cmb_zorluk.addItems(["Kolay","Orta"])
        self.cmb_zorluk.setFixedWidth(90)
        cl.addWidget(self.cmb_zorluk)
        cl.addSpacing(6)

        self.btn_baslat   = self._btn("🎮  Başlat",   "#2563eb","#1d4ed8")
        self.btn_tur_oyna = self._btn("▶  Turu Oyna", "#059669","#047857")
        self.btn_goster   = self._btn("👁  Göster",   "#7c3aed","#6d28d9")
        self.btn_tur_oyna.setEnabled(False)
        self.btn_goster.setEnabled(False)
        cl.addWidget(self.btn_baslat)
        cl.addWidget(self.btn_tur_oyna)
        cl.addWidget(self.btn_goster)
        cl.addSpacing(16)

        sep2 = QFrame(); sep2.setFrameShape(QFrame.VLine)
        sep2.setStyleSheet("background:#1e3a5f;max-width:1px;")
        cl.addWidget(sep2)
        cl.addSpacing(8)

        cl.addWidget(self._lbl("Özellik:","color:#64748b;font-size:12px;"))
        self.cmb_ozellik = QComboBox()
        self.cmb_ozellik.addItems(["Rastgele","Özellik 1","Özellik 2","Özellik 3"])
        self.cmb_ozellik.setFixedWidth(110)
        self.cmb_ozellik.setEnabled(False)
        self.cmb_ozellik.currentIndexChanged.connect(self._oz_degisti)
        cl.addWidget(self.cmb_ozellik)
        cl.addSpacing(12)

        self.lbl_secim = QLabel("⬅  Bir kart seç")
        self.lbl_secim.setStyleSheet("color:#334155;font-size:11px;font-style:italic;background:transparent;")
        cl.addWidget(self.lbl_secim)
        cl.addStretch()
        root.addWidget(ctrl)

        body = QWidget(); body.setStyleSheet("background:#060b18;")
        bl = QHBoxLayout(body); bl.setContentsMargins(10,10,10,10); bl.setSpacing(10)

        self.sol_scroll, self.sol_inner, self.sol_lay = self._kart_panel()
        bl.addWidget(self._panel_wrap("👤  Senin Kartların", self.sol_scroll), 5)

        orta = QWidget()
        orta.setFixedWidth(300)
        orta.setStyleSheet("background:#080e1c;border-radius:14px;border:1px solid #0f2040;")
        ol = QVBoxLayout(orta); ol.setContentsMargins(10,10,10,10); ol.setSpacing(8)

        detay_baslik = QLabel("📋  Kart Detayı")
        detay_baslik.setStyleSheet("color:#3b82f6;font-size:12px;font-weight:bold;letter-spacing:1px;background:transparent;padding:2px 0;")
        ol.addWidget(detay_baslik)

        self.detay_panel = KartDetayPanel()
        self.detay_panel.setMinimumHeight(320)
        ol.addWidget(self.detay_panel)

        sep_orta = QFrame(); sep_orta.setFrameShape(QFrame.HLine)
        sep_orta.setStyleSheet("background:#0f2040;max-height:1px;margin:2px 0;")
        ol.addWidget(sep_orta)

        gecmis_baslik = QLabel("📜  Tur Geçmişi")
        gecmis_baslik.setStyleSheet("color:#3b82f6;font-size:12px;font-weight:bold;letter-spacing:1px;background:transparent;padding:2px 0;")
        ol.addWidget(gecmis_baslik)

        self.log_scroll = QScrollArea()
        self.log_scroll.setWidgetResizable(True)
        self.log_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.log_inner = QWidget(); self.log_inner.setStyleSheet("background:transparent;")
        self.log_lay = QVBoxLayout(self.log_inner)
        self.log_lay.setContentsMargins(0,0,0,0); self.log_lay.setSpacing(4)
        self.log_lay.addStretch()
        self.log_scroll.setWidget(self.log_inner)
        ol.addWidget(self.log_scroll, 1)
        bl.addWidget(orta)

        self.sag_scroll, self.sag_inner, self.sag_lay = self._kart_panel()
        bl.addWidget(self._panel_wrap("🤖  Bilgisayar Kartları", self.sag_scroll), 5)

        root.addWidget(body, 1)

        self.btn_baslat.clicked.connect(self.oyunu_baslat)
        self.btn_tur_oyna.clicked.connect(self.tur_oyna)
        self.btn_goster.clicked.connect(self.goster_gizle)

    def _lbl(self, txt, style=""):
        l = QLabel(txt)
        if style: l.setStyleSheet(style)
        return l

    def _stat(self, baslik, deger):
        w = QFrame()
        w.setStyleSheet("""
            QFrame{background:#0a1628;border-radius:8px;border:1px solid #1e3a5f;}
            QFrame:hover{border:1px solid #3b82f6;}
        """)
        lay = QVBoxLayout(w); lay.setContentsMargins(12,4,12,4); lay.setSpacing(0)
        lb = QLabel(baslik)
        lb.setStyleSheet("color:#3b82f6;font-size:8px;font-weight:bold;letter-spacing:2px;background:transparent;")
        lb.setAlignment(Qt.AlignCenter)
        ld = QLabel(deger)
        ld.setStyleSheet("color:white;font-size:14px;font-weight:bold;background:transparent;")
        ld.setAlignment(Qt.AlignCenter)
        lay.addWidget(lb); lay.addWidget(ld)
        w._d = ld
        return w

    def _stat_set(self, w, v): w._d.setText(v)

    def _btn(self, txt, c1, c2):
        b = QPushButton(txt); b.setFixedHeight(34); b.setCursor(Qt.PointingHandCursor)
        b.setStyleSheet(f"""
            QPushButton{{
                background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {c1},stop:1 {c2});
                color:white;border:none;border-radius:8px;padding:0 16px;
                font-size:12px;font-weight:bold;letter-spacing:0.5px;
            }}
            QPushButton:hover{{
                background:qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {c1}dd,stop:1 {c1});
            }}
            QPushButton:pressed{{background:{c2};}}
            QPushButton:disabled{{background:#0f172a;color:#334155;border:1px solid #1e293b;}}
        """)
        return b

    def _kart_panel(self):
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget(); inner.setStyleSheet("background:transparent;")
        lay = QVBoxLayout(inner); lay.setContentsMargins(4,4,4,4); lay.setSpacing(8)
        scroll.setWidget(inner)
        return scroll, inner, lay

    def _panel_wrap(self, baslik, scroll):
        w = QWidget()
        w.setStyleSheet("background:#080e1c;border-radius:14px;border:1px solid #0f2040;")
        lay = QVBoxLayout(w); lay.setContentsMargins(10,10,10,10); lay.setSpacing(6)
        lbl = QLabel(baslik)
        lbl.setStyleSheet("color:#3b82f6;font-size:13px;font-weight:bold;letter-spacing:1px;background:transparent;padding:2px 0;")
        lay.addWidget(lbl)
        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet("background:#0f2040;max-height:1px;")
        lay.addWidget(sep)
        lay.addWidget(scroll)
        return w

    def _layout_temizle(self, lay):
        while lay.count():
            item = lay.takeAt(0)
            if item.widget(): item.widget().deleteLater()
            elif item.layout(): self._layout_temizle(item.layout())

    def kartlari_goster(self):
        self._layout_temizle(self.sol_lay)
        self._layout_temizle(self.sag_lay)
        if self.oyun is None: return

        mevcut_brans = self.oyun.mevcut_brans()

        def _ekle(lay, kart_listesi, fn, gizli=False):
            for brans in ["Futbol","Basketbol","Voleybol"]:
                grup = [k for k in kart_listesi if k.brans == brans]
                if not grup: continue
                r1,_ = brans_rengi(brans)
                lay.addWidget(self._lbl(f"{brans_ikonu(brans)} {brans}", f"color:{r1};font-size:11px;font-weight:bold;padding:2px 2px;"))
                for i in range(0, len(grup), 2):
                    satir = QHBoxLayout(); satir.setSpacing(6) #dwa dz
                    for k in grup[i:i+2]:
                        if gizli:
                            kw = KartWidget(k, None, True)
                        else:
                            sec = self.secilen_kart is k
                            secilir = k.brans == mevcut_brans and k.enerji > 0
                            kw = KartWidget(k, fn, False, sec, secilir)
                        satir.addWidget(kw)
                    if len(grup[i:i+2]) == 1:
                        satir.addStretch()
                    lay.addLayout(satir)
            lay.addStretch()

        _ekle(self.sol_lay, self.oyun.kullanici.kartListesi, self.kart_sec)
        if self.bilgisayar_kartlari_gorunur:
            _ekle(self.sag_lay, self.oyun.bilgisayar.kartListesi, self.detay_panel.goster)
        else:
            _ekle(self.sag_lay, self.oyun.bilgisayar.kartListesi, None, gizli=True)

    def kart_sec(self, kart):
        if self.oyun is None: return
        if kart.enerji <= 0:
            self.detay_panel.goster(kart)
            return
        if kart.brans != self.oyun.mevcut_brans():
            self.detay_panel.goster(kart)
            self.lbl_secim.setText(f"⚠ Bu tur: {self.oyun.mevcut_brans()}")
            self.lbl_secim.setStyleSheet("color:#f59e0b;font-size:11px;")
            return

        self.secilen_kart = kart
        self.lbl_secim.setText(f"✅ {kart.ad}")
        self.lbl_secim.setStyleSheet("color:#22c55e;font-size:11px;font-weight:bold;")
        self.detay_panel.goster(kart)

        self.cmb_ozellik.setEnabled(True)
        oz1,oz2,oz3 = self._oz_adlari(kart)
        self.cmb_ozellik.setItemText(1, f"1: {oz1} ({kart.ozellik1})")
        self.cmb_ozellik.setItemText(2, f"2: {oz2} ({kart.ozellik2})")
        self.cmb_ozellik.setItemText(3, f"3: {oz3} ({kart.ozellik3})")
        self.kartlari_goster()

    def _oz_adlari(self, kart):
        b = kart.brans
        if b == "Futbol":    return "Penalti","Serbest V.","Kaleci K.K."
        if b == "Basketbol": return "İkilik","Üçlük","Serbest Atış"
        if b == "Voleybol":  return "Servis","Blok","Smaç"
        return "Oz1","Oz2","Oz3"

    def _oz_degisti(self, idx):
        self.secilen_ozellik_no = None if idx == 0 else idx

    def durum_guncelle(self):
        if self.oyun is None: return
        bitti = self.oyun.oyun_bitti_mi()
        mb = self.oyun.mevcut_brans() if not bitti else "-"
        self._stat_set(self.s_tur,   str(self.oyun.tur_sayaci + 1))
        self._stat_set(self.s_brans, mb)
        self._stat_set(self.s_skor,  f"{self.oyun.kullanici.skor}—{self.oyun.bilgisayar.skor}")
        self._stat_set(self.s_moral, f"{self.oyun.kullanici.moral}|{self.oyun.bilgisayar.moral}")
        if self.secilen_kart is None:
            self.lbl_secim.setText("Kart seçilmedi")
            self.lbl_secim.setStyleSheet("color:#64748b;font-size:11px;font-style:italic;")

    def log_ekle_kayit(self, kayit):
        w = TurKayitWidget(kayit)
        self.log_lay.insertWidget(self.log_lay.count() - 1, w)
        QTimer.singleShot(50, lambda: self.log_scroll.verticalScrollBar().setValue(
            self.log_scroll.verticalScrollBar().maximum()))

    def goster_gizle(self):
        self.bilgisayar_kartlari_gorunur = not self.bilgisayar_kartlari_gorunur
        self.kartlari_goster()

    def oyunu_baslat(self):
        self.oyun = OyunYonetici()
        self.secilen_kart = None
        self.secilen_ozellik_no = None

        basarili = self.oyun.oyunu_hazirla(SPORCULAR_DOSYA, self.cmb_zorluk.currentText())
        if not basarili:
            QMessageBox.critical(self, "Hata", self.oyun.sonuc_metni)
            return

        self.btn_tur_oyna.setEnabled(True)
        self.btn_goster.setEnabled(True)
        self.cmb_ozellik.setEnabled(False)
        self.cmb_ozellik.setCurrentIndex(0)
        self.cmb_ozellik.setItemText(1,"Özellik 1"); self.cmb_ozellik.setItemText(2,"Özellik 2"); self.cmb_ozellik.setItemText(3,"Özellik 3")
        self.lbl_secim.setText("Kart seçilmedi")
        self.lbl_secim.setStyleSheet("color:#64748b;font-size:11px;font-style:italic;")

        self._layout_temizle(self.log_lay)
        self.log_lay.addStretch()

        self.detay_panel._placeholder()
        self.durum_guncelle()
        self.kartlari_goster()

    def tur_oyna(self):
        if self.oyun is None: return

        basarili = self.oyun.tur_oyna(self.secilen_kart, self.secilen_ozellik_no)

        if self.oyun.istatistik.tur_kayitlari:
            self.log_ekle_kayit(self.oyun.istatistik.tur_kayitlari[-1])

        self.secilen_kart = None
        self.secilen_ozellik_no = None
        self.cmb_ozellik.setCurrentIndex(0)
        self.cmb_ozellik.setEnabled(False)
        self.cmb_ozellik.setItemText(1,"Özellik 1"); self.cmb_ozellik.setItemText(2,"Özellik 2"); self.cmb_ozellik.setItemText(3,"Özellik 3")

        if not basarili:
            self.detay_panel._temizle()
            lbl = QLabel(self.oyun.sonuc_metni)
            lbl.setWordWrap(True)
            lbl.setStyleSheet("color:#f87171;font-size:12px;padding:8px;")
            self.detay_panel._lay.addWidget(lbl)
            self.detay_panel._lay.addStretch()
            self.durum_guncelle()
            self.kartlari_goster()
            return

        self.detay_panel._temizle()
        sonuc_lbl = QLabel(self.oyun.sonuc_metni)
        sonuc_lbl.setWordWrap(True)
        sonuc_lbl.setStyleSheet("color:#e2e8f0;font-size:11px;padding:8px;background:#111827;border-radius:8px;")
        self.detay_panel._lay.addWidget(sonuc_lbl)
        self.detay_panel._lay.addStretch()

        if self.oyun.oyun_bitti_mi():
            rapor = self.oyun.final_rapor()
            self.detay_panel._temizle()
            r_lbl = QLabel("🏆 OYUN BİTTİ!\n\n" + rapor)
            r_lbl.setWordWrap(True)
            r_lbl.setStyleSheet("color:#fbbf24;font-size:11px;padding:10px;background:#111827;border-radius:8px;")
            self.detay_panel._lay.addWidget(r_lbl)
            self.detay_panel._lay.addStretch()
            self.btn_tur_oyna.setEnabled(False)
            self.cmb_ozellik.setEnabled(False)

        self.durum_guncelle()
        self.kartlari_goster()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    pencere = AnaPencere()
    pencere.show()
    sys.exit(app.exec_())


