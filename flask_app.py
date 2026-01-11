"""
Flask Backend - Jenkins Log Analyzer AI
Modern HTML tabanlı web uygulaması
"""

from flask import Flask, render_template, request, jsonify, send_file
from flask_cors import CORS
import pandas as pd
import numpy as np
from datetime import datetime
import json
import io
import os
import time
import psutil
from functools import wraps
import sys  
import psutil

# Backend modülleri
from src.analyzer import LogAnalyzer
from src.jenkins_client import JenkinsClient

app = Flask(__name__)
CORS(app)

# Global analyzer instance
analyzer = None
jenkins_clients = {}  # Session bazlı Jenkins client'ları

# Metrics için global değişkenler
metrics = {
    'total_requests': 0,
    'total_analyses': 0,
    'total_errors': 0,
    'start_time': time.time(),
    'request_times': []
}

def get_analyzer():
    """Analyzer'ı lazy load et"""
    global analyzer
    if analyzer is None:
        print("[FLASK] Analyzer başlatılıyor...")
        analyzer = LogAnalyzer()
    return analyzer

# Metrics decorator
def track_metrics(f):
    """Request metrics tracking decorator"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        start_time = time.time()
        metrics['total_requests'] += 1
        try:
            result = f(*args, **kwargs)
            duration = time.time() - start_time
            metrics['request_times'].append(duration)
            # Son 1000 request'i sakla
            if len(metrics['request_times']) > 1000:
                metrics['request_times'] = metrics['request_times'][-1000:]
            return result
        except Exception as e:
            metrics['total_errors'] += 1
            raise
    return decorated_function

@app.route('/health')
def health_check():
    """Health check endpoint - Kubernetes liveness/readiness probe"""
    try:
        # Analyzer kontrolü
        analyzer = get_analyzer()
        analyzer_status = analyzer is not None
        
        # Memory kontrolü
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        
        # Disk kontrolü
        disk = psutil.disk_usage('/')
        disk_free_percent = (disk.free / disk.total) * 100
        
        health_status = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'analyzer_loaded': analyzer_status,
            'memory_mb': round(memory_mb, 2),
            'disk_free_percent': round(disk_free_percent, 2),
            'uptime_seconds': round(time.time() - metrics['start_time'], 2)
        }
        
        # Health check kriterleri
        if not analyzer_status:
            health_status['status'] = 'unhealthy'
            return jsonify(health_status), 503
        
        if memory_mb > 3000:  # 3GB'dan fazla memory kullanımı
            health_status['status'] = 'degraded'
            health_status['warning'] = 'High memory usage'
        
        if disk_free_percent < 10:  # %10'dan az disk alanı
            health_status['status'] = 'degraded'
            health_status['warning'] = 'Low disk space'
        
        status_code = 200 if health_status['status'] == 'healthy' else 503
        return jsonify(health_status), status_code
        
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 503

@app.route('/metrics')
def prometheus_metrics():
    """Prometheus metrics endpoint"""
    try:
        process = psutil.Process()
        memory_mb = process.memory_info().rss / 1024 / 1024
        cpu_percent = process.cpu_percent(interval=1)
        
        # Request times hesaplama
        avg_request_time = 0
        if metrics['request_times']:
            avg_request_time = sum(metrics['request_times']) / len(metrics['request_times'])
        
        # Prometheus format
        metrics_output = f"""# HELP jenkins_analyzer_total_requests Total number of requests
# TYPE jenkins_analyzer_total_requests counter
jenkins_analyzer_total_requests {metrics['total_requests']}

# HELP jenkins_analyzer_total_analyses Total number of log analyses
# TYPE jenkins_analyzer_total_analyses counter
jenkins_analyzer_total_analyses {metrics['total_analyses']}

# HELP jenkins_analyzer_total_errors Total number of errors
# TYPE jenkins_analyzer_total_errors counter
jenkins_analyzer_total_errors {metrics['total_errors']}

# HELP jenkins_analyzer_memory_mb Memory usage in MB
# TYPE jenkins_analyzer_memory_mb gauge
jenkins_analyzer_memory_mb {memory_mb:.2f}

# HELP jenkins_analyzer_cpu_percent CPU usage percentage
# TYPE jenkins_analyzer_cpu_percent gauge
jenkins_analyzer_cpu_percent {cpu_percent:.2f}

# HELP jenkins_analyzer_avg_request_time Average request time in seconds
# TYPE jenkins_analyzer_avg_request_time gauge
jenkins_analyzer_avg_request_time {avg_request_time:.4f}

# HELP jenkins_analyzer_uptime_seconds Uptime in seconds
# TYPE jenkins_analyzer_uptime_seconds gauge
jenkins_analyzer_uptime_seconds {time.time() - metrics['start_time']:.2f}
"""
        return metrics_output, 200, {'Content-Type': 'text/plain; charset=utf-8'}
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/')
def index():
    """Ana sayfa"""
    return render_template('index.html', page='home')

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

@app.route('/api/analyze', methods=['POST'])
@track_metrics
def analyze_log():
    """Log analiz endpoint'i"""
    try:
        data = request.json
        log_content = data.get('log_content', '')
        job_name = data.get('job_name', None)  # Job adı opsiyonel
        
        if not log_content:
            return jsonify({
                'success': False,
                'error': 'Log içeriği boş'
            }), 400
        
        # Analiz yap - job_name parametresini geç
        analyzer = get_analyzer()
        results = analyzer.analyze_log(log_content, job_name=job_name)
        
        # Metrics güncelle
        metrics['total_analyses'] += 1
        
        # Timestamp ekle
        results['analyzed_at'] = datetime.now().isoformat()
        
        return jsonify({
            'success': True,
            'results': results
        })
    
    except Exception as e:
        metrics['total_errors'] += 1
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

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
        
        # Job adını al (logs listesinden veya request'ten)
        job_name = data.get('job_name', None)
        
        for log_data in logs:
            log_content = log_data.get('log_content', '')
            if log_content:
                # Job adını kullan (log_data'dan veya genel job_name'den)
                current_job_name = log_data.get('job_name', job_name)
                analysis_result = analyzer.analyze_log(log_content, job_name=current_job_name)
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

# Static files serving
@app.route('/static/<path:filename>')
def static_files(filename):
    """Static dosyaları serve et"""
    return send_file(f'static/{filename}')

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
    
    # Production'da Gunicorn kullanılmalı
    # Development için Flask dev server
    debug_mode = os.getenv('FLASK_DEBUG', '0') == '1'
    
    print("=" * 60)
    print("🚀 Jenkins Log Analyzer AI - HTML Versiyonu")
    print("=" * 60)
    print("📍 Uygulama çalışıyor: http://localhost:5000")
    print(f"🔧 Debug Mode: {debug_mode}")
    print("=" * 60)
    
    app.run(debug=debug_mode, host='0.0.0.0', port=5000)

