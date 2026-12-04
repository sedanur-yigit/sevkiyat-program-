# Sevkiyat Pro v5.4 Web Edition

V5.4'ün ayrı web sürümü. Eski yerel uygulamayı değiştirmez.

## Vercel kurulumu
1. ZIP'i ayıkla. İçindeki `api`, `engine`, `public`, `requirements.txt`, `vercel.json` ve `.gitignore` dosyalarını/klasörlerini aynı seviyede, özel bir GitHub deposuna yükle.
2. Vercel'de Add New > Project > GitHub deposunu Import. Framework Preset: Other. Root Directory: bu dosyaların olduğu dizin. Build Command: boş; Output Directory: public (vercel.json ile tanımlı). Environment Variables gerekmez.
3. Deploy. Oluşan üretim alan adını aç. Giriş PIN'i 1234.
4. Aynı üretim alan adını ve tarayıcı profilini kullan. Yeni adres, cihaz veya profil ayrı arşiv açar.

## Veri saklama ve güvenlik
- IndexedDB arşivi tarayıcıda saklar. Merkezi veri tabanı yoktur. Gizli sekme kullanma. Tarayıcı verilerini temizleme.
- Kaydetme doğrulaması için ilgili gün, içe aktarma için Excel dosyası, çıktı üretimi için gerekli tarih aralığı Vercel Python fonksiyonuna HTTPS üzerinden gönderilir. Fonksiyon bunları kalıcı veri tabanına yazmaz. Barındırma sağlayıcısının kendi işlem ve günlük politikaları geçerlidir.
- 1234 yalnızca tarayıcıda bir giriş ekranıdır; gerçek kimlik doğrulama, şifreleme veya kullanıcı yetkilendirmesi değildir. Şirket verisi kullanmadan önce şirketin iznini ve uygun barındırma/erişim korumasını al. Vercel Hobby kişisel/ticari olmayan kullanım içindir; şirket kullanımı için uygun ücretli plan gerekir.
- Yedek indir ile JSON arşivini güvenli bir konumda tut. Yedekten yükle mevcut tarayıcı arşivini değiştirir. Yedekler gizli şirket verilerini açık şekilde içerir.
- Eski SQLite arşivi otomatik taşınmaz. Eski programdan ay başından bu güne Excel indirerek web sürümüne Geçmiş Excel aktar ile yükle. Aktarılan günler tekrar yüklenirse atlanır. Eski işlem geçmişi bu yöntemle taşınmaz.
- Excel içe aktarma limiti 2,8 MB; büyük dosyaları böl. Vercel istek/yanıt boyutu ve süre sınırları geçerlidir. Çok büyük aylık çıktıların sunucuda başarısız olma ihtimali vardır.
- Ekran görünümü v5.4'ten alınmıştır. Tarayıcıdaki toplamlarda JavaScript sayı aritmetiği, raporlarda orijinal Python Decimal hesaplaması kullanılır.

## Dosyalar
public/: HTML, CSS, JavaScript ve tarayıcı arşiv sistemi.
api/operation.py: kaydetme doğrulaması, Excel içe aktarma, Excel/PDF raporlama için Vercel Python fonksiyonu.
engine/: v5.4 rapor ve hesaplama modülleri, veri içermeyen rapor şablonları.

## Test
Python sözdizimi, JS sözdizimi, örnek Excel'den 3 gün aktarım ve 6 rapor türü yerel olarak test edildi. Gerçek Vercel dağıtımı ve IndexedDB'nin tarayıcıda uçtan uca işleyişi bu ortamda test edilmedi. İlk kullanımı test verileriyle yapın.
