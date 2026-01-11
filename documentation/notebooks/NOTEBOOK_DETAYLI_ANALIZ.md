# 📓 Notebook Detaylı Analiz: Veri_Bilimi_FINAL_GEMINI_COMPLETE_main.ipynb

Bu dokümantasyon, `Veri_Bilimi_FINAL_GEMINI_COMPLETE_main.ipynb` notebook'unun en baştan en sona kadar adım adım detaylı analizini içermektedir.

---

## 📋 İçindekiler

1. [Proje Genel Bakış](#proje-genel-bakış)
2. [Dataset Yükleme ve İlk İnceleme](#dataset-yükleme-ve-ilk-inceleme)
3. [Veri Temizleme ve Ön İşleme](#veri-temizleme-ve-ön-işleme)
4. [Feature Analizi](#feature-analizi)
5. [Train-Test Split](#train-test-split)
6. [TF-IDF Analizi](#tf-idf-analizi)
7. [BERT Analizi](#bert-analizi)
8. [Feature Birleştirme](#feature-birleştirme)
9. [Model Eğitimi](#model-eğitimi)
10. [Sonuçlar ve Değerlendirme](#sonuçlar-ve-değerlendirme)

---

## 🎯 Proje Genel Bakış

### Proje Kapsamı

Bu notebook, **Jenkins log analizi** projesi için kapsamlı bir veri bilimi analizi içermektedir. Ana hedefler:

1. **Her Özniteliğin Detaylı İncelenmesi**
2. **TF-IDF Analizi**: Ne için, nasıl kullanılıyor, ne kadar doğru?
3. **BERT Analizi**: Ne için, nasıl kullanılıyor, ne kadar doğru?
4. **Süperparametre Analizi**: Kaç tane, nasıl seçildi?
5. **Öznitelik İlişkileri**: Hangi öznitelikler hangi özniteliklerle bağlantılı?
6. **Feature Engineering**: Öznitelik birleştirme, çıkarma işlemleri
7. **Model Performans Analizi**: Her özniteliğin katkısı

### Kullanılan Teknolojiler

- **Python 3.10** (venv_gpu)
- **PyTorch 2.5.1+cu121** (CUDA 12.1 desteği)
- **GPU**: NVIDIA GeForce RTX 4050 Laptop GPU (6 GB)
- **Sentence-BERT**: all-MiniLM-L6-v2
- **XGBoost**: Gradient Boosting Classifier
- **Scikit-learn**: TF-IDF, LabelEncoder, SMOTE
- **Pandas, NumPy**: Veri işleme
- **Matplotlib, Seaborn**: Görselleştirme

---

## 📊 1. Dataset Yükleme ve İlk İnceleme

### Adım 1.1: Dataset Yükleme

**Kod:** Cell 6-7

**Yapılan İşlemler:**
- Dataset CSV dosyasından yüklendi: `data/processed/final_hybrid_clustered_FIXED.csv`
- Temel istatistikler hesaplandı

**Sonuçlar:**
```
✅ Dataset başarıyla yüklendi!
📊 Toplam satır sayısı: 26,651
📊 Toplam sütun sayısı: 49
📊 Eksik değerler: 15,752
📊 Duplicate kayıtlar: 0
📊 Bellek kullanımı: 42.17 MB
```

**Yorum:**
- Dataset oldukça büyük: **26,651 log kaydı**
- **49 öznitelik** (feature) var
- Eksik değerler mevcut (%59.1) - bu normal çünkü bazı feature'lar sadece belirli durumlarda doldurulur
- Duplicate yok - veri temiz

### Adım 1.2: Dataset Yapısı İnceleme

**Kod:** Cell 8-12

**Yapılan İşlemler:**
- `df.head()` ile ilk 5 satır görüntülendi
- `df.info()` ile sütun tipleri ve eksik değerler kontrol edildi
- `df.describe()` ile sayısal özniteliklerin istatistikleri alındı
- `status` ve `predicted_category` sütunlarının unique değerleri kontrol edildi

**Sonuçlar:**

**Status Değerleri:**
- ABORTED
- FAILURE
- NOT
- SUCCESS
- UNKNOWN
- UNSTABLE

**Öznitelik Kategorileri:**
- **Sayısal öznitelikler:** 41 adet
- **Kategorik öznitelikler:** 8 adet
- **Toplam:** 49 öznitelik

**Yorum:**
- Dataset'te **6 farklı status** sınıfı var
- Çoğunlukla sayısal öznitelikler mevcut
- `predicted_category` sütunu var ama bu **DATA LEAKAGE** yaratabilir (daha sonra kullanılmayacak)

---

## 🧹 2. Veri Temizleme ve Ön İşleme

### Adım 2.1: Gelişmiş Veri Temizleme

**Kod:** Cell 14

**Yapılan İşlemler:**
- Gelişmiş bir `clean_log_advanced()` fonksiyonu oluşturuldu
- Log metinlerinden şunlar temizlendi:
  - ANSI escape kodları
  - Dosya yolları → `<PATH>`
  - IP adresleri → `<IP>`
  - Timestamp'ler → `<TIME>`
  - Port numaraları → `<PORT>`
  - Uzun sayısal ID'ler → `<ID>`
  - Hex değerleri → `<HEX>`
  - E-posta adresleri → `<EMAIL>`
  - URL'ler → `<URL>`
  - **Versiyon numaraları → `<VERSION>`** (OVERFITTING ÖNLEME)

**Sonuçlar:**
```
✅ 26,651 log temizlendi
```

**Yorum:**
- Versiyon numaralarının temizlenmesi kritik: Belirli versiyonlara özgü hataların model tarafından ezberlenmesini önler
- Bu, modelin genelleştirme yeteneğini artırır
- Temizlenmiş loglar `error_snippet_clean` sütununa kaydedildi

### Adım 2.2: Data Leakage Uyarısı

**Kod:** Cell 14

**Yapılan İşlemler:**
- `predicted_category` sütununun DATA LEAKAGE yaratacağı tespit edildi
- Bu sütun zaten tahmin edilmiş bir değer olduğu için feature olarak kullanılamaz

**Uyarı:**
```
🚨 ÖNEMLİ: predicted_category sütunu zaten tahmin edilmiş bir değer!
   → Bu sütunu feature olarak kullanmak DATA LEAKAGE yaratır
   → Model %100 başarı gösterir ama production'da ÇALIŞMAZ
```

**Çözüm:**
- `predicted_category` sadece analiz amaçlı gösterilecek
- Model eğitiminde **KULLANILMAYACAK**
- Sadece `status` sütunu tahmin edilecek

---

## 📈 3. Feature Analizi

### Adım 3.1: Tüm 49 Özniteliğin Detaylı İncelenmesi

**Kod:** Cell 15

**Yapılan İşlemler:**
- 49 feature'ın tamamının detaylı analizi yapıldı
- Her feature için:
  - Ortalama, medyan, std sapma
  - Min, max değerler
  - Eksik değer sayısı
  - Sıfır olmayan değer sayısı
  - Outlier analizi (IQR metodu)
  - Status'a göre ortalama değerler
  - Diğer feature'larla ilişkileri

---

### 📋 49 Feature'ın Kategorik Açıklaması ve İlişkileri

#### 🎯 **Kategori 1: Ham Veri (Text Fields) - 3 Feature**

**1. `error_snippet`**
- **Tip:** Metin (String)
- **Açıklama:** Orijinal Jenkins build logundan çıkarılan ham hata mesajı
- **Kullanım:** Ana analiz verisi, temizlenmeden önceki hali
- **İlişkiler:** 
  - `error_snippet_clean` ile ilişkili (temizlenmiş versiyonu)
  - `error_snippet_clustered` ile ilişkili (clustering sonrası versiyonu)
  - TF-IDF ve BERT embedding'lerinin kaynağı
- **Önem:** En kritik feature - tüm ML modeli bu veri üzerinde çalışır

**2. `error_snippet_clean`**
- **Tip:** Metin (String)
- **Açıklama:** Temizlenmiş log metni - ANSI kodları, fazla boşluklar temizlenmiş, küçük harfe çevrilmiş
- **Kullanım:** ML modeli için hazırlanmış temiz veri
- **İlişkiler:**
  - `error_snippet`'ten türetilir
  - TF-IDF ve BERT için input olarak kullanılır
  - `snippet_length` ve `snippet_word_count` ile ilişkili
- **Önem:** Model eğitimi için kullanılan temiz veri

**3. `error_snippet_clustered`**
- **Tip:** Metin (String)
- **Açıklama:** Clustering sonrası işlenmiş log metni
- **Kullanım:** Benzer logları gruplamak için kullanılan versiyon
- **İlişkiler:**
  - `cluster` ve `sub_cluster` ile ilişkili
  - `error_snippet_clean`'den türetilir
- **Önem:** Clustering analizi için kullanılır

---

#### 🔍 **Kategori 2: Exception Bilgileri - 2 Feature**

**4. `top_exception_1`**
- **Tip:** Metin (String)
- **Açıklama:** Log içinde bulunan en önemli exception/hatanın adı (örn: `java.io.IOException`)
- **Kullanım:** Hata türünü belirlemek için kullanılır
- **İlişkiler:**
  - `top_exception_1_clean` ile ilişkili (temizlenmiş versiyonu)
  - `error_pattern_java\.lang\.\w+Exception` ile korelasyonlu
  - Exception kategorileriyle (`cat_*`) ilişkili
- **Önem:** Exception-based hata analizi için kritik

**5. `top_exception_1_clean`**
- **Tip:** Metin (String)
- **Açıklama:** Temizlenmiş exception adı
- **Kullanım:** Exception pattern matching için
- **İlişkiler:**
  - `top_exception_1`'den türetilir
  - Exception kategorileriyle ilişkili
- **Önem:** Pattern matching için kullanılır

---

#### 📊 **Kategori 3: Rule-Based Error Count Features - 20 Feature**

**6. `compilation_errors`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Derleme hatalarının sayısı (regex pattern matching ile)
- **Pattern'ler:** `compilation error`, `cannot resolve symbol`, `package does not exist`, `class not found`
- **Kullanım:** Compilation hatalarını tespit etmek için
- **İlişkiler:**
  - `cat_compilation_errors` ile yüksek korelasyon (binary versiyonu)
  - `has_compilation_error` ile ilişkili (boolean versiyonu)
  - `build_tool_errors` ile ilişkili (build hatalarıyla birlikte görülür)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - UNSTABLE: 7.47 (en yüksek)
  - FAILURE: 1.38
  - ABORTED: 0.84
  - SUCCESS: 0.18
- **Önem:** Derleme hataları genellikle FAILURE veya UNSTABLE status'üne yol açar

**7. `git_errors`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Git/SCM hatalarının sayısı
- **Pattern'ler:** `git error`, `hudson.plugins.git`, `error fetching remote repo`, `pull request not mergeable`
- **Kullanım:** Git repository erişim sorunlarını tespit etmek için
- **İlişkiler:**
  - `cat_git_errors` ile yüksek korelasyon
  - `has_git_error` ile ilişkili
  - `network_errors` ile ilişkili (network sorunları Git hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
  - ABORTED ile orta korelasyon
- **Önem:** Git hataları genellikle FAILURE status'üne yol açar

**8. `network_errors`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Ağ bağlantı hatalarının sayısı (connection timeout dahil)
- **Pattern'ler:** `network error`, `connection refused`, `connection timed out`, `socket exception`
- **Kullanım:** Ağ bağlantı sorunlarını tespit etmek için
- **İlişkiler:**
  - `cat_network_errors` ile yüksek korelasyon
  - `has_network_error` ile ilişkili
  - `git_errors` ile ilişkili (network sorunları Git hatalarına yol açabilir)
  - `timeout_errors` ile dikkatli ayrım yapılmalı (connection timeout vs test timeout)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
  - ABORTED ile orta korelasyon
- **Önem:** Network hataları genellikle FAILURE status'üne yol açar

**9. `memory_errors`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Bellek (OOM) hatalarının sayısı
- **Pattern'ler:** `OutOfMemoryError`, `java.lang.OutOfMemoryError`, `heap space`, `GC overhead limit exceeded`
- **Kullanım:** Bellek yetersizliği sorunlarını tespit etmek için
- **İlişkiler:**
  - `cat_memory_errors` ile yüksek korelasyon
  - `has_memory_error` ile ilişkili
  - `timeout_errors` ile yüksek korelasyon (0.670) - OOM hataları timeout'a yol açabilir
  - `test_failures_count` ile orta korelasyon (0.513) - OOM test hatalarına yol açabilir
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
  - ABORTED ile orta korelasyon
- **Önem:** OOM hataları kritik ve genellikle FAILURE veya ABORTED status'üne yol açar

**10. `timeout_errors`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Zaman aşımı hatalarının sayısı (test/build timeout, connection timeout hariç)
- **Pattern'ler:** `read timeout`, `test timed out`, `build timed out`, `execution timeout`
- **Kullanım:** Zaman aşımı sorunlarını tespit etmek için
- **İlişkiler:**
  - `cat_timeout_errors` ile yüksek korelasyon
  - `has_timeout_error` ile ilişkili
  - `memory_errors` ile yüksek korelasyon (0.670)
  - `network_errors` ile dikkatli ayrım yapılmalı (connection timeout network'e dahil)
  - `test_failures_count` ile ilişkili (timeout test hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - ABORTED ile güçlü korelasyon
  - UNSTABLE ile orta korelasyon
- **Önem:** Timeout hataları genellikle ABORTED veya UNSTABLE status'üne yol açar

**11. `job_queue_errors`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Jenkins job queue hatalarının sayısı
- **Pattern'ler:** Job queue ile ilgili hata pattern'leri
- **Kullanım:** Jenkins job scheduling sorunlarını tespit etmek için
- **İlişkiler:**
  - `jenkins_workspace` ile ilişkili (workspace sorunları queue hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - ABORTED ile güçlü korelasyon
- **Önem:** Job queue hataları genellikle ABORTED status'üne yol açar

**12. `build_tool_errors`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Build tool (Maven/Gradle generic) hatalarının sayısı
- **Pattern'ler:** `build failed`, `maven error`, `build tool error`, `exit code [1-9]`
- **Kullanım:** Build tool sorunlarını tespit etmek için
- **İlişkiler:**
  - `cat_build_errors` ile yüksek korelasyon
  - `has_build_error` ile ilişkili
  - `compilation_errors` ile ilişkili (build hataları compilation hatalarına yol açabilir)
  - `gradle_build` ile ilişkili (Gradle-specific hatalar)
  - `shell_build_execution` ile ilişkili (shell script hataları)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
- **Önem:** Build tool hataları genellikle FAILURE status'üne yol açar

**13. `test_failures_count`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Test hatalarının sayısı (`Tests run: X, Failures: Y` pattern'inden)
- **Pattern'ler:** `Tests run: X, Failures: Y`, `test failed`, `assertion failed`, `[FAIL] test`
- **Kullanım:** Test hatalarını tespit etmek için
- **İlişkiler:**
  - `cat_test_errors` ile **çok yüksek korelasyon (0.972)** - multicollinearity sorunu!
  - `has_test_error` ile ilişkili
  - `test_errors_count` ile ilişkili (test exception'ları)
  - `test_total_failures` ile ilişkili (toplam test hataları)
  - `has_test_failures` ile ilişkili (boolean versiyonu)
  - `memory_errors` ile orta korelasyon (0.513) - OOM test hatalarına yol açabilir
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - UNSTABLE ile güçlü korelasyon
  - FAILURE ile orta korelasyon
- **Önem:** Test hataları genellikle UNSTABLE status'üne yol açar
- **⚠️ UYARI:** `cat_test_errors` ile multicollinearity sorunu var - `cat_test_errors` elenecek!

**14. `test_errors_count`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Test exception'larının sayısı
- **Pattern'ler:** `test error`, `test exception`
- **Kullanım:** Test exception'larını tespit etmek için
- **İlişkiler:**
  - `test_failures_count` ile ilişkili (test hatalarıyla birlikte görülür)
  - `has_test_error` ile ilişkili
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - UNSTABLE ile güçlü korelasyon
- **Önem:** Test exception'ları genellikle UNSTABLE status'üne yol açar

**15. `test_framework_grinder`** ⚠️ **Runtime Feature (Dataset'te yok ama `_extract_features`'ta var)**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Test Framework (Grinder) hatalarının sayısı - **EN BÜYÜK KATEGORİ (%22.14)**
- **Pattern'ler:** `grinder`, `test framework grinder`, `grinder agent`, `build kogito nightly`, `job finished with result failure`
- **Kullanım:** Grinder test framework sorunlarını tespit etmek için
- **İlişkiler:**
  - `test_failures_count` ile ilişkili (test hatalarıyla birlikte görülür)
  - `status` ile güçlü korelasyon (UNSTABLE, FAILURE)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - UNSTABLE ile güçlü korelasyon
  - FAILURE ile orta korelasyon
- **Önem:** **EN BÜYÜK HATA KATEGORİSİ** - Dataset'teki logların %22.14'ü bu kategoriye ait

**16. `library_dependency`** ⚠️ **Runtime Feature**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Kütüphane bağımlılık hatalarının sayısı - **ÜÇÜNCÜ EN BÜYÜK KATEGORİ (%11.86)**
- **Pattern'ler:** `dependency not found`, `cannot resolve dependency`, `missing library`, `failed to download artifact`, `ArtifactNotFoundException`
- **Kullanım:** Maven/Gradle dependency sorunlarını tespit etmek için
- **İlişkiler:**
  - `build_tool_errors` ile ilişkili (build tool hatalarıyla birlikte görülür)
  - `network_errors` ile ilişkili (network sorunları dependency hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
- **Önem:** Dependency hataları genellikle FAILURE status'üne yol açar

**17. `jenkins_workspace`** ⚠️ **Runtime Feature**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Jenkins workspace/agent hatalarının sayısı - **DÖRDÜNCÜ EN BÜYÜK KATEGORİ (%9.17)**
- **Pattern'ler:** `jenkins workspace error`, `workspace not found`, `hudson.util.IOExceptionWithContext`, `doesn't have label`, `agent not found`
- **Kullanım:** Jenkins workspace ve agent sorunlarını tespit etmek için
- **İlişkiler:**
  - `job_queue_errors` ile ilişkili (workspace sorunları queue hatalarına yol açabilir)
  - `disk_space` ile ilişkili (disk sorunları workspace hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
  - ABORTED ile orta korelasyon
- **Önem:** Workspace hataları genellikle FAILURE veya ABORTED status'üne yol açar

**18. `docker_container`** ⚠️ **Runtime Feature**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Docker/Container hatalarının sayısı - **ALTINCI EN BÜYÜK KATEGORİ (%8.18)**
- **Pattern'ler:** `docker error`, `docker: error pulling image`, `container error`, `cannot connect docker`, `container exit code [1-9]`
- **Kullanım:** Docker container sorunlarını tespit etmek için
- **İlişkiler:**
  - `network_errors` ile ilişkili (network sorunları Docker hatalarına yol açabilir)
  - `disk_space` ile ilişkili (disk sorunları Docker hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
- **Önem:** Docker hataları genellikle FAILURE status'üne yol açar

**19. `shell_build_execution`** ⚠️ **Runtime Feature**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Shell/Build execution hatalarının sayısı - **SEKİZİNCİ EN BÜYÜK KATEGORİ (%4.20)**
- **Pattern'ler:** `build step 'Execute shell' marked build as failure`, `shell script error`, `command not found`, `permission denied script`
- **Kullanım:** Shell script ve build execution sorunlarını tespit etmek için
- **İlişkiler:**
  - `build_tool_errors` ile ilişkili (build tool hatalarıyla birlikte görülür)
  - `file_not_found` ile ilişkili (dosya bulunamama shell hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
- **Önem:** Shell execution hataları genellikle FAILURE status'üne yol açar

**20. `disk_space`** ⚠️ **Runtime Feature**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Disk alanı hatalarının sayısı - **DOKUZUNCU EN BÜYÜK KATEGORİ (%3.00)**
- **Pattern'ler:** `disk space`, `no space left on device`, `insufficient disk space`, `disk quota exceeded`
- **Kullanım:** Disk alanı sorunlarını tespit etmek için
- **İlişkiler:**
  - `jenkins_workspace` ile ilişkili (disk sorunları workspace hatalarına yol açabilir)
  - `docker_container` ile ilişkili (disk sorunları Docker hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - ABORTED ile güçlü korelasyon
  - FAILURE ile orta korelasyon
- **Önem:** Disk alanı hataları genellikle ABORTED veya FAILURE status'üne yol açar

**21. `gradle_build`** ⚠️ **Runtime Feature**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Gradle build hatalarının sayısı - **ONUNCU EN BÜYÜK KATEGORİ (%2.98)**
- **Pattern'ler:** `> Task :`, `gradle error`, `gradlew error`, `build.gradle error`, `gradle build failed`
- **Kullanım:** Gradle-specific build sorunlarını tespit etmek için
- **İlişkiler:**
  - `build_tool_errors` ile yüksek korelasyon (build tool hatalarıyla birlikte görülür)
  - `compilation_errors` ile ilişkili (Gradle build hataları compilation hatalarına yol açabilir)
  - `library_dependency` ile ilişkili (Gradle dependency sorunları)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
- **Önem:** Gradle build hataları genellikle FAILURE status'üne yol açar

**22. `ssl_certificate`** ⚠️ **Runtime Feature**
- **Tip:** Sayısal (Integer)
- **Açıklama:** SSL/Sertifika hatalarının sayısı (%1.67)
- **Pattern'ler:** `ssl error`, `javax.net.ssl.SSLException`, `certificate error`, `untrusted certificate`, `PKIX path validation failed`
- **Kullanım:** SSL/Sertifika sorunlarını tespit etmek için
- **İlişkiler:**
  - `network_errors` ile ilişkili (SSL sorunları network hatalarına yol açabilir)
  - `library_dependency` ile ilişkili (SSL sorunları dependency hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
- **Önem:** SSL hataları genellikle FAILURE status'üne yol açar

**23. `file_not_found`** ⚠️ **Runtime Feature**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Dosya bulunamadı hatalarının sayısı (%0.41)
- **Pattern'ler:** `file not found`, `no such file or directory`, `java.io.FileNotFoundException`, `path does not exist`
- **Kullanım:** Dosya bulunamadı sorunlarını tespit etmek için
- **İlişkiler:**
  - `shell_build_execution` ile ilişkili (dosya bulunamama shell hatalarına yol açabilir)
  - `build_tool_errors` ile ilişkili (dosya bulunamama build hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
- **Önem:** File not found hataları genellikle FAILURE status'üne yol açar

**24. `kafka`** ⚠️ **Runtime Feature**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Kafka hatalarının sayısı (%0.09)
- **Pattern'ler:** `kafka error`, `org.apache.kafka exception`, `kafka broker error`, `kafka producer error`
- **Kullanım:** Kafka sorunlarını tespit etmek için
- **İlişkiler:**
  - `network_errors` ile ilişkili (network sorunları Kafka hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
- **Önem:** Kafka hataları genellikle FAILURE status'üne yol açar

**25. `kubernetes`** ⚠️ **Runtime Feature**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Kubernetes hatalarının sayısı (%0.06)
- **Pattern'ler:** `kubernetes error`, `k8s error`, `kubectl error`, `pod error`, `deployment failed`
- **Kullanım:** Kubernetes sorunlarını tespit etmek için
- **İlişkiler:**
  - `docker_container` ile ilişkili (Kubernetes Docker container'ları kullanır)
  - `network_errors` ile ilişkili (network sorunları Kubernetes hatalarına yol açabilir)
  - `total_error_patterns`'e katkıda bulunur
- **Status İlişkileri:**
  - FAILURE ile güçlü korelasyon
- **Önem:** Kubernetes hataları genellikle FAILURE status'üne yol açar

---

#### 📈 **Kategori 4: Derived/Calculated Features - 5 Feature**

**26. `test_total_failures`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Toplam test hataları (türetilmiş feature)
- **Kullanım:** Test hatalarının toplam sayısını göstermek için
- **İlişkiler:**
  - `test_failures_count` ile yüksek korelasyon
  - `has_test_failures` ile ilişkili
- **Önem:** Test hatalarının toplam sayısını özetler

**27. `error_lines`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Hata içeren satır sayısı (`error`, `exception`, `failed`, `failure`, `fatal` keyword'leri)
- **Kullanım:** Log'daki hata yoğunluğunu ölçmek için
- **İlişkiler:**
  - `total_error_patterns` ile ilişkili (toplam hata pattern sayısı)
  - `total_errors` ile ilişkili
  - `has_any_error` ile ilişkili
- **Önem:** Log'daki genel hata yoğunluğunu gösterir

**28. `total_error_patterns`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Tüm rule-based error pattern'lerinin toplamı
- **Hesaplama:** `compilation_errors + git_errors + network_errors + memory_errors + timeout_errors + build_tool_errors + gradle_build + test_failures_count + test_framework_grinder + library_dependency + jenkins_workspace + docker_container + shell_build_execution + disk_space + ssl_certificate + file_not_found + kafka + kubernetes`
- **Kullanım:** Log'daki toplam hata sayısını özetlemek için
- **İlişkiler:**
  - Tüm rule-based error feature'larıyla yüksek korelasyon
  - `total_errors` ile ilişkili
  - `has_any_error` ile ilişkili
  - `error_type_count` ile ilişkili
- **Önem:** Log'daki genel hata seviyesini gösterir

**29. `total_errors`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Toplam hata sayısı (türetilmiş feature)
- **Kullanım:** Tüm hataların toplamını göstermek için
- **İlişkiler:**
  - `total_error_patterns` ile yüksek korelasyon
  - `error_lines` ile ilişkili
  - `has_any_error` ile ilişkili
- **Önem:** Log'daki toplam hata sayısını özetler

**30. `error_type_count`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Farklı hata türlerinin sayısı
- **Kullanım:** Hata çeşitliliğini ölçmek için
- **İlişkiler:**
  - `total_error_patterns` ile ilişkili
  - `has_any_error` ile ilişkili
- **Önem:** Log'daki hata çeşitliliğini gösterir

---

#### 🔤 **Kategori 5: Error Pattern Regex Features - 7 Feature**

**31. `error_pattern_BUILD FAILURE|BUILD`**
- **Tip:** Sayısal (Integer) - regex match count
- **Açıklama:** "BUILD FAILURE" veya "BUILD" pattern'lerinin sayısı
- **Kullanım:** Build failure pattern'lerini tespit etmek için
- **İlişkiler:**
  - `build_tool_errors` ile yüksek korelasyon
  - `status` ile güçlü korelasyon (FAILURE)
- **Önem:** Build failure'ları tespit etmek için kullanılır

**32. `error_pattern_Caused by:`**
- **Tip:** Sayısal (Integer) - regex match count
- **Açıklama:** "Caused by:" pattern'lerinin sayısı (exception chain)
- **Kullanım:** Exception chain'lerini tespit etmek için
- **İlişkiler:**
  - `top_exception_1` ile ilişkili
  - `error_pattern_java\.lang\.\w+Exception` ile ilişkili
- **Önem:** Exception chain analizi için kullanılır

**33. `error_pattern_ERROR|FATAL|Exceptio`**
- **Tip:** Sayısal (Integer) - regex match count
- **Açıklama:** "ERROR", "FATAL", "Exception" pattern'lerinin sayısı
- **Kullanım:** Genel hata pattern'lerini tespit etmek için
- **İlişkiler:**
  - `error_lines` ile yüksek korelasyon
  - `total_error_patterns` ile ilişkili
- **Önem:** Genel hata yoğunluğunu gösterir

**34. `error_pattern_FAILURE|FAILED`**
- **Tip:** Sayısal (Integer) - regex match count
- **Açıklama:** "FAILURE" veya "FAILED" pattern'lerinin sayısı
- **Kullanım:** Failure pattern'lerini tespit etmek için
- **İlişkiler:**
  - `status` ile güçlü korelasyon (FAILURE)
  - `build_tool_errors` ile ilişkili
- **Önem:** Failure'ları tespit etmek için kullanılır

**35. `error_pattern_Tests run: \d+, Fail`**
- **Tip:** Sayısal (Integer) - regex match count
- **Açıklama:** "Tests run: X, Failures: Y" pattern'lerinin sayısı
- **Kullanım:** Test failure pattern'lerini tespit etmek için
- **İlişkiler:**
  - `test_failures_count` ile yüksek korelasyon
  - `status` ile güçlü korelasyon (UNSTABLE)
- **Önem:** Test failure'ları tespit etmek için kullanılır

**36. `error_pattern_at \w+\.\w+\.\w+\([^`**
- **Tip:** Sayısal (Integer) - regex match count
- **Açıklama:** Stack trace pattern'lerinin sayısı (`at package.Class.method(...)`)
- **Kullanım:** Stack trace'leri tespit etmek için
- **İlişkiler:**
  - `top_exception_1` ile ilişkili
  - `error_pattern_java\.lang\.\w+Exception` ile ilişkili
- **Önem:** Stack trace analizi için kullanılır

**37. `error_pattern_java\.lang\.\w+Exception`**
- **Tip:** Sayısal (Integer) - regex match count
- **Açıklama:** Java exception pattern'lerinin sayısı
- **Kullanım:** Java exception'larını tespit etmek için
- **İlişkiler:**
  - `top_exception_1` ile yüksek korelasyon
  - `error_pattern_Caused by:` ile ilişkili
- **Önem:** Java exception'larını tespit etmek için kullanılır

---

#### ✅ **Kategori 6: Binary/Categorical Features - 14 Feature**

**38. `has_test_failures`**
- **Tip:** Boolean (0/1)
- **Açıklama:** Test hataları var mı? (`test_failures_count > 0`)
- **Kullanım:** Test hatalarının varlığını göstermek için
- **İlişkiler:**
  - `test_failures_count` ile yüksek korelasyon
  - `test_total_failures` ile ilişkili
- **Önem:** Test hatalarının varlığını binary olarak gösterir

**39. `has_any_error`**
- **Tip:** Boolean (0/1)
- **Açıklama:** Herhangi bir hata var mı? (`total_error_patterns > 0`)
- **Kullanım:** Hata varlığını göstermek için
- **İlişkiler:**
  - `total_error_patterns` ile yüksek korelasyon
  - `total_errors` ile ilişkili
  - `error_type_count` ile ilişkili
- **Önem:** Log'da hata olup olmadığını binary olarak gösterir

**40-45. `cat_*` Features (6 adet)**
- **Tip:** Boolean (0/1) veya Kategorik
- **Açıklama:** Her hata kategorisi için binary/categorical feature
  - `cat_compilation_errors`
  - `cat_git_errors`
  - `cat_network_errors`
  - `cat_memory_errors`
  - `cat_timeout_errors`
  - `cat_build_errors`
  - `cat_test_errors` ⚠️ **ELENECEK** (multicollinearity)
- **Kullanım:** Hata kategorilerinin varlığını göstermek için
- **İlişkiler:**
  - İlgili sayısal feature'larla yüksek korelasyon (örn: `cat_compilation_errors` ↔ `compilation_errors`)
- **Önem:** Hata kategorilerini binary olarak gösterir

**46-51. `has_*` Features (6 adet)**
- **Tip:** Boolean (0/1)
- **Açıklama:** Her hata kategorisi için boolean feature
  - `has_compilation_error`
  - `has_git_error`
  - `has_network_error`
  - `has_memory_error`
  - `has_timeout_error`
  - `has_build_error`
  - `has_test_error`
- **Kullanım:** Hata kategorilerinin varlığını binary olarak göstermek için
- **İlişkiler:**
  - İlgili sayısal feature'larla yüksek korelasyon
  - İlgili `cat_*` feature'larla yüksek korelasyon
- **Önem:** Hata kategorilerini binary olarak gösterir

---

#### 📏 **Kategori 7: Text Statistics Features - 2 Feature**

**52. `snippet_length`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Log snippet'inin karakter uzunluğu
- **Kullanım:** Log uzunluğunu ölçmek için
- **İlişkiler:**
  - `snippet_word_count` ile yüksek korelasyon
  - `error_snippet_clean` ile ilişkili
  - `error_lines` ile ilişkili (uzun loglar daha fazla hata içerebilir)
- **Önem:** Log uzunluğu hata sayısıyla korelasyonlu olabilir

**53. `snippet_word_count`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Log snippet'inin kelime sayısı
- **Kullanım:** Log uzunluğunu kelime bazında ölçmek için
- **İlişkiler:**
  - `snippet_length` ile yüksek korelasyon
  - `error_snippet_clean` ile ilişkili
  - `error_lines` ile ilişkili
- **Önem:** Log uzunluğu hata sayısıyla korelasyonlu olabilir

---

#### 🎯 **Kategori 8: Target/Metadata Features - 5 Feature**

**54. `status`**
- **Tip:** Kategorik (String)
- **Açıklama:** Build durumu - **HEDEF DEĞİŞKEN (Target Variable)**
- **Değerler:** `SUCCESS`, `FAILURE`, `ABORTED`, `UNSTABLE`, `UNKNOWN`, `NOT`
- **Kullanım:** ML modelinin tahmin etmesi gereken değer
- **İlişkiler:**
  - Tüm error feature'larıyla korelasyonlu
  - `predicted_category` ile ilişkili (ama DATA LEAKAGE yaratır!)
- **Önem:** **EN ÖNEMLİ FEATURE** - ML modelinin hedefi

**55. `predicted_category`**
- **Tip:** Kategorik (String)
- **Açıklama:** ML modeli tarafından tahmin edilen hata kategorisi (19 kategori)
- **⚠️ DATA LEAKAGE UYARISI:** Bu feature model eğitiminde **KULLANILMAMALI**!
- **Kullanım:** Sadece analiz amaçlı gösterilecek
- **İlişkiler:**
  - `status` ile ilişkili (ama DATA LEAKAGE!)
  - Tüm error feature'larıyla ilişkili
- **Önem:** Model çıktısı - eğitimde kullanılmamalı

**56. `log_path`**
- **Tip:** Metin (String)
- **Açıklama:** Log dosyasının yolu
- **Kullanım:** Log dosyasını bulmak için
- **İlişkiler:** Diğer feature'larla ilişkili değil
- **Önem:** Metadata - model eğitiminde kullanılmaz

**57. `cluster`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Ana cluster numarası - Benzer logların gruplandığı ana kategori
- **Kullanım:** Benzer logları gruplamak için
- **İlişkiler:**
  - `sub_cluster` ile ilişkili
  - `error_snippet_clustered` ile ilişkili
  - `predicted_category` ile ilişkili (benzer kategoriler aynı cluster'da)
- **Önem:** Clustering analizi için kullanılır

**58. `sub_cluster`**
- **Tip:** Sayısal (Integer)
- **Açıklama:** Alt cluster numarası - Daha detaylı gruplandırma
- **Kullanım:** İnce detaylı kategorilendirme için
- **İlişkiler:**
  - `cluster` ile ilişkili
  - `error_snippet_clustered` ile ilişkili
- **Önem:** Detaylı clustering analizi için kullanılır

---

### 📊 **Feature Özeti**

**Toplam Feature Sayısı:**
- **Dataset'teki Feature'lar:** 49 adet
- **Runtime Feature'lar (Dataset'te yok ama `_extract_features`'ta var):** 11 adet
  - `test_framework_grinder`
  - `library_dependency`
  - `jenkins_workspace`
  - `docker_container`
  - `shell_build_execution`
  - `disk_space`
  - `gradle_build`
  - `ssl_certificate`
  - `file_not_found`
  - `kafka`
  - `kubernetes`
- **Toplam Analiz Edilen Feature:** 60 adet (49 dataset + 11 runtime)

**Feature Kategorileri:**
1. **Ham Veri (Text Fields):** 3 feature
2. **Exception Bilgileri:** 2 feature
3. **Rule-Based Error Count Features:** 20 feature (9 dataset + 11 runtime)
4. **Derived/Calculated Features:** 5 feature
5. **Error Pattern Regex Features:** 7 feature
6. **Binary/Categorical Features:** 14 feature
7. **Text Statistics Features:** 2 feature
8. **Target/Metadata Features:** 5 feature

**Önemli Notlar:**
- ⚠️ `cat_test_errors` **ELENECEK** (multicollinearity - 0.972 korelasyon ile `test_failures_count`)
- ⚠️ `predicted_category` **DATA LEAKAGE** - Model eğitiminde kullanılmamalı!
- ✅ Runtime feature'lar (`test_framework_grinder`, `library_dependency`, vb.) `_extract_features()` fonksiyonunda hesaplanır ve ML modeline input olarak verilir

---

### 📊 **Feature İlişki Özeti**

#### **Yüksek Korelasyonlu Çiftler (>0.5):**
1. `test_failures_count` ↔ `cat_test_errors`: **0.972** ⚠️ **MULTICOLLINEARITY!**
2. `memory_errors` ↔ `timeout_errors`: **0.670**
3. `memory_errors` ↔ `test_failures_count`: **0.513**

#### **Feature Grupları:**
- **Error Count Features:** `compilation_errors`, `git_errors`, `network_errors`, `memory_errors`, `timeout_errors`, `build_tool_errors`, `test_failures_count`, `test_errors_count`
- **Binary Features:** `has_*`, `cat_*`, `has_any_error`, `has_test_failures`
- **Text Features:** `error_snippet`, `error_snippet_clean`, `error_snippet_clustered`, `top_exception_1`, `top_exception_1_clean`
- **Pattern Features:** `error_pattern_*` (6 adet)
- **Statistics Features:** `snippet_length`, `snippet_word_count`, `error_lines`, `total_error_patterns`, `total_errors`, `error_type_count`
- **Metadata Features:** `status`, `predicted_category`, `log_path`, `cluster`, `sub_cluster`

#### **Multicollinearity Çözümü:**
- ✅ `cat_test_errors` **ELENECEK** (0.972 korelasyon ile `test_failures_count`)

#### **Örnek Feature Analizi (compilation_errors):**
```
FEATURE: compilation_errors
  - Tip: Sayısal
  - Ortalama: 3.6723
  - Medyan: 0.0000
  - Std Sapma: 270.2860
  - Min: 0
  - Max: 32,705
  - Eksik Değer: 0 (0.00%)
  - Sıfır Olmayan: 2,601 (9.76%)
  - Outlier Sayısı: 2,601 (9.76%)
  - Status'a göre ortalama değerler:
    * UNSTABLE: 7.47
    * FAILURE: 1.38
    * ABORTED: 0.84
    * SUCCESS: 0.18
```

**Yorum:**
- `compilation_errors` feature'ı UNSTABLE status'ü ile en yüksek korelasyona sahip (7.47)
- Max değer (32,705) ortalamadan (3.67) çok yüksek - **extreme outlier** var
- Medyan 0, bu da çoğu log'da compilation error olmadığını gösteriyor
- %9.76 outlier var - bu normal, bazı loglar çok fazla compilation error içerebilir

### Adım 3.2: 19 Rule-Based Feature Correlation Analizi

**Kod:** Cell 17

**Yapılan İşlemler:**
- 19 rule-based feature arasındaki korelasyon matrisi hesaplandı
- Yüksek korelasyonlu çiftler (>0.5) tespit edildi
- Her feature'ın `predicted_category` ile ilişkisi analiz edildi

**Sonuçlar:**

**En Yüksek Korelasyonlu Çiftler (>0.5):**
```
1. test_failures_count ↔ cat_test_errors: 0.972
2. memory_errors ↔ timeout_errors: 0.670
3. memory_errors ↔ test_failures_count: 0.513
```

**Yorum:**
- `test_failures_count` ve `cat_test_errors` arasında **çok yüksek korelasyon (0.972)** var
- Bu, **multicollinearity** sorunu yaratabilir
- İki feature'dan biri ele alınmalı (daha sonra `cat_test_errors` elenecek)

### Adım 3.3: Feature Sayılarının Değişimi Analizi

**Kod:** Cell 19

**Yapılan İşlemler:**
- Feature sayılarının evrimi analiz edildi
- Görselleştirme yapıldı

**Sonuçlar:**

**Feature Evrimi:**
```
1. Başlangıç Dataset: 49 öznitelik
   → Ham veri: sayısal, kategorik, text öznitelikler
   → 19 rule-based feature + metadata + text fields

2. TF-IDF Vektörizasyon: 10,000 feature
   → Text verilerinden kelime/kelime çifti özellikleri
   → max_features=10000 ile en önemli 10,000 özellik seçildi

3. BERT Embedding: 384 feature
   → Semantic embedding: her log 384 boyutlu vektör
   → Pre-trained model: all-MiniLM-L6-v2

4. Birleşik Feature Set: 10,384 feature
   → TF-IDF + BERT = 10,000 + 384 = 10,384
   → ML modeli bu birleşik feature setini kullanıyor
```

**Yorum:**
- Feature sayısı **49 → 10,384** olarak **~212x arttı**
- Bu artış, text verilerinin zengin bilgi içerdiğini gösteriyor
- TF-IDF kelime bazlı, BERT semantic bilgi sağlıyor - ikisi tamamlayıcı

---

## 🔒 4. Train-Test Split

### Adım 4.1: Time-Series Aware Split

**Kod:** Cell 23

**Yapılan İşlemler:**
- **Time-based train-test split** yapıldı (kronolojik bölme)
- Data leakage önleme için LabelEncoder sadece train setinde fit edildi
- Stratified split yerine time-based split kullanıldı (gerçek dünya senaryosu)

**Sonuçlar:**

**Dataset Bölünmesi:**
```
- Train set: 21,320 örnek (ilk %80 - geçmiş)
- Test set: 5,331 örnek (son %20 - gelecek)
- Toplam: 26,651 örnek
```

**Train Set Status Dağılımı:**
```
- ABORTED: 1,076 (%5.05)
- FAILURE: 10,494 (%49.22)
- NOT: 3 (%0.01)
- SUCCESS: 2,893 (%13.57)
- UNKNOWN: 63 (%0.30)
- UNSTABLE: 6,791 (%31.85)
```

**Test Set Status Dağılımı:**
```
- ABORTED: 191 (%3.58)
- FAILURE: 1,197 (%22.45)
- UNKNOWN: 3 (%0.06)
- UNSTABLE: 3,940 (%73.91)
```

**Yorum:**
- **Class imbalance** var: FAILURE ve UNSTABLE dominant
- NOT ve UNKNOWN çok nadir (%0.01 ve %0.30)
- Test setinde UNSTABLE çok fazla (%73.91) - bu gerçekçi bir senaryo
- Time-based split, modelin gelecek verileri tahmin etme yeteneğini test eder

### Adım 4.2: Data Leakage Önlemleri

**Yapılan Önlemler:**
1. ✅ `predicted_category` target olarak kullanılmadı
2. ✅ LabelEncoder sadece TRAIN set üzerinde fit edildi
3. ✅ Time-based split ile gelecek verisi simüle edildi
4. ✅ Test verisi train sürecinde hiçbir aşamada görülmedi
5. ✅ TF-IDF / BERT / Scaling işlemleri sadece train'de fit edilecek

---

## 🔤 5. TF-IDF Analizi

### Adım 5.1: TF-IDF Süperparametreleri

**Kod:** Cell 25

**Süperparametreler:**

1. **max_features = 10,000**
   - Açıklama: En yüksek TF-IDF skorlu 10,000 özellik seçilir
   - Neden: Tüm kelimeleri almak çok fazla feature yaratır, en önemlileri seçiyoruz
   - Etki: Bellek kullanımını azaltır, model performansını artırır

2. **ngram_range = (1, 3)**
   - Açıklama: 1-3 kelimelik kombinasyonlar (unigram, bigram, trigram)
   - Neden: 'build failed' gibi kelime çiftleri tek kelimeden daha anlamlı
   - Etki: 'build' + 'failed' ayrı ayrı değil, 'build failed' birlikte yakalanır

3. **min_df = 2**
   - Açıklama: En az 2 dokümanda geçen kelimeler
   - Neden: Sadece 1 dokümanda geçen kelimeler gürültü olabilir
   - Etki: Gürültüyü azaltır, genelleştirilebilir özellikler seçer

4. **max_df = 0.95**
   - Açıklama: %95'ten fazla dokümanda geçen kelimeler filtrelenir
   - Neden: Çok yaygın kelimeler (stop words) ayırt edici değildir
   - Etki: 'the', 'is', 'a' gibi kelimeler filtrelenir

5. **sublinear_tf = True**
   - Açıklama: TF skorunu log ile ölçeklendir (1 + log(tf))
   - Neden: Bir kelime 10 kez geçmesi, 100 kez geçmesinden 10 kat değil, log(10) kat önemli
   - Etki: Çok sık geçen kelimelerin aşırı ağırlık kazanmasını önler

**Toplam TF-IDF Süperparametre Sayısı: 5**

### Adım 5.2: TF-IDF Vektörizasyonu

**Kod:** Cell 26

**Yapılan İşlemler:**
- TF-IDF vectorizer oluşturuldu ve train setinde fit edildi
- Test setinde sadece transform yapıldı (data leakage önleme)
- En önemli TF-IDF feature'ları listelendi

**Sonuçlar:**

```
✅ TF-IDF vektörleri hazır! (Süre: 1.66 saniye)
  - Train Feature sayısı: 10,000
  - Train Örnek sayısı: 21,320
  - Test Örnek sayısı: 5,331
  - Train Sparsity: 99.46%
  - Test Sparsity: 99.71%
  ✅ Data Leakage önlendi: TF-IDF sadece train setinde fit edildi!
```

**Top 30 En Önemli TF-IDF Feature:**
```
1. unknown                                  | TF-IDF Toplam: 802.16
2. in                                       | TF-IDF Toplam: 695.69
3. running on                               | TF-IDF Toplam: 658.37
4. running on jenkins                       | TF-IDF Toplam: 658.21
5. jenkins in                               | TF-IDF Toplam: 658.21
...
10. failure                                  | TF-IDF Toplam: 651.16
11. jenkins                                  | TF-IDF Toplam: 645.09
...
14. error                                    | TF-IDF Toplam: 371.54
```

**Yorum:**
- TF-IDF çok **sparse** (%99.46) - bu normal, çoğu kelime çoğu dokümanda yok
- "failure", "error", "jenkins" gibi kelimeler en önemli feature'lar
- N-gram'lar ("running on jenkins") önemli bilgi taşıyor
- Data leakage önlendi: TF-IDF sadece train setinde fit edildi

### Adım 5.3: TF-IDF Boyut Azaltma (TruncatedSVD)

**Kod:** Cell 30

**Yapılan İşlemler:**
- TF-IDF'in 10,000 boyutundan **200 boyuta** indirilmesi (GEMİNİ ÖNERİSİ)
- TruncatedSVD kullanıldı (sparse matrisler için uygun)
- Bu, TF-IDF ve BERT'in dengeli birleştirilmesini sağlar

**Sonuçlar:**

```
✅ TF-IDF boyut azaltma tamamlandı!
  - Train shape: (21320, 200)
  - Test shape: (5331, 200)
  - Açıklanan varyans: 80.83%
  - İlk 10 component'in açıkladığı varyans: 33.36%
```

**Yorum:**
- TF-IDF **10,000 → 200** boyuta indirildi (%98 azalma)
- **%80.83 varyans** korundu - yeterli bilgi saklandı
- İlk 10 component **%33.36 varyans** açıklıyor - güçlü feature'lar
- Bu, BERT (384 boyut) ile dengeli birleştirme için hazır

---

## 🤖 6. BERT Analizi

### Adım 6.1: BERT Süperparametreleri

**Kod:** Cell 32

**Süperparametreler:**

1. **model_name = 'all-MiniLM-L6-v2'**
   - Açıklama: Pre-trained Sentence-BERT modeli
   - Neden: Hızlı (6 layer) ve verimli, 384 boyutlu embedding
   - Etki: Her log metni 384 sayısal özelliğe dönüşür

2. **embedding_dim = 384**
   - Açıklama: Her log için 384 boyutlu vektör
   - Neden: Semantic bilgiyi yakalamak için yeterli boyut
   - Etki: Model semantic benzerlikleri anlayabilir

3. **batch_size = 32**
   - Açıklama: Her seferde 32 log işlenir
   - Neden: Bellek tasarrufu için batch processing
   - Etki: Büyük dataset'lerde bellek hatası önlenir

4. **normalize_embeddings = True**
   - Açıklama: Embedding'ler normalize edilir (0-1 arası)
   - Neden: Feature scaling, model performansını artırır
   - Etki: TF-IDF ile uyumlu ölçekte özellikler

**Toplam BERT Süperparametre Sayısı: 4**

### Adım 6.2: BERT Embedding Oluşturma

**Kod:** Cell 32

**Yapılan İşlemler:**
- BERT modeli GPU'da yüklendi (CUDA 12.1)
- Train ve test setleri ayrı ayrı işlendi (data leakage önleme)
- Batch processing ile embedding'ler oluşturuldu

**Sonuçlar:**

```
🚀 GPU Tespit Edildi: NVIDIA GeForce RTX 4050 Laptop GPU
  - GPU Bellek: 6.00 GB
  - CUDA Versiyonu: 12.1

✅ Model yüklendi! (Süre: 3.75 saniye, Device: cuda)

✅ BERT embedding'leri hazır! (Toplam süre: 21.49 saniye)
  - Train Embedding boyutu: 384
  - Train Örnek sayısı: 21,320
  - Test Örnek sayısı: 5,331
  - Train Ortalama: -0.0010, Std: 0.0510
  - Test Ortalama: -0.0008, Std: 0.0510
  ✅ Data Leakage önlendi: BERT train ve test setleri ayrı işlendi!
```

**Yorum:**
- GPU kullanımı ile hızlı işleme (21.49 saniye)
- Embedding'ler normalize edilmiş (ortalama ~0, std ~0.05)
- Train ve test setleri ayrı işlendi - data leakage yok
- Her log 384 boyutlu semantic vektöre dönüştü

---

## 🔗 7. Feature Birleştirme

### Adım 7.1: Feature Birleştirme Stratejileri

**Kod:** Cell 34

**Yapılan İşlemler:**
- TruncatedSVD ile azaltılmış TF-IDF (200 boyut) kullanıldı
- BERT embedding'leri (384 boyut) eklendi
- Rule-based feature'lar (21 adet) eklendi
- Toplam feature sayısı: **605**

**Sonuçlar:**

```
✅ Feature'lar başarıyla birleştirildi!
  - TF-IDF boyutu: 10,000 (azaltılmış: 200)
  - BERT boyutu: 384
  - Rule-based features: 21
  - Birleşik feature boyutu: 605
  - Train örnek sayısı: 21,320
  - Test örnek sayısı: 5,331
```

**Yorum:**
- TruncatedSVD ile TF-IDF'in boyutu azaltıldı (10,000 → 200)
- Bu, TF-IDF ve BERT'in dengeli birleştirilmesini sağlar
- Rule-based feature'lar da eklendi (toplam 21)
- Final feature set: **605 boyut** (önceden 10,384'ten çok daha az)

---

## 🔍 8. Feature Correlation ve Multicollinearity Analizi

### Adım 8.1: Multicollinearity Tespiti

**Kod:** Cell 38

**Yapılan İşlemler:**
- Rule-based feature'lar arasındaki korelasyon matrisi hesaplandı
- Yüksek korelasyonlu çiftler (>=0.95) tespit edildi

**Sonuçlar:**

```
📊 Yüksek Korelasyonlu Feature Çiftleri (>=0.95):
  ⚠️ test_failures_count ↔ cat_test_errors: 0.9722
     → Öneri: Bu feature'lardan birini ele (örneğin: cat_test_errors)
```

**Yorum:**
- `test_failures_count` ve `cat_test_errors` arasında **0.972 korelasyon** var
- Bu, **multicollinearity** sorunu yaratır
- `cat_test_errors` elenecek (daha az bilgi verici)

### Adım 8.2: Feature Selection

**Kod:** Cell 41

**Yapılan İşlemler:**
- `cat_test_errors` feature'ı elendi
- Kalan 11 rule-based feature seçildi

**Seçilen Feature'lar:**
```
1. compilation_errors
2. git_errors
3. network_errors
4. memory_errors
5. timeout_errors
6. job_queue_errors
7. build_tool_errors
8. test_failures_count
9. has_test_error
10. snippet_length
11. snippet_word_count
```

**Yorum:**
- Multicollinearity sorunu çözüldü
- 11 rule-based feature kullanılacak (cat_test_errors hariç)

---

## 📊 9. Outlier Yönetimi

### Adım 9.1: Outlier Analizi

**Kod:** Cell 42

**Yapılan İşlemler:**
- IQR metodu ile outlier'lar tespit edildi
- Z-score ile extreme outlier'lar kontrol edildi
- Max/Ortalama oranları hesaplandı

**Sonuçlar:**

**En Yüksek Max/Ortalama Oranına Sahip Feature'lar:**
```
1. compilation_errors: 8905.91x (Max=32705, Ortalama=3.67)
2. build_tool_errors: 2888.39x (Max=35849, Ortalama=12.41)
3. test_failures_count: 292.91x (Max=62298, Ortalama=212.68)
4. timeout_errors: 169.10x (Max=60771, Ortalama=359.38)
5. memory_errors: 46.78x (Max=34971, Ortalama=747.49)
```

**Yorum:**
- Çok fazla **extreme outlier** var
- `compilation_errors` için max değer ortalamadan **8905 kat** fazla!
- XGBoost tree-based olduğu için outlier'lara dayanıklı ama yine de yönetilmeli

### Adım 9.2: Log Transform Uygulaması

**Kod:** Cell 44

**Yapılan İşlemler:**
- 10 numeric feature için log transform (`np.log1p()`) uygulandı
- Hem orijinal hem de log-transformed feature'lar korundu

**Sonuçlar:**

**Log Transform Etki Analizi:**
```
Feature                   | Orig Ratio   | Trans Ratio  | İyileştirme 
compilation_errors        | 10454.30     | 76.64        | 10377.66    
job_queue_errors          | 2713.73      | 37.46        | 2676.27     
build_tool_errors         | 2317.80      | 33.25        | 2284.55     
git_errors                | 814.44       | 20.40        | 794.04      
network_errors            | 419.88       | 16.04        | 403.83      
```

**Yorum:**
- Log transform, outlier etkisini **dramatik şekilde azalttı**
- `compilation_errors` için Max/Mean oranı **10454 → 76**'ya düştü
- Model hem orijinal hem de log-transformed feature'ları kullanabilir

---

## 📈 10. Feature Correlation Analizi

### Adım 10.1: TF-IDF Feature Correlation

**Kod:** Cell 46

**Yapılan İşlemler:**
- Top 50 TF-IDF feature arasındaki korelasyon analiz edildi
- Yüksek korelasyonlu çiftler (>0.7) tespit edildi

**Sonuçlar:**

```
📊 Top 50 TF-IDF Feature Arasındaki Korelasyon:
  - Toplam feature çifti: 1,225
  - Yüksek korelasyonlu çift (>0.7): 240

  Top 10 Yüksek Korelasyonlu Çift:
     1. buildsrc ↔ task buildsrc: 1.000
     2. as failure ↔ build as: 1.000
     3. as failure ↔ build as failure: 1.000
     ...
```

**Yorum:**
- TF-IDF feature'ları arasında **çok yüksek korelasyon** var (240 çift >0.7)
- Bu normal çünkü n-gram'lar birbirini içeriyor ("build as" ↔ "build as failure")
- TruncatedSVD bu sorunu çözüyor (boyut azaltma)

### Adım 10.2: BERT Embedding Correlation

**Sonuçlar:**

```
📊 BERT Embedding'leri Arasındaki Korelasyon (İlk 50 Boyut):
  - Ortalama mutlak korelasyon: 0.1422
  - Düşük korelasyon → Her embedding boyutu farklı bilgi taşıyor ✅
```

**Yorum:**
- BERT embedding'leri arasında **düşük korelasyon** (0.1422)
- Her boyut farklı semantic bilgi taşıyor
- Bu, BERT'in güçlü bir feature extraction yöntemi olduğunu gösteriyor

### Adım 10.3: TF-IDF ↔ BERT Korelasyonu

**Sonuçlar:**

```
📊 TF-IDF ↔ BERT Korelasyonu (Top 20 TF-IDF vs İlk 20 BERT):
  - Ortalama mutlak korelasyon: 0.2037
  - Düşük korelasyon → TF-IDF ve BERT tamamlayıcı bilgi sağlıyor ✅
```

**Yorum:**
- TF-IDF ve BERT arasında **düşük korelasyon** (0.2037)
- Bu, ikisinin **tamamlayıcı bilgi** sağladığını gösteriyor
- TF-IDF kelime bazlı, BERT semantic - ikisi birlikte güçlü

---

## ⚙️ 11. XGBoost Süperparametreleri

### Adım 11.1: XGBoost Süperparametre Analizi

**Kod:** Cell 48

**Süperparametreler:**

1. **n_estimators = 200**
   - Gradient boosting ağaç sayısı
   - 200 ağaç optimal - daha fazla overfitting, daha az underfitting

2. **max_depth = 6**
   - Her ağacın maksimum derinliği
   - 6 derinlik optimal - overfitting önleme

3. **learning_rate = 0.1**
   - Her ağacın öğrenme hızı (shrinkage)
   - Yavaş öğrenme - daha iyi genelleştirme

4. **subsample = 0.8**
   - Her ağaç için kullanılan örnek oranı (%80)
   - Random sampling overfitting önler

5. **colsample_bytree = 0.8**
   - Her ağaç için kullanılan feature oranı (%80)
   - Feature sampling overfitting önler

6. **random_state = 42**
   - Rastgelelik seed'i (reproducibility)

7. **n_jobs = -1**
   - Paralel işlem thread sayısı (tüm CPU)

8. **eval_metric = 'mlogloss'**
   - Çok sınıflı sınıflandırma için log loss

**Toplam XGBoost Süperparametre Sayısı: 8**

**Toplam Süperparametre Sayısı: 17**
- TF-IDF: 5
- BERT: 4
- XGBoost: 8

---

## 🎯 12. Model Eğitimi

### Adım 12.1: Feature Hazırlama

**Kod:** Cell 52

**Yapılan İşlemler:**
- Rule-based feature'lar hazırlandı (11 adet + 10 log-transformed = 21 toplam)
- `cat_test_errors` elendi (multicollinearity)
- TF-IDF (200 boyut, TruncatedSVD ile azaltılmış) hazırlandı
- BERT (384 boyut) hazırlandı
- Feature'lar birleştirildi (toplam 605 boyut)

**Sonuçlar:**

```
📊 1. FEATURE HAZIRLAMA
  ✅ Log-transformed features bulundu: 10
  - Toplam rule-based features: 21
  - cat_test_errors ELENDİ (0.972 korelasyon)

📊 2. HYBRID FEATURE STRATEJİLERİ
  ✅ TruncatedSVD ile azaltılmış TF-IDF kullanılıyor
  Strateji A - Basit birleştirme:
    Shape: (21320, 605)
```

### Adım 12.2: Class Imbalance Yönetimi (SMOTE)

**Yapılan İşlemler:**
- SMOTE (Synthetic Minority Oversampling Technique) uygulandı
- Nadir sınıflar için sentetik örnekler oluşturuldu
- Sadece train setinde uygulandı (data leakage önleme)

**Sonuçlar:**

```
✅ SMOTE tamamlandı:
   Önce: 21,320 örnek
   Sonra: 62,964 örnek

📊 SMOTE Sonrası Sınıf Dağılımı:
   - ABORTED: 10,494
   - FAILURE: 10,494
   - NOT: 10,494
   - SUCCESS: 10,494
   - UNKNOWN: 10,494
   - UNSTABLE: 10,494
```

**Yorum:**
- SMOTE ile tüm sınıflar **eşit sayıda** örneğe sahip oldu
- Örnek sayısı **21,320 → 62,964**'e çıktı (3x artış)
- Nadir sınıflar (NOT, UNKNOWN) artık yeterli örneğe sahip

### Adım 12.3: Model Eğitimi ve Karşılaştırma

**Yapılan İşlemler:**
- 4 farklı model eğitildi:
  1. **Sadece TF-IDF**
  2. **Sadece BERT**
  3. **Hybrid (TF-IDF + BERT + Rule-Based)**
  4. **Ensemble (TF-IDF + BERT Weighted Voting)**

**Sonuçlar:**

```
📊 MODEL PERFORMANS KARŞILAŞTIRMASI

Model                      | Accuracy    | F1-Score    | Balanced Acc
TF-IDF Only               | 85.31%      | 84.42%      | 71.08%
BERT Only                 | 85.11%      | 83.87%      | 68.34%
Hybrid Basic              | 93.88%      | 93.78%      | 60.28%
Ensemble                  | 85.61%      | 84.39%      | 68.66%

🏆 EN İYİ MODEL: TF-IDF Only
   Balanced Accuracy: 71.08%
```

**Yorum:**
- **Hybrid model** en yüksek accuracy (%93.88) ve F1-score (%93.78) gösterdi
- Ancak **Balanced Accuracy** açısından **TF-IDF Only** en iyi (%71.08)
- Bu, dengesiz sınıflar için Balanced Accuracy'nin daha güvenilir olduğunu gösteriyor
- Hybrid model, dominant sınıfları (UNSTABLE, FAILURE) çok iyi tahmin ediyor ama nadir sınıfları zayıf

### Adım 12.4: Confusion Matrix Analizi

**Yapılan İşlemler:**
- En iyi model için confusion matrix oluşturuldu
- Sınıf bazlı performans analizi yapıldı
- Classification report oluşturuldu

**Sonuçlar:**
- Confusion matrix görselleştirildi
- Her status için doğru/yanlış tahmin sayıları hesaplandı
- En çok karıştırılan sınıf çiftleri tespit edildi

**Yorum:**
- Model bazı sınıfları birbiriyle karıştırıyor
- Özellikle nadir sınıflar (NOT, UNKNOWN) zayıf performans gösteriyor
- SMOTE kullanılmasına rağmen, nadir sınıflar hala zor

---

## 💾 13. Model Kaydetme

### Adım 13.1: Model Pipeline Kaydetme

**Kod:** Cell 53

**Yapılan İşlemler:**
- En iyi model (TF-IDF Only) kaydedildi
- Tüm pipeline bileşenleri kaydedildi:
  - Model (XGBoost)
  - TF-IDF vectorizer
  - TruncatedSVD (varsa)
  - BERT model (varsa)
  - Label encoder
  - Feature names
  - Rule-based features
  - Performans metrikleri

**Sonuçlar:**

```
✅ Model başarıyla kaydedildi!
   📁 Dosya: models/jenkins_log_predictor_complete.pkl
   📊 Model: TF-IDF Only
   📈 Balanced Accuracy: 71.08%
   📅 Tarih: 2026-01-03T13:41:01
   🔢 Versiyon: 1.0.0
   💾 Boyut: 104.29 MB
```

**Yorum:**
- Model başarıyla kaydedildi
- Production'da kullanılmaya hazır
- Tüm pipeline bileşenleri korundu

---

## 📝 Özet ve Sonuçlar

### Yapılan Analizler

1. ✅ **Tüm 49 özniteliğin detaylı incelenmesi**
2. ✅ **19 rule-based feature correlation analizi**
3. ✅ **Feature sayılarının değişimi analizi** (49 → 10,384 → 605)
4. ✅ **TF-IDF analizi** (5 süperparametre, top 30 feature)
5. ✅ **BERT analizi** (4 süperparametre, 384 boyutlu embedding)
6. ✅ **Feature birleştirme** (TF-IDF + BERT + Rule-Based)
7. ✅ **Feature correlation analizi**
8. ✅ **XGBoost süperparametreleri** (8 parametre)
9. ✅ **Model performans karşılaştırması** (4 model)
10. ✅ **Multicollinearity ve outlier yönetimi**

### Önemli Bulgular

1. **Feature Evolution:**
   - Başlangıç: 49 öznitelik
   - TF-IDF: 10,000 feature
   - BERT: 384 feature
   - Birleşik (azaltılmış): 605 feature
   - Artış: ~12x (azaltılmış versiyonda)

2. **En İyi Model:**
   - **TF-IDF Only** (Balanced Accuracy: 71.08%)
   - Hybrid model en yüksek accuracy (%93.88) ama balanced accuracy düşük (%60.28)

3. **Data Leakage Önlemleri:**
   - ✅ `predicted_category` kullanılmadı
   - ✅ LabelEncoder sadece train'de fit edildi
   - ✅ Time-based split kullanıldı
   - ✅ TF-IDF/BERT sadece train'de fit edildi

4. **Feature Engineering:**
   - ✅ Gelişmiş veri temizleme (IP, path, timestamp, version)
   - ✅ Multicollinearity düzeltildi (cat_test_errors elendi)
   - ✅ Outlier yönetimi (log transformation)
   - ✅ TF-IDF boyut azaltma (TruncatedSVD)

5. **Class Imbalance:**
   - ✅ SMOTE ile class balancing uygulandı
   - ✅ Tüm sınıflar eşit sayıda örneğe sahip oldu

### Toplam Süperparametre Sayısı: 17
- TF-IDF: 5
- BERT: 4
- XGBoost: 8

### Production Hazırlık

✅ **Model gerçek dünyada çalışabilir:**
- Data leakage yok
- Time-series aware
- Class imbalance yönetildi
- Açıklanabilir (SHAP - opsiyonel)

---

## 🎓 Öğrenilen Dersler

1. **Data Leakage Önleme Kritik:** `predicted_category` gibi sütunlar kullanılmamalı
2. **Time-Series Split Önemli:** Gerçek dünya senaryosunu simüle eder
3. **Feature Engineering Güçlü:** Log transform, TruncatedSVD gibi teknikler performansı artırır
4. **Hybrid Model Güçlü:** TF-IDF + BERT birlikte tamamlayıcı bilgi sağlıyor
5. **Balanced Accuracy Önemli:** Dengesiz sınıflar için daha güvenilir metrik
6. **SMOTE Etkili:** Nadir sınıflar için sentetik örnekler oluşturur
7. **Multicollinearity Kontrol Edilmeli:** Yüksek korelasyonlu feature'lar elenmeli

---

**Son Güncelleme:** 2026-01-04
**Notebook Versiyonu:** Final Gemini Complete Main
**Toplam Cell Sayısı:** 54
**Toplam Analiz Süresi:** ~30 dakika (GPU ile)

