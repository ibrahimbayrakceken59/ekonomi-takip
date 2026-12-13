# Sanal işlem paneli (E-SANAL-1)
Son güncelleme: **13.12.2026 19:13 TSİ** · ⚠️ Sanal portföy — gerçek emir verilmez.

| | Sermaye | Bugün | Toplam | Açık | Kapanan | İsabet | Ort. R | En derin düşüş |
|---|---|---|---|---|---|---|---|---|
| **P1** | 1.012,86 $ | +14,00 $ | +12,86 $ (+%1,29) | 3 | 1 | %0,00 | −1,01 R | −%1,98 |
| **P2-OYN30** | 1.007,41 $ | +10,89 $ | +7,41 $ (+%0,74) | 4 | 1 | %0,00 | −1,01 R | −%1,61 |

P1: sabit k=1, karar portföyü · P2: oynaklık hedefi %30, üst 1,4×, izleme

![Sermaye](panel/sermaye.png)

## P1 — açık pozisyonlar (3)
| Coin | Yön | Giriş | Güncel | Stop | Büyüklük | K/Z | Süre |
|---|---|---|---|---|---|---|---|
| SOL | SHORT | 60,6000 | 57,6200 | 59,4861 | 128,48 $ | +6,32 $ (+%4,92) | 144 s |
| ADA | SHORT | 0,1284 | 0,1233 | 0,1296 | 151,31 $ | +6,01 $ (+%3,97) | 132 s |
| TRX | LONG | 0,2727 | 0,2766 | 0,2713 | 731,26 $ | +10,38 $ (+%1,42) | 16 s |

## P2-OYN30 — açık pozisyonlar (4)
| Coin | Yön | Giriş | Güncel | Stop | Büyüklük | K/Z | Süre |
|---|---|---|---|---|---|---|---|
| SOL | SHORT | 60,6000 | 57,6200 | 59,4861 | 103,63 $ | +5,10 $ (+%4,92) | 144 s |
| ADA | SHORT | 0,1284 | 0,1233 | 0,1296 | 122,28 $ | +4,86 $ (+%3,97) | 132 s |
| BCH | SHORT | 183,39 | 187,18 | 193,66 | 144,36 $ | −2,98 $ (−%2,06) | 48 s |
| TRX | LONG | 0,2727 | 0,2766 | 0,2713 | 596,30 $ | +8,47 $ (+%1,42) | 16 s |

## P1 — son 20 kapanan işlem
| Kapanış (TSİ) | Coin | Yön | Giriş → Çıkış | Net | R | Not |
|---|---|---|---|---|---|---|
| 09.12 17:52 | BTC | S | 46.984,20 → 50.585,83 | −9,85 $ | −1,01 R |  |

## Değerlendirme durumu
P1 kapanan işlem: **1** · sonraki eşik: **30**

Karar kuralları: `docs/on_kayit_sanal_2026_12.md` (ana dalda). 30 işlem: işleyiş denetimi; 100/300 işlem: pilot kararı (kullanıcı onayı şart).