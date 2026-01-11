"""
Jenkins Job'larını test et - Kategori doğruluğunu kontrol et
"""

import requests
from src.analyzer import LogAnalyzer
from src.jenkins_client import JenkinsClient
import json
from datetime import datetime

# Test edilecek job'lar
TEST_JOBS = [
    "AGENT_ERROR_JOB",
    "API_RATE_LIMIT_ERROR_JOB",
    "ARCHIVING_ERROR_JOB",
    "ARTIFACT_ERROR_JOB",
    "ASSERTION_ERROR_JOB",
    "AUTHENTICATION_ERROR_JOB",
    "AUTHORIZATION_ERROR_JOB",
    "BACKUP_RESTORE_ERROR_JOB",
    "BUILD_SCRIPT_ERROR_JOB",
    "BUILD_TOOL_ERROR_JOB",
    "CACHE_ERROR_JOB",
    "COMPILATION_ERROR_JOB",
    "CONFIGURATION_ERROR_JOB",
    "CONNECTION_REFUSED_ERROR_JOB",
    "COVERAGE_ERROR_JOB",
    "DATABASE_ERROR_JOB",
    "DEPENDENCY_ERROR_JOB",
    "DISK_SPACE_ERROR_JOB",
    "DISTRIBUTED_BUILD_ERROR_JOB",
    "DNS_ERROR_JOB",
    "DOCKER_ERROR_JOB",
    "DOCKER_IMAGE_PULL_ERROR_JOB",
    "DOCKER_LOGIN_ERROR_JOB",
    "DOCKER_NETWORK_ERROR_JOB",
    "DOCKER_RUNTIME_ERROR_JOB",
    "DOCKERFILE_SYNTAX_ERROR_JOB",
    "ENV_VAR_ERROR_JOB",
    "ENVIRONMENT_ERROR_JOB",
    "FILE_NOT_FOUND_ERROR_JOB",
    "FILE_SYSTEM_ERROR",
    "GENERAL_FAILURE_JOB",
    "HEALTHCHECK_ERROR_JOB",
    "INTEGRATION_ERROR_JOB",
    "JVM_ERROR_JOB",
    "KUBERNETES_DEPLOYMENT_ERROR_JOB",
    "KUBERNETES_ERROR_JOB",
    "LICENSING_ERROR_JOB",
    "MEMORY_ERROR_JOB",
    "MIGRATION_ERROR_JOB",
    "MONITORING_ERROR_JOB",
    "NETWORK_ERROR_JOB",
    "NOTIFICATION_ERROR_JOB",
    "NPM_ERROR_JOB",
    "PACKAGE_MANAGER_ERROR_JOB",
    "PARALLEL_EXECUTION_ERROR_JOB",
    "PARALLELIZATION_ERROR_JOB",
    "PATH_ERROR_JOB",
    "PERMISSION_ERROR_JOB",
    "PIPELINE_SCRIPT_ERROR_JOB",
    "PLUGIN_ERROR_JOB",
    "PROXY_ERROR_JOB",
    "QUERY_ERROR_JOB",
    "RESOURCE_LIMIT_ERROR_JOB",
    "SCM_ERROR_JOB",
    "SECURITY_ERROR_JOB",
    "SSL_ERROR_JOB",
    "SUCCESS_JOB",
    "SYNTAX_ERROR_JOB",
    "TEST_FAILURE_JOB",
    "TIMEOUT_ERROR_JOB",
    "TRIGGER_ERROR_JOB",
    "UNKNOWN_ERROR_JOB",
    "UPGRADE_MIGRATION_ERROR_JOB",
    "VERSION_MISMATCH_ERROR_JOB",
    "WORKSPACE_LOCK_ERROR_JOB",
]

# Beklenen kategoriler (job adından tahmin)
EXPECTED_CATEGORIES = {
    "AGENT_ERROR_JOB": "Jenkins Workspace",
    "API_RATE_LIMIT_ERROR_JOB": "Network",
    "ARCHIVING_ERROR_JOB": "Build Finished Failure",
    "ARTIFACT_ERROR_JOB": "Library Dependency",
    "ASSERTION_ERROR_JOB": "Test Failures",
    "AUTHENTICATION_ERROR_JOB": "Network",
    "AUTHORIZATION_ERROR_JOB": "Network",
    "BACKUP_RESTORE_ERROR_JOB": "Other/Mixed",
    "BUILD_SCRIPT_ERROR_JOB": "Shell/Build Execution",
    "BUILD_TOOL_ERROR_JOB": "Build Finished Failure",
    "CACHE_ERROR_JOB": "Other/Mixed",
    "COMPILATION_ERROR_JOB": "Compilation",
    "CONFIGURATION_ERROR_JOB": "Other/Mixed",
    "CONNECTION_REFUSED_ERROR_JOB": "Network",
    "COVERAGE_ERROR_JOB": "Test Failures",
    "DATABASE_ERROR_JOB": "Other/Mixed",
    "DEPENDENCY_ERROR_JOB": "Library Dependency",
    "DISK_SPACE_ERROR_JOB": "Disk Space",
    "DISTRIBUTED_BUILD_ERROR_JOB": "Jenkins Workspace",
    "DNS_ERROR_JOB": "Network",
    "DOCKER_ERROR_JOB": "Docker/Container",
    "DOCKER_IMAGE_PULL_ERROR_JOB": "Docker/Container",
    "DOCKER_LOGIN_ERROR_JOB": "Docker/Container",
    "DOCKER_NETWORK_ERROR_JOB": "Docker/Container",
    "DOCKER_RUNTIME_ERROR_JOB": "Docker/Container",
    "DOCKERFILE_SYNTAX_ERROR_JOB": "Docker/Container",
    "ENV_VAR_ERROR_JOB": "Other/Mixed",
    "ENVIRONMENT_ERROR_JOB": "Other/Mixed",
    "FILE_NOT_FOUND_ERROR_JOB": "File Not Found",
    "FILE_SYSTEM_ERROR": "File Not Found",
    "GENERAL_FAILURE_JOB": "Other/Mixed",
    "HEALTHCHECK_ERROR_JOB": "Other/Mixed",
    "INTEGRATION_ERROR_JOB": "Other/Mixed",
    "JVM_ERROR_JOB": "Memory/OOM",
    "KUBERNETES_DEPLOYMENT_ERROR_JOB": "Kubernetes",
    "KUBERNETES_ERROR_JOB": "Kubernetes",
    "LICENSING_ERROR_JOB": "Other/Mixed",
    "MEMORY_ERROR_JOB": "Memory/OOM",
    "MIGRATION_ERROR_JOB": "Other/Mixed",
    "MONITORING_ERROR_JOB": "Other/Mixed",
    "NETWORK_ERROR_JOB": "Network",
    "NOTIFICATION_ERROR_JOB": "Other/Mixed",
    "NPM_ERROR_JOB": "Library Dependency",
    "PACKAGE_MANAGER_ERROR_JOB": "Library Dependency",
    "PARALLEL_EXECUTION_ERROR_JOB": "Other/Mixed",
    "PARALLELIZATION_ERROR_JOB": "Other/Mixed",
    "PATH_ERROR_JOB": "File Not Found",
    "PERMISSION_ERROR_JOB": "Jenkins Workspace",
    "PIPELINE_SCRIPT_ERROR_JOB": "Shell/Build Execution",
    "PLUGIN_ERROR_JOB": "Other/Mixed",
    "PROXY_ERROR_JOB": "Network",
    "QUERY_ERROR_JOB": "Other/Mixed",
    "RESOURCE_LIMIT_ERROR_JOB": "Memory/OOM",
    "SCM_ERROR_JOB": "Git/SCM",
    "SECURITY_ERROR_JOB": "SSL/Certificate",
    "SSL_ERROR_JOB": "SSL/Certificate",
    "SUCCESS_JOB": "Other/Mixed",
    "SYNTAX_ERROR_JOB": "Compilation",
    "TEST_FAILURE_JOB": "Test Failures",
    "TIMEOUT_ERROR_JOB": "Timeout",
    "TRIGGER_ERROR_JOB": "Other/Mixed",
    "UNKNOWN_ERROR_JOB": "Other/Mixed",
    "UPGRADE_MIGRATION_ERROR_JOB": "Other/Mixed",
    "VERSION_MISMATCH_ERROR_JOB": "Library Dependency",
    "WORKSPACE_LOCK_ERROR_JOB": "Jenkins Workspace",
}

def test_jenkins_jobs():
    """Jenkins job'larını test et"""
    import sys
    import io
    # UTF-8 encoding için
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    
    print("=" * 80)
    print("JENKINS JOB KATEGORI TESTI")
    print("=" * 80)
    
    # Analyzer'ı başlat
    print("\n[1/3] Analyzer baslatiliyor...")
    analyzer = LogAnalyzer()
    print("[OK] Analyzer hazir")
    
    # Jenkins'e bağlan
    print("\n[2/3] Jenkins'e baglaniliyor...")
    jenkins_url = "http://localhost:8080"
    username = "admin"  # Varsayılan, değiştirilebilir
    api_token = ""  # Token varsa buraya
    
    # Basit bağlantı testi (token olmadan da deneyebiliriz)
    try:
        client = JenkinsClient(jenkins_url, username, api_token if api_token else None)
        test_result = client.test_connection()
        if not test_result['success']:
            print(f"[WARNING] Jenkins bağlantısı başarısız: {test_result.get('message', 'Unknown error')}")
            print("[INFO] Token olmadan devam ediliyor...")
    except Exception as e:
        print(f"[WARNING] Jenkins bağlantı hatası: {e}")
        print("[INFO] Token olmadan devam ediliyor...")
    
    # Job'ları test et
    print("\n[3/3] Job logları analiz ediliyor...")
    print("-" * 80)
    
    results = []
    correct = 0
    total = 0
    
    for job_name in TEST_JOBS:
        try:
            # Job'un son build'ini al
            builds = client.get_builds(job_name, limit=1)
            if not builds:
                print(f"⏭️  {job_name:<45} - Build bulunamadı")
                continue
            
            build = builds[0]
            build_number = build['number']
            
            # Log'u al
            log_content = client.get_build_log(job_name, build_number)
            if not log_content:
                print(f"⏭️  {job_name:<45} - Log bulunamadı")
                continue
            
            # Analiz et (job_name'i geçir)
            analysis = analyzer.analyze_log(log_content, job_name=job_name)
            predicted_category = analysis['category']
            predicted_status = analysis['status']
            confidence = analysis['confidence']
            features = analysis.get('features', {})
            category_reason = analysis.get('category_reason', 'N/A')
            errors = analysis.get('errors', [])
            
            # Beklenen kategoriyi kontrol et
            expected_category = EXPECTED_CATEGORIES.get(job_name, "Other/Mixed")
            is_correct = predicted_category == expected_category
            
            # Debug için feature'ları göster (yanlış tahminlerde)
            if not is_correct:
                print(f"    [DEBUG] Features: network={features.get('network_errors', 0)}, ssl={features.get('ssl_certificate', 0)}, file_not_found={features.get('file_not_found', 0)}, compilation={features.get('compilation_errors', 0)}, build_tool={features.get('build_tool_errors', 0)}, jenkins_workspace={features.get('jenkins_workspace', 0)}")
                print(f"    [DEBUG] Category Reason: {category_reason}")
                if errors:
                    print(f"    [DEBUG] Errors: {len(errors)} adet")
                    for err in errors[:2]:  # İlk 2 hatayı göster
                        print(f"      - {err.get('type', 'N/A')}: {err.get('detailed_reason', 'N/A')[:100]}...")
            
            if is_correct:
                correct += 1
                status_icon = "[OK]"
            else:
                status_icon = "[X]"
            
            total += 1
            
            # Sonuçları kaydet
            results.append({
                'job_name': job_name,
                'build_number': build_number,
                'expected_category': expected_category,
                'predicted_category': predicted_category,
                'predicted_status': predicted_status,
                'confidence': confidence,
                'is_correct': is_correct,
                'total_errors': analysis.get('total_errors', 0),
                'category_reason': category_reason,
                'errors': errors[:5]  # İlk 5 hatayı kaydet
            })
            
            # Konsola yazdır
            print(f"{status_icon} {job_name:<45} | Beklenen: {expected_category:<25} | Bulunan: {predicted_category:<25} | Guven: {confidence*100:.1f}% | Status: {predicted_status}")
            
        except Exception as e:
            print(f"[ERROR] {job_name:<45} - HATA: {str(e)[:50]}")
            results.append({
                'job_name': job_name,
                'error': str(e),
                'is_correct': False
            })
    
    # Özet
    print("\n" + "=" * 80)
    print("TEST SONUCLARI")
    print("=" * 80)
    print(f"Toplam test edilen: {total}")
    print(f"Dogru tahmin: {correct}")
    print(f"Yanlis tahmin: {total - correct}")
    if total > 0:
        print(f"Dogruluk Orani: {(correct / total * 100):.2f}%")
    
    # Yanlış tahminleri göster
    incorrect = [r for r in results if not r.get('is_correct', False) and 'error' not in r]
    if incorrect:
        print("\n" + "-" * 80)
        print("YANLIS TAHMINLER")
        print("-" * 80)
        for r in incorrect:
            print(f"  {r['job_name']:<45} | Beklenen: {r['expected_category']:<25} | Bulunan: {r['predicted_category']:<25} | Status: {r.get('predicted_status', 'N/A')}")
    
    # Sonuçları JSON'a kaydet
    output_file = f"jenkins_job_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"\n[INFO] Detaylı sonuçlar kaydedildi: {output_file}")
    
    return results

if __name__ == "__main__":
    test_jenkins_jobs()

