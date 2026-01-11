"""Problematic kategorileri test et"""
from analyzer import LogAnalyzer
import warnings
warnings.filterwarnings('ignore')

analyzer = LogAnalyzer()

print("="*80)
print("PROBLEMATIK KATEGORILERI TEST ET")
print("="*80)

test_cases = [
    # File Not Found
    ("File Not Found", "java.io.FileNotFoundException: /path/to/file.txt"),
    ("File Not Found", "File not found: pom.xml"),
    ("File Not Found", "No such file or directory: build.gradle"),
    
    # SSL/Certificate
    ("SSL/Certificate", "javax.net.ssl.SSLException: handshake failure"),
    ("SSL/Certificate", "certificate error: untrusted certificate"),
    
    # Docker/Container
    ("Docker/Container", "docker: error pulling image"),
    ("Docker/Container", "docker daemon error"),
    ("Docker/Container", "container exit code 1"),
    
    # Disk Space
    ("Disk Space", "No space left on device"),
    ("Disk Space", "disk space full"),
    ("Disk Space", "insufficient disk space"),
    
    # Kubernetes
    ("Kubernetes", "kubectl: error connecting to cluster"),
    ("Kubernetes", "kubernetes deployment failed"),
    ("Kubernetes", "pod error: crash loop"),
    
    # Timeout
    ("Timeout", "Build timed out after 300 minutes"),
    ("Timeout", "test execution exceeded timeout"),
]

print(f"\n{'Beklenen':<30} {'Tahmin':<40} {'Features'}")
print("-" * 100)

for expected, log_text in test_cases:
    result = analyzer.analyze_log(log_text)
    predicted = result['category']
    
    # Feature extraction'ı manuel test et
    features = analyzer._extract_features(log_text)
    
    # İlgili feature'ları göster
    relevant_features = []
    if 'file_not_found' in expected.lower():
        relevant_features.append(f"file_not_found={features.get('file_not_found', 0)}")
    if 'ssl' in expected.lower() or 'certificate' in expected.lower():
        relevant_features.append(f"ssl_certificate={features.get('ssl_certificate', 0)}")
    if 'docker' in expected.lower() or 'container' in expected.lower():
        relevant_features.append(f"docker_container={features.get('docker_container', 0)}")
    if 'disk' in expected.lower():
        relevant_features.append(f"disk_space={features.get('disk_space', 0)}")
    if 'kubernetes' in expected.lower():
        relevant_features.append(f"kubernetes={features.get('kubernetes', 0)}")
    if 'timeout' in expected.lower():
        relevant_features.append(f"timeout_errors={features.get('timeout_errors', 0)}")
    
    match = expected == predicted
    status = "[OK]" if match else "[X]"
    features_str = ", ".join(relevant_features) if relevant_features else "-"
    
    print(f"{status} {expected:<30} {predicted:<40} {features_str}")

print("="*80)

