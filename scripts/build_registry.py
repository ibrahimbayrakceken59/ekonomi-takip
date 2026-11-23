"""500 değişkenlik kaydı (config/variables.csv) üretir.
Envanterdeki her değişken korunur; ücretsiz otomatik bağlantısı olanlara konektör atanır."""
import csv, json, sys
inv = json.load(open(sys.argv[1]))
# no: (konektor, anahtar, donusum, faktor, isaret, not)
# donusum: level | chg20 (20 gunluk % degisim) | yoy (yillik %) | mom (aylik %) | diff (fark)
M = {
 1:("fred","DFEDTARU","level","F1",-1,""),
 3:("fred","DGS2","level","F1",-1,""),
 4:("fred","DGS10","level","F1",-1,""),
 5:("fred","DFII10","level","F1",-1,""),
 6:("fred","WALCL","yoy","F1",1,""),
 7:("fred","CPIAUCSL","yoy","F1",-1,""),
 8:("fred","UNRATE","level","F1",1,""),
 9:("fred","INDPRO","yoy","F2",-1,""),
 13:("fred","IRLTLT01JPM156N","level","F1",-1,"Aylık seri"),
 19:("fred","M2SL","yoy","F1",1,"ABD M2 (küresel M2 vekili)"),
 20:("fred","SOFR","level","F1",-1,""),
 21:("yahoo","^VIX","level","F2",1,""),
 22:("yahoo","^MOVE","level","F2",1,""),
 23:("fred","BAMLEMCBPIOAS","level","F2",1,"Vekil: ICE BofA EM kurumsal spread (EMBI değil)"),
 24:("fred","BAMLH0A0HYM2","level","F2",1,""),
 25:("yahoo","^GSPC","chg20","F2",-1,""),
 27:("yahoo","EEM","chg20","F2",-1,"MSCI EM ETF"),
 30:("yahoo","BTC-USD","chg20","F2",-1,""),
 32:("yahoo","KBE","chg20","F2",-1,"ABD banka ETF"),
 38:("yahoo","FXI","chg20","F2",-1,"Çin hisse ETF"),
 41:("yahoo","DX-Y.NYB","level","F1",-1,""),
 42:("yahoo","EURUSD=X","level","F1",1,""),
 43:("yahoo","JPY=X","chg20","F1",1,"Yen değer kazanırsa (düşüş) carry riski"),
 44:("yahoo","CNY=X","chg20","F2",1,""),
 45:("yahoo","MXN=X","chg20","F2",1,""),
 46:("yahoo","BRL=X","chg20","F2",1,""),
 47:("yahoo","ZAR=X","chg20","F2",1,""),
 48:("yahoo","RUB=X","chg20","F2",1,""),
 49:("yahoo","EGP=X","chg20","F8",1,"Rakip para değer kaybı → TL göreceli pahalı"),
 50:("yahoo","INR=X","chg20","F8",1,""),
 51:("yahoo","GBPUSD=X","level","",0,"İzleme"),
 52:("yahoo","CHF=X","chg20","F2",-1,"Frank değer kazanırsa risk-off"),
 59:("yahoo","EURTRY=X","level","",0,"İzleme"),
 61:("yahoo","BZ=F","chg20","F3",1,""),
 62:("yahoo","CL=F","chg20","F3",1,""),
 63:("yahoo","TTF=F","chg20","F3",1,""),
 67:("fred","WCESTUS1","level","F3",-1,"Haftalık ABD ham petrol stoku"),
 69:("yahoo","HO=F","chg20","F3",1,"Dizel vekili"),
 81:("yahoo","GC=F","level","",0,"Varlık"),
 82:("yahoo","SI=F","level","",0,"İzleme"),
 89:("yahoo","HG=F","chg20","F2",-1,"Büyüme göstergesi"),
 90:("yahoo","ALI=F","level","",0,"İzleme"),
 101:("yahoo","ZW=F","chg20","F3",1,""),
 102:("yahoo","ZC=F","chg20","F3",1,""),
 103:("yahoo","ZS=F","chg20","F3",1,""),
 105:("yahoo","SB=F","chg20","F3",1,""),
 106:("yahoo","KC=F","chg20","F3",1,"Kahve"),
 107:("yahoo","CT=F","chg20","F3",1,""),
 116:("gdelt","hurricane refinery Gulf of Mexico","vol","F3",1,"Haber hacmi tetikleyicisi"),
 121:("gdelt","Russia Ukraine ceasefire","tone","F2",-1,"Haber tonu"),
 122:("gdelt","Iran United States strike","vol","F2",1,""),
 123:("gdelt","Israel Lebanon Gaza","vol","F2",1,""),
 126:("gdelt","Red Sea Hormuz shipping attack","vol","F3",1,""),
 127:("gdelt","Turkey sanctions United States","vol","F10",1,""),
 130:("gdelt","tariffs China United States","vol","F2",1,""),
 135:("gdelt","Turkey terror attack","vol","F10",1,""),
 139:("gdelt","Turkey credit rating Moody's Fitch S&P","tone","F10",-1,""),
 161:("evds","?","level","F4",1,"Politika faizi; seri kodu ilk çalıştırmada keşfedilir"),
 162:("derived","161-189","level","F4",1,"Politika faizi − 12 ay sonrası TÜFE beklentisi"),
 167:("evds","TP.AB.C2","level","F6",1,"Brüt döviz rezervi"),
 168:("evds","TP.AB.N06","level","F6",1,"Net uluslararası rezerv (swap düzeltmesi yok, yaklaşık)"),
 174:("evds","?","level","F7",-1,"KKM stoku; kod keşfedilir"),
 181:("evds","TP.FE.OKTG01","mom","F5",1,"TÜFE genel endeksi → aylık %"),
 189:("evds","?","level","F5",1,"12 ay sonrası TÜFE beklentisi; kod keşfedilir"),
 221:("evds","TP.HARICCARIACIK.K1","level","F6",1,"Cari işlemler hesabı"),
 241:("evds","?","yoy","F11",1,"Toplam krediler; kod keşfedilir"),
 245:("evds","?","level","F4",1,"TL mevduat faizi; kod keşfedilir"),
 251:("evds","TP.KARTMETRE.D2","yoy","F11",1,"Reel kartlı ödeme endeksi"),
 281:("evds","?","level","F7",1,"Yabancı hisse alım-satımı; kod keşfedilir"),
 301:("evds","?","chg20","F7",-1,"Yerleşik döviz mevduatı; kod keşfedilir"),
 312:("btcturk","USDTTRY","level","F7",-1,"USDT/TRY primi (geçmişi sistem biriktirir)"),
 321:("gdelt","Türkiye erken seçim","vol","F9",1,""),
 323:("gdelt","Turkey finance minister Simsek central bank governor","vol","F10",1,""),
 332:("gdelt","Turkey opposition detained arrested","vol","F10",1,""),
 371:("evds","TP.RK.T1.Y","level","F8",1,"TÜFE bazlı reel efektif kur"),
 375:("derived","kur-tufe","level","F8",1,"12 aylık kur artışı − 12 aylık TÜFE"),
 380:("derived","usdtry-vol","level","F12",1,"USD/TRY 20 günlük oynaklık"),
 381:("derived","gramaltin","level","",0,"Varlık: ons × USD/TRY ÷ 31,1035"),
 370:("derived","bist-usd","chg20","F12",-1,"Dolar bazlı BIST 100"),
 401:("yahoo","XBANK.IS","chg20","F7",1,"Banka endeksi (yabancı ilgisi vekili)"),
 421:("evds","TP.HKFE01","yoy","F11",1,"Konut fiyat endeksi"),
 461:("usgs","turkiye-m6","count","F10",1,"Türkiye ve çevresinde M≥6 deprem"),
 481:("gdelt","Turkey economy lira","tone","F10",-1,"Haber tonu"),
}
# Varlıklar (sinyal hedefleri) ayrıca: USD/TRY, XU100
ASSET = {"usdtry":("yahoo","TRY=X"),"xu100":("yahoo","XU100.IS")}
out = []
for r in inv:
    n = r["No"]; m = M.get(n)
    if m:
        kon, key, tr, fak, sgn, note = m
        durum = "aktif" if kon != "evds" or key != "?" else "aktif-kod-kesfi"
        if kon == "derived": durum = "turetilmis"
    else:
        kon, key, tr, fak, sgn, note = "", "", "", "", 0, ""
        e = r["Erişilebilirlik"]
        if e.startswith("Sadece ücretli") or e.startswith("Ücretli (düşük"): durum = "pasif-ucretli"
        elif e.startswith("Nitel") or e.startswith("Ücretsiz-nitel"): durum = "pasif-nitel"
        elif e.startswith("Kazıma"): durum = "pasif-kazima"
        elif e.startswith("Kısmen"): durum = "pasif-tahmin"
        elif e == "Türetilmiş": durum = "pasif-turetilmis"
        elif "API yok" in e: durum = "pasif-api-yok"
        elif e.startswith("Ücretli (gerçek"): durum = "pasif-ucretli"
        else: durum = "pasif-planli"
    out.append({"no":n,"grup":r["Grup"].split(".")[0],"degisken":r["Değişken"],"katman":r["Katman"],
        "siklik":r["Katalog sıklığı"],"veri_turu":r["Veri türü"],"durum":durum,"konektor":kon,"anahtar":key,
        "donusum":tr,"faktor":fak,"isaret":sgn,"kaynak":r["Birincil kaynak"],"not":note or r["Not"]})
with open("config/variables.csv","w",newline="",encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
from collections import Counter
print(len(out), Counter(o["durum"] for o in out))
