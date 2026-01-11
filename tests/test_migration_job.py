"""MIGRATION_ERROR_JOB'un logunu analiz et"""
from src.analyzer import LogAnalyzer
from src.jenkins_client import JenkinsClient

# Analyzer'ı başlat
print("Analyzer baslatiliyor...")
analyzer = LogAnalyzer()
print("Analyzer hazir\n")

# Jenkins'e bağlan
jenkins_url = "http://localhost:8080"
client = JenkinsClient(jenkins_url)

# MIGRATION_ERROR_JOB'un son build'ini al
job_name = "MIGRATION_ERROR_JOB"
builds = client.get_builds(job_name, limit=1)

if not builds:
    print(f"{job_name} icin build bulunamadi!")
    exit(1)

build = builds[0]
build_number = build['number']
print(f"Job: {job_name}")
print(f"Build: #{build_number}")
print(f"Durum: {build.get('result', 'N/A')}")
print("-" * 60)

# Log'u al
log_content = client.get_build_log(job_name, build_number)
if not log_content:
    print("Log bulunamadi!")
    exit(1)

print(f"\nLog Uzunlugu: {len(log_content)} karakter")
print("\nLog Icerigi:")
print("=" * 60)
print(log_content)
print("=" * 60)

# Analiz et
print("\n" + "=" * 60)
print("ANALIZ SONUCLARI")
print("=" * 60)
analysis = analyzer.analyze_log(log_content, job_name=job_name)

print(f"Durum: {analysis['status']}")
print(f"Güven: {analysis['confidence']*100:.1f}%")
print(f"Kategori: {analysis['category']}")
print(f"Toplam Hata: {analysis['total_errors']}")
print(f"\nHata Tipleri:")
for err_type, count in analysis.get('error_types', {}).items():
    print(f"  - {err_type}: {count}")

print(f"\nÖneriler:")
for i, rec in enumerate(analysis.get('recommendations', [])[:5], 1):
    print(f"  {i}. {rec}")

print("\n" + "=" * 60)
print("BEKLENEN: Other/Mixed")
print(f"BULUNAN: {analysis['category']}")
print(f"SONUC: {'✓ DOĞRU' if analysis['category'] == 'Other/Mixed' else '✗ YANLIŞ'}")
print("=" * 60)

