# API Documentation

Bu klasör, Flask backend API'sinin detaylı dokümantasyonunu içerir.

## 📄 Dosyalar

### [FLASK_APP_DETAYLI_ACIKLAMA.md](./FLASK_APP_DETAYLI_ACIKLAMA.md)
Flask uygulamasının (`flask_app.py`) detaylı kod açıklamaları:

- Import'lar ve başlangıç
- Flask uygulaması ve global değişkenler
- Yardımcı fonksiyonlar (lazy loading)
- Route'lar (sayfa yükleme)
- API Endpoint'leri:
  - `/api/analyze` - Log analizi
  - `/api/jenkins/connect` - Jenkins bağlantısı
  - `/api/jenkins/jobs` - Job listesi
  - `/api/jenkins/builds` - Build listesi
  - `/api/jenkins/log` - Build log'u
  - `/api/batch/analyze` - Toplu analiz
  - `/api/export/csv` - CSV export
- Request/Response formatları
- Hata yönetimi
- Uygulama başlatma

## 🔌 API Endpoint Özeti

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/` | GET | Ana sayfa |
| `/templates/<path>` | GET | Template dosyaları (AJAX) |
| `/api/analyze` | POST | Tek log analizi |
| `/api/jenkins/connect` | POST | Jenkins bağlantısı |
| `/api/jenkins/jobs` | GET | Job listesi |
| `/api/jenkins/builds` | GET | Build listesi |
| `/api/jenkins/log` | GET | Build log'u |
| `/api/batch/analyze` | POST | Toplu analiz |
| `/api/export/csv` | POST | CSV export |

Detaylı bilgi için [FLASK_APP_DETAYLI_ACIKLAMA.md](./FLASK_APP_DETAYLI_ACIKLAMA.md) dosyasına bakın.

