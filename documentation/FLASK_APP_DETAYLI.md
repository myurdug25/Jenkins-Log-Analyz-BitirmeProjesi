# Flask App Fonksiyonları - Detaylı Açıklama

Bu dokümantasyon, `flask_app.py` dosyasındaki Flask backend uygulamasının tüm route'larını ve fonksiyonlarını adım adım açıklar.

---

## 📋 İçindekiler

1. [Genel Bakış](#genel-bakış)
2. [Başlatma ve Yapılandırma](#başlatma-ve-yapılandırma)
3. [Ana Sayfa ve Template Yükleme](#ana-sayfa-ve-template-yükleme)
4. [Log Analiz API](#log-analiz-api)
5. [Jenkins API](#jenkins-api)
6. [Toplu Analiz API](#toplu-analiz-api)
7. [Export API](#export-api)
8. [Static Dosyalar](#static-dosyalar)

---

## 🎯 Genel Bakış

**Flask App** backend uygulaması, HTML frontend ile AI/ML log analiz motoru arasında köprü görevi görür:
- RESTful API endpoint'leri sağlar
- Log analiz işlemlerini koordine eder
- Jenkins entegrasyonunu yönetir
- Session yönetimi yapar
- Template ve static dosyaları serve eder

**Kullanılan Teknolojiler:**
- Flask (web framework)
- Flask-CORS (Cross-Origin Resource Sharing)
- Pandas (CSV export için)
- LogAnalyzer (AI/ML analiz motoru)
- JenkinsClient (Jenkins API client)

---

## 🚀 Başlatma ve Yapılandırma

### 1. Flask App ve CORS Ayarları (Satır 19-20)

**Ne İşe Yarar:**
- Flask uygulamasını başlatır
- CORS (Cross-Origin Resource Sharing) desteği ekler

**Kod:**
```python
app = Flask(__name__)
CORS(app)
```

**Açıklama:**
- `Flask(__name__)`: Flask uygulaması oluşturulur
  - `__name__`: Mevcut modül adı (template ve static dosya yolları için)
- `CORS(app)`: Tüm route'lara CORS desteği ekler
  - Frontend farklı bir port'tan (örn: 3000) istek yapabilir
  - Browser security policy'lerini bypass eder

**Önemli Notlar:**
- CORS production'da daha kısıtlayıcı ayarlanmalı
- Şu anda tüm origin'lere izin veriyor (development için uygun)

---

### 2. Global Değişkenler (Satır 22-24)

**Ne İşe Yarar:**
- Uygulama genelinde kullanılacak değişkenleri tanımlar

**Kod:**
```python
analyzer = None
jenkins_clients = {}  # Session bazlı Jenkins client'ları
```

**Açıklama:**
- `analyzer`: LogAnalyzer instance'ı (lazy loading ile yüklenir)
  - İlk kullanımda yüklenir (model yükleme uzun sürebilir)
- `jenkins_clients`: Session bazlı Jenkins client'ları
  - Dictionary: `{session_id: {'client': JenkinsClient, 'url': str, 'connected_at': str}}`
  - Her kullanıcı için ayrı Jenkins bağlantısı saklanır

**Önemli Notlar:**
- `analyzer` None'dan başlar (lazy loading)
- `jenkins_clients` session yönetimi için kullanılır
- Production'da Redis veya database kullanılabilir

---

### 3. `get_analyzer()` - Analyzer Lazy Loading (Satır 26-32)

**Ne Zaman Çağrılır:**
- Log analiz endpoint'leri çağrıldığında
- İlk analiz isteğinde

**Ne İşe Yarar:**
- LogAnalyzer instance'ını lazy loading ile yükler
- İlk kullanımda model dosyalarını yükler

**Döndürdüğü Değer:**
- `LogAnalyzer` instance'ı

**Çalışma Adımları:**

1. **Global Variable Kontrolü:**
   ```python
   global analyzer
   if analyzer is None:
   ```
   - Global `analyzer` değişkenini kontrol eder
   - None ise yeni instance oluşturur

2. **Analyzer Başlatma:**
   ```python
   print("[FLASK] Analyzer başlatılıyor...")
   analyzer = LogAnalyzer()
   ```
   - LogAnalyzer constructor'ı çağrılır
   - Model dosyaları yüklenir (uzun sürebilir)
   - İlk kullanımda ~5-10 saniye sürebilir

3. **Instance Döndürme:**
   ```python
   return analyzer
   ```
   - Mevcut veya yeni oluşturulan instance'ı döndürür

**Örnek Senaryo:**
```python
# İlk çağrı: Analyzer yüklenir
analyzer1 = get_analyzer()  # ~5 saniye
# İkinci çağrı: Mevcut instance döndürülür
analyzer2 = get_analyzer()  # ~0.001 saniye
# analyzer1 == analyzer2 → True (aynı instance)
```

**Önemli Notlar:**
- Lazy loading sayesinde uygulama başlangıcı hızlıdır
- Model yükleme sadece gerektiğinde yapılır
- Singleton pattern benzeri (tek instance)

---

## 🏠 Ana Sayfa ve Template Yükleme

### 4. `index()` - Ana Sayfa Route (Satır 34-37)

**Ne Zaman Çağrılır:**
- `GET /` endpoint'ine istek geldiğinde
- Kullanıcı ana sayfayı açtığında

**Ne İşe Yarar:**
- Ana sayfa HTML template'ini render eder
- Frontend'in giriş noktasıdır

**Kod:**
```python
@app.route('/')
def index():
    """Ana sayfa"""
    return render_template('index.html', page='home')
```

**Çalışma Adımları:**

1. **Route Decorator:**
   ```python
   @app.route('/')
   ```
   - Root path (`/`) için route tanımlar
   - Sadece GET method'u (default)

2. **Template Rendering:**
   ```python
   return render_template('index.html', page='home')
   ```
   - `templates/index.html` dosyasını render eder
   - `page='home'` parametresini template'e gönderir
   - Flask otomatik olarak `templates/` klasöründe arar

**Örnek Response:**
```html
<!DOCTYPE html>
<html>
<head>
    <title>Jenkins Log Analyzer</title>
    ...
</head>
<body>
    <!-- index.html içeriği -->
</body>
</html>
```

**Önemli Notlar:**
- Template dosyası `templates/index.html` olmalı
- `page` parametresi frontend'de kullanılabilir
- Bu route sadece HTML döndürür (SPA için)

---

### 5. `load_template()` - Template Yükleme Route (Satır 39-67)

**Ne Zaman Çağrılır:**
- Frontend AJAX ile template dosyası yüklemek istediğinde
- `GET /templates/<template_name>` endpoint'ine istek geldiğinde

**Ne İşe Yarar:**
- HTML template dosyalarını AJAX için serve eder
- Flask template syntax'ını static path'lere çevirir
- SPA (Single Page Application) için dinamik içerik yükleme

**Parametreler:**
- `template_name`: Template dosya yolu (örn: `job_list.html`, `batch_analysis.html`)

**Döndürdüğü Değer:**
- HTML içeriği (başarılıysa)
- JSON error (başarısızsa)

**Çalışma Adımları:**

1. **Template Path Oluşturma:**
   ```python
   template_path = os.path.join('templates', template_name)
   ```
   - Template dosya yolunu oluşturur
   - Örnek: `templates/job_list.html`

2. **Dosya Kontrolü:**
   ```python
   if not os.path.exists(template_path):
       return jsonify({'error': f'Template bulunamadı: {template_name}'}), 404
   ```
   - Dosya mevcut mu kontrol eder
   - Yoksa 404 error döndürür

3. **Dosya Okuma:**
   ```python
   with open(template_path, 'r', encoding='utf-8') as f:
       content = f.read()
   ```
   - UTF-8 encoding ile dosyayı okur
   - İçeriği string olarak alır

4. **Flask Syntax Temizleme:**
   ```python
   content = content.replace('{{ url_for(\'static\', filename=', '/static/')
   content = content.replace(') }}', '')
   ```
   - Flask template syntax'ını static path'e çevirir
   - `{{ url_for('static', filename='css/style.css') }}` → `/static/css/style.css`
   - AJAX ile yüklenen template'lerde Flask syntax çalışmaz

5. **Response Oluşturma:**
   ```python
   response = app.response_class(
       response=content,
       status=200,
       mimetype='text/html'
   )
   return response
   ```
   - HTML content type ile response oluşturur
   - Browser'ın HTML olarak yorumlamasını sağlar

**Örnek Senaryo:**

**Frontend İsteği:**
```javascript
fetch('/templates/job_list.html')
    .then(response => response.text())
    .then(html => {
        document.querySelector('.content-wrapper').innerHTML = html;
    });
```

**Backend Response:**
```html
<div class="page-header">
    <h1>Jenkins Jobs</h1>
</div>
<div class="job-list">
    <!-- Job listesi içeriği -->
</div>
```

**Önemli Notlar:**
- Bu route AJAX için tasarlanmıştır
- Flask template syntax'ı temizlenir (çalışmaz)
- Static path'ler manuel olarak `/static/` ile başlamalı
- Debug log'ları konsola yazdırılır

---

## 📊 Log Analiz API

### 6. `analyze_log()` - Log Analiz Endpoint (Satır 69-98)

**Ne Zaman Çağrılır:**
- Frontend log analiz yapmak istediğinde
- `POST /api/analyze` endpoint'ine istek geldiğinde

**Ne İşe Yarar:**
- Log metnini analiz eder
- AI/ML model ile status ve kategori tahmini yapar
- Sonuçları JSON olarak döndürür

**HTTP Method:** POST

**Request Body:**
```json
{
    "log_content": "Started by user admin\nBuilding in workspace...\nFinished: FAILURE"
}
```

**Response (Başarılı):**
```json
{
    "success": true,
    "results": {
        "status": "FAILURE",
        "confidence": 0.95,
        "category": "Compilation Error",
        "total_errors": 5,
        "errors": [...],
        "recommendations": [...],
        "analyzed_at": "2024-01-15T10:30:45.123456"
    }
}
```

**Response (Hata):**
```json
{
    "success": false,
    "error": "Log içeriği boş"
}
```

**Çalışma Adımları:**

1. **Request Data Parsing:**
   ```python
   data = request.json
   log_content = data.get('log_content', '')
   ```
   - JSON request body'yi parse eder
   - `log_content` field'ını alır

2. **Validasyon:**
   ```python
   if not log_content:
       return jsonify({
           'success': False,
           'error': 'Log içeriği boş'
       }), 400
   ```
   - Log içeriği boş mu kontrol eder
   - Boşsa 400 Bad Request döndürür

3. **Analyzer Alma:**
   ```python
   analyzer = get_analyzer()
   ```
   - Lazy loading ile analyzer instance'ını alır
   - İlk kullanımda model yüklenir

4. **Log Analizi:**
   ```python
   results = analyzer.analyze_log(log_content)
   ```
   - LogAnalyzer.analyze_log() çağrılır
   - AI/ML model ile analiz yapılır
   - Status, category, errors, recommendations üretilir

5. **Timestamp Ekleme:**
   ```python
   results['analyzed_at'] = datetime.now().isoformat()
   ```
   - Analiz zamanını ekler
   - ISO format: `2024-01-15T10:30:45.123456`

6. **Response Döndürme:**
   ```python
   return jsonify({
       'success': True,
       'results': results
   })
   ```
   - JSON response oluşturur
   - Success flag ve results içerir

**Exception Handling:**
```python
except Exception as e:
    return jsonify({
        'success': False,
        'error': str(e)
    }), 500
```
- Herhangi bir hata → 500 Internal Server Error
- Hata mesajı JSON'da döndürülür

**Örnek Senaryo:**

**Frontend İsteği:**
```javascript
const response = await fetch('/api/analyze', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
        log_content: logText
    })
});
const data = await response.json();
if (data.success) {
    displayResults(data.results);
}
```

**Backend İşlemi:**
1. Request alınır
2. Log içeriği validate edilir
3. Analyzer yüklenir (ilk kullanımda)
4. Log analiz edilir (~1-2 saniye)
5. Sonuçlar JSON olarak döndürülür

**Önemli Notlar:**
- İlk analiz uzun sürebilir (model yükleme)
- Sonraki analizler hızlıdır (~1-2 saniye)
- Log içeriği büyük olabilir (MB'lar)
- Memory kullanımına dikkat edilmeli

---

## 🔌 Jenkins API

### 7. `jenkins_connect()` - Jenkins Bağlantı Endpoint (Satır 100-154)

**Ne Zaman Çağrılır:**
- Frontend Jenkins sunucusuna bağlanmak istediğinde
- `POST /api/jenkins/connect` endpoint'ine istek geldiğinde

**Ne İşe Yarar:**
- Jenkins sunucusuna bağlantı kurar
- Bağlantıyı test eder
- Session ID oluşturur ve client'ı saklar

**HTTP Method:** POST

**Request Body:**
```json
{
    "jenkins_url": "https://jenkins.example.com",
    "username": "admin",
    "api_token": "abc123xyz"
}
```
veya
```json
{
    "jenkins_url": "https://jenkins.example.com",
    "username": "admin",
    "password": "password123"
}
```

**Response (Başarılı):**
```json
{
    "success": true,
    "session_id": "192.168.1.1https://jenkins.example.com",
    "jenkins_version": "2.414.1"
}
```

**Response (Hata):**
```json
{
    "success": false,
    "error": "Jenkins URL ve kullanıcı adı gerekli"
}
```

**Çalışma Adımları:**

1. **Request Data Parsing:**
   ```python
   data = request.json
   jenkins_url = data.get('jenkins_url', '')
   username = data.get('username', '')
   api_token = data.get('api_token', '')
   password = data.get('password', '')
   ```
   - JSON request body'den bilgileri alır
   - API token veya password kullanılabilir

2. **Validasyon:**
   ```python
   if not jenkins_url or not username:
       return jsonify({
           'success': False,
           'error': 'Jenkins URL ve kullanıcı adı gerekli'
       }), 400
   ```
   - URL ve username zorunlu
   - Boşsa 400 Bad Request

3. **JenkinsClient Oluşturma:**
   ```python
   if api_token:
       client = JenkinsClient(jenkins_url, username, api_token)
   elif password:
       client = JenkinsClient(jenkins_url, username, password)
   else:
       return jsonify({
           'success': False,
           'error': 'API Token veya şifre gerekli'
       }), 400
   ```
   - API token varsa token ile client oluşturur
   - Password varsa password ile client oluşturur
   - İkisi de yoksa hata döndürür

4. **Bağlantı Testi:**
   ```python
   test_result = client.test_connection()
   ```
   - JenkinsClient.test_connection() çağrılır
   - Jenkins sunucusuna bağlantı test edilir

5. **Session ID Oluşturma:**
   ```python
   if test_result['success']:
       session_id = request.remote_addr + jenkins_url
       jenkins_clients[session_id] = {
           'client': client,
           'url': jenkins_url,
           'connected_at': datetime.now().isoformat()
       }
   ```
   - Bağlantı başarılıysa session ID oluşturulur
   - Format: `IP_ADDRESS + JENKINS_URL`
   - Client dictionary'de saklanır

6. **Response Döndürme:**
   ```python
   return jsonify({
       'success': True,
       'session_id': session_id,
       'jenkins_version': test_result.get('jenkins_version', 'Unknown')
   })
   ```
   - Session ID ve Jenkins versiyonu döndürülür

**Örnek Senaryo:**

**Frontend İsteği:**
```javascript
const response = await fetch('/api/jenkins/connect', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
        jenkins_url: 'https://jenkins.com',
        username: 'admin',
        api_token: 'abc123'
    })
});
const data = await response.json();
if (data.success) {
    sessionId = data.session_id;
    // Session ID'yi sakla, sonraki isteklerde kullan
}
```

**Backend İşlemi:**
1. Request alınır
2. JenkinsClient oluşturulur
3. Bağlantı test edilir
4. Session ID oluşturulur
5. Client saklanır
6. Session ID döndürülür

**Önemli Notlar:**
- Session ID basit bir yaklaşımla oluşturulur (IP + URL)
- Production'da daha güvenli session yönetimi gerekir
- Client memory'de saklanır (server restart'ta kaybolur)
- Her kullanıcı için ayrı client instance'ı

---

### 8. `jenkins_jobs()` - Jenkins Job Listesi Endpoint (Satır 156-180)

**Ne Zaman Çağrılır:**
- Frontend Jenkins job'larını listelemek istediğinde
- `GET /api/jenkins/jobs?session_id=xxx` endpoint'ine istek geldiğinde

**Ne İşe Yarar:**
- Jenkins'teki tüm job'ları listeler
- Session ID ile doğru client'ı bulur

**HTTP Method:** GET

**Query Parameters:**
- `session_id`: Jenkins bağlantı session ID'si (zorunlu)

**Response (Başarılı):**
```json
{
    "success": true,
    "jobs": [
        {
            "name": "my-job",
            "url": "https://jenkins.com/job/my-job/",
            "status": "blue",
            "health_score": 100
        },
        ...
    ]
}
```

**Response (Hata):**
```json
{
    "success": false,
    "error": "Jenkins bağlantısı bulunamadı"
}
```

**Çalışma Adımları:**

1. **Session ID Alma:**
   ```python
   session_id = request.args.get('session_id')
   ```
   - Query parameter'dan session ID alınır

2. **Session Kontrolü:**
   ```python
   if not session_id or session_id not in jenkins_clients:
       return jsonify({
           'success': False,
           'error': 'Jenkins bağlantısı bulunamadı'
       }), 401
   ```
   - Session ID var mı ve geçerli mi kontrol eder
   - Yoksa 401 Unauthorized döndürür

3. **Client Alma:**
   ```python
   client = jenkins_clients[session_id]['client']
   ```
   - Session ID'den client instance'ını alır

4. **Job Listesi Çekme:**
   ```python
   jobs = client.get_jobs()
   ```
   - JenkinsClient.get_jobs() çağrılır
   - Tüm job'lar listelenir

5. **Response Döndürme:**
   ```python
   return jsonify({
       'success': True,
       'jobs': jobs
   })
   ```

**Örnek Senaryo:**

**Frontend İsteği:**
```javascript
const response = await fetch(`/api/jenkins/jobs?session_id=${sessionId}`);
const data = await response.json();
if (data.success) {
    displayJobs(data.jobs);
}
```

**Önemli Notlar:**
- Session ID query parameter olarak gönderilir
- Her istekte session ID gerekir
- Client memory'de saklanır

---

### 9. `jenkins_builds()` - Jenkins Build Listesi Endpoint (Satır 182-214)

**Ne Zaman Çağrılır:**
- Frontend bir job'un build'lerini listelemek istediğinde
- `GET /api/jenkins/builds?session_id=xxx&job_name=my-job&limit=20` endpoint'ine istek geldiğinde

**Ne İşe Yarar:**
- Belirli bir job'un build'lerini listeler
- Build sayısını limit ile sınırlayabilir

**HTTP Method:** GET

**Query Parameters:**
- `session_id`: Jenkins bağlantı session ID'si (zorunlu)
- `job_name`: Job adı (zorunlu)
- `limit`: Maksimum build sayısı (opsiyonel, default: 20)

**Response (Başarılı):**
```json
{
    "success": true,
    "builds": [
        {
            "number": 123,
            "status": "SUCCESS",
            "result": "SUCCESS",
            "timestamp": 1699123456789,
            "duration": 120000,
            "url": "https://jenkins.com/job/my-job/123/",
            "date": "2024-01-15 10:30:45"
        },
        ...
    ]
}
```

**Çalışma Adımları:**

1. **Query Parameters Alma:**
   ```python
   session_id = request.args.get('session_id')
   job_name = request.args.get('job_name')
   limit = int(request.args.get('limit', 20))
   ```
   - Session ID, job name ve limit alınır
   - Limit default: 20

2. **Validasyon:**
   ```python
   if not session_id or session_id not in jenkins_clients:
       return jsonify({'success': False, 'error': 'Jenkins bağlantısı bulunamadı'}), 401
   
   if not job_name:
       return jsonify({'success': False, 'error': 'Job adı gerekli'}), 400
   ```
   - Session ve job name kontrol edilir

3. **Build Listesi Çekme:**
   ```python
   client = jenkins_clients[session_id]['client']
   builds = client.get_builds(job_name, limit=limit)
   ```
   - JenkinsClient.get_builds() çağrılır
   - Limit ile build sayısı sınırlanır

4. **Response Döndürme:**
   ```python
   return jsonify({
       'success': True,
       'builds': builds
   })
   ```

**Örnek Senaryo:**

**Frontend İsteği:**
```javascript
const response = await fetch(
    `/api/jenkins/builds?session_id=${sessionId}&job_name=my-job&limit=50`
);
const data = await response.json();
if (data.success) {
    displayBuilds(data.builds);
}
```

**Önemli Notlar:**
- Limit parametresi performans için önemli
- Build'ler en yeni → en eski sırada gelir
- Her build için detaylı bilgi içerir

---

### 10. `jenkins_log()` - Jenkins Build Log Endpoint (Satır 216-254)

**Ne Zaman Çağrılır:**
- Frontend bir build'in log'unu görmek istediğinde
- `GET /api/jenkins/log?session_id=xxx&job_name=my-job&build_number=123` endpoint'ine istek geldiğinde

**Ne İşe Yarar:**
- Belirli bir build'in console log'unu indirir
- Log metnini JSON olarak döndürür

**HTTP Method:** GET

**Query Parameters:**
- `session_id`: Jenkins bağlantı session ID'si (zorunlu)
- `job_name`: Job adı (zorunlu)
- `build_number`: Build numarası (zorunlu)

**Response (Başarılı):**
```json
{
    "success": true,
    "log_content": "Started by user admin\nBuilding in workspace...\nFinished: FAILURE"
}
```

**Response (Hata):**
```json
{
    "success": false,
    "error": "Log alınamadı"
}
```

**Çalışma Adımları:**

1. **Query Parameters Alma:**
   ```python
   session_id = request.args.get('session_id')
   job_name = request.args.get('job_name')
   build_number = int(request.args.get('build_number'))
   ```
   - Session ID, job name ve build number alınır
   - Build number integer'a çevrilir

2. **Validasyon:**
   ```python
   if not session_id or session_id not in jenkins_clients:
       return jsonify({'success': False, 'error': 'Jenkins bağlantısı bulunamadı'}), 401
   
   if not job_name or not build_number:
       return jsonify({'success': False, 'error': 'Job adı ve build numarası gerekli'}), 400
   ```
   - Session, job name ve build number kontrol edilir

3. **Log İndirme:**
   ```python
   client = jenkins_clients[session_id]['client']
   log_content = client.get_build_log(job_name, build_number)
   ```
   - JenkinsClient.get_build_log() çağrılır
   - Log metni indirilir

4. **Response Döndürme:**
   ```python
   if log_content:
       return jsonify({
           'success': True,
           'log_content': log_content
       })
   else:
       return jsonify({
           'success': False,
           'error': 'Log alınamadı'
       }), 404
   ```
   - Log varsa döndürülür
   - Yoksa 404 Not Found

**Örnek Senaryo:**

**Frontend İsteği:**
```javascript
const response = await fetch(
    `/api/jenkins/log?session_id=${sessionId}&job_name=my-job&build_number=123`
);
const data = await response.json();
if (data.success) {
    const logText = data.log_content;
    // Log'u analiz et veya göster
    analyzeLog(logText);
}
```

**Önemli Notlar:**
- Log'lar büyük olabilir (MB'lar)
- Response JSON'da string olarak döndürülür
- Memory kullanımına dikkat edilmeli
- Log alınamazsa 404 döndürülür

---

## 📦 Toplu Analiz API

### 11. `batch_analyze()` - Toplu Analiz Endpoint (Satır 256-295)

**Ne Zaman Çağrılır:**
- Frontend birden fazla log'u toplu analiz etmek istediğinde
- `POST /api/batch/analyze` endpoint'ine istek geldiğinde

**Ne İşe Yarar:**
- Birden fazla log'u sırayla analiz eder
- Her log için status, category, confidence bilgilerini döndürür
- Batch processing için optimize edilmiştir

**HTTP Method:** POST

**Request Body:**
```json
{
    "logs": [
        {
            "log_content": "Started by user...\nFinished: FAILURE",
            "build_number": 123,
            "build_date": "2024-01-15 10:30:45",
            "build_result": "FAILURE"
        },
        {
            "log_content": "Started by user...\nFinished: SUCCESS",
            "build_number": 124,
            "build_date": "2024-01-15 11:00:00",
            "build_result": "SUCCESS"
        }
    ]
}
```

**Response (Başarılı):**
```json
{
    "success": true,
    "results": [
        {
            "build_number": 123,
            "build_date": "2024-01-15 10:30:45",
            "build_result": "FAILURE",
            "status": "FAILURE",
            "category": "Compilation Error",
            "confidence": 0.95,
            "total_errors": 5
        },
        {
            "build_number": 124,
            "build_date": "2024-01-15 11:00:00",
            "build_result": "SUCCESS",
            "status": "SUCCESS",
            "category": "Other/Mixed",
            "confidence": 0.98,
            "total_errors": 0
        }
    ]
}
```

**Çalışma Adımları:**

1. **Request Data Parsing:**
   ```python
   data = request.json
   logs = data.get('logs', [])
   ```
   - JSON request body'den log listesini alır

2. **Validasyon:**
   ```python
   if not logs:
       return jsonify({
           'success': False,
           'error': 'Log listesi boş'
       }), 400
   ```
   - Log listesi boş mu kontrol eder

3. **Analyzer Alma:**
   ```python
   analyzer = get_analyzer()
   results = []
   ```
   - Analyzer instance'ını alır
   - Sonuç listesi oluşturur

4. **Her Log İçin Analiz:**
   ```python
   for log_data in logs:
       log_content = log_data.get('log_content', '')
       if log_content:
           analysis_result = analyzer.analyze_log(log_content)
           results.append({
               'build_number': log_data.get('build_number'),
               'build_date': log_data.get('build_date'),
               'build_result': log_data.get('build_result'),
               'status': analysis_result['status'],
               'category': analysis_result.get('category', 'Unknown'),
               'confidence': analysis_result['confidence'],
               'total_errors': analysis_result.get('total_errors', 0)
           })
   ```
   - Her log için:
     - Log içeriği alınır
     - Analiz yapılır
     - Sonuçlar results listesine eklenir
     - Build metadata'sı korunur

5. **Response Döndürme:**
   ```python
   return jsonify({
       'success': True,
       'results': results
   })
   ```

**Örnek Senaryo:**

**Frontend İsteği:**
```javascript
const logs = [
    {log_content: log1, build_number: 123, build_date: '...', build_result: 'FAILURE'},
    {log_content: log2, build_number: 124, build_date: '...', build_result: 'SUCCESS'}
];
const response = await fetch('/api/batch/analyze', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({logs})
});
const data = await response.json();
if (data.success) {
    displayBatchResults(data.results);
}
```

**Önemli Notlar:**
- Toplu analiz uzun sürebilir (her log ~1-2 saniye)
- Sıralı işleme yapılır (paralel değil)
- Memory kullanımına dikkat (çok sayıda log)
- Build metadata'sı korunur (build_number, build_date, build_result)

---

## 📤 Export API

### 12. `export_csv()` - CSV Export Endpoint (Satır 297-326)

**Ne Zaman Çağrılır:**
- Frontend analiz sonuçlarını CSV olarak indirmek istediğinde
- `POST /api/export/csv` endpoint'ine istek geldiğinde

**Ne İşe Yarar:**
- Analiz sonuçlarını CSV formatında export eder
- Excel'de açılabilir format (UTF-8 BOM)

**HTTP Method:** POST

**Request Body:**
```json
{
    "results": [
        {
            "build_number": 123,
            "status": "FAILURE",
            "category": "Compilation Error",
            "confidence": 0.95,
            "total_errors": 5
        },
        ...
    ]
}
```

**Response:**
- CSV dosyası (download)
- Filename: `jenkins_analysis_YYYYMMDD_HHMMSS.csv`

**Çalışma Adımları:**

1. **Request Data Parsing:**
   ```python
   data = request.json
   results = data.get('results', [])
   ```
   - JSON request body'den results listesini alır

2. **Validasyon:**
   ```python
   if not results:
       return jsonify({
           'success': False,
           'error': 'Export edilecek veri yok'
       }), 400
   ```
   - Results boş mu kontrol eder

3. **DataFrame Oluşturma:**
   ```python
   df = pd.DataFrame(results)
   ```
   - Pandas DataFrame oluşturulur
   - Dictionary listesi → DataFrame

4. **CSV Buffer Oluşturma:**
   ```python
   csv_buffer = io.StringIO()
   df.to_csv(csv_buffer, index=False, encoding='utf-8-sig')
   csv_buffer.seek(0)
   ```
   - StringIO buffer oluşturulur
   - DataFrame CSV'ye yazılır
   - `utf-8-sig`: UTF-8 BOM (Excel uyumlu)
   - `index=False`: Index kolonu eklenmez

5. **File Response:**
   ```python
   return send_file(
       io.BytesIO(csv_buffer.getvalue().encode('utf-8-sig')),
       mimetype='text/csv',
       as_attachment=True,
       download_name=f'jenkins_analysis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
   )
   ```
   - BytesIO buffer oluşturulur
   - `send_file()` ile dosya gönderilir
   - `as_attachment=True`: Download olarak gönderilir
   - Filename timestamp içerir

**Örnek Senaryo:**

**Frontend İsteği:**
```javascript
const response = await fetch('/api/export/csv', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({results: analysisResults})
});
const blob = await response.blob();
const url = window.URL.createObjectURL(blob);
const a = document.createElement('a');
a.href = url;
a.download = 'jenkins_analysis.csv';
a.click();
```

**CSV Formatı:**
```csv
build_number,status,category,confidence,total_errors
123,FAILURE,Compilation Error,0.95,5
124,SUCCESS,Other/Mixed,0.98,0
```

**Önemli Notlar:**
- UTF-8 BOM kullanılır (Excel uyumlu)
- Timestamp filename'e eklenir
- Memory'de buffer oluşturulur (büyük dosyalar için dikkat)
- `send_file()` Flask'in file serving fonksiyonu

---

## 📁 Static Dosyalar

### 13. `static_files()` - Static Dosya Serving (Satır 329-332)

**Ne Zaman Çağrılır:**
- Frontend CSS, JavaScript, image dosyalarını yüklemek istediğinde
- `GET /static/<filename>` endpoint'ine istek geldiğinde

**Ne İşe Yarar:**
- Static dosyaları (CSS, JS, images) serve eder
- Flask'in default static handling'i yerine custom route

**HTTP Method:** GET

**Route:** `/static/<path:filename>`

**Çalışma Adımları:**

1. **File Path:**
   ```python
   return send_file(f'static/{filename}')
   ```
   - `static/` klasöründen dosyayı gönderir
   - `send_file()` Flask'in file serving fonksiyonu

**Örnek Senaryo:**

**Frontend İsteği:**
```html
<link rel="stylesheet" href="/static/css/style.css">
<script src="/static/js/main.js"></script>
```

**Backend Response:**
- CSS/JS dosyası içeriği
- Proper content-type header'ları

**Önemli Notlar:**
- Flask'in default static handling'i de kullanılabilir
- Custom route daha fazla kontrol sağlar
- Security için dosya path validation eklenebilir

---

## 🚀 Uygulama Başlatma

### 14. `if __name__ == '__main__':` - Uygulama Başlatma (Satır 334-351)

**Ne Zaman Çağrılır:**
- Python script direkt çalıştırıldığında
- `python flask_app.py` komutu çalıştırıldığında

**Ne İşe Yarar:**
- Flask uygulamasını başlatır
- Gerekli klasörleri oluşturur
- Development server'ı başlatır

**Çalışma Adımları:**

1. **Klasör Kontrolü ve Oluşturma:**
   ```python
   if not os.path.exists('templates'):
       os.makedirs('templates')
   if not os.path.exists('static'):
       os.makedirs('static')
   if not os.path.exists('static/css'):
       os.makedirs('static/css')
   if not os.path.exists('static/js'):
       os.makedirs('static/js')
   ```
   - Gerekli klasörler yoksa oluşturulur
   - `templates/`, `static/`, `static/css/`, `static/js/`

2. **Başlangıç Mesajı:**
   ```python
   print("=" * 60)
   print("🚀 Jenkins Log Analyzer AI - HTML Versiyonu")
   print("=" * 60)
   print("📍 Uygulama çalışıyor: http://localhost:5000")
   print("=" * 60)
   ```
   - Konsola başlangıç mesajı yazdırılır
   - URL bilgisi gösterilir

3. **Flask Server Başlatma:**
   ```python
   app.run(debug=True, host='0.0.0.0', port=5000)
   ```
   - `debug=True`: Development mode (auto-reload, debug info)
   - `host='0.0.0.0'`: Tüm network interface'lerden erişilebilir
   - `port=5000`: Port 5000'de çalışır

**Örnek Çalıştırma:**
```bash
python flask_app.py
```

**Konsol Çıktısı:**
```
============================================================
🚀 Jenkins Log Analyzer AI - HTML Versiyonu
============================================================
📍 Uygulama çalışıyor: http://localhost:5000
============================================================
 * Running on http://0.0.0.0:5000
 * Restarting with stat
 * Debugger is active!
```

**Önemli Notlar:**
- Development mode (`debug=True`) production'da kullanılmamalı
- `host='0.0.0.0'` tüm network interface'lerden erişime izin verir
- Production'da Gunicorn veya uWSGI kullanılmalı
- Port 5000 default Flask port'u

---

## 📊 API Endpoint Özeti

### Ana Sayfa
- `GET /` → Ana sayfa HTML

### Template Yükleme
- `GET /templates/<template_name>` → HTML template (AJAX için)

### Log Analiz
- `POST /api/analyze` → Log analiz et

### Jenkins API
- `POST /api/jenkins/connect` → Jenkins bağlantı kur
- `GET /api/jenkins/jobs?session_id=xxx` → Job listesi
- `GET /api/jenkins/builds?session_id=xxx&job_name=xxx&limit=20` → Build listesi
- `GET /api/jenkins/log?session_id=xxx&job_name=xxx&build_number=123` → Build log'u

### Toplu Analiz
- `POST /api/batch/analyze` → Birden fazla log analiz et

### Export
- `POST /api/export/csv` → CSV export

### Static Dosyalar
- `GET /static/<filename>` → CSS, JS, images

---

## 🔑 Önemli Notlar

1. **Session Management:**
   - Basit bir yaklaşım kullanılıyor (IP + URL)
   - Production'da daha güvenli session yönetimi gerekir
   - Redis veya database kullanılabilir

2. **Error Handling:**
   - Tüm endpoint'lerde try-except kullanılır
   - Hata mesajları JSON'da döndürülür
   - HTTP status code'ları doğru kullanılır

3. **CORS:**
   - Tüm origin'lere izin veriliyor (development için)
   - Production'da kısıtlanmalı

4. **Performance:**
   - Analyzer lazy loading ile yüklenir
   - Batch analiz sıralı yapılır (paralel değil)
   - Memory kullanımına dikkat edilmeli

5. **Security:**
   - Authentication basit (API token/password)
   - Production'da daha güvenli authentication gerekir
   - File path validation eklenebilir

---

## 💡 Kullanım Örnekleri

### Örnek 1: Log Analiz

```python
import requests

# Log analiz et
response = requests.post('http://localhost:5000/api/analyze', json={
    'log_content': 'Started by user...\nFinished: FAILURE'
})
data = response.json()
if data['success']:
    print(f"Status: {data['results']['status']}")
    print(f"Category: {data['results']['category']}")
```

### Örnek 2: Jenkins Entegrasyonu

```python
import requests

# Jenkins bağlan
response = requests.post('http://localhost:5000/api/jenkins/connect', json={
    'jenkins_url': 'https://jenkins.com',
    'username': 'admin',
    'api_token': 'abc123'
})
data = response.json()
session_id = data['session_id']

# Job'ları listele
response = requests.get(f'http://localhost:5000/api/jenkins/jobs?session_id={session_id}')
jobs = response.json()['jobs']

# Build'leri listele
response = requests.get(
    f'http://localhost:5000/api/jenkins/builds?session_id={session_id}&job_name=my-job'
)
builds = response.json()['builds']

# Log'u indir
response = requests.get(
    f'http://localhost:5000/api/jenkins/log?session_id={session_id}&job_name=my-job&build_number=123'
)
log = response.json()['log_content']
```

### Örnek 3: Toplu Analiz ve Export

```python
import requests

# Toplu analiz
logs = [
    {'log_content': log1, 'build_number': 123, 'build_date': '...', 'build_result': 'FAILURE'},
    {'log_content': log2, 'build_number': 124, 'build_date': '...', 'build_result': 'SUCCESS'}
]
response = requests.post('http://localhost:5000/api/batch/analyze', json={'logs': logs})
results = response.json()['results']

# CSV export
response = requests.post('http://localhost:5000/api/export/csv', json={'results': results})
with open('analysis.csv', 'wb') as f:
    f.write(response.content)
```

---

**Son Güncelleme:** 2026-01-04
**Versiyon:** 1.0.0

