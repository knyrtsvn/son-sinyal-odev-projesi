# son-sinyal ödev projesi

[**@knyrtsvn**](https://github.com/knyrtsvn) · Algoritma ve Programlama · Python 3 ve Tkinter

Son verici sustu. Küçük bir bakım robotunu yöneterek enerji çekirdeklerini topla, röleleri çalıştır ve yörüngedeki Muhafız'ı yen. Bu üç sahneli platform oyununda her bölüm farklı bir karar vermeni gerektiriyor. İlkinde izleyeceğin rotayı seçiyor, ikincisinde atlayışlarını zamanlıyor, sonuncusunda düşmanın saldırılarını okuyorsun.

![Son Sinyal ana menüsünde robot ve Güneş Vadisi](gorseller/menu.png)

## Oyunu başlat

Python 3 ve Tkinter yeterli. Oyun grafikleri ve sesleri kod içinde üretir. Çalışırken internet bağlantısı veya ek paket gerekmez.

1. GitHub'da **Code → Download ZIP** seçeneğiyle projeyi indir ve ZIP dosyasını ayıkla.
2. Cursor IDE'de **Dosya → Dosyadan Çalışma Alanı Aç** seçeneğiyle [son-sinyal-odev-projesi.code-workspace](son-sinyal-odev-projesi.code-workspace) dosyasını aç.
3. **Ctrl + Shift + B** tuşlarına bas. Ana menü gelince **Enter** ile oyuna başla.

Windows'ta doğrudan `Baslat.cmd` dosyasına da çift tıklayabilirsin. Cursor terminalinden çalıştırmak için oyun klasöründe şu komutu kullan.

```powershell
py kod/son_sinyal.py
```

macOS ve Linux'ta terminal komutu `python3 kod/son_sinyal.py`. Yalnızca kodu ve çalışma alanını indirirsen ikisini aynı klasöre koy. Görseller README için kullanılır ve oyunun çalışması için gerekmez.

**İlk atlayış** için D ile sağa koş ve ilk platforma yaklaşınca Boşluk tuşuna bas. Havadayken bir kez daha zıplayabilirsin. X tuşunu basılı tutarsan robot yakınındaki hedefe nişan alır.

## Üç sahne

| 01 · Güneş Vadisi | 02 · Kristal Geçit | 03 · Yörünge Kalesi |
| --- | --- | --- |
| ![Çekirdek toplayan robot](gorseller/01-gunes-vadisi.png) | ![Hareketli platformlar, lazer ve röle](gorseller/02-kristal-gecit.png) | ![Muhafız ile son karşılaşma](gorseller/03-yorunge-kalesi.png) |
| Üç büyük sarı çekirdeği toplayıp çıkışa git. Küçük altınlar puan verir. | Üç sarı rölenin üzerine bas. Kesikli sarı çizgi görünürse lazer yakında açılacak. | Muhafızın atışlarından kaçarken ateş et. Canı yarıya düşünce iki ayrı ışınla saldırır. |

İlk iki sahnede bayrağa dokunmak bir kontrol noktası açar ve eksikse bir can kazandırır. Düşünce bir can kaybedip son kontrol noktasına dönersin. Topladıkların korunur. Beş canın da biterse bulunduğun sahneyi yeniden oynayabilirsin.

## Kontroller

| Tuş | İşlev |
| --- | --- |
| Enter | Başla, sıradaki sahneye geç veya yeniden dene |
| A / D veya sol / sağ ok | Koş |
| Boşluk, W veya yukarı ok | Zıpla. Havada tekrar basarak çift zıpla |
| X, J veya sol fare tuşu | Basılı tutarak ateş et |
| Shift veya K | İleri atıl. Mavi çubuk dolduğunda tekrar kullan |
| Esc veya P | Duraklat veya devam et |
| R | Bulunduğun sahneyi yeniden başlat |
| Q | Duraklatma veya sonuç ekranından ana menüye dön |
| M | Windows'ta ses efektlerini aç veya kapat |

## Algoritma nasıl çalışıyor?

- **Oyun döngüsü.** `Oyun.guncelle` fizik hesaplarını saniyenin 1/120'si kadar sabit adımlarla yürütür. `Ekran.dongu` geçen süreye göre gereken adımları işleyip görüntüyü yeniler. Duraklatma sırasında oyun süresi ilerlemez.
- **Zıplama ve çarpışma.** `Oyun.fizik` konumu hız ve yerçekimine göre değiştirir. Robot aşağı inerken ayakları bir platformun üst kenarını geçerse o platforma iner. Platform hareket ederse robotu da taşır.
- **Görevler.** `Oyun.nesneler` çekirdek ve röle numaralarını bir Python kümesinde tutar. Örneğin 1. ve 2. röleler açıkken 1. röleye yeniden basarsan sayı ikide kalır. Kapı ancak üçüncü farklı röle açılınca etkinleşir.
- **Otomatik nişan.** `Oyun.savas` yakındaki düşmanların uzaklığını hesaplar. En yakın hedefin yönüne göre merminin yatay ve düşey hızlarını belirler.
- **İki evreli son savaş.** `Oyun.boss` kalan canı ve saldırı sayaçlarını kontrol eder. İkinci evrede atışlar sıklaşır. Işınların vuracağı yerleri önceden işaretleyerek oyuncuya kaçma süresi verir.

## Puanlama

| Olay | Puan |
| --- | ---: |
| Altın veya can alma | 25 |
| Dronu yok etme | 125 |
| Çekirdek toplama veya röle açma | 200 |
| Muhafız'ı yenme | 1.250 |
| Sahneyi bitirme | 500 + kalan her can için 50 |

Sahneyi baştan başlatınca yalnızca o sahnede kazanılan puanlar sıfırlanır. Finalde toplam puan, oynama süresi ve tekrar sayısı gösterilir. Oturum rekoru oyun kapatılana kadar saklanır.

## Testler

```powershell
cd kod && py -m unittest test_oyun.py
```

Üç otomatik test, hareket ve atış komutlarıyla oyunun baştan sona bitirilebildiğini, duraklatma sırasında sürenin durduğunu ve kapı ile kontrol noktalarının doğru çalıştığını denetler. Testler pencere açmaz.

## Proje dosyaları

| Dosya | İçerik |
| --- | --- |
| [kod/son_sinyal.py](kod/son_sinyal.py) | Oyun kuralları, sahne verileri, grafikler ve sesler |
| [test_oyun.py](test_oyun.py) | Python `unittest` ile otomatik oyun testleri |
| [Baslat.cmd](Baslat.cmd) | Windows başlatıcısı |
| [son-sinyal-odev-projesi.code-workspace](son-sinyal-odev-projesi.code-workspace) | Cursor kodu|
| [gorseller/menu.png](gorseller/menu.png) ve üç sahne görseli | Oyun içinden alınan ekran görüntüleri |

**Kurulum sorunu yaşarsan** Windows'ta `py --version` ile Python'u, `py -m tkinter` ile pencere desteğini kontrol et. `py` komutu tanınmazsa `python kod/son_sinyal.py` komutunu dene. Tkinter eksikse Python yükleyicisinde **Modify** üzerinden **Tcl/Tk and IDLE** bileşenini ekle.
