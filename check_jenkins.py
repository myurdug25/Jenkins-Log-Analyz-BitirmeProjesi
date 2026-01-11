"""Jenkins job'larını ve loglarını kontrol et"""
from src.jenkins_client import JenkinsClient
import json

# Jenkins'e bağlan
jenkins_url = "http://localhost:8080"
client = JenkinsClient(jenkins_url)

# Bağlantı testi
print("=" * 60)
print("JENKINS BAĞLANTI TESTİ")
print("=" * 60)
result = client.test_connection()
print(f"Baglanti Durumu: {'OK' if result['success'] else 'FAILED'}")
print(f"Mesaj: {result.get('message', 'N/A')}")

if not result['success']:
    print("\nJenkins'e bağlanılamadı. Lütfen Jenkins'in çalıştığından emin olun.")
    exit(1)

# Job listesini al
print("\n" + "=" * 60)
print("JOB LİSTESİ")
print("=" * 60)
jobs = client.get_jobs()
print(f"Toplam Job Sayısı: {len(jobs)}")
print("\nİlk 20 Job:")
for i, job in enumerate(jobs[:20], 1):
    print(f"  {i:2d}. {job['name']}")

# MIGRATION_ERROR_JOB'u kontrol et
print("\n" + "=" * 60)
print("MIGRATION_ERROR_JOB KONTROLÜ")
print("=" * 60)
migration_job = None
for job in jobs:
    if job['name'] == 'MIGRATION_ERROR_JOB':
        migration_job = job
        break

if migration_job:
    print(f"Job Bulundu: {migration_job['name']}")
    print(f"Durum: {migration_job.get('color', 'N/A')}")
    
    # Build'leri al
    builds = client.get_builds('MIGRATION_ERROR_JOB', limit=3)
    print(f"\nSon {len(builds)} Build:")
    for build in builds:
        print(f"  Build #{build['number']}: {build.get('result', 'N/A')} - {build.get('timestamp', 'N/A')}")
        
        # Son build'in logunu al
        if build == builds[0]:
            print("\n  Son Build Log (ilk 500 karakter):")
            log = client.get_build_log('MIGRATION_ERROR_JOB', build['number'])
            if log:
                print(f"  {log[:500]}...")
            else:
                print("  Log bulunamadı")
else:
    print("MIGRATION_ERROR_JOB bulunamadı!")

print("\n" + "=" * 60)
print("TAMAMLANDI")
print("=" * 60)

