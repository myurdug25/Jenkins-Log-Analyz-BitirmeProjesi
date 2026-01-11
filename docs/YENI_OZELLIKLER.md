# 🚀 Yeni Özellikler

## ✅ Eklenen Özellikler

### 1. 🔗 Jenkins API Entegrasyonu
- **Jenkins Bağlantı Sayfası**: Jenkins sunucusuna URL, kullanıcı adı ve API token ile bağlanma
- **Bağlantı Testi**: Bağlantı durumunu kontrol etme
- **Güvenli Kimlik Doğrulama**: API Token veya Username/Password desteği

### 2. 📋 Job Listesi ve Yönetimi
- **Job Listesi Görüntüleme**: Tüm Jenkins job'larını listeleme
- **Filtreleme**: Job adı ve duruma göre filtreleme
- **Build Listesi**: Her job için son build'leri görüntüleme
- **Build Bilgileri**: Build numarası, durum, tarih bilgileri

### 3. 📥 Otomatik Log Çekme ve Analiz
- **Build Log Çekme**: Jenkins'ten build loglarını otomatik çekme
- **Otomatik Analiz**: Çekilen logları otomatik analiz etme
- **Sonuç Kaydetme**: Analiz sonuçlarını geçmişe kaydetme

### 4. 📈 Gelişmiş Dashboard
- **Metrikler**: Toplam analiz, başarı oranları, ortalama güven skoru
- **Görselleştirmeler**: Status ve kategori dağılım grafikleri
- **İstatistikler**: Detaylı analiz istatistikleri

### 5. 📥 Export Özellikleri
- **CSV Export**: Analiz sonuçlarını CSV formatında indirme
- **JSON Export**: Analiz sonuçlarını JSON formatında indirme
- **Geçmiş Kayıtları**: Tüm analiz geçmişini export etme

## 🎯 Kullanım Senaryoları

### Senaryo 1: Jenkins'e Bağlanma
1. **Jenkins Bağlantı** sayfasına gidin
2. Jenkins URL'inizi girin (örn: `https://jenkins.example.com`)
3. Kullanıcı adı ve API token'ınızı girin
4. **Bağlan** butonuna tıklayın
5. Bağlantı başarılı olursa ✅ mesajı görünecek

### Senaryo 2: Job Listesini Görüntüleme
1. **Job Listesi** sayfasına gidin
2. Tüm job'lar otomatik olarak listelenecek
3. Job adı ile arama yapabilirsiniz
4. Durum filtresi ile başarısız/build'leri filtreleyebilirsiniz

### Senaryo 3: Build Log Analizi
1. **Job Listesi** sayfasında bir job seçin
2. **Build'leri Gör** butonuna tıklayın
3. Build listesinden bir build seçin
4. **Log Çek** butonuna tıklayın
5. Log otomatik olarak çekilip analiz edilecek
6. Sonuçlar gösterilecek ve geçmişe kaydedilecek

### Senaryo 4: Dashboard Kullanımı
1. **Dashboard** sayfasına gidin
2. Tüm analiz istatistiklerini görüntüleyin
3. Grafiklerle görselleştirmeleri inceleyin
4. CSV veya JSON formatında export edin

## 🔧 Teknik Detaylar

### Jenkins API Client (`jenkins_client.py`)
- **Bağlantı Yönetimi**: Jenkins sunucusuna bağlanma ve kimlik doğrulama
- **Job İşlemleri**: Job listesi, build listesi alma
- **Log İşlemleri**: Build loglarını çekme
- **Build İşlemleri**: Build bilgilerini alma, build tetikleme

### Yeni Sayfalar
- **🔗 Jenkins Bağlantı**: Jenkins sunucusuna bağlanma
- **📋 Job Listesi**: Job ve build yönetimi
- **📈 Dashboard**: İstatistikler ve görselleştirmeler

## 📝 Notlar

- API Token kullanımı önerilir (daha güvenli)
- Bağlantı bilgileri session state'te saklanır (sayfa yenilendiğinde kaybolur)
- Log çekme işlemi büyük loglar için zaman alabilir
- Export özellikleri tüm geçmiş analizleri içerir

## 🚀 Gelecek Özellikler

- [ ] Batch analiz (çoklu build analizi)
- [ ] Alert sistemi (başarısız build bildirimleri)
- [ ] PDF rapor export
- [ ] Email bildirimleri
- [ ] Webhook entegrasyonu
- [ ] Real-time monitoring

