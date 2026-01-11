# Jenkins Log Analyzer AI - HTML Versiyonu

Modern, profesyonel HTML tabanlı web uygulaması.

## 🚀 Kurulum

### 1. Gereksinimler

```bash
pip install -r requirements.txt
```

### 2. Flask Uygulamasını Çalıştırma

```bash
python flask_app.py
```

Uygulama `http://localhost:5000` adresinde çalışacaktır.

## 📁 Dosya Yapısı

```
├── flask_app.py          # Flask backend
├── templates/
│   ├── base.html         # Base template (sidebar, layout)
│   └── index.html        # Ana analiz sayfası
├── static/
│   ├── css/
│   │   └── style.css     # Modern CSS stilleri
│   └── js/
│       ├── main.js       # Ana JavaScript (navigation, utilities)
│       └── analysis.js   # Analiz sayfası JavaScript
└── src/
    ├── analyzer.py       # Log analiz motoru
    └── jenkins_client.py # Jenkins API client
```

## 🎨 Özellikler

### Modern Tasarım
- ✅ Mor gradient tema
- ✅ Responsive tasarım (mobil uyumlu)
- ✅ Sidebar navigasyon
- ✅ Smooth animasyonlar
- ✅ Modern kartlar ve butonlar

### Sayfalar
1. **Yeni Analiz** - Log yükleme ve analiz
2. **Jenkins Bağlantı** - Jenkins sunucusuna bağlanma
3. **Job Listesi** - Jenkins job'larını görüntüleme
4. **Batch Analiz** - Toplu analiz
5. **Geçmiş Loglar** - Analiz geçmişi
6. **Dashboard** - İstatistikler ve görselleştirmeler
7. **Trend Analizi** - Zaman serisi analizi
8. **Hakkında** - Sistem bilgileri

### Teknolojiler
- **Backend**: Flask (Python)
- **Frontend**: HTML5, CSS3, JavaScript (Vanilla)
- **Charts**: Chart.js
- **Icons**: Font Awesome
- **Fonts**: Inter (Google Fonts)

## 🔧 API Endpoints

- `POST /api/analyze` - Log analizi
- `POST /api/jenkins/connect` - Jenkins bağlantı
- `GET /api/jenkins/jobs` - Job listesi
- `GET /api/jenkins/builds` - Build listesi
- `GET /api/jenkins/log` - Build log
- `POST /api/batch/analyze` - Toplu analiz
- `POST /api/export/csv` - CSV export

## 📱 Responsive

Uygulama tam responsive tasarıma sahiptir:
- Desktop: Full sidebar + content
- Tablet: Collapsible sidebar
- Mobile: Hamburger menu

## 🎯 Kullanım

1. Flask uygulamasını başlatın
2. Tarayıcıda `http://localhost:5000` adresine gidin
3. Log dosyası yükleyin veya metin olarak yapıştırın
4. "Analiz Et" butonuna tıklayın
5. Sonuçları görüntüleyin

## 🔄 Streamlit'ten Farklar

- ✅ Modern HTML/CSS/JS tabanlı
- ✅ Daha hızlı ve responsive
- ✅ Daha fazla özelleştirme imkanı
- ✅ SEO dostu
- ✅ Production-ready

## 📝 Notlar

- Analiz geçmişi localStorage'da saklanır
- Jenkins bağlantı bilgileri session bazlıdır
- Tüm API çağrıları AJAX ile yapılır

