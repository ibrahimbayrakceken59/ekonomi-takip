# B-ENDEKS-1 sonucu — BIST 100'e alınan paylar (13 Aralık 2026)

Ön kayıt: `docs/on_kayit_bist_endeks_2026_12.md` (934be85, veri çalışmasından önce). Kod: `scripts/tarihsel/bist_endeks_v6.py` (934be85).
Veri çalışması: `tarihsel.yml` 48963783021, çıktı `tarihsel-sonuc-bist` dalı 2c0e407 `bist_endeks6/` (`kod_commit` 934be85).
Sicil: `B-ENDEKS-1` → **geçmedi** (LORD++ sıra 14, α_i 0,000777; tutucu α 0,000609).

## Birincil sonuç (karar)
| D (dönem) | n (olay) | m = net artık getiri, dönem eşit ağırlık | p_boot | p_t | p = max | pozitif dönem |
|---|---|---|---|---|---|---|
| 40 | 290 | **+%0,59 / olay** | 0,273 | 0,278 | **0,278** | 20/40 |

On inanç 0,12 ve on_etki net +%0,6 idi: nokta tahmin önselle neredeyse aynı, ama güç bu büyüklükte çok düşüktü (ön kayıt §6: net %1'de 0,06–0,24).
Doğru okuma: **"büyük (net ≥ %2) bir etki yok"**; küçük bir etki ne gösterildi ne dışlandı.

## Mekanizmaya özgü mü? (betimsel, karar değil, sicile yazılmaz — eleştiri 2026-12-12 önemli 2)
| Kol | m (dönem eşit ağırlık) | tek yönlü p_t | not |
|---|---|---|---|
| Alınacak, brüt AR (XU100'e göre) | +%0,89 | 0,19 | maliyetsiz |
| **Aynı pencerede çıkarılacak**, brüt AR | **+%1,22** | 0,054 | mekanizma doğruysa negatif olmalıydı |
| **Alınacak − çıkarılacak** (dönem başına fark) | **−%0,33** | 0,62 | 40 dönem, 21 pozitif |

Endekse alınan payların XU100'ü yenmesi zorunlu alıma özgü görünmüyor: endekse giren ve çıkan küçük-orta paylar aynı pencerede birlikte
XU100'ün (değer ağırlıklı) üzerinde. Olası açıklamalar: büyüklük/beta sapması, çıkarılanlarda önceki düşüşün geri dönüşü. Bu yüzden brüt +%0,9
"brüt endeks etkisi" diye anılmaz; katalog 37 notu: **"mekanizmaya özgü artık getiri görülmedi"**.

## Duyarlılıklar (karar değil)
| Kol | m | p | not |
|---|---|---|---|
| s1 maliyet %0,6 | +%0,29 | 0,386 | |
| s2 bölünmeli olaylar hariç | +%0,65 | 0,256 | |
| s3 tek gün < −%10 olan olaylar hariç | +%0,99 | 0,094 | **üst sınır, mekanik olarak yukarı yanlı** (eleştiri 12 küçük 2): 38 olay (%13) çıkarılıyor, eşdeğer yükselişler kalıyor; "sinyale yakın" diye yorumlanmaz. Simetrik kol için yükseliş bayrağı çıktıda yok; yeni veri çalışması gerektirdiğinden yapılmadı |
| s4 adjclose (temettü düzeltmeli) | +%0,63 | 0,266 | |
| s5 giriş = duyuru sonrası ilk açılış | +%1,17 | 0,140 | ilk gün fiyatlamasının bir kısmı |
| s6 2019T4 hariç | +%0,54 | 0,299 | |
| s8 alt dönem 2015–2020 / 2021–2026 | +%0,50 / +%0,69 | 0,374 / 0,297 | yön tutarlı, ikisi de anlamsız |

## Yürürlük sonrası 5 gün geri dönüş (betimsel; eleştiri 12 küçük 1)
| Örneklem | n | m | not |
|---|---|---|---|
| Eski (v6 çıktısı): tüm alınacaklar A | 294 | +%0,002 | 4 `kayitsiz_sicrama` olayı dahildi |
| Yeni: birincil örneklem D | 290 | −%0,06 | `bist_endeks_rapor.py` |
İkisi de sıfır: yürürlükten sonra belirgin geri dönüş yok (zorunlu alım fiyat baskısı yaratsaydı beklenirdi).

## Beklenen değer tablosunun düzeltmesi (eleştiri 12 küçük 3)
12 Aralık tablosundaki (c) "200 bin TL × 4 × %0–4 = 0–30 bin TL" ön inançla tutarsızdı. `on_etki` ile: 200 bin × 4 × %0,6 ≈ **5 bin TL/yıl** (üst %2,5 ile ≈ 20 bin TL).
200 bin TL dönem kapasitesinin kaynağı yoktu; pencere dışı işlem hacmi verisi depoda yok (Yahoo çıktısı hacim içermiyor), kapasite **bilinmiyor**.
Test geçmediği için bugünkü gerçekleştirilebilir değer ≈ 0.

## Yeniden üretim komutu
```
git fetch origin +refs/heads/tarihsel-sonuc-bist:refs/remotes/origin/tarihsel-sonuc-bist
mkdir -p /tmp/b6 && for f in olay.csv ozet.json; do git show origin/tarihsel-sonuc-bist:bist_endeks6/$f > /tmp/b6/$f; done
python scripts/tarihsel/bist_endeks_rapor.py /tmp/b6/olay.csv /tmp/b6/ozet.json   # "yeniden_uretim_esit": true
```
Ham fiyatlardan tam üretim: `tarihsel.yml` betik `bist_endeks_v6`, grup `bist` (v3/v4 çıktılarını girdi alır).

## Sınırlılıklar
Tamamı tarihsel (varsayımsal) getiri; gerçek işlem yok. Kapanış fiyatıyla giriş/çıkış (gerçekleştirilebilir fiyat değil); küçük paylarda kayma %0,3'ü aşabilir (s1).
Duyuru saati bilinmiyor; temettüsüz fiyat getirisi (s4 ile sınandı); XU100 basit piyasa düzeltmesi, beta tahmini yok.
