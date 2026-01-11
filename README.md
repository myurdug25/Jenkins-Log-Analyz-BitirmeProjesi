# 🤖 Jenkins Log Analyzer AI

<div align="center">

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Flask](https://img.shields.io/badge/Flask-2.3+-green.svg)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)
![Status](https://img.shields.io/badge/Status-Production-brightgreen.svg)

**Makine Öğrenmesi Destekli Jenkins Log Analiz ve Hata Tespit Sistemi**

[Özellikler](#-özellikler) • [Kurulum](#-kurulum) • [Kullanım](#-kullanım) • [Dokümantasyon](#-dokümantasyon) • [Katkıda Bulunma](#-katkıda-bulunma)

</div>

---

## 📋 İçindekiler

- [Proje Hakkında](#-proje-hakkında)
- [Özellikler](#-özellikler)
- [Teknolojiler](#-teknolojiler)
- [Kurulum](#-kurulum)
- [Kullanım](#-kullanım)
- [Model Performansı](#-model-performansı)
- [Proje Yapısı](#-proje-yapısı)
- [Dokümantasyon](#-dokümantasyon)
- [Docker & Kubernetes](#-docker--kubernetes)
- [API Dokümantasyonu](#-api-dokümantasyonu)
- [Katkıda Bulunma](#-katkıda-bulunma)
- [Lisans](#-lisans)

---

## 🎯 Proje Hakkında

**Jenkins Log Analyzer AI**, Jenkins build loglarını otomatik olarak analiz eden, build durumunu tahmin eden, hata kategorisini belirleyen ve kullanıcıya çözüm önerileri sunan yapay zeka destekli bir web uygulamasıdır.

### Problem Tanımı

Jenkins build loglarının manuel analizi:
- ⏱️ **Zaman alıcı**: Büyük log dosyalarının analizi saatler sürebilir
- ⚠️ **Hata riski**: Kritik hatalar gözden kaçabilir
- 👨‍💻 **Deneyim gereksinimi**: Uzman bilgisi gerektirir
- 📈 **Ölçeklenebilirlik**: Çok sayıda build'in paralel analizi zordur

### Çözüm

Bu proje, **kural tabanlı (rule-based) analiz** ile **makine öğrenmesi modellerini** birleştirerek:
- ✅ Otomatik ve hızlı log analizi
- ✅ %89+ doğrulukla build durumu tahmini
- ✅ 19 farklı hata kategorisi sınıflandırması
- ✅ Gerçek zamanlı Jenkins API entegrasyonu
- ✅ Toplu analiz (batch processing) desteği

---

## ✨ Özellikler

### 🔍 Analiz Özellikleri
- **Build Durumu Tahmini**: SUCCESS, FAILURE, ABORTED, UNSTABLE
- **Hata Kategorilendirme**: 19 farklı kategori (Compilation, Git/SCM, Network, Memory, Timeout, Test, vb.)
- **Root Cause Analizi**: Hata sebeplerini otomatik tespit
- **Çözüm Önerileri**: Tespit edilen hatalar için öneriler
- **Toplu Analiz**: Birden fazla build'in paralel analizi

### 🌐 Web Arayüzü
- Modern, responsive tasarım
- Drag-and-drop dosya yükleme
- Gerçek zamanlı analiz sonuçları
- İnteraktif grafikler ve görselleştirmeler
- Analiz geçmişi yönetimi
- Dashboard ve trend analizi

### 🔌 Entegrasyonlar
- **Jenkins API**: Gerçek zamanlı build log çekme
- **RESTful API**: Programatik erişim
- **Docker & Kubernetes**: Container desteği
- **Prometheus & Grafana**: Monitoring ve metrikler

---

## 🛠️ Teknolojiler

### Backend
- **Python 3.10+**
- **Flask 2.3+**: Web framework
- **Gunicorn**: Production WSGI server
- **scikit-learn**: ML modelleri ve preprocessing
- **XGBoost**: Gradient boosting sınıflandırma
- **sentence-transformers**: BERT embeddings
- **pandas & numpy**: Veri işleme

### Frontend
- **HTML5, CSS3, JavaScript (ES6+)**
- **Chart.js**: Veri görselleştirme
- **Font Awesome**: İkonlar

### ML & NLP
- **TF-IDF Vektörizasyonu**: 10,000 feature
- **BERT (Sentence-BERT)**: 384-dimensional embeddings
- **Hybrid Yaklaşım**: TF-IDF + BERT kombinasyonu
- **SMOTE**: Class imbalance yönetimi
- **Time-Series Split**: Kronolojik veri bölme

### DevOps
- **Docker**: Containerization
- **Kubernetes**: Orchestration
- **Prometheus**: Metrics collection
- **Grafana**: Visualization

---

## 🚀 Kurulum

### Gereksinimler

- Python 3.10 veya üzeri
- pip (Python paket yöneticisi)
- 2GB+ RAM (model yükleme için)
- (Opsiyonel) GPU desteği için CUDA

### Adım 1: Repository'yi Klonlayın

```bash
git clone https://github.com/yourusername/jenkins-log-analyzer-ai.git
cd jenkins-log-analyzer-ai
```

### Adım 2: Virtual Environment Oluşturun

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python -m venv venv
source venv/bin/activate
```

### Adım 3: Bağımlılıkları Yükleyin

```bash
pip install -r requirements.txt
```

### Adım 4: GPU Desteği (Opsiyonel)

```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

### Adım 5: Model Dosyalarını Kontrol Edin

Model dosyalarının `model_cache/` klasöründe olduğundan emin olun:
- `category_model.pkl`
- `status_model.pkl`
- `label_encoders.pkl`
- `tfidf_vectorizer.pkl`

---

## 💻 Kullanım

### Web Uygulaması ile

```bash
python flask_app.py
```

Tarayıcıda `http://localhost:5000` adresine gidin.

### Docker ile

```bash
# Image build
docker build -t jenkins-log-analyzer:latest .

# Container çalıştır
docker run -d -p 5000:5000 jenkins-log-analyzer:latest
```

### Docker Compose ile

```bash
docker-compose up -d
```

### Kubernetes ile

```bash
kubectl apply -f k8s/
```

Detaylı kurulum için [QUICK_START.md](QUICK_START.md) dosyasına bakın.

---

## 📊 Model Performansı

### Status Tahmini (SUCCESS/FAILURE/ABORTED/UNSTABLE)

| Model | Accuracy | Precision | Recall | F1-Score |
|-------|----------|-----------|--------|----------|
| **XGBoost** | **89.21%** | 0.89 | 0.89 | 0.89 |
| Ensemble (Voting) | 88.33% | 0.88 | 0.88 | 0.88 |
| LightGBM | 87.02% | 0.87 | 0.87 | 0.87 |
| RandomForest | 80.74% | 0.81 | 0.81 | 0.81 |

### Category Tahmini (19 Kategori)

| Model | Accuracy | Precision | Recall | F1-Score |
|-------|----------|-----------|--------|----------|
| **XGBoost** | **98.48%** | 0.98 | 0.98 | 0.98 |
| RandomForest | 89.05% | 0.89 | 0.89 | 0.89 |
| Ensemble (Voting) | 89.68% | 0.90 | 0.90 | 0.90 |

**Dataset:** 26,651 Jenkins build logu
- Train Set: 21,320 örnek
- Test Set: 5,331 örnek
- Feature Sayısı: 10,384 (TF-IDF: 10,000 + BERT: 384)

Detaylı performans metrikleri için `docs/MODEL_KARSILASTIRMA_SONUCLARI.md` dosyasına bakın.

---

## 📁 Proje Yapısı

```
jenkins-log-analyzer-ai/
├── src/                          # Kaynak kod
│   ├── analyzer.py               # Log analiz modülü
│   ├── app.py                    # Streamlit uygulaması (legacy)
│   ├── jenkins_client.py         # Jenkins API client
│   ├── ml_pipeline.py            # ML pipeline
│   └── ui_enhancements.py        # UI yardımcı fonksiyonları
│
├── flask_app.py                  # Flask web uygulaması (ana uygulama)
│
├── templates/                    # HTML şablonları
│   ├── base.html
│   ├── index.html
│   ├── dashboard.html
│   └── ...
│
├── static/                       # Statik dosyalar
│   ├── css/                      # Stil dosyaları
│   └── js/                       # JavaScript dosyaları
│
├── models/                       # Eğitilmiş modeller
│   └── jenkins_log_predictor_complete.pkl
│
├── model_cache/                  # Model cache dosyaları
│   ├── category_model.pkl
│   ├── status_model.pkl
│   ├── label_encoders.pkl
│   └── tfidf_vectorizer.pkl
│
├── notebooks/                    # Jupyter notebook'lar
│   ├── Jenkins_Log_Analizi_ML_BERT_TFIDF.ipynb
│   └── Veri_Bilimi_FINAL_COMPLETE_v2.ipynb
│
├── data/                         # Veri dosyaları
│   ├── raw/                      # Ham veriler
│   │   └── sample_logs/
│   └── processed/                # İşlenmiş veriler
│       └── final_hybrid_clustered_FIXED.csv
│
├── tests/                        # Test dosyaları
│   ├── test_*.py
│   └── results/                  # Test sonuçları
│
├── scripts/                      # Yardımcı scriptler
│   ├── docker-build.sh
│   ├── k8s-deploy.sh
│   └── ...
│
├── docs/                         # Dokümantasyon
│   ├── MODEL_KARSILASTIRMA_SONUCLARI.md
│   ├── SISTEM_METODLARI.md
│   └── ...
│
├── documentation/                # Detaylı dokümantasyon
│   ├── FINAL_PROJE_RAPORU_DETAYLI.md
│   ├── architecture/
│   ├── api/
│   └── ...
│
├── k8s/                          # Kubernetes manifest'leri
│   ├── deployment.yaml
│   ├── service.yaml
│   └── ...
│
├── monitoring/                   # Monitoring yapılandırmaları
│   ├── prometheus.yml
│   └── grafana/
│
├── Dockerfile                    # Docker image tanımı
├── docker-compose.yml            # Docker Compose yapılandırması
├── requirements.txt              # Python bağımlılıkları
├── gunicorn_config.py            # Gunicorn yapılandırması
├── QUICK_START.md                # Hızlı başlangıç rehberi
└── README.md                     # Bu dosya
```

---

## 📚 Dokümantasyon

### Hızlı Başlangıç
- [QUICK_START.md](QUICK_START.md) - Docker & Kubernetes hızlı başlangıç
- [docs/HIZLI_BASLANGIC.md](docs/HIZLI_BASLANGIC.md) - Genel hızlı başlangıç

### Teknik Dokümantasyon
- [docs/MODEL_KARSILASTIRMA_SONUCLARI.md](docs/MODEL_KARSILASTIRMA_SONUCLARI.md) - Model performans karşılaştırması
- [docs/SISTEM_METODLARI.md](docs/SISTEM_METODLARI.md) - Sistem metodları açıklaması
- [documentation/FINAL_PROJE_RAPORU_DETAYLI.md](documentation/FINAL_PROJE_RAPORU_DETAYLI.md) - Detaylı proje raporu
- [documentation/architecture/](documentation/architecture/) - Mimari dokümantasyonu

### API Dokümantasyonu
- [documentation/api/](documentation/api/) - API endpoint'leri ve kullanımı

### Geliştirme Rehberleri
- [docs/GELISTIRME_ONERILERI.md](docs/GELISTIRME_ONERILERI.md) - Geliştirme önerileri
- [docs/IYILESTIRME_ONERILERI.md](docs/IYILESTIRME_ONERILERI.md) - İyileştirme önerileri

---

## 🐳 Docker & Kubernetes

### Docker

```bash
# Build
docker build -t jenkins-log-analyzer:latest .

# Run
docker run -d -p 5000:5000 jenkins-log-analyzer:latest
```

### Docker Compose

```bash
# Başlat
docker-compose up -d

# Monitoring ile birlikte
docker-compose --profile monitoring up -d

# Durdur
docker-compose down
```

### Kubernetes

```bash
# Deploy
kubectl apply -f k8s/

# Port forwarding
kubectl port-forward svc/jenkins-log-analyzer-service 5000:80
```

Detaylı bilgi için [QUICK_START.md](QUICK_START.md) ve [README_DOCKER_KUBERNETES.md](README_DOCKER_KUBERNETES.md) dosyalarına bakın.

---

## 🔌 API Dokümantasyonu

### Ana Endpoint'ler

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/api/analyze` | POST | Log analizi yapar |
| `/api/jenkins/connect` | POST | Jenkins sunucusuna bağlanır |
| `/api/jenkins/jobs` | GET | Jenkins job listesini getirir |
| `/api/jenkins/builds` | GET | Build listesini getirir |
| `/api/jenkins/log` | GET | Build log'unu çeker |
| `/api/batch/analyze` | POST | Toplu analiz yapar |
| `/api/export/csv` | POST | Sonuçları CSV olarak export eder |
| `/health` | GET | Sistem sağlık kontrolü |
| `/metrics` | GET | Prometheus metrikleri |

### Örnek Kullanım

```python
import requests

# Log analizi
response = requests.post('http://localhost:5000/api/analyze', json={
    'log_text': 'BUILD FAILED\nError: compilation error...'
})

result = response.json()
print(result['status'])  # FAILURE
print(result['category'])  # Compilation Error
```

Detaylı API dokümantasyonu için [documentation/api/](documentation/api/) klasörüne bakın.

---

## 🤝 Katkıda Bulunma

Katkılarınızı bekliyoruz! Lütfen şu adımları izleyin:

1. **Fork** edin
2. **Feature branch** oluşturun (`git checkout -b feature/AmazingFeature`)
3. **Commit** edin (`git commit -m 'Add some AmazingFeature'`)
4. **Push** edin (`git push origin feature/AmazingFeature`)
5. **Pull Request** açın

### Geliştirme Kuralları

- Kod standartlarına uyun (PEP 8)
- Test yazın
- Dokümantasyonu güncelleyin
- Commit mesajlarını açıklayıcı yazın

---

## 📄 Lisans

Bu proje MIT lisansı altında lisanslanmıştır. Detaylar için `LICENSE` dosyasına bakın.

---

## 👤 Yazar

**Murat Yurdugül**
- Öğrenci Numarası: 220710024
- Ders: Seçmeli Tasarım
- Akademik Dönem: 2025 – 2026

---

## 🙏 Teşekkürler

- [scikit-learn](https://scikit-learn.org/) - Machine learning kütüphanesi
- [XGBoost](https://xgboost.ai/) - Gradient boosting framework
- [sentence-transformers](https://www.sbert.net/) - BERT embeddings
- [Flask](https://flask.palletsprojects.com/) - Web framework
- [Jenkins](https://www.jenkins.io/) - CI/CD platformu

---

## 📞 İletişim

Sorularınız için issue açabilir veya pull request gönderebilirsiniz.

---

<div align="center">

**⭐ Bu projeyi beğendiyseniz yıldız vermeyi unutmayın! ⭐**

Made with ❤️ by Murat Yurdugül

</div>
