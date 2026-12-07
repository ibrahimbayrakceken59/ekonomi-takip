// PortWatch kayıtlarındaki boğaz/kanal ve limanların konumları. PortWatch CSV'leri koordinat içermez; aşağıdaki noktalar
// adlandırılmış coğrafi yerlerin yaklaşık merkezidir (elle girildi, ±0,3°). Haritada "yaklaşık konum" olarak etiketlenir.
export const BOGAZ_KOORD: Record<string, [number, number]> = {
  "Suez Canal": [32.34, 30.6], "Panama Canal": [-79.75, 9.12], "Bosporus Strait": [29.06, 41.12], "Bab el-Mandeb Strait": [43.33, 12.58],
  "Malacca Strait": [101.4, 2.5], "Strait of Hormuz": [56.25, 26.57], "Cape of Good Hope": [18.47, -34.36], "Gibraltar Strait": [-5.6, 35.96],
  "Dover Strait": [1.45, 51.0], "Oresund Strait": [12.7, 55.9], "Taiwan Strait": [119.5, 24.4], "Korea Strait": [129.0, 34.6],
  "Tsugaru Strait": [140.5, 41.5], "Luzon Strait": [121.0, 20.5], "Lombok Strait": [115.75, -8.7], "Ombai Strait": [125.0, -8.4],
  "Bohai Strait": [120.9, 38.1], "Torres Strait": [142.2, -10.6], "Sunda Strait": [105.8, -6.0], "Makassar Strait": [118.0, -2.0],
  "Magellan Strait": [-70.5, -53.5], "Yucatan Channel": [-85.8, 21.6], "Windward Passage": [-73.8, 20.0], "Mona Passage": [-67.9, 18.3],
  "Balabac Strait": [116.9, 7.6], "Bering Strait": [-168.9, 65.8], "Mindoro Strait": [120.6, 12.4], "Kerch Strait": [36.5, 45.3],
};
export const BOGAZ_TR: Record<string, string> = {
  "Suez Canal": "Süveyş Kanalı", "Panama Canal": "Panama Kanalı", "Bosporus Strait": "İstanbul Boğazı", "Bab el-Mandeb Strait": "Babülmendep",
  "Malacca Strait": "Malakka Boğazı", "Strait of Hormuz": "Hürmüz Boğazı", "Cape of Good Hope": "Ümit Burnu", "Gibraltar Strait": "Cebelitarık Boğazı",
  "Dover Strait": "Dover Boğazı", "Kerch Strait": "Kerç Boğazı", "Taiwan Strait": "Tayvan Boğazı", "Bering Strait": "Bering Boğazı",
};
export const LIMAN_KOORD: Record<string, [number, number]> = {
  Rotterdam: [4.13, 51.95], Shanghai: [121.6, 31.36], Singapore: [103.84, 1.26], Yarimca: [29.76, 40.76], Diliskelesi: [29.53, 40.77],
  Ambarli: [28.68, 40.97], Istanbul: [29.02, 41.0], "Los Angeles-Long Beach": [-118.22, 33.75], Mersin: [34.64, 36.79], "Jebel Ali": [55.06, 25.01],
  "Nemrut Bay": [26.92, 38.77], Piraeus: [23.63, 37.94],
};
// PortWatch ülke adı → Natural Earth ADM0_A3 (ad eşleşmeyenler)
export const ULKE_ADI_EN_A3: Record<string, string> = {
  "The Netherlands": "NLD", "Russian Federation": "RUS", "Korea": "KOR", "Türkiye": "TUR", "United States": "USA", "United Kingdom": "GBR",
  "Taiwan Province of China": "TWN", "Hong Kong SAR": "HKG", "Macao SAR": "MAC", "Côte d'Ivoire": "CIV", "Democratic Republic of the Congo": "COD",
  "Republic of Congo": "COG", "The Bahamas": "BHS", "The Gambia": "GMB", "Brunei Darussalam": "BRN", "Cabo Verde": "CPV", "Micronesia": "FSM",
  "São Tomé and Príncipe": "STP", "Timor-Leste": "TLS", "Syria": "SYR", "Iran": "IRN", "Vietnam": "VNM", "Czech Republic": "CZE", "Eswatini": "SWZ",
};
