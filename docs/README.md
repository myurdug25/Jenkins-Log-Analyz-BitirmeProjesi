# 🔍 Jenkins Log Analiz AI Uygulaması

Jenkins build loglarını analiz eden, TF-IDF ve Machine Learning tabanlı özellik çıkarımı kullanan akıllı bir web uygulaması.

## ✨ Özellikler

- 📊 **Build Durumu Tahmini**: Logları analiz ederek build durumunu belirler (SUCCESS, FAILURE, ABORTED, UNSTABLE)
- 🔍 **Hata Tespiti**: Exception'ları ve hata türlerini otomatik tespit eder
- 📈 **Kategorilendirme**: Hataları kategorilere ayırır (Compilation, Git/SCM, Network, Memory, Timeout, Test, vb.)
- 💡 **Çözüm Önerileri**: Tespit edilen hatalar için öneriler sunar
- 🎯 **Detaylı Analiz**: Hata sayıları, exception türleri ve önem seviyelerini gösterir

## 🚀 Kurulum

### Gereksinimler

- Python 3.8 veya üzeri
- pip

### Adımlar

1. **Bağımlılıkları yükleyin:**
```bash
pip install -r requirements.txt
```

2. **Uygulamayı başlatın:**
```bash
streamlit run app.py
```

3. **Tarayıcıda açın:**
   - Uygulama otomatik olarak `http://localhost:8501` adresinde açılacaktır

## 📖 Kullanım

### 1. Log Yükleme
- **Dosya Yükle**: `.log` veya `.txt` formatında Jenkins log dosyası yükleyin
- **Metin Gir**: Log içeriğini doğrudan metin kutusuna yapıştırın

### 2. Analiz
"🔍 Analiz Et" butonuna tıklayın

### 3. Sonuçları İnceleme
- **Durum**: Build durumu ve güven skoru
- **Özet İstatistikler**: Toplam hata sayısı, kategori, exception bilgileri
- **Hata Türleri**: Tespit edilen hata kategorileri ve miktarları
- **Detaylı Analiz**: Her hata için açıklama ve öneriler
- **Çözüm Önerileri**: Hataları çözmek için öneriler

## 🔬 Teknik Detaylar

### Kullanılan Teknolojiler

- **Streamlit**: Web arayüzü
- **scikit-learn**: Makine öğrenmesi modelleri (RandomForest, TF-IDF)
- **pandas/numpy**: Veri işleme

### Analiz Yöntemi

1. **Özellik Çıkarımı**: Log metninden özellikler çıkarılır
   - Compilation errors
   - Git/SCM errors
   - Network errors
   - Memory errors
   - Timeout errors
   - Build tool errors
   - Test failures

2. **Status Tahmini**: 
   - TF-IDF + RandomForest kombinasyonu
   - Rule-based fallback mekanizması

3. **Kategorilendirme**:
   - Hata türüne göre otomatik kategorilendirme
   - Exception pattern matching

4. **Açıklama Üretimi**:
   - Her hata türü için özel açıklamalar
   - Çözüm önerileri

## 📊 Desteklenen Hata Türleri

- ✅ Compilation Errors (Derleme Hataları)
- ✅ Git/SCM Errors (Git/SCM Hataları)
- ✅ Network Errors (Ağ Hataları)
- ✅ Memory Errors (Bellek Hataları)
- ✅ Timeout Errors (Zaman Aşımı Hataları)
- ✅ Build Tool Errors (Maven/Gradle Hataları)
- ✅ Test Failures (Test Hataları)
- ✅ Runtime Exceptions (Çalışma Zamanı Hataları)

## 🎯 Örnek Çıktılar

### Build Durumu
- ✅ **SUCCESS**: Build başarılı
- ❌ **FAILURE**: Build başarısız
- ⚠️ **ABORTED**: Build iptal edildi
- 🟡 **UNSTABLE**: Build kararsız (test hataları vb.)

### Hata Analizi
Her hata için:
- Hata türü ve kategorisi
- Görülme sayısı
- Önem seviyesi (Yüksek/Orta/Düşük)
- Detaylı açıklama
- Çözüm önerileri

## 📝 Notlar

- Dataset dosyası (`final_hybrid_clustered_FIXED.csv`) proje dizininde bulunmalıdır
- İlk çalıştırmada modeller eğitileceği için biraz zaman alabilir
- Büyük log dosyaları için işlem süresi artabilir

## 🔧 Sorun Giderme

### Model eğitimi hatası
- Dataset dosyasının doğru konumda olduğundan emin olun
- Gerekli kütüphanelerin yüklü olduğunu kontrol edin

### Analiz hatası
- Log formatının doğru olduğundan emin olun
- Hata mesajını kontrol edin ve gerekirse log içeriğini temizleyin

## 📄 Lisans

Bu proje eğitim amaçlıdır.

## 👥 Katkıda Bulunma

Öneriler ve katkılarınızı bekliyoruz!

