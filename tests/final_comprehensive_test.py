"""
SON KAPSAMLI TEST - Tüm 19 Kategoriyi Test Et
"""
import pandas as pd
from analyzer import LogAnalyzer
import warnings
warnings.filterwarnings('ignore')

def test_all_19_categories():
    """Dataset'teki tüm 19 kategoriyi test et"""
    print("="*80)
    print("SON KAPSAMLI TEST - TÜM 19 KATEGORİYİ DOĞRULA")
    print("="*80)
    
    analyzer = LogAnalyzer()
    
    # Dataset'i yükle
    df = pd.read_csv('final_hybrid_clustered_FIXED.csv')
    
    # Her kategoriden örnek log al
    categories = df['predicted_category'].unique()
    print(f"\nDataset'te {len(categories)} kategori bulundu\n")
    
    results = {}
    test_logs = {}
    
    # Her kategoriden 1-2 örnek log al
    for cat in sorted(categories):
        cat_logs = df[df['predicted_category'] == cat]['error_snippet'].head(2)
        if len(cat_logs) > 0:
            test_logs[cat] = cat_logs.iloc[0]
    
    print("="*80)
    print("KATEGORİ TEST SONUÇLARI")
    print("="*80)
    
    correct = 0
    total = 0
    category_results = {}
    
    for expected_cat, log_text in test_logs.items():
        if pd.isna(log_text) or len(str(log_text)) < 10:
            continue
            
        total += 1
        result = analyzer.analyze_log(str(log_text))
        predicted_cat = result['category']
        
        # Sonuç kaydet
        category_results[expected_cat] = {
            'predicted': predicted_cat,
            'status': result['status'],
            'confidence': result.get('confidence', 0),
            'match': expected_cat == predicted_cat
        }
        
        if expected_cat == predicted_cat:
            correct += 1
            print(f"[OK] {expected_cat:<40} -> {predicted_cat:<40} (Confidence: {result.get('confidence', 0):.3f})")
        else:
            print(f"[X] {expected_cat:<40} -> {predicted_cat:<40} (Confidence: {result.get('confidence', 0):.3f})")
    
    print("="*80)
    print(f"\nÖZET:")
    print(f"  Toplam Test: {total}")
    print(f"  Doğru: {correct}")
    print(f"  Hatalı: {total - correct}")
    print(f"  Doğruluk: {correct/total*100:.1f}%")
    
    # Detaylı analiz
    print("\n" + "="*80)
    print("KATEGORİ BAZLI DETAY")
    print("="*80)
    
    for cat in sorted(categories):
        if cat in category_results:
            r = category_results[cat]
            status_icon = "[OK]" if r['match'] else "[X]"
            print(f"{status_icon} {cat:<40} -> {r['predicted']:<40} (Conf: {r['confidence']:.3f})")
    
    return category_results, correct, total

def test_pattern_detection():
    """Pattern detection'ı test et"""
    print("\n" + "="*80)
    print("PATTERN DETECTION TEST")
    print("="*80)
    
    analyzer = LogAnalyzer()
    
    test_cases = [
        ("Test Framework (Grinder)", "Build KIE kogito 10.0.x nightly quarkus-platform.deploy completed: FAILURE"),
        ("Test Framework (Grinder)", "WARNING: Job quarkus-platform.deploy finished with result FAILURE"),
        ("Gradle Build", "> Task :buildSrc:checkKotlinGradlePluginConfigurationErrors"),
        ("Shell/Build Execution", "Build step 'Execute shell' marked build as failure"),
        ("Timeout", "Build timed out after 300 minutes"),
        ("Git/SCM", "ERROR: Pull request 165 : Not mergeable"),
        ("Memory/OOM", "java.lang.OutOfMemoryError: Java heap space"),
        ("Network", "Connection timed out"),
        ("Disk Space", "No space left on device"),
        ("Docker/Container", "docker: error pulling image"),
        ("Jenkins Workspace", "ActiveMQ did not yet start"),
        ("Library Dependency", "Could not resolve dependency"),
        ("Test Failures", "Tests run: 10, Failures: 3"),
        ("Build Finished Failure", "ERROR: script returned exit code 1"),
        ("SSL/Certificate", "javax.net.ssl.SSLException"),
        ("Compilation", "cannot resolve symbol"),
        ("File Not Found", "java.io.FileNotFoundException"),
        ("Kafka", "org.apache.kafka.KafkaException"),
        ("Kubernetes", "kubectl: error connecting to cluster"),
    ]
    
    print(f"\n{'Beklenen':<40} {'Tahmin':<40} {'Sonuç'}")
    print("-" * 90)
    
    correct = 0
    for expected, log_text in test_cases:
        result = analyzer.analyze_log(log_text)
        predicted = result['category']
        match = expected == predicted
        if match:
            correct += 1
        
        status = "[OK]" if match else "[X]"
        print(f"{status} {expected:<40} {predicted:<40}")
    
    print("="*80)
    print(f"Pattern Test Doğruluk: {correct}/{len(test_cases)} ({correct/len(test_cases)*100:.1f}%)")
    
    return correct, len(test_cases)

def main():
    print("\n")
    print("SON KAPSAMLI TEST BASLIYOR...")
    print("="*80)
    print("\n[1/2] Kategori Test (Dataset'ten örnekler)")
    print("-" * 80)
    cat_results, cat_correct, cat_total = test_all_19_categories()
    
    print("\n[2/2] Pattern Detection Test")
    print("-" * 80)
    pattern_correct, pattern_total = test_pattern_detection()
    
    print("\n" + "="*80)
    print("GENEL SONUÇ")
    print("="*80)
    print(f"Kategori Test: {cat_correct}/{cat_total} ({cat_correct/cat_total*100:.1f}%)")
    print(f"Pattern Test: {pattern_correct}/{pattern_total} ({pattern_correct/pattern_total*100:.1f}%)")
    print(f"\n[OK] Sistem hazir! Tum testler tamamlandi.")
    print("="*80)

if __name__ == '__main__':
    main()

