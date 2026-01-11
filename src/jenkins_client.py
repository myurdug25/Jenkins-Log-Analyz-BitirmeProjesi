"""
Jenkins API Client - Jenkins sunucusuna bağlanma ve log çekme
"""

import requests
import base64
from typing import List, Dict, Optional
from datetime import datetime
import json
import time

class JenkinsClient:
    """Jenkins API client"""
    
    def __init__(self, jenkins_url: str, username: Optional[str] = None, api_token: Optional[str] = None):
        """
        Jenkins client'ı başlat
        
        Args:
            jenkins_url: Jenkins sunucu URL'i (örn: https://jenkins.example.com)
            username: Jenkins kullanıcı adı (opsiyonel)
            api_token: Jenkins API token (opsiyonel)
        """
        self.jenkins_url = jenkins_url.rstrip('/')
        self.username = username
        self.api_token = api_token
        self.session = requests.Session()
        
        # Authentication
        if username and api_token:
            self.session.auth = (username, api_token)
    
    def test_connection(self) -> Dict:
        """Jenkins bağlantısını test et"""
        try:
            response = self.session.get(f"{self.jenkins_url}/api/json", timeout=10)
            if response.status_code == 200:
                return {
                    'success': True,
                    'message': 'Jenkins baglantisi basarili',
                    'jenkins_version': response.json().get('jenkinsVersion', 'Unknown')
                }
            else:
                return {
                    'success': False,
                    'message': f'Baglanti hatasi: {response.status_code}',
                    'status_code': response.status_code
                }
        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'message': f'Baglanti hatasi: {str(e)}',
                'error': str(e)
            }
    
    def get_jobs(self, folder: Optional[str] = None) -> List[Dict]:
        """Tüm job'ları listele"""
        try:
            if folder:
                url = f"{self.jenkins_url}/job/{folder}/api/json?tree=jobs[name,url,color,healthReport[description,score]]"
            else:
                url = f"{self.jenkins_url}/api/json?tree=jobs[name,url,color,healthReport[description,score]]"
            
            response = self.session.get(url, timeout=30)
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
                
                return jobs
            else:
                return []
        except Exception as e:
            print(f"Job listesi alinamadi: {e}")
            return []
    
    def get_builds(self, job_name: str, folder: Optional[str] = None, limit: int = 50) -> List[Dict]:
        """Bir job'un build'lerini listele"""
        try:
            if folder:
                job_path = f"job/{folder}/job/{job_name}"
            else:
                job_path = f"job/{job_name}"
            
            url = f"{self.jenkins_url}/{job_path}/api/json?tree=builds[number,status,timestamp,result,duration,url]"
            response = self.session.get(url, timeout=30)
            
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
                
                return builds
            else:
                return []
        except Exception as e:
            print(f"Build listesi alinamadi: {e}")
            return []
    
    def get_build_log(self, job_name: str, build_number: int, folder: Optional[str] = None) -> Optional[str]:
        """Bir build'in log'unu çek"""
        try:
            if folder:
                job_path = f"job/{folder}/job/{job_name}"
            else:
                job_path = f"job/{job_name}"
            
            url = f"{self.jenkins_url}/{job_path}/{build_number}/consoleText"
            response = self.session.get(url, timeout=60)
            
            if response.status_code == 200:
                return response.text
            else:
                print(f"Log alinamadi: {response.status_code}")
                return None
        except Exception as e:
            print(f"Log cekme hatasi: {e}")
            return None
    
    def get_build_info(self, job_name: str, build_number: int, folder: Optional[str] = None) -> Optional[Dict]:
        """Build bilgilerini al"""
        try:
            if folder:
                job_path = f"job/{folder}/job/{job_name}"
            else:
                job_path = f"job/{job_name}"
            
            url = f"{self.jenkins_url}/{job_path}/{build_number}/api/json"
            response = self.session.get(url, timeout=30)
            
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
            else:
                return None
        except Exception as e:
            print(f"Build bilgisi alinamadi: {e}")
            return None
    
    def trigger_build(self, job_name: str, folder: Optional[str] = None, parameters: Optional[Dict] = None) -> bool:
        """Bir build'i tetikle"""
        try:
            if folder:
                job_path = f"job/{folder}/job/{job_name}"
            else:
                job_path = f"job/{job_name}"
            
            if parameters:
                url = f"{self.jenkins_url}/{job_path}/buildWithParameters"
                response = self.session.post(url, data=parameters, timeout=30)
            else:
                url = f"{self.jenkins_url}/{job_path}/build"
                response = self.session.post(url, timeout=30)
            
            return response.status_code in [200, 201]
        except Exception as e:
            print(f"Build tetiklenemedi: {e}")
            return False
    
    def get_failed_builds(self, job_name: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """Başarısız build'leri getir"""
        try:
            if job_name:
                builds = self.get_builds(job_name, limit=limit)
            else:
                # Tüm job'lardan başarısız build'leri bul
                jobs = self.get_jobs()
                builds = []
                for job in jobs[:10]:  # İlk 10 job'u kontrol et
                    job_builds = self.get_builds(job['name'], limit=20)
                    builds.extend([{**b, 'job_name': job['name']} for b in job_builds if b.get('result') in ['FAILURE', 'UNSTABLE', 'ABORTED']])
            
            failed_builds = [b for b in builds if b.get('result') in ['FAILURE', 'UNSTABLE', 'ABORTED']]
            return failed_builds[:limit]
        except Exception as e:
            print(f"Basarisiz build'ler alinamadi: {e}")
            return []

