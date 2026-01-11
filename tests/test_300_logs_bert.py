"""
300 Log Test - BERT + XGBoost Performans Kontrolü
"""
import os
import json
from pathlib import Path
from analyzer import LogAnalyzer
import warnings
import random
warnings.filterwarnings('ignore')

def test_logs_comprehensive(directories, max_logs=300):
    """Farklı klasörlerden karışık log dosyalarını test et"""
    analyzer = LogAnalyzer()
    results = []
    
    # Tüm log dosyalarını topla
    all_log_files = []
    for directory in directories:
        log_files = list(Path(directory).rglob('*.log'))
        all_log_files.extend(log_files)
    
    # Karıştır ve limit uygula
    random.shuffle(all_log_files)
    log_files = all_log_files[:max_logs]
    
    print(f"\n{'='*80}")
    print(f"300 LOG TEST - BERT + XGBoost Performans Kontrolu")
    print(f"{'='*80}\n")
    print(f"Toplam Log Dosyasi: {len(log_files)}")
    print(f"Test basliyor...\n")
    
    success_count = 0
    error_count = 0
    
    for idx, log_file in enumerate(log_files, 1):
        try:
            with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                log_content = f.read()
            
            if len(log_content.strip()) < 10:  # Çok kısa logları atla
                continue
                
            result = analyzer.analyze_log(log_content)
            
            # Sonuçları kaydet
            results.append({
                'file': str(log_file.name),
                'directory': str(log_file.parent.name),
                'status': result['status'],
                'category': result['category'],
                'total_errors': result['total_errors'],
                'error_count': len(result['errors']),
                'confidence': result.get('confidence', 0),
                'top_exception': result['top_exception']
            })
            
            success_count += 1
            
            # İlerleme göstergesi
            if idx % 50 == 0:
                print(f"[{idx}/{len(log_files)}] Test edildi... (Basarili: {success_count})")
            
        except Exception as e:
            error_count += 1
            results.append({
                'file': str(log_file.name),
                'directory': str(log_file.parent.name),
                'status': 'ERROR',
                'error': str(e)[:100]
            })
            if idx % 50 == 0:
                print(f"[{idx}/{len(log_files)}] Hata: {error_count}")
    
    return results, success_count, error_count

def analyze_results(results):
    """Test sonuçlarını detaylı analiz et"""
    print(f"\n{'='*80}")
    print("SONUC ANALIZI")
    print(f"{'='*80}\n")
    
    total = len(results)
    valid_results = [r for r in results if 'error' not in r]
    
    print(f"Toplam Test Edilen: {total}")
    print(f"Basarili Analiz: {len(valid_results)}")
    print(f"Hatali: {total - len(valid_results)}\n")
    
    if len(valid_results) == 0:
        print("Analiz edilecek sonuc yok!")
        return
    
    # Status dağılımı
    statuses = {}
    for r in valid_results:
        status = r['status']
        statuses[status] = statuses.get(status, 0) + 1
    
    print("Status Dagilimi:")
    for status, count in sorted(statuses.items(), key=lambda x: x[1], reverse=True):
        print(f"  {status:<12}: {count:>4} ({count/len(valid_results)*100:.1f}%)")
    
    # Kategori dağılımı
    categories = {}
    for r in valid_results:
        cat = r['category']
        categories[cat] = categories.get(cat, 0) + 1
    
    print(f"\nKategori Dagilimi:")
    for cat, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
        print(f"  {cat:<30}: {count:>4} ({count/len(valid_results)*100:.1f}%)")
    
    # Güven skorları
    confidences = [r.get('confidence', 0) for r in valid_results if 'confidence' in r]
    if confidences:
        avg_confidence = sum(confidences) / len(confidences)
        min_confidence = min(confidences)
        max_confidence = max(confidences)
        print(f"\nGuven Skorlari:")
        print(f"  Ortalama: {avg_confidence:.3f}")
        print(f"  Minimum: {min_confidence:.3f}")
        print(f"  Maksimum: {max_confidence:.3f}")
        low_confidence = sum(1 for c in confidences if c < 0.5)
        print(f"  Dusuk guven (<0.5): {low_confidence} ({low_confidence/len(confidences)*100:.1f}%)")
    
    # Hata analizi
    zero_error_results = [r for r in valid_results if r['total_errors'] == 0]
    high_error_results = [r for r in valid_results if r['total_errors'] > 20]
    
    print(f"\nHata Analizi:")
    print(f"  Hata sayisi 0 olan: {len(zero_error_results)} ({len(zero_error_results)/len(valid_results)*100:.1f}%)")
    print(f"  Hata sayisi >20 olan: {len(high_error_results)} ({len(high_error_results)/len(valid_results)*100:.1f}%)")
    
    # İlginç durumlar
    print(f"\nIlginc Durumlar:")
    
    # FAILURE ama 0 hata
    failure_zero = [r for r in valid_results if r['status'] == 'FAILURE' and r['total_errors'] == 0]
    if failure_zero:
        print(f"  [!] FAILURE ama 0 hata ({len(failure_zero)} adet):")
        for r in failure_zero[:5]:
            print(f"      - {r['file']} ({r['directory']})")
    
    # SUCCESS ama çok hata
    success_high_error = [r for r in valid_results if r['status'] == 'SUCCESS' and r['total_errors'] > 10]
    if success_high_error:
        print(f"  [!] SUCCESS ama >10 hata ({len(success_high_error)} adet):")
        for r in success_high_error[:5]:
            print(f"      - {r['file']} ({r['directory']}): {r['total_errors']} hata")
    
    # Düşük güven skorlu
    low_conf = [r for r in valid_results if r.get('confidence', 1) < 0.5]
    if low_conf:
        print(f"  [!] Dusuk guven skoru (<0.5) ({len(low_conf)} adet):")
        for r in low_conf[:5]:
            print(f"      - {r['file']} ({r['directory']}): {r.get('confidence', 0):.3f}")
    
    return {
        'total': total,
        'valid': len(valid_results),
        'statuses': statuses,
        'categories': categories,
        'avg_confidence': avg_confidence if confidences else 0,
        'failure_zero_error': len(failure_zero),
        'success_high_error': len(success_high_error),
        'low_confidence': len(low_conf)
    }

def main():
    print("="*80)
    print("BERT + XGBoost PERFORMANS TESTI - 300 LOG")
    print("="*80)
    
    # Test edilecek klasörler
    test_directories = [
        'sample_logs',
        'logs/TIMEOUT_ERROR_JOB',
        'logs/TEST_FAILURE_JOB',
        'logs/DISK_SPACE_ERROR_JOB',
        'logs/BUILD_TOOL_ERROR_JOB',
        'logs/AGENT_ERROR_JOB',
        'logs/MEMORY_ERROR_JOB',
        'logs/NETWORK_ERROR_JOB',
        'logs/GIT_ERROR_JOB',
        'logs/COMPILATION_ERROR_JOB'
    ]
    
    # Sadece var olan klasörleri kullan
    existing_dirs = [d for d in test_directories if Path(d).exists()]
    
    results, success, errors = test_logs_comprehensive(existing_dirs, max_logs=300)
    
    analysis = analyze_results(results)
    
    # Sonuçları JSON'a kaydet
    with open('test_300_logs_results.json', 'w', encoding='utf-8') as f:
        json.dump({
            'results': results,
            'analysis': analysis,
            'summary': {
                'total_tested': len(results),
                'successful': success,
                'errors': errors
            }
        }, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*80}")
    print("OZET")
    print(f"{'='*80}")
    print(f"Toplam Test Edilen: {len(results)}")
    print(f"Basarili: {success}")
    print(f"Hatali: {errors}")
    print(f"\n[OK] Sonuclar 'test_300_logs_results.json' dosyasina kaydedildi.")
    print("="*80)

if __name__ == '__main__':
    main()

