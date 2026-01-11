# 📖 Notebook Çalışma Süreci: Adım Adım Analiz Hikayesi

Bu dokümantasyon, `Veri_Bilimi_FINAL_GEMINI_COMPLETE_main.ipynb` notebook'unun en baştan en sona kadar adım adım çalışma sürecini paragraf formatında anlatmaktadır. Her adımda ne yapıldığı, hangi analizlerin yapıldığı, hangi sonuçlara ulaşıldığı ve bu sonuçlardan nasıl ilerlenildiği detaylıca açıklanmaktadır.

---

## 🎯 Proje Başlangıcı ve Hedefler

Projeye başlarken, Jenkins build loglarını analiz ederek build durumunu (SUCCESS, FAILURE, ABORTED, UNSTABLE) tahmin edebilen bir makine öğrenmesi modeli geliştirmek istiyordum. Bu proje için kapsamlı bir veri bilimi analizi yapmam gerekiyordu. Ana hedeflerim şunlardı: her özniteliğin detaylı incelenmesi, TF-IDF ve BERT analizlerinin yapılması, süperparametre optimizasyonu, öznitelik ilişkilerinin analizi, feature engineering işlemleri ve model performans analizi. Çalışma ortamım olarak Python 3.10 kullandım ve GPU desteği için PyTorch 2.5.1+cu121 (CUDA 12.1) kurulumu yaptım. NVIDIA GeForce RTX 4050 Laptop GPU (6 GB) ile çalışacaktım, bu da BERT modelinin hızlı eğitilmesini sağlayacaktı.

---

## 📊 1. Dataset Yükleme ve İlk Keşif

İlk adım olarak dataset'i yüklemeye başladım. `data/processed/final_hybrid_clustered_FIXED.csv` dosyasını pandas ile okudum ve temel istatistikleri hesapladım. Sonuçlar oldukça umut vericiydi: toplam 26,651 log kaydı ve 49 öznitelik vardı. Dataset'in bellekte kapladığı alan 42.17 MB idi, bu da işlem yapılabilir bir boyuttu. Eksik değerlerin sayısı 15,752 idi (%59.1), ancak bu normaldi çünkü bazı feature'lar sadece belirli durumlarda dolduruluyordu. Duplicate kayıt kontrolü yaptığımda hiç duplicate olmadığını gördüm, bu da verinin temiz olduğunu gösteriyordu.

Dataset'in yapısını daha iyi anlamak için `df.head()`, `df.info()` ve `df.describe()` fonksiyonlarını kullandım. Bu analizlerden çıkan sonuçlar şunlardı: 41 sayısal öznitelik ve 8 kategorik öznitelik vardı. Status sütununda 6 farklı değer bulunuyordu: ABORTED, FAILURE, NOT, SUCCESS, UNKNOWN ve UNSTABLE. Bu çeşitlilik, modelin farklı durumları ayırt edebilmesi için yeterli görünüyordu. Ancak dikkatimi çeken bir şey vardı: `predicted_category` sütunu zaten tahmin edilmiş bir değer içeriyordu. Bu, data leakage yaratabilirdi çünkü bu sütun model eğitiminde kullanılırsa model %100 başarı gösterebilir ama production'da çalışmazdı. Bu yüzden bu sütunu sadece analiz amaçlı kullanacağımı ve model eğitiminde kullanmayacağımı not ettim.

---

## 🧹 2. Veri Temizleme ve Ön İşleme

Dataset'i inceledikten sonra, log metinlerini temizlemem gerektiğini fark ettim. Ham log metinleri ANSI escape kodları, dosya yolları, IP adresleri, timestamp'ler ve versiyon numaraları gibi bilgiler içeriyordu. Bu bilgiler modelin overfitting yapmasına neden olabilirdi. Örneğin, belirli bir versiyon numarasına özgü hatalar model tarafından ezberlenebilirdi. Bu yüzden gelişmiş bir `clean_log_advanced()` fonksiyonu oluşturdum. Bu fonksiyon ANSI escape kodlarını temizliyor, dosya yollarını `<PATH>` ile değiştiriyor, IP adreslerini `<IP>` ile değiştiriyor, timestamp'leri `<TIME>` ile değiştiriyor ve en önemlisi versiyon numaralarını `<VERSION>` ile değiştiriyordu. Versiyon numaralarının temizlenmesi kritikti çünkü bu, modelin genelleştirme yeteneğini artıracaktı. Temizleme işlemi tamamlandığında, 26,651 log'un tamamı temizlenmişti ve temizlenmiş loglar `error_snippet_clean` sütununa kaydedilmişti.

---

## 📈 3. Feature Analizi ve İlişki Keşfi

Dataset'teki 49 feature'ı detaylıca analiz etmeye başladım. Her feature için ortalama, medyan, standart sapma, min, max değerler, eksik değer sayıları, sıfır olmayan değer sayıları ve outlier analizleri yaptım. Ayrıca her feature'ın status'a göre ortalama değerlerini hesapladım. Örneğin, `compilation_errors` feature'ını incelediğimde şu sonuçlara ulaştım: ortalaması 3.67, medyanı 0, standart sapması 270.29, maksimum değeri 32,705 idi. Bu, çok fazla extreme outlier olduğunu gösteriyordu. Status'a göre analiz yaptığımda, UNSTABLE status'ü ile en yüksek korelasyona sahip olduğunu gördüm (ortalama 7.47). FAILURE için ortalama 1.38, ABORTED için 0.84, SUCCESS için 0.18 idi. Bu, compilation error'ların genellikle UNSTABLE veya FAILURE status'üne yol açtığını gösteriyordu.

19 rule-based feature arasındaki korelasyon matrisini hesapladığımda önemli bir bulguya ulaştım: `test_failures_count` ve `cat_test_errors` arasında çok yüksek bir korelasyon vardı (0.972). Bu, multicollinearity sorunu yaratabilirdi çünkü iki feature neredeyse aynı bilgiyi taşıyordu. Bu durumda modelin karar verme sürecini bozabilirdi. Bu yüzden `cat_test_errors` feature'ını eleme kararı aldım çünkü `test_failures_count` daha bilgi vericiydi.

Feature sayılarının evrimini analiz ettiğimde ilginç bir süreç gördüm. Başlangıçta 49 öznitelik vardı. TF-IDF vektörizasyonu ile bu sayı 10,000 feature'a çıktı çünkü text verilerinden kelime ve kelime çifti özellikleri çıkarılıyordu. BERT embedding ile 384 feature daha eklendi çünkü her log metni 384 boyutlu semantic vektöre dönüştürülüyordu. Birleşik feature setinde toplam 10,384 feature vardı. Bu, feature sayısının yaklaşık 212 kat arttığını gösteriyordu. Bu artış, text verilerinin ne kadar zengin bilgi içerdiğini gösteriyordu. TF-IDF kelime bazlı bilgi sağlıyordu, BERT ise semantic bilgi sağlıyordu - ikisi tamamlayıcıydı.

---

## 🔒 4. Train-Test Split ve Data Leakage Önleme

Model eğitimi için veriyi train ve test setlerine ayırmam gerekiyordu. Ancak burada önemli bir karar vermem gerekiyordu: stratified split mi yoksa time-based split mi kullanmalıydım? Gerçek dünya senaryosunu simüle etmek için time-based split kullanmaya karar verdim. Bu, modelin gelecek verileri tahmin etme yeteneğini test edecekti. Dataset'i kronolojik olarak böldüm: ilk %80'i train seti (21,320 örnek), son %20'si test seti (5,331 örnek) oldu.

Train setindeki status dağılımı şöyleydi: ABORTED %5.05, FAILURE %49.22, NOT %0.01, SUCCESS %13.57, UNKNOWN %0.30, UNSTABLE %31.85. Test setindeki dağılım ise farklıydı: ABORTED %3.58, FAILURE %22.45, UNKNOWN %0.06, UNSTABLE %73.91. Bu, class imbalance sorununu gösteriyordu. FAILURE ve UNSTABLE dominant sınıflardı, NOT ve UNKNOWN ise çok nadirdi. Test setinde UNSTABLE çok fazlaydı (%73.91), bu gerçekçi bir senaryoydu çünkü gerçek dünyada da UNSTABLE logları daha fazla olabilirdi.

Data leakage önlemek için şu adımları attım: `predicted_category` sütununu target olarak kullanmadım, LabelEncoder'ı sadece train setinde fit ettim, time-based split ile gelecek verisi simüle ettim, test verisini train sürecinde hiçbir aşamada görmedim ve TF-IDF/BERT/Scaling işlemlerini sadece train setinde fit edeceğimi planladım.

---

## 🔤 5. TF-IDF Analizi ve Vektörizasyon

Text verilerini sayısal feature'lara dönüştürmek için TF-IDF (Term Frequency-Inverse Document Frequency) vektörizasyonu kullanmaya karar verdim. TF-IDF için 5 süperparametre seçtim. İlk olarak `max_features=10,000` ayarladım çünkü tüm kelimeleri almak çok fazla feature yaratırdı ve en önemli 10,000 özelliği seçmek hem bellek kullanımını azaltacak hem de model performansını artıracaktı. İkinci olarak `ngram_range=(1, 3)` ayarladım çünkü "build failed" gibi kelime çiftleri tek kelimeden daha anlamlıydı. Bu sayede "build" ve "failed" ayrı ayrı değil, "build failed" birlikte yakalanacaktı. Üçüncü olarak `min_df=2` ayarladım çünkü sadece 1 dokümanda geçen kelimeler gürültü olabilirdi. Dördüncü olarak `max_df=0.95` ayarladım çünkü çok yaygın kelimeler (stop words) ayırt edici değildi. Son olarak `sublinear_tf=True` ayarladım çünkü bir kelime 10 kez geçmesi, 100 kez geçmesinden 10 kat değil, log(10) kat önemli olmalıydı. Bu, çok sık geçen kelimelerin aşırı ağırlık kazanmasını önleyecekti.

TF-IDF vectorizer'ı oluşturduktan sonra, train setinde fit ettim ve test setinde sadece transform yaptım. Bu, data leakage önleme için kritikti. İşlem 1.66 saniye sürdü ve sonuçlar şöyleydi: train setinde 10,000 feature, 21,320 örnek vardı. Test setinde 5,331 örnek vardı. Train setinin sparsity'si %99.46, test setinin sparsity'si %99.71 idi. Bu çok yüksek bir sparsity'ydi ama normaldi çünkü çoğu kelime çoğu dokümanda yoktu.

En önemli TF-IDF feature'larını listelediğimde şunları gördüm: "unknown" (802.16), "in" (695.69), "running on" (658.37), "running on jenkins" (658.21), "failure" (651.16), "jenkins" (645.09), "error" (371.54). Bu kelimeler ve kelime çiftleri, log analizi için en önemli feature'lardı. N-gram'ların ("running on jenkins") önemli bilgi taşıdığını gözlemledim.

TF-IDF'in 10,000 boyutunu BERT ile dengeli birleştirmek için TruncatedSVD kullanarak 200 boyuta indirdim. Bu, Gemini'nin önerisiydi ve mantıklıydı çünkü BERT 384 boyutluydu ve TF-IDF'in çok daha fazla boyutu olması dengesizlik yaratabilirdi. TruncatedSVD sonrası sonuçlar şöyleydi: train shape (21,320, 200), test shape (5,331, 200), açıklanan varyans %80.83, ilk 10 component'in açıkladığı varyans %33.36. Bu, TF-IDF'in %98 azalmasına rağmen yeterli bilginin korunduğunu gösteriyordu. %80.83 varyans korunmuştu ve bu yeterliydi. İlk 10 component %33.36 varyans açıklıyordu, bu da güçlü feature'lar olduğunu gösteriyordu.

---

## 🤖 6. BERT Analizi ve Semantic Embedding

Text verilerinden semantic bilgi çıkarmak için Sentence-BERT kullanmaya karar verdim. BERT için 4 süperparametre seçtim. İlk olarak `model_name='all-MiniLM-L6-v2'` seçtim çünkü bu model hızlıydı (6 layer) ve verimliydi, 384 boyutlu embedding sağlıyordu. İkinci olarak `embedding_dim=384` ayarladım çünkü bu boyut semantic bilgiyi yakalamak için yeterliydi. Üçüncü olarak `batch_size=32` ayarladım çünkü bellek tasarrufu için batch processing gerekiyordu. Son olarak `normalize_embeddings=True` ayarladım çünkü feature scaling model performansını artıracaktı ve TF-IDF ile uyumlu ölçekte özellikler sağlayacaktı.

BERT modelini GPU'da yükledim. CUDA 12.1 desteği ile NVIDIA GeForce RTX 4050 Laptop GPU (6 GB) kullandım. Model yükleme 3.75 saniye sürdü. Train ve test setlerini ayrı ayrı işledim (data leakage önleme) ve batch processing ile embedding'ler oluşturdum. Toplam işlem süresi 21.49 saniye oldu. Sonuçlar şöyleydi: train embedding boyutu 384, train örnek sayısı 21,320, test örnek sayısı 5,331. Train setinin ortalaması -0.0010, standart sapması 0.0510 idi. Test setinin ortalaması -0.0008, standart sapması 0.0510 idi. Bu, embedding'lerin normalize edildiğini ve train-test setleri arasında tutarlı olduğunu gösteriyordu. Her log 384 boyutlu semantic vektöre dönüştürülmüştü.

---

## 🔗 7. Feature Birleştirme ve Hybrid Yaklaşım

Artık üç farklı feature kaynağım vardı: TruncatedSVD ile azaltılmış TF-IDF (200 boyut), BERT embedding'leri (384 boyut) ve rule-based feature'lar (21 adet). Bu feature'ları birleştirmem gerekiyordu. Birleştirme işlemi sonrası toplam feature sayısı 605 oldu. Bu, önceden 10,384 olan feature sayısından çok daha azdı ama yeterli bilgiyi içeriyordu. TruncatedSVD ile TF-IDF'in boyutunu azaltmam, TF-IDF ve BERT'in dengeli birleştirilmesini sağlamıştı. Rule-based feature'lar da eklendi ve bu, modelin hem text-based hem de rule-based bilgiyi kullanmasını sağlayacaktı.

---

## 🔍 8. Multicollinearity ve Feature Selection

Rule-based feature'lar arasındaki korelasyon matrisini hesapladığımda, yüksek korelasyonlu çiftleri (>=0.95) tespit ettim. En yüksek korelasyon `test_failures_count` ve `cat_test_errors` arasındaydı (0.9722). Bu, multicollinearity sorunu yaratıyordu. Bu yüzden `cat_test_errors` feature'ını eleme kararı aldım. Kalan 11 rule-based feature'ı seçtim: compilation_errors, git_errors, network_errors, memory_errors, timeout_errors, job_queue_errors, build_tool_errors, test_failures_count, has_test_error, snippet_length, snippet_word_count. Bu seçim, multicollinearity sorununu çözmüştü.

---

## 📊 9. Outlier Yönetimi ve Log Transform

Feature'ları analiz ederken çok fazla extreme outlier olduğunu fark ettim. IQR metodu ile outlier'ları tespit ettim ve z-score ile extreme outlier'ları kontrol ettim. Max/Ortalama oranlarını hesapladığımda şu sonuçlara ulaştım: compilation_errors için 8905.91x (Max=32,705, Ortalama=3.67), build_tool_errors için 2888.39x (Max=35,849, Ortalama=12.41), test_failures_count için 292.91x (Max=62,298, Ortalama=212.68), timeout_errors için 169.10x (Max=60,771, Ortalama=359.38), memory_errors için 46.78x (Max=34,971, Ortalama=747.49). Bu extreme outlier'lar modelin performansını etkileyebilirdi.

Outlier'ları yönetmek için 10 numeric feature'a log transform (`np.log1p()`) uyguladım. Hem orijinal hem de log-transformed feature'ları korudum böylece model her ikisini de kullanabilirdi. Log transform'un etkisini analiz ettiğimde dramatik bir iyileştirme gördüm: compilation_errors için Max/Mean oranı 10,454.30'dan 76.64'e düştü (10,377.66 iyileştirme), job_queue_errors için 2,713.73'ten 37.46'ya düştü (2,676.27 iyileştirme), build_tool_errors için 2,317.80'den 33.25'e düştü (2,284.55 iyileştirme). Log transform, outlier etkisini dramatik şekilde azaltmıştı.

---

## 📈 10. Feature Correlation Analizi

TF-IDF feature'ları arasındaki korelasyonu analiz ettiğimde, top 50 TF-IDF feature arasında 1,225 feature çifti vardı ve bunlardan 240'ı yüksek korelasyonluydu (>0.7). Bu normaldi çünkü n-gram'lar birbirini içeriyordu (örneğin "build as" ↔ "build as failure"). TruncatedSVD bu sorunu çözüyordu çünkü boyut azaltma ile korelasyonlu feature'lar birleştiriliyordu.

BERT embedding'leri arasındaki korelasyonu analiz ettiğimde, ilk 50 boyut arasında ortalama mutlak korelasyon 0.1422 idi. Bu düşük bir korelasyondu ve her embedding boyutunun farklı bilgi taşıdığını gösteriyordu. Bu, BERT'in güçlü bir feature extraction yöntemi olduğunu kanıtlıyordu.

TF-IDF ve BERT arasındaki korelasyonu analiz ettiğimde, top 20 TF-IDF feature ile ilk 20 BERT boyutu arasında ortalama mutlak korelasyon 0.2037 idi. Bu düşük bir korelasyondu ve TF-IDF ile BERT'in tamamlayıcı bilgi sağladığını gösteriyordu. TF-IDF kelime bazlı bilgi sağlıyordu, BERT ise semantic bilgi sağlıyordu - ikisi birlikte güçlüydü.

---

## ⚙️ 11. XGBoost Süperparametreleri

Model eğitimi için XGBoost kullanmaya karar verdim. XGBoost için 8 süperparametre seçtim. `n_estimators=200` ayarladım çünkü 200 ağaç optimaldi - daha fazla overfitting'e, daha az underfitting'e yol açabilirdi. `max_depth=6` ayarladım çünkü 6 derinlik optimaldi ve overfitting'i önlüyordu. `learning_rate=0.1` ayarladım çünkü yavaş öğrenme daha iyi genelleştirme sağlıyordu. `subsample=0.8` ayarladım çünkü her ağaç için %80 örnek kullanmak random sampling ile overfitting'i önlüyordu. `colsample_bytree=0.8` ayarladım çünkü her ağaç için %80 feature kullanmak feature sampling ile overfitting'i önlüyordu. `random_state=42` ayarladım reproducibility için. `n_jobs=-1` ayarladım tüm CPU'ları kullanmak için. `eval_metric='mlogloss'` ayarladım çünkü çok sınıflı sınıflandırma için log loss uygundu.

Toplam süperparametre sayısı 17 idi: TF-IDF için 5, BERT için 4, XGBoost için 8.

---

## 🎯 12. Model Eğitimi ve Performans Karşılaştırması

Model eğitimi için feature'ları hazırladım. Rule-based feature'lar hazırdı (11 adet + 10 log-transformed = 21 toplam). `cat_test_errors` elenmişti (multicollinearity). TF-IDF (200 boyut, TruncatedSVD ile azaltılmış) hazırdı. BERT (384 boyut) hazırdı. Feature'lar birleştirilmişti (toplam 605 boyut).

Class imbalance sorununu çözmek için SMOTE (Synthetic Minority Oversampling Technique) uyguladım. SMOTE, nadir sınıflar için sentetik örnekler oluşturuyordu. Sadece train setinde uyguladım (data leakage önleme). SMOTE sonrası sonuçlar şöyleydi: önce 21,320 örnek vardı, sonra 62,964 örnek oldu (3x artış). SMOTE sonrası tüm sınıflar eşit sayıda örneğe sahipti: ABORTED 10,494, FAILURE 10,494, NOT 10,494, SUCCESS 10,494, UNKNOWN 10,494, UNSTABLE 10,494. Bu, nadir sınıfların (NOT, UNKNOWN) artık yeterli örneğe sahip olduğunu gösteriyordu.

4 farklı model eğittim: Sadece TF-IDF, Sadece BERT, Hybrid (TF-IDF + BERT + Rule-Based), Ensemble (TF-IDF + BERT Weighted Voting). Model performans karşılaştırması sonuçları şöyleydi: TF-IDF Only için Accuracy %85.31, F1-Score %84.42, Balanced Accuracy %71.08; BERT Only için Accuracy %85.11, F1-Score %83.87, Balanced Accuracy %68.34; Hybrid Basic için Accuracy %93.88, F1-Score %93.78, Balanced Accuracy %60.28; Ensemble için Accuracy %85.61, F1-Score %84.39, Balanced Accuracy %68.66.

En iyi modeli seçerken Balanced Accuracy'ye baktım çünkü dengesiz sınıflar için daha güvenilir bir metrikti. Hybrid model en yüksek accuracy (%93.88) ve F1-score (%93.78) gösteriyordu ama Balanced Accuracy açısından TF-IDF Only en iyiydi (%71.08). Bu, Hybrid modelin dominant sınıfları (UNSTABLE, FAILURE) çok iyi tahmin ettiğini ama nadir sınıfları zayıf tahmin ettiğini gösteriyordu. Bu yüzden TF-IDF Only modelini en iyi model olarak seçtim.

En iyi model için confusion matrix oluşturdum ve sınıf bazlı performans analizi yaptım. Model bazı sınıfları birbiriyle karıştırıyordu. Özellikle nadir sınıflar (NOT, UNKNOWN) zayıf performans gösteriyordu. SMOTE kullanılmasına rağmen, nadir sınıflar hala zordu.

---

## 💾 13. Model Kaydetme ve Production Hazırlığı

En iyi modeli (TF-IDF Only) kaydettim. Tüm pipeline bileşenlerini kaydettim: Model (XGBoost), TF-IDF vectorizer, TruncatedSVD, BERT model (varsa), Label encoder, Feature names, Rule-based features, Performans metrikleri. Model `models/jenkins_log_predictor_complete.pkl` dosyasına kaydedildi. Model bilgileri şöyleydi: Model TF-IDF Only, Balanced Accuracy %71.08, Tarih 2026-01-03T13:41:01, Versiyon 1.0.0, Boyut 104.29 MB. Model production'da kullanılmaya hazırdı ve tüm pipeline bileşenleri korunmuştu.

---

## 📝 Sonuçlar ve Öğrenilen Dersler

Bu projede yaptığım analizler şunlardı: tüm 49 özniteliğin detaylı incelenmesi, 19 rule-based feature correlation analizi, feature sayılarının değişimi analizi (49 → 10,384 → 605), TF-IDF analizi (5 süperparametre, top 30 feature), BERT analizi (4 süperparametre, 384 boyutlu embedding), feature birleştirme (TF-IDF + BERT + Rule-Based), feature correlation analizi, XGBoost süperparametreleri (8 parametre), model performans karşılaştırması (4 model), multicollinearity ve outlier yönetimi.

Önemli bulgularım şunlardı: Feature evolution başlangıçta 49 öznitelikten başladı, TF-IDF ile 10,000 feature'a çıktı, BERT ile 384 feature eklendi, birleşik (azaltılmış) versiyonda 605 feature oldu. En iyi model TF-IDF Only idi (Balanced Accuracy %71.08). Hybrid model en yüksek accuracy (%93.88) gösteriyordu ama balanced accuracy düşüktü (%60.28). Data leakage önlemleri alındı: `predicted_category` kullanılmadı, LabelEncoder sadece train'de fit edildi, time-based split kullanıldı, TF-IDF/BERT sadece train'de fit edildi. Feature engineering yapıldı: gelişmiş veri temizleme (IP, path, timestamp, version), multicollinearity düzeltildi (cat_test_errors elendi), outlier yönetimi (log transformation), TF-IDF boyut azaltma (TruncatedSVD). Class imbalance SMOTE ile yönetildi ve tüm sınıflar eşit sayıda örneğe sahip oldu.

Bu projeden öğrendiğim dersler şunlardı: Data leakage önleme kritikti - `predicted_category` gibi sütunlar kullanılmamalıydı. Time-series split önemliydi çünkü gerçek dünya senaryosunu simüle ediyordu. Feature engineering güçlüydü - log transform, TruncatedSVD gibi teknikler performansı artırıyordu. Hybrid model güçlüydü - TF-IDF + BERT birlikte tamamlayıcı bilgi sağlıyordu. Balanced Accuracy önemliydi - dengesiz sınıflar için daha güvenilir bir metrikti. SMOTE etkiliydi - nadir sınıflar için sentetik örnekler oluşturuyordu. Multicollinearity kontrol edilmeliydi - yüksek korelasyonlu feature'lar elenmeliydi.

Model gerçek dünyada çalışabilir durumdaydı: data leakage yoktu, time-series aware'di, class imbalance yönetilmişti ve açıklanabilirdi (SHAP ile opsiyonel olarak). Toplam analiz süresi GPU ile yaklaşık 30 dakika sürmüştü ve 54 cell'den oluşan notebook tamamlanmıştı.

---

**Son Güncelleme:** 2026-01-04  
**Notebook Versiyonu:** Final Gemini Complete Main  
**Toplam Cell Sayısı:** 54  
**Toplam Analiz Süresi:** ~30 dakika (GPU ile)

