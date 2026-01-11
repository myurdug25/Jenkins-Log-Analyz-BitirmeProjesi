"""
Batch Log Test Script
1000-2000 log dosyasını test eder ve doğruluğu kontrol eder
"""

import os
import glob
import random
from pathlib import Path
from datetime import datetime
import json
from collections import defaultdict
from src.analyzer import LogAnalyzer

def find_all_log_files(base_dir='data/failed_logs'):
    """Tüm log dosyalarını bul"""
    log_files = []
    
    # Farklı uzantıları kontrol et
    extensions = ['*.log', '*.txt', '*.out']
    
    for ext in extensions:
        pattern = os.path.join(base_dir, '**', ext)
        log_files.extend(glob.glob(pattern, recursive=True))
    
    print(f"[INFO] Toplam {len(log_files)} log dosyası bulundu")
    return log_files

def extract_expected_status_from_filename(filepath):
    """Dosya adından veya içerikten beklenen status'u çıkar"""
    filename = os.path.basename(filepath).lower()
    dirname = os.path.basename(os.path.dirname(filepath)).lower()
    
    # Klasör adından çıkarım
    if 'failed' in dirname or 'failed' in filename:
        return 'FAILURE'
    elif 'unstable' in dirname or 'unstable' in filename:
        return 'UNSTABLE'
    elif 'success' in dirname or 'success' in filename:
        return 'SUCCESS'
    elif 'aborted' in dirname or 'aborted' in filename:
        return 'ABORTED'
    
    return None

def extract_expected_status_from_content(content):
    """Log içeriğinden beklenen status'u çıkar"""
    content_lower = content.lower()
    
    # En güvenilir pattern'ler
    if 'finished: failure' in content_lower:
        return 'FAILURE'
    elif 'finished: unstable' in content_lower or 'build result to unstable' in content_lower:
        return 'UNSTABLE'
    elif 'finished: success' in content_lower or 'build successful' in content_lower:
        return 'SUCCESS'
    elif 'finished: aborted' in content_lower or 'aborted' in content_lower:
        return 'ABORTED'
    
    # Test failure pattern'leri
    if re.search(r'tests?\s+run:.*failures?:\s*[1-9]\d*', content_lower):
        return 'FAILURE'
    
    return None

def test_log_file(analyzer, filepath):
    """Tek bir log dosyasını test et"""
    try:
        # Dosyayı oku
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        
        if len(content.strip()) == 0:
            return None
        
        # Beklenen status'u belirle
        expected_status = extract_expected_status_from_content(content)
        if expected_status is None:
            expected_status = extract_expected_status_from_filename(filepath)
        
        # Analiz et
        results = analyzer.analyze_log(content)
        
        predicted_status = results['status']
        confidence = results['confidence']
        category = results.get('category', 'Unknown')
        
        # Doğruluk kontrolü
        is_correct = (expected_status is None) or (predicted_status == expected_status)
        
        return {
            'filepath': filepath,
            'expected_status': expected_status,
            'predicted_status': predicted_status,
            'confidence': confidence,
            'category': category,
            'is_correct': is_correct,
            'total_errors': results.get('total_errors', 0),
            'file_size': len(content)
        }
    except Exception as e:
        print(f"[ERROR] {filepath}: {str(e)}")
        return None

def run_batch_test(num_logs=1500):
    """Batch test çalıştır"""
    print("=" * 80)
    print("BATCH LOG TEST BAŞLIYOR")
    print("=" * 80)
    print(f"Hedef: {num_logs} log dosyası test edilecek")
    print(f"Başlangıç zamanı: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Analyzer'ı başlat
    print("\n[1/4] Analyzer başlatılıyor...")
    analyzer = LogAnalyzer()
    print("[OK] Analyzer hazır")
    
    # Log dosyalarını bul
    print("\n[2/4] Log dosyaları aranıyor...")
    all_logs = find_all_log_files()
    
    if len(all_logs) == 0:
        print("[ERROR] Hiç log dosyası bulunamadı!")
        return
    
    # Rastgele seç (veya hepsini al)
    if len(all_logs) > num_logs:
        selected_logs = random.sample(all_logs, num_logs)
        print(f"[INFO] {num_logs} log dosyası rastgele seçildi")
    else:
        selected_logs = all_logs
        print(f"[INFO] Tüm {len(selected_logs)} log dosyası kullanılacak")
    
    # Test et
    print("\n[3/4] Log dosyaları test ediliyor...")
    print("Bu işlem uzun sürebilir, lütfen bekleyin...\n")
    
    results = []
    stats = defaultdict(int)
    status_confusion = defaultdict(lambda: defaultdict(int))
    category_distribution = defaultdict(int)
    confidence_by_status = defaultdict(list)
    
    for i, log_file in enumerate(selected_logs, 1):
        if i % 100 == 0:
            print(f"[PROGRESS] {i}/{len(selected_logs)} log test edildi...")
        
        result = test_log_file(analyzer, log_file)
        
        if result:
            results.append(result)
            
            # İstatistikler
            stats['total_tested'] += 1
            stats[result['predicted_status']] += 1
            
            if result['expected_status']:
                stats['has_expected'] += 1
                if result['is_correct']:
                    stats['correct'] += 1
                else:
                    stats['incorrect'] += 1
                    status_confusion[result['expected_status']][result['predicted_status']] += 1
            
            category_distribution[result['category']] += 1
            confidence_by_status[result['predicted_status']].append(result['confidence'])
    
    # Sonuçları analiz et
    print("\n[4/4] Sonuçlar analiz ediliyor...")
    
    # Rapor oluştur
    print("\n" + "=" * 80)
    print("TEST SONUÇLARI")
    print("=" * 80)
    print(f"Toplam test edilen: {stats['total_tested']}")
    print(f"Beklenen status'u olan: {stats['has_expected']}")
    print(f"Doğru tahmin: {stats['correct']}")
    print(f"Yanlış tahmin: {stats['incorrect']}")
    
    if stats['has_expected'] > 0:
        accuracy = (stats['correct'] / stats['has_expected']) * 100
        print(f"\nDoğruluk Oranı: {accuracy:.2f}%")
    
    print("\n" + "-" * 80)
    print("STATUS DAĞILIMI (Tahmin Edilen)")
    print("-" * 80)
    for status in ['SUCCESS', 'FAILURE', 'UNSTABLE', 'ABORTED', 'UNKNOWN']:
        count = stats[status]
        if count > 0:
            avg_conf = sum(confidence_by_status[status]) / len(confidence_by_status[status]) if confidence_by_status[status] else 0
            print(f"{status:12} : {count:5} adet (Ortalama Güven: {avg_conf*100:.1f}%)")
    
    print("\n" + "-" * 80)
    print("KATEGORİ DAĞILIMI (Top 10)")
    print("-" * 80)
    sorted_categories = sorted(category_distribution.items(), key=lambda x: x[1], reverse=True)
    for category, count in sorted_categories[:10]:
        percentage = (count / stats['total_tested']) * 100
        print(f"{category:30} : {count:5} adet ({percentage:.1f}%)")
    
    if stats['incorrect'] > 0:
        print("\n" + "-" * 80)
        print("HATA MATRİSİ (Expected -> Predicted)")
        print("-" * 80)
        for expected, predicted_dict in status_confusion.items():
            for predicted, count in predicted_dict.items():
                print(f"{expected:12} -> {predicted:12} : {count:4} adet")
    
    # Detaylı sonuçları dosyaya kaydet
    output_file = f"test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    print(f"\n[INFO] Detaylı sonuçlar kaydediliyor: {output_file}")
    
    summary = {
        'test_date': datetime.now().isoformat(),
        'total_tested': stats['total_tested'],
        'has_expected': stats['has_expected'],
        'correct': stats['correct'],
        'incorrect': stats['incorrect'],
        'accuracy': (stats['correct'] / stats['has_expected'] * 100) if stats['has_expected'] > 0 else 0,
        'status_distribution': dict(stats),
        'category_distribution': dict(category_distribution),
        'confusion_matrix': {k: dict(v) for k, v in status_confusion.items()},
        'results': results
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    
    print(f"[OK] Sonuçlar kaydedildi: {output_file}")
    print("\n" + "=" * 80)
    print("TEST TAMAMLANDI")
    print("=" * 80)
    
    return summary

if __name__ == '__main__':
    import re
    # 1500 log test et
    run_batch_test(num_logs=1500)

