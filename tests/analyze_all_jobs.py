"""Tüm Jenkins job'larını analiz et"""
import sys
import io
from src.analyzer import LogAnalyzer
from src.jenkins_client import JenkinsClient
import json
from datetime import datetime

# UTF-8 encoding için
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

print("=" * 80)
print("TUM JENKINS JOB ANALIZI")
print("=" * 80)

# Analyzer'ı başlat
print("\n[1/3] Analyzer baslatiliyor...")
analyzer = LogAnalyzer()
print("[OK] Analyzer hazir")

# Jenkins'e bağlan
print("\n[2/3] Jenkins'e baglaniliyor...")
jenkins_url = "http://localhost:8080"
client = JenkinsClient(jenkins_url)

# Bağlantı testi
result = client.test_connection()
if not result['success']:
    print(f"[HATA] Jenkins baglantisi basarisiz: {result.get('message', 'Unknown error')}")
    exit(1)
print("[OK] Jenkins baglantisi basarili")

# Tüm job'ları al
print("\n[3/3] Job listesi aliniyor...")
all_jobs = client.get_jobs()
print(f"[OK] {len(all_jobs)} job bulundu")

# Analiz et
print("\n" + "=" * 80)
print("JOB ANALIZI BASLIYOR")
print("=" * 80)
print("Bu islem uzun surebilir, lutfen bekleyin...\n")

results = []
successful_analyses = 0
failed_analyses = 0

for i, job in enumerate(all_jobs, 1):
    job_name = job['name']
    
    try:
        # Son build'i al
        builds = client.get_builds(job_name, limit=1)
        if not builds:
            print(f"[{i:3d}/{len(all_jobs)}] {job_name:<50} - Build bulunamadi")
            results.append({
                'job_name': job_name,
                'status': 'NO_BUILD',
                'error': 'Build bulunamadi'
            })
            failed_analyses += 1
            continue
        
        build = builds[0]
        build_number = build['number']
        
        # Log'u al
        log_content = client.get_build_log(job_name, build_number)
        if not log_content:
            print(f"[{i:3d}/{len(all_jobs)}] {job_name:<50} - Log bulunamadi")
            results.append({
                'job_name': job_name,
                'build_number': build_number,
                'status': 'NO_LOG',
                'error': 'Log bulunamadi'
            })
            failed_analyses += 1
            continue
        
        # Analiz et
        analysis = analyzer.analyze_log(log_content, job_name=job_name)
        
        status = analysis['status']
        category = analysis['category']
        confidence = analysis['confidence']
        total_errors = analysis['total_errors']
        
        results.append({
            'job_name': job_name,
            'build_number': build_number,
            'status': status,
            'category': category,
            'confidence': confidence,
            'total_errors': total_errors,
            'error_types': analysis.get('error_types', {})
        })
        
        successful_analyses += 1
        
        # İlerleme göster (her 10 job'da bir)
        if i % 10 == 0:
            print(f"[{i:3d}/{len(all_jobs)}] {job_name:<50} | Status: {status:<10} | Kategori: {category:<25} | Guven: {confidence*100:.1f}%")
    
    except Exception as e:
        print(f"[{i:3d}/{len(all_jobs)}] {job_name:<50} - HATA: {str(e)[:50]}")
        results.append({
            'job_name': job_name,
            'status': 'ERROR',
            'error': str(e)
        })
        failed_analyses += 1

# Özet
print("\n" + "=" * 80)
print("ANALIZ SONUCLARI")
print("=" * 80)
print(f"Toplam Job: {len(all_jobs)}")
print(f"Basarili Analiz: {successful_analyses}")
print(f"Basarisiz Analiz: {failed_analyses}")

# Kategori dağılımı
if successful_analyses > 0:
    category_dist = {}
    status_dist = {}
    
    for r in results:
        if 'category' in r:
            cat = r['category']
            category_dist[cat] = category_dist.get(cat, 0) + 1
        if 'status' in r:
            stat = r['status']
            status_dist[stat] = status_dist.get(stat, 0) + 1
    
    print("\n" + "-" * 80)
    print("KATEGORI DAGILIMI")
    print("-" * 80)
    for cat, count in sorted(category_dist.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / successful_analyses) * 100
        print(f"  {cat:<30}: {count:>4} adet ({percentage:>5.1f}%)")
    
    print("\n" + "-" * 80)
    print("STATUS DAGILIMI")
    print("-" * 80)
    for stat, count in sorted(status_dist.items(), key=lambda x: x[1], reverse=True):
        percentage = (count / successful_analyses) * 100
        print(f"  {stat:<15}: {count:>4} adet ({percentage:>5.1f}%)")

# Sonuçları JSON'a kaydet
output_file = f"all_jobs_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
with open(output_file, 'w', encoding='utf-8') as f:
    json.dump(results, f, indent=2, ensure_ascii=False)
print(f"\n[INFO] Detayli sonuclar kaydedildi: {output_file}")

# CSV formatında da kaydet
csv_file = output_file.replace('.json', '.csv')
with open(csv_file, 'w', encoding='utf-8') as f:
    f.write("Job Name,Build Number,Status,Category,Confidence,Total Errors\n")
    for r in results:
        if 'category' in r:
            f.write(f"{r['job_name']},{r.get('build_number', 'N/A')},{r['status']},{r['category']},{r['confidence']:.2f},{r['total_errors']}\n")
print(f"[INFO] CSV sonuclar kaydedildi: {csv_file}")

print("\n" + "=" * 80)
print("ANALIZ TAMAMLANDI")
print("=" * 80)

