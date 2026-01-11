# JenkinsClient Fonksiyonları - Detaylı Açıklama

Bu dokümantasyon, `src/jenkins_client.py` dosyasındaki `JenkinsClient` sınıfının tüm fonksiyonlarını adım adım açıklar.

---

## 📋 İçindekiler

1. [Genel Bakış](#genel-bakış)
2. [Başlatma ve Yapılandırma](#başlatma-ve-yapılandırma)
3. [Bağlantı Testi](#bağlantı-testi)
4. [Job İşlemleri](#job-işlemleri)
5. [Build İşlemleri](#build-işlemleri)
6. [Log İşlemleri](#log-işlemleri)
7. [Build Tetikleme](#build-tetikleme)
8. [Hata Yönetimi](#hata-yönetimi)

---

## 🎯 Genel Bakış

**JenkinsClient** sınıfı, Jenkins sunucusuna REST API üzerinden bağlanarak çeşitli işlemler yapmayı sağlar:
- Jenkins bağlantısını test etme
- Job listelerini çekme
- Build bilgilerini alma
- Build log'larını indirme
- Build tetikleme
- Başarısız build'leri bulma

**Kullanılan Teknolojiler:**
- `requests` kütüphanesi (HTTP istekleri)
- Jenkins REST API
- Base64 encoding (authentication için)

---

## 🚀 Başlatma ve Yapılandırma

### 1. `__init__(self, jenkins_url: str, username: Optional[str] = None, api_token: Optional[str] = None)` - Constructor (Satır 15-31)

**Ne Zaman Çağrılır:**
- `JenkinsClient()` nesnesi oluşturulduğunda
- Flask backend'de `/api/jenkins/connect` endpoint'i çağrıldığında

**Ne İşe Yarar:**
- JenkinsClient nesnesini başlatır
- Jenkins sunucu URL'ini ve kimlik bilgilerini saklar
- HTTP session'ı hazırlar

**Parametreler:**
- `jenkins_url`: Jenkins sunucu URL'i (örn: `https://jenkins.example.com`)
- `username`: Jenkins kullanıcı adı (opsiyonel, authentication için)
- `api_token`: Jenkins API token (opsiyonel, authentication için)

**Çalışma Adımları:**

1. **URL Normalizasyonu:**
   ```python
   self.jenkins_url = jenkins_url.rstrip('/')
   ```
   - URL'in sonundaki `/` karakterini kaldırır
   - Örnek: `https://jenkins.com/` → `https://jenkins.com`

2. **Kimlik Bilgilerini Saklama:**
   ```python
   self.username = username
   self.api_token = api_token
   ```
   - Username ve API token'ı instance variable olarak saklar

3. **HTTP Session Oluşturma:**
   ```python
   self.session = requests.Session()
   ```
   - `requests.Session()` ile HTTP session oluşturur
   - Session, connection pooling ve cookie yönetimi sağlar
   - Her istek için yeni connection açmak yerine mevcut connection'ı kullanır (performans)

4. **Authentication Ayarlama:**
   ```python
   if username and api_token:
       self.session.auth = (username, api_token)
   ```
   - Eğer username ve api_token varsa, HTTP Basic Authentication ayarlar
   - `requests` kütüphanesi otomatik olarak Base64 encoding yapar
   - Format: `Authorization: Basic base64(username:api_token)`

**Örnek Kullanım:**
```python
# Authentication ile
client = JenkinsClient(
    jenkins_url="https://jenkins.example.com",
    username="admin",
    api_token="abc123xyz"
)

# Authentication olmadan (public Jenkins)
client = JenkinsClient(jenkins_url="https://jenkins.example.com")
```

**Önemli Notlar:**
- Authentication opsiyoneldir (public Jenkins için gerekmez)
- API token Jenkins web arayüzünden oluşturulur (User → Configure → API Token)
- Session, tüm isteklerde aynı authentication bilgilerini kullanır

---

## 🔌 Bağlantı Testi

### 2. `test_connection(self) -> Dict` - Bağlantı Testi (Satır 33-54)

**Ne Zaman Çağrılır:**
- Flask backend'de `/api/jenkins/connect` endpoint'i çağrıldığında
- Kullanıcı Jenkins bağlantısını test etmek istediğinde

**Ne İşe Yarar:**
- Jenkins sunucusuna bağlantıyı test eder
- Jenkins versiyonunu öğrenir
- Bağlantı başarılı mı kontrol eder

**Döndürdüğü Değer:**
- Dictionary:
  ```python
  {
      'success': True/False,
      'message': 'Bağlantı mesajı',
      'jenkins_version': '2.414.1' (başarılıysa),
      'status_code': 200 (hata varsa),
      'error': 'Hata mesajı' (hata varsa)
  }
  ```

**Çalışma Adımları:**

1. **API Endpoint'ine İstek:**
   ```python
   response = self.session.get(f"{self.jenkins_url}/api/json", timeout=10)
   ```
   - `/api/json` endpoint'ine GET isteği gönderir
   - Bu endpoint Jenkins'in temel bilgilerini döndürür
   - `timeout=10` → 10 saniye içinde yanıt gelmezse timeout hatası

2. **Başarılı Yanıt Kontrolü:**
   ```python
   if response.status_code == 200:
       return {
           'success': True,
           'message': 'Jenkins baglantisi basarili',
           'jenkins_version': response.json().get('jenkinsVersion', 'Unknown')
       }
   ```
   - HTTP 200 OK → Bağlantı başarılı
   - JSON response'dan `jenkinsVersion` bilgisini çıkarır
   - Başarı mesajı döndürür

3. **HTTP Hata Durumu:**
   ```python
   else:
       return {
           'success': False,
           'message': f'Baglanti hatasi: {response.status_code}',
           'status_code': response.status_code
       }
   ```
   - HTTP 200 dışında bir status code → Hata
   - Status code'u mesajda belirtir
   - Örnek: 401 (Unauthorized), 404 (Not Found), 500 (Server Error)

4. **Exception Handling:**
   ```python
   except requests.exceptions.RequestException as e:
       return {
           'success': False,
           'message': f'Baglanti hatasi: {str(e)}',
           'error': str(e)
       }
   ```
   - Network hatası, timeout, DNS hatası gibi durumları yakalar
   - Hata mesajını döndürür

**Örnek Senaryolar:**

**Başarılı Bağlantı:**
```python
client = JenkinsClient("https://jenkins.example.com", "admin", "token123")
result = client.test_connection()
# {
#     'success': True,
#     'message': 'Jenkins baglantisi basarili',
#     'jenkins_version': '2.414.1'
# }
```

**Hatalı URL:**
```python
client = JenkinsClient("https://yanlis-url.com")
result = client.test_connection()
# {
#     'success': False,
#     'message': 'Baglanti hatasi: Connection refused',
#     'error': 'Connection refused'
# }
```

**Yanlış Authentication:**
```python
client = JenkinsClient("https://jenkins.com", "yanlis_user", "yanlis_token")
result = client.test_connection()
# {
#     'success': False,
#     'message': 'Baglanti hatasi: 401',
#     'status_code': 401
# }
```

**Önemli Notlar:**
- Timeout 10 saniye (uzun süren bağlantıları engeller)
- `/api/json` endpoint'i authentication gerektirebilir
- Jenkins versiyonu bilgisi opsiyoneldir (response'da olmayabilir)

---

## 📋 Job İşlemleri

### 3. `get_jobs(self, folder: Optional[str] = None) -> List[Dict]` - Job Listesi (Satır 56-82)

**Ne Zaman Çağrılır:**
- Flask backend'de `/api/jenkins/jobs` endpoint'i çağrıldığında
- Kullanıcı Jenkins job'larını listelemek istediğinde

**Ne İşe Yarar:**
- Jenkins'teki tüm job'ları listeler
- Her job için isim, URL, durum ve health score bilgilerini getirir
- Folder içindeki job'ları da listeleyebilir

**Parametreler:**
- `folder`: Folder adı (opsiyonel, folder içindeki job'ları listelemek için)

**Döndürdüğü Değer:**
- List of Dict:
  ```python
  [
      {
          'name': 'my-job',
          'url': 'https://jenkins.com/job/my-job/',
          'status': 'blue',  # blue=success, red=failure, yellow=unstable, etc.
          'health_score': 100  # 0-100 arası
      },
      ...
  ]
  ```

**Çalışma Adımları:**

1. **URL Oluşturma:**
   ```python
   if folder:
       url = f"{self.jenkins_url}/job/{folder}/api/json?tree=jobs[name,url,color,healthReport[description,score]]"
   else:
       url = f"{self.jenkins_url}/api/json?tree=jobs[name,url,color,healthReport[description,score]]"
   ```
   - Folder varsa: `/job/{folder}/api/json`
   - Folder yoksa: `/api/json`
   - `tree` parametresi: Sadece gerekli alanları çeker (performans)
   - `jobs[name,url,color,healthReport[description,score]]` → Sadece bu alanlar

2. **API İsteği:**
   ```python
   response = self.session.get(url, timeout=30)
   ```
   - GET isteği gönderir
   - Timeout 30 saniye (çok sayıda job varsa uzun sürebilir)

3. **Response Parsing:**
   ```python
   if response.status_code == 200:
       data = response.json()
       jobs = []
       
       for job in data.get('jobs', []):
           jobs.append({
               'name': job.get('name'),
               'url': job.get('url'),
               'status': job.get('color', 'unknown'),
               'health_score': job.get('healthReport', [{}])[0].get('score', 0) if job.get('healthReport') else 0
           })
   ```
   - JSON response'u parse eder
   - Her job için gerekli bilgileri çıkarır:
     - `name`: Job adı
     - `url`: Job URL'i
     - `color`: Job durumu (blue=success, red=failure, yellow=unstable, aborted=gray)
     - `health_score`: Health report skoru (0-100)

4. **Hata Durumu:**
   ```python
   else:
       return []
   ```
   - HTTP 200 dışında → Boş liste döndürür

5. **Exception Handling:**
   ```python
   except Exception as e:
       print(f"Job listesi alinamadi: {e}")
       return []
   ```
   - Herhangi bir hata → Boş liste döndürür

**Örnek Senaryolar:**

**Tüm Job'ları Listeleme:**
```python
client = JenkinsClient("https://jenkins.com", "admin", "token")
jobs = client.get_jobs()
# [
#     {'name': 'build-job', 'url': '...', 'status': 'blue', 'health_score': 100},
#     {'name': 'test-job', 'url': '...', 'status': 'red', 'health_score': 50}
# ]
```

**Folder İçindeki Job'ları Listeleme:**
```python
jobs = client.get_jobs(folder="my-folder")
# Folder içindeki job'ları döndürür
```

**Jenkins Status Renkleri:**
- `blue`: Build başarılı (SUCCESS)
- `red`: Build başarısız (FAILURE)
- `yellow`: Build kararsız (UNSTABLE)
- `aborted`: Build iptal edildi (ABORTED)
- `disabled`: Job devre dışı
- `notbuilt`: Henüz build edilmemiş

**Önemli Notlar:**
- `tree` parametresi performans için önemli (tüm job detaylarını çekmez)
- Health score her job'da olmayabilir (default: 0)
- Folder desteği nested folder'ları destekler (`folder/subfolder`)

---

## 🔨 Build İşlemleri

### 4. `get_builds(self, job_name: str, folder: Optional[str] = None, limit: int = 50) -> List[Dict]` - Build Listesi (Satır 84-115)

**Ne Zaman Çağrılır:**
- Flask backend'de `/api/jenkins/builds/<job_name>` endpoint'i çağrıldığında
- Kullanıcı bir job'un build'lerini listelemek istediğinde

**Ne İşe Yarar:**
- Belirli bir job'un build'lerini listeler
- Her build için numara, durum, sonuç, timestamp, süre bilgilerini getirir
- Build sayısını limit ile sınırlayabilir

**Parametreler:**
- `job_name`: Job adı (zorunlu)
- `folder`: Folder adı (opsiyonel)
- `limit`: Maksimum build sayısı (default: 50)

**Döndürdüğü Değer:**
- List of Dict:
  ```python
  [
      {
          'number': 123,
          'status': 'SUCCESS',
          'result': 'SUCCESS',
          'timestamp': 1699123456789,
          'duration': 120000,  # milisaniye
          'url': 'https://jenkins.com/job/my-job/123/',
          'date': '2024-01-15 10:30:45'
      },
      ...
  ]
  ```

**Çalışma Adımları:**

1. **Job Path Oluşturma:**
   ```python
   if folder:
       job_path = f"job/{folder}/job/{job_name}"
   else:
       job_path = f"job/{job_name}"
   ```
   - Folder varsa: `job/{folder}/job/{job_name}`
   - Folder yoksa: `job/{job_name}`
   - Jenkins API path formatı

2. **API URL Oluşturma:**
   ```python
   url = f"{self.jenkins_url}/{job_path}/api/json?tree=builds[number,status,timestamp,result,duration,url]"
   ```
   - `tree` parametresi: Sadece gerekli build alanlarını çeker
   - `builds[number,status,timestamp,result,duration,url]` → Bu alanlar

3. **API İsteği:**
   ```python
   response = self.session.get(url, timeout=30)
   ```
   - GET isteği gönderir
   - Timeout 30 saniye

4. **Response Parsing:**
   ```python
   if response.status_code == 200:
       data = response.json()
       builds = []
       
       for build in data.get('builds', [])[:limit]:
           builds.append({
               'number': build.get('number'),
               'status': build.get('status', 'UNKNOWN'),
               'result': build.get('result', 'UNKNOWN'),
               'timestamp': build.get('timestamp', 0),
               'duration': build.get('duration', 0),
               'url': build.get('url'),
               'date': datetime.fromtimestamp(build.get('timestamp', 0) / 1000).strftime('%Y-%m-%d %H:%M:%S') if build.get('timestamp') else 'Unknown'
           })
   ```
   - JSON response'u parse eder
   - `[:limit]` ile build sayısını sınırlar
   - Her build için:
     - `number`: Build numarası
     - `status`: Build durumu (RUNNING, SUCCESS, FAILURE, etc.)
     - `result`: Build sonucu (SUCCESS, FAILURE, UNSTABLE, ABORTED, None)
     - `timestamp`: Unix timestamp (milisaniye)
     - `duration`: Build süresi (milisaniye)
     - `url`: Build URL'i
     - `date`: İnsan okunabilir tarih formatı

5. **Timestamp Dönüşümü:**
   ```python
   datetime.fromtimestamp(build.get('timestamp', 0) / 1000).strftime('%Y-%m-%d %H:%M:%S')
   ```
   - Unix timestamp (milisaniye) → Python datetime
   - `/1000` → Saniyeye çevirir
   - `strftime` → String formatına çevirir

**Örnek Senaryolar:**

**Job Build'lerini Listeleme:**
```python
client = JenkinsClient("https://jenkins.com", "admin", "token")
builds = client.get_builds("my-job", limit=10)
# [
#     {'number': 100, 'status': 'SUCCESS', 'result': 'SUCCESS', 'timestamp': ..., 'date': '2024-01-15 10:30:45'},
#     {'number': 99, 'status': 'FAILURE', 'result': 'FAILURE', 'timestamp': ..., 'date': '2024-01-14 09:20:30'}
# ]
```

**Folder İçindeki Job Build'leri:**
```python
builds = client.get_builds("my-job", folder="my-folder")
```

**Build Status vs Result:**
- `status`: Build'in şu anki durumu (RUNNING, SUCCESS, FAILURE, etc.)
- `result`: Build'in final sonucu (SUCCESS, FAILURE, UNSTABLE, ABORTED, None)
- Build çalışırken `status='RUNNING'`, `result=None`
- Build bitince `status='SUCCESS'`, `result='SUCCESS'`

**Önemli Notlar:**
- `limit` parametresi performans için önemli (çok sayıda build varsa)
- Timestamp milisaniye cinsinden (Python `datetime` saniye bekler)
- `result` None olabilir (build henüz bitmemişse)

---

### 5. `get_build_info(self, job_name: str, build_number: int, folder: Optional[str] = None) -> Optional[Dict]` - Build Bilgileri (Satır 137-164)

**Ne Zaman Çağrılır:**
- Flask backend'de build detayları gösterilirken
- Kullanıcı belirli bir build'in detaylarını görmek istediğinde

**Ne İşe Yarar:**
- Belirli bir build'in detaylı bilgilerini getirir
- Build durumu, sonucu, süresi, URL'i gibi bilgileri döndürür

**Parametreler:**
- `job_name`: Job adı (zorunlu)
- `build_number`: Build numarası (zorunlu)
- `folder`: Folder adı (opsiyonel)

**Döndürdüğü Değer:**
- Dictionary (başarılıysa):
  ```python
  {
      'number': 123,
      'result': 'SUCCESS',
      'status': 'SUCCESS',
      'timestamp': 1699123456789,
      'duration': 120000,
      'building': False,
      'url': 'https://jenkins.com/job/my-job/123/',
      'date': '2024-01-15 10:30:45'
  }
  ```
- `None` (başarısızsa)

**Çalışma Adımları:**

1. **Job Path Oluşturma:**
   ```python
   if folder:
       job_path = f"job/{folder}/job/{job_name}"
   else:
       job_path = f"job/{job_name}"
   ```

2. **API URL:**
   ```python
   url = f"{self.jenkins_url}/{job_path}/{build_number}/api/json"
   ```
   - Build-specific API endpoint: `/{job_path}/{build_number}/api/json`
   - Bu endpoint build'in tüm bilgilerini döndürür

3. **API İsteği:**
   ```python
   response = self.session.get(url, timeout=30)
   ```

4. **Response Parsing:**
   ```python
   if response.status_code == 200:
       data = response.json()
       return {
           'number': data.get('number'),
           'result': data.get('result', 'UNKNOWN'),
           'status': data.get('status', 'UNKNOWN'),
           'timestamp': data.get('timestamp', 0),
           'duration': data.get('duration', 0),
           'building': data.get('building', False),
           'url': data.get('url'),
           'date': datetime.fromtimestamp(data.get('timestamp', 0) / 1000).strftime('%Y-%m-%d %H:%M:%S') if data.get('timestamp') else 'Unknown'
       }
   ```
   - JSON response'dan build bilgilerini çıkarır
   - `building`: Build şu anda çalışıyor mu? (True/False)

5. **Hata Durumu:**
   ```python
   else:
       return None
   ```

**Örnek Senaryolar:**

**Build Bilgilerini Alma:**
```python
client = JenkinsClient("https://jenkins.com", "admin", "token")
build_info = client.get_build_info("my-job", 123)
# {
#     'number': 123,
#     'result': 'SUCCESS',
#     'status': 'SUCCESS',
#     'building': False,
#     'duration': 120000,
#     'date': '2024-01-15 10:30:45'
# }
```

**Çalışan Build:**
```python
build_info = client.get_build_info("my-job", 124)
# {
#     'number': 124,
#     'result': None,  # Henüz bitmedi
#     'status': 'RUNNING',
#     'building': True,  # Hala çalışıyor
#     'duration': 50000  # Şu ana kadar geçen süre
# }
```

**Önemli Notlar:**
- `get_builds()` ile `get_build_info()` farkı:
  - `get_builds()`: Tüm build'leri listeler (özet bilgi)
  - `get_build_info()`: Tek bir build'in detaylı bilgilerini getirir
- `building` field'ı build'in şu anda çalışıp çalışmadığını gösterir
- Build çalışırken `result=None` olabilir

---

## 📄 Log İşlemleri

### 6. `get_build_log(self, job_name: str, build_number: int, folder: Optional[str] = None) -> Optional[str]` - Build Log'u (Satır 117-135)

**Ne Zaman Çağrılır:**
- Flask backend'de `/api/jenkins/log/<job_name>/<build_number>` endpoint'i çağrıldığında
- Kullanıcı bir build'in log'unu görmek istediğinde
- Log analizi yapılırken

**Ne İşe Yarar:**
- Belirli bir build'in console log'unu indirir
- Log metnini string olarak döndürür
- Bu log daha sonra `LogAnalyzer` ile analiz edilir

**Parametreler:**
- `job_name`: Job adı (zorunlu)
- `build_number`: Build numarası (zorunlu)
- `folder`: Folder adı (opsiyonel)

**Döndürdüğü Değer:**
- `str`: Build log metni (başarılıysa)
- `None`: Log alınamazsa

**Çalışma Adımları:**

1. **Job Path Oluşturma:**
   ```python
   if folder:
       job_path = f"job/{folder}/job/{job_name}"
   else:
       job_path = f"job/{job_name}"
   ```

2. **Log URL:**
   ```python
   url = f"{self.jenkins_url}/{job_path}/{build_number}/consoleText"
   ```
   - `/consoleText` endpoint'i build'in console log'unu döndürür
   - Bu endpoint plain text döndürür (JSON değil)

3. **API İsteği:**
   ```python
   response = self.session.get(url, timeout=60)
   ```
   - Timeout 60 saniye (log'lar büyük olabilir)
   - `response.text` → Plain text içeriği

4. **Response Kontrolü:**
   ```python
   if response.status_code == 200:
       return response.text
   else:
       print(f"Log alinamadi: {response.status_code}")
       return None
   ```
   - HTTP 200 → Log metnini döndürür
   - Diğer durumlar → `None` döndürür

5. **Exception Handling:**
   ```python
   except Exception as e:
       print(f"Log cekme hatasi: {e}")
       return None
   ```

**Örnek Senaryolar:**

**Build Log'unu İndirme:**
```python
client = JenkinsClient("https://jenkins.com", "admin", "token")
log = client.get_build_log("my-job", 123)
# "Started by user admin\nBuilding in workspace /var/jenkins/workspace/my-job\n..."
```

**Log Analizi:**
```python
log = client.get_build_log("my-job", 123)
if log:
    analyzer = LogAnalyzer()
    result = analyzer.analyze_log(log)
    # Log analiz edilir
```

**Büyük Log'lar:**
- Bazı build log'ları çok büyük olabilir (MB'lar)
- Timeout 60 saniye yeterli olmalı
- Memory kullanımına dikkat edilmeli

**Önemli Notlar:**
- `/consoleText` endpoint'i plain text döndürür
- Log'lar ANSI escape kodları içerebilir (renkli output)
- `LogAnalyzer._clean_log()` bu kodları temizler
- Log'lar büyük olabilir, memory kullanımına dikkat

---

## 🚀 Build Tetikleme

### 7. `trigger_build(self, job_name: str, folder: Optional[str] = None, parameters: Optional[Dict] = None) -> bool` - Build Tetikleme (Satır 166-184)

**Ne Zaman Çağrılır:**
- Flask backend'de build tetikleme endpoint'i çağrıldığında
- Kullanıcı bir job'u manuel olarak çalıştırmak istediğinde

**Ne İşe Yarar:**
- Belirli bir job'u tetikler (build başlatır)
- Parametreli build'leri de destekler
- Build'in başlatılıp başlatılmadığını döndürür

**Parametreler:**
- `job_name`: Job adı (zorunlu)
- `folder`: Folder adı (opsiyonel)
- `parameters`: Build parametreleri (opsiyonel, parametreli build için)

**Döndürdüğü Değer:**
- `bool`: `True` (başarılıysa), `False` (başarısızsa)

**Çalışma Adımları:**

1. **Job Path Oluşturma:**
   ```python
   if folder:
       job_path = f"job/{folder}/job/{job_name}"
   else:
       job_path = f"job/{job_name}"
   ```

2. **URL ve Method Seçimi:**
   ```python
   if parameters:
       url = f"{self.jenkins_url}/{job_path}/buildWithParameters"
       response = self.session.post(url, data=parameters, timeout=30)
   else:
       url = f"{self.jenkins_url}/{job_path}/build"
       response = self.session.post(url, timeout=30)
   ```
   - Parametreler varsa: `/buildWithParameters` endpoint'i
   - Parametreler yoksa: `/build` endpoint'i
   - Her ikisi de POST isteği

3. **Success Kontrolü:**
   ```python
   return response.status_code in [200, 201]
   ```
   - HTTP 200 veya 201 → Başarılı
   - Diğer durumlar → Başarısız

**Örnek Senaryolar:**

**Basit Build Tetikleme:**
```python
client = JenkinsClient("https://jenkins.com", "admin", "token")
success = client.trigger_build("my-job")
# True → Build başlatıldı
```

**Parametreli Build Tetikleme:**
```python
parameters = {
    'BRANCH': 'main',
    'ENVIRONMENT': 'production'
}
success = client.trigger_build("my-job", parameters=parameters)
# True → Parametreli build başlatıldı
```

**Folder İçindeki Job:**
```python
success = client.trigger_build("my-job", folder="my-folder")
```

**Önemli Notlar:**
- Build tetikleme asenkron bir işlemdir (build hemen başlamaz)
- HTTP 200/201 döndüğünde build kuyruğa eklenir
- Build'in gerçek durumunu kontrol etmek için `get_build_info()` kullanılmalı
- Parametreli build'ler için job'un parametreleri tanımlı olmalı

---

## ❌ Hata Yönetimi

### 8. `get_failed_builds(self, job_name: Optional[str] = None, limit: int = 100) -> List[Dict]` - Başarısız Build'ler (Satır 186-203)

**Ne Zaman Çağrılır:**
- Flask backend'de başarısız build'leri listelemek için
- Kullanıcı başarısız build'leri görmek istediğinde

**Ne İşe Yarar:**
- Başarısız build'leri bulur (FAILURE, UNSTABLE, ABORTED)
- Belirli bir job için veya tüm job'lar için çalışabilir
- Build sayısını limit ile sınırlayabilir

**Parametreler:**
- `job_name`: Job adı (opsiyonel, belirtilmezse tüm job'lar kontrol edilir)
- `limit`: Maksimum build sayısı (default: 100)

**Döndürdüğü Değer:**
- List of Dict:
  ```python
  [
      {
          'number': 123,
          'result': 'FAILURE',
          'job_name': 'my-job',  # Tüm job'lar için
          ...
      },
      ...
  ]
  ```

**Çalışma Adımları:**

1. **Job-Specific veya All Jobs:**
   ```python
   if job_name:
       builds = self.get_builds(job_name, limit=limit)
   else:
       # Tüm job'lardan başarısız build'leri bul
       jobs = self.get_jobs()
       builds = []
       for job in jobs[:10]:  # İlk 10 job'u kontrol et
           job_builds = self.get_builds(job['name'], limit=20)
           builds.extend([{**b, 'job_name': job['name']} for b in job_builds if b.get('result') in ['FAILURE', 'UNSTABLE', 'ABORTED']])
   ```
   - `job_name` varsa: Sadece o job'un build'lerini kontrol et
   - `job_name` yoksa: Tüm job'ları kontrol et (ilk 10 job)

2. **Başarısız Build Filtreleme:**
   ```python
   failed_builds = [b for b in builds if b.get('result') in ['FAILURE', 'UNSTABLE', 'ABORTED']]
   ```
   - `result` field'ına göre filtrele
   - FAILURE, UNSTABLE, ABORTED → Başarısız

3. **Limit Uygulama:**
   ```python
   return failed_builds[:limit]
   ```
   - İlk `limit` kadar build'i döndür

**Örnek Senaryolar:**

**Belirli Job'un Başarısız Build'leri:**
```python
client = JenkinsClient("https://jenkins.com", "admin", "token")
failed = client.get_failed_builds("my-job", limit=10)
# [
#     {'number': 123, 'result': 'FAILURE', ...},
#     {'number': 122, 'result': 'UNSTABLE', ...}
# ]
```

**Tüm Job'ların Başarısız Build'leri:**
```python
failed = client.get_failed_builds(limit=50)
# [
#     {'number': 123, 'result': 'FAILURE', 'job_name': 'job1', ...},
#     {'number': 456, 'result': 'ABORTED', 'job_name': 'job2', ...}
# ]
```

**Önemli Notlar:**
- Tüm job'lar için sadece ilk 10 job kontrol edilir (performans)
- Her job için maksimum 20 build kontrol edilir
- `job_name` field'ı sadece tüm job'lar modunda eklenir
- FAILURE, UNSTABLE, ABORTED → Başarısız sayılır

---

## 📊 Fonksiyon Çağrı Sırası

### Normal Kullanım Akışı:

```
1. JenkinsClient() oluştur
   └─ __init__() → Session ve authentication ayarlanır

2. Bağlantıyı test et
   └─ test_connection() → Jenkins erişilebilir mi?

3. Job'ları listele
   └─ get_jobs() → Tüm job'ları gör

4. Bir job'un build'lerini listele
   └─ get_builds(job_name) → Build listesi

5. Bir build'in log'unu indir
   └─ get_build_log(job_name, build_number) → Log metni

6. Log'u analiz et
   └─ LogAnalyzer.analyze_log(log) → Analiz sonucu
```

### Build Tetikleme Akışı:

```
1. JenkinsClient() oluştur

2. Build tetikle
   └─ trigger_build(job_name, parameters) → Build başlatılır

3. Build durumunu kontrol et
   └─ get_build_info(job_name, build_number) → Build durumu

4. Build bitince log'u indir
   └─ get_build_log(job_name, build_number) → Log metni
```

---

## 🔑 Önemli Notlar

1. **Authentication:**
   - Username ve API token opsiyoneldir
   - Public Jenkins için gerekmez
   - API token Jenkins web arayüzünden oluşturulur

2. **Session Management:**
   - `requests.Session()` kullanılır (connection pooling)
   - Tüm isteklerde aynı session kullanılır
   - Cookie ve authentication bilgileri otomatik yönetilir

3. **Error Handling:**
   - Tüm fonksiyonlar exception handling içerir
   - Hata durumunda boş liste veya `None` döndürülür
   - Hata mesajları `print()` ile konsola yazdırılır

4. **Timeout Değerleri:**
   - `test_connection()`: 10 saniye
   - `get_jobs()`: 30 saniye
   - `get_builds()`: 30 saniye
   - `get_build_log()`: 60 saniye (log'lar büyük olabilir)
   - `trigger_build()`: 30 saniye

5. **Folder Desteği:**
   - Tüm fonksiyonlar folder parametresini destekler
   - Format: `job/{folder}/job/{job_name}`
   - Nested folder'lar desteklenir

6. **Performance:**
   - `tree` parametresi kullanılır (sadece gerekli alanlar)
   - `limit` parametresi ile sonuç sayısı sınırlanır
   - Connection pooling ile performans artırılır

---

## 💡 Kullanım Örnekleri

### Örnek 1: Basit Kullanım

```python
from src.jenkins_client import JenkinsClient

# Client oluştur
client = JenkinsClient(
    jenkins_url="https://jenkins.example.com",
    username="admin",
    api_token="abc123xyz"
)

# Bağlantıyı test et
result = client.test_connection()
if result['success']:
    print(f"Jenkins versiyonu: {result['jenkins_version']}")

# Job'ları listele
jobs = client.get_jobs()
for job in jobs:
    print(f"{job['name']}: {job['status']}")

# Build'leri listele
builds = client.get_builds("my-job", limit=10)
for build in builds:
    print(f"Build #{build['number']}: {build['result']}")

# Log'u indir ve analiz et
log = client.get_build_log("my-job", 123)
if log:
    from src.analyzer import LogAnalyzer
    analyzer = LogAnalyzer()
    result = analyzer.analyze_log(log)
    print(f"Status: {result['status']}, Category: {result['category']}")
```

### Örnek 2: Başarısız Build'leri Bulma

```python
client = JenkinsClient("https://jenkins.com", "admin", "token")

# Tüm başarısız build'leri bul
failed_builds = client.get_failed_builds(limit=50)

for build in failed_builds:
    job_name = build.get('job_name', 'unknown')
    build_number = build['number']
    result = build['result']
    
    print(f"{job_name} #{build_number}: {result}")
    
    # Log'u indir ve analiz et
    log = client.get_build_log(job_name, build_number)
    if log:
        analyzer = LogAnalyzer()
        analysis = analyzer.analyze_log(log)
        print(f"  Category: {analysis['category']}")
        print(f"  Errors: {analysis['total_errors']}")
```

### Örnek 3: Build Tetikleme

```python
client = JenkinsClient("https://jenkins.com", "admin", "token")

# Basit build tetikle
success = client.trigger_build("my-job")
if success:
    print("Build başlatıldı!")

# Parametreli build tetikle
parameters = {
    'BRANCH': 'main',
    'ENVIRONMENT': 'production',
    'SKIP_TESTS': 'false'
}
success = client.trigger_build("my-job", parameters=parameters)
if success:
    print("Parametreli build başlatıldı!")
    
    # Build durumunu kontrol et (polling)
    import time
    for i in range(10):
        time.sleep(5)  # 5 saniye bekle
        builds = client.get_builds("my-job", limit=1)
        if builds:
            latest_build = builds[0]
            if latest_build['building'] == False:
                print(f"Build #{latest_build['number']} tamamlandı: {latest_build['result']}")
                break
```

---

**Son Güncelleme:** 2026-01-04
**Versiyon:** 1.0.0

