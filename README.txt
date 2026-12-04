SEVKİYAT PRO v2 — Windows kullanım kılavuzu
1. ZIP dosyasını bir klasöre tamamen çıkarın.
2. Python 3 (3.10 veya üzeri) bilgisayarda kurulu olmalı. Python yoksa python.org adresinden kurun, PATH seçeneğini işaretleyin.
3. BASLAT.bat dosyasına çift tıklayın. İlk kurulumda openpyxl için internet gerekir. Sonrasında çevrimdışı çalışır.
4. Tarayıcı otomatik açılır. Açılmazsa http://127.0.0.1:8765 adresine gidin. Siyah komut penceresini kullanım boyunca kapatmayın.
5. Ayı ve günü seçin, müşteri ekleyin, ürünleri ve müşteri toplamlarını girin. Kaydet düğmesine basın. Excel indir düğmesi kaydedilmemiş veriyi önce kaydeder.
6. Aylık özet üzerinden tüm günlerin ayrı sayfalarda yer aldığı Excel dosyasını indirin.
8. Gün kilidi yanlışlıkla düzenlemeyi engeller. Geçmişten eski kaydı geri yükleyip kaydedebilirsiniz. Her kayıt sonrası o güne ait veritabanı yedeği güncellenir. Yedek indir ile harici konuma kopyalayın.
9. Veri dosyası data/sevkiyat.db. Programı kapatmadan bu dosyayı elle değiştirmeyin. Geri yükleme için programı kapatın ve mevcut dosyayı başka yere kopyalayıp yedek dosyasını sevkiyat.db adıyla data klasörüne koyun.
NOTLAR: Tek bilgisayar / tek kullanıcı için yerel ilk sürüm. Kullanıcı hesabı ve ağ erişimi yok. Otomatik kayıt yerine bilinçli Kaydet ve sayfadan çıkış uyarısı vardır. Fatura ve ağırlıklar elle girilir; günlük ve aylık toplamlar hesaplanır. Excel raporu excel_template.xlsx dosyasından renkleri, yazı biçimlerini ve ana yerleşimi alır. Dinamik müşteri ve ürün satırlarına göre birleşimler yeniden oluşturulur. Excel çıktı değerleri sabittir; güncelleme programdan yapılmalıdır. KIZILKAN miktarları manuel girilir; 6x5x6 ve 8x6x8 sabit satırları vardır. Ürün kodu metin olarak korunur. Yedekler aynı diskte tutulduğundan ayrıca harici yedek alın. Kaydedilmemiş taslaklar tarayıcı kapatılırsa kaybolabilir. Gün kilidi kullanıcı yetkisi değil, yanlışlıkla değişikliği engelleyen korumadır.


V2 GÜNCELLEME
Programı durdurun. Eski klasörün tamamını yedekleyin. Yeni ZIP içindeki sevkiyat_pro klasörünün içindeki dosyaları eski app.py dosyasının bulunduğu klasöre kopyalayın. Var olan data klasörünü silmeyin. Yeni ZIP boş veri tabanı içermez.
Tek günlük Excel: yalnızca seçili gün. Ay başından bu güne Excel: 1. günden seçilen güne kadar ayrı sekmeler; kayıt olmayan günler açıkça boş olarak işaretlenir. Aylık Excel: bütün ay ve aylık özet.
Eski KIZILKAN etiketleri otomatik eşlenir. Diğer eski satırlar legacy_hours alanında saklanır ve standart rapora dahil edilmez.

KOD YAPISI
app.py: veri doğrulama, SQLite, API ve rapor istekleri.
excel_export.py: orijinal şablonla Excel oluşturma.
excel_template.xlsx: şirketin biçim şablonu; silmeyin.
localweb.py: yerel HTTP sunucusu.
index.html / style.css / script.js: kullanıcı arayüzü.

V3 — Müşteri/ürün katalogları ve otomatik KIZILKAN
Üst menüden Müşteri listesi veya Ürün listesi açılır; ekleme ve silme
SQLite içinde saklanır. Silme geçmiş sevkiyatları etkilemez.
KIZILKAN adı içeren müşterilerin aynı günkü tüm yüklemeleri toplanır.
Kodun ilk parçası ölçü, 5. ve 6. parçaları varyanttır.
0600.0500 -> 6x5x6, 0800.0600 -> 8x6x8. Diğer kodlar dahil edilmez.
Eski manuel tablo değerleri legacy_hours alanında korunur; yeni raporlar
ürün satırlarından hesaplanır. catalog.py katalog, kizilkan.py hesaplama modülüdür.
Güncellemeden önce eski klasörü yedekleyin; data klasörünü koruyun.

v4: Açılır listede + Yeni seçenek ekle… ile ad girin; günlük Kaydet işleminde
listeye kalıcı eklenir. Üstteki katalog yönetimi de kullanılabilir.
Betafence: Fatura yoksa panel ağırlığını otomatik hesapla kutusunu işaretleyin.
İlk iki kod parçası mm, 5. ve 6. parçalar tel varyantıdır. SINGLE/DOUBLE ürün
adına göre katsayı seçilir. Desteklenmeyen kodlarda kayıt durdurulur; manuel
hesaplama için kutuyu kaldırın. Direk ağırlıkları manuel kalır. Fatura tutarı
bilinmiyorsa sıfır bırakılır; tutarların gerçek fatura toplamı olmadığına dikkat.
Aylık toplam rapor ekranı ve aylık Excel özeti KIZILKAN toplamlarını içerir.

v5: BETAFENCE otomatik panel ağırlığı her yükleme toplamında en yakın 10 kg'a yuvarlanır (452 -> 450; 455 -> 460). Manuel değerler değişmez. Eski kaydedilmiş kayıtlar otomatik olarak yeniden yazılmaz; düzenleyip kaydedebilirsiniz.
Excel günlük ve birikimli dosya adı GG.AA.YYYY, aylık dosya adı AA.YYYY biçimindedir.
Giriş şifresi 1234; auth.py içinde değiştirilebilir. Oturum sunucu yeniden başladığında sona erer. Bu basit yerel giriş ekranı, veri tabanı şifrelemesi veya kurumsal kullanıcı yetkilendirmesi değildir. Programı ağda yayınlamayın. Çıkış yap düğmesi oturumu sonlandırır.

V5.1 (v5.0 tabanlı): Örnek yükle kaldırıldı. Günlük sevk raporu Excel ay başından seçili güne kadar ayrı sekmeler; PDF yalnız seçili gün. Kayıtlı yükleme başına bir satır. TONAJ alanları örnek dosyadaki gibi kg değerlerini içerir. Ürün adları panel/direk grup seçimine göre tekrar etmeden listelenir. Raporlar kayıtlardan yeniden oluşturulur, ayrı veri girişi gerekmez. Yeni bağımlılık: reportlab. python -m pip install -r requirements.txt. PDF Windows Arial yazı tipini kullanır.

V5.2: Günlük sevk raporu Excel ve PDF dosya adları seçili ay/yıl bazlıdır. Tek günlük ve birikimli detaylı Excel aynı aylık isimle indirilir. Tam sayı tonajlar virgülsüz gösterilir. ReportLab isteğe bağlıdır; bulunmazsa bağımlılıksız PDF oluşturucu devreye girer.
