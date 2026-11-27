"""Gümrük kodları için kısa Türkçe adlar ve inşaat malzemesi işareti.
Önce 6 haneli özel ad, yoksa 4 haneli başlık, o da yoksa fasıl adı kullanılır."""

HS6 = {
    "840820": "Dizel motorlar (taşıt için)", "853710": "Elektrik kontrol panoları", "848180": "Vana ve musluklar",
    "392690": "Diğer plastik eşya", "850760": "Lityum iyon piller", "850440": "Elektrik dönüştürücüler (invertör, adaptör)",
    "382499": "Diğer kimyasal karışımlar", "847989": "Diğer makineler", "840999": "Dizel motor parçaları",
    "851762": "Haberleşme cihazları (modem, router)", "840991": "Benzinli motor parçaları", "854370": "Diğer elektrikli cihazlar",
    "853669": "Priz ve fişler", "850231": "Rüzgâr türbinleri", "401110": "Binek otomobil lastikleri",
    "854142": "Güneş hücreleri ve panelleri", "842952": "Ekskavatörler", "850811": "Elektrik süpürgeleri",
    "842951": "Kepçe yükleyiciler", "640419": "Ayakkabı (tekstil yüzlü)", "851830": "Kulaklıklar",
    "293399": "Organik kimyasal bileşikler", "640299": "Ayakkabı (kauçuk/plastik)", "854143": "Güneş panelleri (modül)",
    "940542": "LED aydınlatma armatürleri", "940541": "LED aydınlatma (fotovoltaik)", "841810": "Buzdolapları",
    "845011": "Çamaşır makineleri", "841510": "Split klimalar", "847130": "Dizüstü bilgisayarlar", "852852": "Monitörler",
    "730890": "Çelik yapı elemanları", "731815": "Vida ve cıvatalar", "691090": "Vitrifiye (lavabo, klozet)",
    "690721": "Seramik karo", "854449": "Elektrik kabloları", "390410": "PVC hammaddesi",
}

HS4 = {
    "2523": "Çimento", "3214": "Macun ve dolgu", "3917": "Plastik boru ve bağlantılar", "3922": "Plastik banyo eşyası",
    "3925": "Plastik yapı malzemesi", "4011": "Lastikler", "4418": "Ahşap doğrama", "6402": "Ayakkabı", "6403": "Deri ayakkabı",
    "6404": "Ayakkabı", "6802": "İşlenmiş taş ve mermer", "6810": "Beton ve çimento eşya", "6907": "Seramik karo",
    "6910": "Vitrifiye", "7005": "Düz cam", "7019": "Cam elyafı", "7213": "İnşaat demiri (filmaşin)", "7214": "İnşaat demiri",
    "7306": "Çelik boru ve profil", "7308": "Çelik yapı elemanları", "7318": "Vida, cıvata, somun", "7321": "Soba ve ocaklar",
    "7322": "Radyatörler", "7324": "Çelik banyo eşyası", "7610": "Alüminyum doğrama ve yapı elemanları", "8301": "Kilitler",
    "8302": "Kapı ve mobilya aksesuarı", "8413": "Pompalar", "8414": "Fan ve kompresörler", "8415": "Klimalar",
    "8418": "Buzdolabı ve soğutucular", "8429": "İş makineleri", "8450": "Çamaşır makineleri", "8467": "Elektrikli el aletleri",
    "8471": "Bilgisayarlar", "8481": "Vana ve musluklar", "8504": "Trafo ve dönüştürücüler", "8507": "Akü ve piller",
    "8516": "Elektrikli ısıtıcılar", "8517": "Telefon ve haberleşme cihazları", "8518": "Hoparlör ve kulaklık",
    "8528": "Monitör ve televizyon", "8536": "Anahtar, priz, sigorta", "8537": "Elektrik panoları", "8541": "Güneş paneli, LED, diyot",
    "8544": "Kablolar", "8708": "Otomobil parçaları", "9401": "Oturma mobilyası", "9403": "Mobilya", "9405": "Aydınlatma",
    "9503": "Oyuncaklar",
}

FASIL = {
    "01": "Canlı hayvan", "02": "Et", "03": "Balık", "04": "Süt ürünleri", "05": "Hayvansal ürünler", "06": "Bitki ve çiçek",
    "07": "Sebze", "08": "Meyve ve kuruyemiş", "09": "Kahve, çay, baharat", "10": "Hububat", "11": "Un ve nişasta",
    "12": "Yağlı tohumlar", "13": "Bitkisel özler", "14": "Bitkisel örgü maddeleri", "15": "Yağlar", "16": "Et ve balık mamulleri",
    "17": "Şeker", "18": "Kakao", "19": "Unlu mamuller", "20": "Sebze ve meyve mamulleri", "21": "Çeşitli gıda", "22": "İçecekler",
    "23": "Yem", "24": "Tütün", "25": "Tuz, taş, çimento", "26": "Cevherler", "27": "Yakıtlar", "28": "İnorganik kimyasallar",
    "29": "Organik kimyasallar", "30": "İlaç", "31": "Gübre", "32": "Boya ve vernik", "33": "Kozmetik", "34": "Sabun ve deterjan",
    "35": "Tutkal ve enzim", "36": "Patlayıcılar", "37": "Fotoğrafçılık", "38": "Çeşitli kimyasallar", "39": "Plastik eşya",
    "40": "Kauçuk", "41": "Ham deri", "42": "Deri eşya", "43": "Kürk", "44": "Ahşap", "45": "Mantar", "46": "Hasır",
    "47": "Kağıt hamuru", "48": "Kağıt ve karton", "49": "Basılı yayın", "50": "İpek", "51": "Yün", "52": "Pamuk",
    "53": "Bitkisel lifler", "54": "Sentetik iplik", "55": "Sentetik lif", "56": "Keçe ve ip", "57": "Halı", "58": "Özel dokumalar",
    "59": "Teknik tekstil", "60": "Örme kumaş", "61": "Örme giyim", "62": "Dokuma giyim", "63": "Ev tekstili", "64": "Ayakkabı",
    "65": "Şapka", "66": "Şemsiye", "67": "Yapma çiçek", "68": "Taş ve çimento eşya", "69": "Seramik", "70": "Cam",
    "71": "Kıymetli maden", "72": "Demir-çelik", "73": "Demir-çelik eşya", "74": "Bakır", "75": "Nikel", "76": "Alüminyum",
    "78": "Kurşun", "79": "Çinko", "80": "Kalay", "81": "Diğer metaller", "82": "El aletleri", "83": "Metal eşya",
    "84": "Makineler", "85": "Elektrikli cihazlar", "86": "Demiryolu", "87": "Taşıtlar", "88": "Hava taşıtları", "89": "Gemiler",
    "90": "Optik ve ölçü cihazları", "91": "Saat", "92": "Müzik aletleri", "93": "Silah", "94": "Mobilya ve aydınlatma",
    "95": "Oyuncak ve spor", "96": "Çeşitli eşya", "97": "Sanat eseri",
}

INSAAT_HS4 = {"2523", "3214", "3917", "3922", "3925", "4418", "6802", "6810", "6907", "6908", "6910", "7005", "7019",
              "7213", "7214", "7306", "7308", "7314", "7318", "7321", "7322", "7324", "7604", "7610", "8301", "8302",
              "8413", "8414", "8415", "8429", "8467", "8481", "8504", "8516", "8536", "8537", "8541", "8544", "9405"}


def ad(kod, ingilizce=""):
    kod = str(kod).zfill(6)
    if kod in HS6:
        return HS6[kod]
    if kod[:4] in HS4:
        return HS4[kod[:4]]
    return FASIL.get(kod[:2], "Ürün grubu") + (" · " + str(ingilizce)[:40] if ingilizce else "")


def insaat(kod):
    return str(kod).zfill(6)[:4] in INSAAT_HS4


def sepet(aciklama):
    a = str(aciklama).lower()
    return ("n.e.c" in a) or a.startswith("other") or "; other" in a
