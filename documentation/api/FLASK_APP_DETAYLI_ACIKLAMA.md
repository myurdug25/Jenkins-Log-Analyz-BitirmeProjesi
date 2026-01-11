# Flask App (flask_app.py) - Detaylı Kod Açıklaması

## 📋 İçindekiler
1. [Import ve Başlangıç](#1-import-ve-başlangıç)
2. [Flask Uygulaması ve Global Değişkenler](#2-flask-uygulaması-ve-global-değişkenler)
3. [Yardımcı Fonksiyonlar](#3-yardımcı-fonksiyonlar)
4. [Route'lar (Sayfa Yükleme)](#4-routelar-sayfa-yükleme)
5. [API Endpoint'leri](#5-api-endpointleri)
6. [Uygulama Başlatma](#6-uygulama-başlatma)

---

## 1. Import ve Başlangıç

```python
from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import pandas as pd
import numpy as np
from datetime import datetime
import json
import io
import os

# Backend modülleri
from src.analyzer import LogAnalyzer
from src.jenkins_client import JenkinsClient
```

### Açıklama:
- **Flask**: Web framework, route tanımlama, request/response işleme
- **render_template**: HTML şablonlarını render etme
- **request**: HTTP request verilerine erişim
- **jsonify**: JSON response oluşturma
- **send_file**: Dosya gönderme (CSV export için)
- **CORS**: Cross-Origin Resource Sharing (farklı domain'lerden istek kabul etme)
- **LogAnalyzer**: AI/ML analiz modülü
- **JenkinsClient**: Jenkins API client modülü

---

## 2. Flask Uygulaması ve Global Değişkenler

```python
app = Flask(__name__)
CORS(app)

# Global analyzer instance
analyzer = None
jenkins_clients = {}  # Session bazlı Jenkins client'ları
```

### Açıklama:

#### `app = Flask(__name__)`
- Flask uygulaması instance'ı oluşturulur
- `__name__` parametresi template ve static dosya yollarını belirler

#### `CORS(app)`
- **CORS (Cross-Origin Resource Sharing)** aktif edilir
- Farklı domain'lerden (örn: localhost:3000 → localhost:5000) API çağrılarına izin verir
- Frontend ve backend farklı portlarda çalışıyorsa gerekli

#### `analyzer = None`
- **Lazy Loading Pattern**: Analyzer sadece gerektiğinde yüklenir
- İlk analiz isteğinde yüklenir (performans için)
- Global değişken olarak saklanır (her request'te yeniden yüklenmez)

#### `jenkins_clients = {}`
- **Session Yönetimi**: Her kullanıcı için ayrı Jenkins client saklanır
- Key: `session_id` (IP + URL kombinasyonu)
- Value: `{ 'client': JenkinsClient, 'url': str, 'connected_at': datetime }`
- Multi-user desteği için kullanılır

---

## 3. Yardımcı Fonksiyonlar

### `get_analyzer()` - Lazy Loading

```python
def get_analyzer():
    """Analyzer'ı lazy load et"""
    global analyzer
    if analyzer is None:
        print("[FLASK] Analyzer başlatılıyor...")
        analyzer = LogAnalyzer()
    return analyzer
```

### Açıklama:

**Lazy Loading Pattern:**
- Analyzer sadece ilk kullanımda yüklenir
- Model dosyaları büyük olduğu için (BERT, XGBoost) başlangıçta yüklenmez
- İlk analiz isteğinde yüklenir, sonraki isteklerde aynı instance kullanılır

**Neden Lazy Loading?**
- ✅ Uygulama başlatma süresi kısalır
- ✅ Gereksiz kaynak kullanımı önlenir
- ✅ Sadece analiz yapılacaksa model yüklenir

**Akış:**
1. İlk `/api/analyze` isteği → `analyzer = None` → `LogAnalyzer()` oluşturulur
2. İkinci `/api/analyze` isteği → `analyzer != None` → Mevcut instance kullanılır

---

## 4. Route'lar (Sayfa Yükleme)

### 4.1 Ana Sayfa Route'u

```python
@app.route('/')
def index():
    """Ana sayfa"""
    return render_template('index.html', page='home')
```

### Açıklama:

**`@app.route('/')`**
- **Decorator**: Flask route tanımlama
- **Path**: `/` (root path)
- **Method**: GET (varsayılan)

**`render_template('index.html', page='home')`**
- `templates/index.html` dosyasını render eder
- `page='home'` parametresi template'e gönderilir (şu an kullanılmıyor)

**Kullanım:**
- Tarayıcıda `http://localhost:5000/` açıldığında `index.html` gösterilir

---

### 4.2 Template Yükleme Route'u (AJAX için)

```python
@app.route('/templates/<path:template_name>')
def load_template(template_name):
    """Template dosyalarını serve et (AJAX için)"""
    try:
        template_path = os.path.join('templates', template_name)
        print(f"[DEBUG] Template yükleniyor: {template_path}")
        
        if not os.path.exists(template_path):
            print(f"[ERROR] Template bulunamadı: {template_path}")
            return jsonify({'error': f'Template bulunamadı: {template_name}'}), 404
        
        with open(template_path, 'r', encoding='utf-8') as f:
            content = f.read()
            # Replace Flask template syntax with static paths
            content = content.replace('{{ url_for(\'static\', filename=', '/static/')
            content = content.replace(') }}', '')
            # Return with proper content type
            response = app.response_class(
                response=content,
                status=200,
                mimetype='text/html'
            )
            print(f"[DEBUG] Template başarıyla yüklendi: {template_name}")
            return response
    except Exception as e:
        print(f"[ERROR] Template yükleme hatası: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500
```

### Açıklama:

**`@app.route('/templates/<path:template_name>')`**
- **Dynamic Route**: `<path:template_name>` herhangi bir path'i yakalar
- Örnek: `/templates/job_list.html` → `template_name = 'job_list.html'`

**Neden Bu Route Gerekli?**
- Frontend SPA (Single Page Application) mantığıyla çalışıyor
- Sayfa geçişleri AJAX ile yapılıyor
- JavaScript `fetch('/templates/job_list.html')` ile HTML içeriği çekiyor

**İşlem Adımları:**
1. **Template Path Oluşturma**: `os.path.join('templates', template_name)`
2. **Dosya Kontrolü**: `os.path.exists()` ile dosya var mı kontrol edilir
3. **Dosya Okuma**: UTF-8 encoding ile okunur
4. **Flask Syntax Temizleme**: `{{ url_for(...) }}` → `/static/` dönüştürülür
   - Neden? AJAX ile yüklenen HTML'de Flask template syntax çalışmaz
5. **Response Oluşturma**: `mimetype='text/html'` ile HTML olarak döndürülür

**Hata Yönetimi:**
- Dosya yoksa → 404 error
- Okuma hatası → 500 error + traceback

**Örnek Kullanım:**
```javascript
// Frontend'den
fetch('/templates/job_list.html')
  .then(response => response.text())
  .then(html => {
    document.querySelector('.content-wrapper').innerHTML = html;
  });
```

---

## 5. API Endpoint'leri

### 5.1 Log Analizi Endpoint'i

```python
@app.route('/api/analyze', methods=['POST'])
def analyze_log():
    """Log analiz endpoint'i"""
    try:
        data = request.json
        log_content = data.get('log_content', '')
        
        if not log_content:
            return jsonify({
                'success': False,
                'error': 'Log içeriği boş'
            }), 400
        
        # Analiz yap
        analyzer = get_analyzer()
        results = analyzer.analyze_log(log_content)
        
        # Timestamp ekle
        results['analyzed_at'] = datetime.now().isoformat()
        
        return jsonify({
            'success': True,
            'results': results
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
```

### Açıklama:

**`@app.route('/api/analyze', methods=['POST'])`**
- **Path**: `/api/analyze`
- **Method**: POST (veri gönderme)

**Request Format:**
```json
{
  "log_content": "Jenkins build log metni..."
}
```

**İşlem Adımları:**
1. **Request Verisi Alma**: `request.json` ile JSON body okunur
2. **Log İçeriği Çıkarma**: `data.get('log_content', '')`
3. **Validasyon**: Log içeriği boşsa 400 error döndürülür
4. **Analyzer Yükleme**: `get_analyzer()` ile lazy loading
5. **Analiz Yapma**: `analyzer.analyze_log(log_content)` çağrılır
6. **Timestamp Ekleme**: Analiz zamanı eklenir
7. **Response Döndürme**: JSON formatında sonuç

**Response Format (Başarılı):**
```json
{
  "success": true,
  "results": {
    "status": "FAILURE",
    "category": "Compilation Error",
    "confidence": 0.95,
    "recommendations": ["...", "..."],
    "analyzed_at": "2026-01-04T17:20:48"
  }
}
```

**Response Format (Hata):**
```json
{
  "success": false,
  "error": "Hata mesajı"
}
```

**Hata Yönetimi:**
- Try-except ile tüm hatalar yakalanır
- 500 error ile genel hata döndürülür

---

### 5.2 Jenkins Bağlantı Endpoint'i

```python
@app.route('/api/jenkins/connect', methods=['POST'])
def jenkins_connect():
    """Jenkins bağlantı endpoint'i"""
    try:
        data = request.json
        jenkins_url = data.get('jenkins_url', '')
        username = data.get('username', '')
        api_token = data.get('api_token', '')
        password = data.get('password', '')
        
        if not jenkins_url or not username:
            return jsonify({
                'success': False,
                'error': 'Jenkins URL ve kullanıcı adı gerekli'
            }), 400
        
        # Client oluştur
        if api_token:
            client = JenkinsClient(jenkins_url, username, api_token)
        elif password:
            client = JenkinsClient(jenkins_url, username, password)
        else:
            return jsonify({
                'success': False,
                'error': 'API Token veya şifre gerekli'
            }), 400
        
        # Bağlantıyı test et
        test_result = client.test_connection()
        
        if test_result['success']:
            # Session ID oluştur (basit bir yaklaşım)
            session_id = request.remote_addr + jenkins_url
            jenkins_clients[session_id] = {
                'client': client,
                'url': jenkins_url,
                'connected_at': datetime.now().isoformat()
            }
            
            return jsonify({
                'success': True,
                'session_id': session_id,
                'jenkins_version': test_result.get('jenkins_version', 'Unknown')
            })
        else:
            return jsonify({
                'success': False,
                'error': test_result.get('message', 'Bağlantı başarısız')
            }), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
```

### Açıklama:

**Request Format:**
```json
{
  "jenkins_url": "https://jenkins.example.com",
  "username": "admin",
  "api_token": "abc123..." // veya "password": "secret"
}
```

**İşlem Adımları:**
1. **Veri Alma**: URL, username, api_token/password alınır
2. **Validasyon**: URL ve username zorunlu
3. **Client Oluşturma**: API token varsa token, yoksa password kullanılır
4. **Bağlantı Testi**: `client.test_connection()` ile Jenkins'e bağlanılır
5. **Session Oluşturma**: Başarılıysa session_id oluşturulur ve `jenkins_clients` dict'ine eklenir
6. **Response**: Session ID ve Jenkins versiyonu döndürülür

**Session ID Oluşturma:**
```python
session_id = request.remote_addr + jenkins_url
```
- **Basit Yaklaşım**: IP + URL kombinasyonu
- **Sorun**: Aynı IP'den farklı kullanıcılar aynı session'ı paylaşır
- **Çözüm**: Production'da gerçek session yönetimi (Flask-Session, JWT) kullanılmalı

**Session Saklama:**
```python
jenkins_clients[session_id] = {
    'client': client,           # JenkinsClient instance
    'url': jenkins_url,         # Jenkins URL
    'connected_at': datetime...  # Bağlantı zamanı
}
```

**Response Format:**
```json
{
  "success": true,
  "session_id": "192.168.1.1https://jenkins.example.com",
  "jenkins_version": "2.400"
}
```

---

### 5.3 Jenkins Job Listesi Endpoint'i

```python
@app.route('/api/jenkins/jobs', methods=['GET'])
def jenkins_jobs():
    """Jenkins job listesi"""
    try:
        session_id = request.args.get('session_id')
        
        if not session_id or session_id not in jenkins_clients:
            return jsonify({
                'success': False,
                'error': 'Jenkins bağlantısı bulunamadı'
            }), 401
        
        client = jenkins_clients[session_id]['client']
        jobs = client.get_jobs()
        
        return jsonify({
            'success': True,
            'jobs': jobs
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
```

### Açıklama:

**`@app.route('/api/jenkins/jobs', methods=['GET'])`**
- **Method**: GET (veri çekme)
- **Query Parameter**: `session_id` (URL'de: `?session_id=...`)

**Request Format:**
```
GET /api/jenkins/jobs?session_id=192.168.1.1https://jenkins.example.com
```

**İşlem Adımları:**
1. **Session ID Alma**: `request.args.get('session_id')` ile query parameter okunur
2. **Session Kontrolü**: Session ID `jenkins_clients` dict'inde var mı kontrol edilir
3. **Client Alma**: Session'dan `JenkinsClient` instance'ı alınır
4. **Job Listesi Çekme**: `client.get_jobs()` ile Jenkins'ten job listesi alınır
5. **Response**: Job listesi JSON olarak döndürülür

**Response Format:**
```json
{
  "success": true,
  "jobs": [
    {
      "name": "my-job",
      "url": "https://jenkins.example.com/job/my-job/",
      "color": "blue"
    },
    ...
  ]
}
```

**Hata Durumları:**
- Session yoksa → 401 Unauthorized
- Jenkins API hatası → 500 Internal Server Error

---

### 5.4 Jenkins Build Listesi Endpoint'i

```python
@app.route('/api/jenkins/builds', methods=['GET'])
def jenkins_builds():
    """Jenkins build listesi"""
    try:
        session_id = request.args.get('session_id')
        job_name = request.args.get('job_name')
        limit = int(request.args.get('limit', 20))
        
        if not session_id or session_id not in jenkins_clients:
            return jsonify({
                'success': False,
                'error': 'Jenkins bağlantısı bulunamadı'
            }), 401
        
        if not job_name:
            return jsonify({
                'success': False,
                'error': 'Job adı gerekli'
            }), 400
        
        client = jenkins_clients[session_id]['client']
        builds = client.get_builds(job_name, limit=limit)
        
        return jsonify({
            'success': True,
            'builds': builds
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
```

### Açıklama:

**Request Format:**
```
GET /api/jenkins/builds?session_id=...&job_name=my-job&limit=20
```

**Query Parameters:**
- `session_id`: Zorunlu (Jenkins bağlantısı)
- `job_name`: Zorunlu (hangi job'un build'leri)
- `limit`: Opsiyonel (varsayılan: 20)

**İşlem Adımları:**
1. **Parametreler Alma**: session_id, job_name, limit
2. **Validasyon**: Session ve job_name kontrolü
3. **Build Listesi Çekme**: `client.get_builds(job_name, limit=limit)`
4. **Response**: Build listesi döndürülür

**Response Format:**
```json
{
  "success": true,
  "builds": [
    {
      "number": 123,
      "url": "https://jenkins.example.com/job/my-job/123/",
      "result": "SUCCESS",
      "timestamp": 1234567890
    },
    ...
  ]
}
```

---

### 5.5 Jenkins Log Endpoint'i

```python
@app.route('/api/jenkins/log', methods=['GET'])
def jenkins_log():
    """Jenkins build log"""
    try:
        session_id = request.args.get('session_id')
        job_name = request.args.get('job_name')
        build_number = int(request.args.get('build_number'))
        
        if not session_id or session_id not in jenkins_clients:
            return jsonify({
                'success': False,
                'error': 'Jenkins bağlantısı bulunamadı'
            }), 401
        
        if not job_name or not build_number:
            return jsonify({
                'success': False,
                'error': 'Job adı ve build numarası gerekli'
            }), 400
        
        client = jenkins_clients[session_id]['client']
        log_content = client.get_build_log(job_name, build_number)
        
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
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
```

### Açıklama:

**Request Format:**
```
GET /api/jenkins/log?session_id=...&job_name=my-job&build_number=123
```

**İşlem Adımları:**
1. **Parametreler Alma**: session_id, job_name, build_number
2. **Validasyon**: Tüm parametreler kontrol edilir
3. **Log Çekme**: `client.get_build_log(job_name, build_number)`
4. **Response**: Log içeriği döndürülür

**Response Format:**
```json
{
  "success": true,
  "log_content": "Jenkins build log metni..."
}
```

**Hata Durumları:**
- Log bulunamazsa → 404 Not Found
- Session yoksa → 401 Unauthorized

---

### 5.6 Toplu Analiz Endpoint'i

```python
@app.route('/api/batch/analyze', methods=['POST'])
def batch_analyze():
    """Toplu analiz endpoint'i"""
    try:
        data = request.json
        logs = data.get('logs', [])  # [{log_content, build_number, build_date}, ...]
        
        if not logs:
            return jsonify({
                'success': False,
                'error': 'Log listesi boş'
            }), 400
        
        analyzer = get_analyzer()
        results = []
        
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
        
        return jsonify({
            'success': True,
            'results': results
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
```

### Açıklama:

**Request Format:**
```json
{
  "logs": [
    {
      "log_content": "Log metni 1...",
      "build_number": 123,
      "build_date": "2026-01-04",
      "build_result": "FAILURE"
    },
    {
      "log_content": "Log metni 2...",
      "build_number": 124,
      "build_date": "2026-01-04",
      "build_result": "SUCCESS"
    }
  ]
}
```

**İşlem Adımları:**
1. **Log Listesi Alma**: `data.get('logs', [])`
2. **Validasyon**: Liste boş mu kontrol edilir
3. **Analyzer Yükleme**: `get_analyzer()` ile lazy loading
4. **Döngü**: Her log için:
   - `analyzer.analyze_log(log_content)` çağrılır
   - Sonuçlar birleştirilir
5. **Response**: Tüm sonuçlar döndürülür

**Response Format:**
```json
{
  "success": true,
  "results": [
    {
      "build_number": 123,
      "build_date": "2026-01-04",
      "build_result": "FAILURE",
      "status": "FAILURE",
      "category": "Compilation Error",
      "confidence": 0.95,
      "total_errors": 5
    },
    ...
  ]
}
```

**Performans Notu:**
- Çok sayıda log için uzun sürebilir
- Production'da async processing (Celery, Background tasks) kullanılmalı

---

### 5.7 CSV Export Endpoint'i

```python
@app.route('/api/export/csv', methods=['POST'])
def export_csv():
    """CSV export endpoint'i"""
    try:
        data = request.json
        results = data.get('results', [])
        
        if not results:
            return jsonify({
                'success': False,
                'error': 'Export edilecek veri yok'
            }), 400
        
        df = pd.DataFrame(results)
        csv_buffer = io.StringIO()
        df.to_csv(csv_buffer, index=False, encoding='utf-8-sig')
        csv_buffer.seek(0)
        
        return send_file(
            io.BytesIO(csv_buffer.getvalue().encode('utf-8-sig')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'jenkins_analysis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        )
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
```

### Açıklama:

**Request Format:**
```json
{
  "results": [
    { "status": "FAILURE", "category": "Compilation Error", ... },
    ...
  ]
}
```

**İşlem Adımları:**
1. **Veri Alma**: `results` listesi alınır
2. **DataFrame Oluşturma**: Pandas DataFrame'e dönüştürülür
3. **CSV Oluşturma**: `df.to_csv()` ile CSV string oluşturulur
4. **Encoding**: UTF-8-SIG (BOM ile, Excel'de Türkçe karakter desteği)
5. **Dosya Gönderme**: `send_file()` ile CSV dosyası indirilir

**Response:**
- **Content-Type**: `text/csv`
- **Content-Disposition**: `attachment; filename=jenkins_analysis_20260104_172048.csv`
- **Body**: CSV dosya içeriği

**Kullanım:**
```javascript
// Frontend'den
fetch('/api/export/csv', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ results: [...] })
})
.then(response => response.blob())
.then(blob => {
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = 'analysis.csv';
  a.click();
});
```

---

### 5.8 Static Dosyalar Endpoint'i

```python
@app.route('/static/<path:filename>')
def static_files(filename):
    """Static dosyaları serve et"""
    return send_file(f'static/{filename}')
```

### Açıklama:

**`@app.route('/static/<path:filename>')`**
- **Path**: `/static/css/style.css`, `/static/js/main.js`, vb.
- **Method**: GET (varsayılan)

**İşlev:**
- Static dosyaları (CSS, JS, images) serve eder
- Flask'ın varsayılan static file serving'i yerine manuel route

**Not:** Flask'ın varsayılan `static_folder` parametresi de kullanılabilir, bu route opsiyonel.

---

## 6. Uygulama Başlatma

```python
if __name__ == '__main__':
    # Templates ve static klasörlerini kontrol et
    if not os.path.exists('templates'):
        os.makedirs('templates')
    if not os.path.exists('static'):
        os.makedirs('static')
    if not os.path.exists('static/css'):
        os.makedirs('static/css')
    if not os.path.exists('static/js'):
        os.makedirs('static/js')
    
    print("=" * 60)
    print("🚀 Jenkins Log Analyzer AI - HTML Versiyonu")
    print("=" * 60)
    print("📍 Uygulama çalışıyor: http://localhost:5000")
    print("=" * 60)
    
    app.run(debug=True, host='0.0.0.0', port=5000)
```

### Açıklama:

**`if __name__ == '__main__':`**
- Script doğrudan çalıştırıldığında (import edilmediğinde) çalışır
- Production'da genellikle `gunicorn` veya `uwsgi` kullanılır

**Klasör Kontrolü:**
- `templates/`, `static/`, `static/css/`, `static/js/` klasörleri yoksa oluşturulur
- İlk çalıştırmada gerekli

**`app.run(debug=True, host='0.0.0.0', port=5000)`**
- **debug=True**: Development modu (auto-reload, detailed errors)
- **host='0.0.0.0'**: Tüm network interface'lerinden erişilebilir
- **port=5000**: Port numarası

**Production Notları:**
- `debug=False` olmalı
- `gunicorn` veya `uwsgi` kullanılmalı
- HTTPS kullanılmalı
- Environment variables ile config yönetilmeli

---

## 📊 Özet: Endpoint'ler ve Kullanımları

| Endpoint | Method | Açıklama |
|----------|--------|----------|
| `/` | GET | Ana sayfa (index.html) |
| `/templates/<path>` | GET | Template dosyaları (AJAX) |
| `/api/analyze` | POST | Tek log analizi |
| `/api/jenkins/connect` | POST | Jenkins bağlantısı |
| `/api/jenkins/jobs` | GET | Job listesi |
| `/api/jenkins/builds` | GET | Build listesi |
| `/api/jenkins/log` | GET | Build log'u |
| `/api/batch/analyze` | POST | Toplu analiz |
| `/api/export/csv` | POST | CSV export |
| `/static/<path>` | GET | Static dosyalar |

---

## 🔍 Önemli Notlar

1. **Lazy Loading**: Analyzer sadece gerektiğinde yüklenir
2. **Session Yönetimi**: Basit IP+URL yaklaşımı, production'da geliştirilmeli
3. **Error Handling**: Tüm endpoint'lerde try-except kullanılır
4. **CORS**: Farklı domain'lerden istek kabul edilir
5. **Debug Mode**: Development için aktif, production'da kapatılmalı

---

**Son Güncelleme:** 2026-01-04

