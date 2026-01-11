"""
Detaylı sonuç analizi - Özellikle çıktı vermeyen logları kontrol et
"""

import json
import os
from collections import defaultdict

def analyze_detailed_results(json_file):
    """Test sonuçlarını detaylı analiz et"""
    with open(json_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    results = data['results']
    
    print("=" * 80)
    print("DETAYLI SONUÇ ANALİZİ")
    print("=" * 80)
    print(f"Toplam Test: {data['total_tested']}")
    print(f"Doğruluk: {data['accuracy']:.2f}%")
    print(f"Doğru: {data['correct']}, Yanlış: {data['incorrect']}")
    print()
    
    # UNKNOWN status'lu logları bul
    unknown_logs = [r for r in results if r.get('predicted_status') == 'UNKNOWN']
    print("-" * 80)
    print("UNKNOWN STATUS'LU LOGLAR (Çıktı Vermeyenler)")
    print("-" * 80)
    print(f"Toplam UNKNOWN: {len(unknown_logs)}")
    
    for i, log in enumerate(unknown_logs[:5], 1):
        print(f"\n{i}. Dosya: {os.path.basename(log.get('filepath', 'N/A'))}")
        print(f"   Beklenen: {log.get('expected_status', 'N/A')}")
        print(f"   Tahmin: {log.get('predicted_status', 'N/A')}")
        print(f"   Güven: {log.get('confidence', 0)*100:.1f}%")
        print(f"   Kategori: {log.get('category', 'N/A')}")
        print(f"   Toplam Hata: {log.get('total_errors', 0)}")
        
        # Log içeriğini kontrol et
        try:
            filepath = log.get('filepath')
            if filepath and os.path.exists(filepath):
                with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                
                content_lower = content.lower()
                
                # Status pattern'lerini kontrol et
                patterns_found = []
                if 'finished: failure' in content_lower:
                    patterns_found.append("'finished: failure'")
                if 'finished: unstable' in content_lower:
                    patterns_found.append("'finished: unstable'")
                if 'finished: success' in content_lower:
                    patterns_found.append("'finished: success'")
                if 'finished: aborted' in content_lower:
                    patterns_found.append("'finished: aborted'")
                if 'build result to unstable' in content_lower:
                    patterns_found.append("'build result to unstable'")
                if 'build successful' in content_lower:
                    patterns_found.append("'build successful'")
                if 'build failure' in content_lower:
                    patterns_found.append("'build failure'")
                
                if patterns_found:
                    print(f"   ⚠️ Log'da bulunan pattern'ler: {', '.join(patterns_found)}")
                else:
                    print(f"   ⚠️ Log'da açık status pattern'i bulunamadı!")
                
                # Log uzunluğu
                print(f"   Log uzunluğu: {len(content)} karakter")
                
                # Son 300 karakteri göster
                print(f"\n   Log sonu (son 300 karakter):")
                print("   " + "-" * 76)
                last_part = content[-300:].replace('\n', '\\n')
                print(f"   {last_part[:250]}...")
                print("   " + "-" * 76)
        except Exception as e:
            print(f"   [ERROR] Log okunamadı: {e}")
    
    # Beklenen status'u olmayan loglar
    no_expected_status = [r for r in results if not r.get('expected_status') or r.get('expected_status') == 'UNKNOWN']
    print("\n" + "-" * 80)
    print("BEKLENEN STATUS'U OLMAYAN LOGLAR")
    print("-" * 80)
    print(f"Toplam: {len(no_expected_status)}")
    
    for i, log in enumerate(no_expected_status[:3], 1):
        print(f"\n{i}. Dosya: {os.path.basename(log.get('filepath', 'N/A'))}")
        print(f"   Beklenen: {log.get('expected_status', 'YOK')}")
        print(f"   Tahmin: {log.get('predicted_status', 'N/A')}")
        print(f"   Güven: {log.get('confidence', 0)*100:.1f}%")
    
    # Yanlış tahminleri analiz et
    incorrect_results = [r for r in results if not r.get('is_correct', True)]
    
    print("\n" + "=" * 80)
    print("YANLIŞ TAHMİN EDİLEN LOGLAR (Detaylı)")
    print("=" * 80)
    print(f"Toplam yanlış: {len(incorrect_results)}")
    
    # Hata tiplerine göre grupla
    error_types = defaultdict(list)
    for r in incorrect_results:
        key = f"{r.get('expected_status', 'N/A')} -> {r.get('predicted_status', 'N/A')}"
        error_types[key].append(r)
    
    # Her hata tipi için örnekleri göster
    for error_type, examples in sorted(error_types.items(), key=lambda x: len(x[1]), reverse=True):
        print(f"\n{error_type}: {len(examples)} adet")
        print("-" * 80)
        
        # İlk 2 örneği göster
        for i, example in enumerate(examples[:2], 1):
            print(f"\nÖrnek {i}:")
            print(f"  Dosya: {os.path.basename(example.get('filepath', 'N/A'))}")
            print(f"  Beklenen: {example.get('expected_status', 'N/A')}")
            print(f"  Tahmin: {example.get('predicted_status', 'N/A')}")
            print(f"  Güven: {example.get('confidence', 0)*100:.1f}%")
            print(f"  Kategori: {example.get('category', 'N/A')}")
            print(f"  Hata Sayısı: {example.get('total_errors', 0)}")
            
            # Log içeriğini oku ve kontrol et
            try:
                filepath = example.get('filepath')
                if filepath and os.path.exists(filepath):
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    
                    content_lower = content.lower()
                    log_end = content[-2000:].lower() if len(content) > 2000 else content_lower
                    
                    # Status pattern'lerini kontrol et
                    patterns_found = []
                    if 'finished: failure' in log_end:
                        patterns_found.append("'finished: failure' (log sonunda)")
                    elif 'finished: failure' in content_lower:
                        patterns_found.append("'finished: failure' (log içinde)")
                    
                    if 'finished: unstable' in log_end:
                        patterns_found.append("'finished: unstable' (log sonunda)")
                    elif 'finished: unstable' in content_lower:
                        patterns_found.append("'finished: unstable' (log içinde)")
                    
                    if 'finished: aborted' in log_end:
                        patterns_found.append("'finished: aborted' (log sonunda)")
                    elif 'finished: aborted' in content_lower:
                        patterns_found.append("'finished: aborted' (log içinde)")
                    
                    if 'finished: success' in log_end:
                        patterns_found.append("'finished: success' (log sonunda)")
                    elif 'finished: success' in content_lower:
                        patterns_found.append("'finished: success' (log içinde)")
                    
                    if 'build successful' in log_end:
                        patterns_found.append("'build successful' (log sonunda)")
                    elif 'build successful' in content_lower:
                        patterns_found.append("'build successful' (log içinde)")
                    
                    if patterns_found:
                        print(f"  Log'da bulunan pattern'ler:")
                        for p in patterns_found:
                            print(f"    - {p}")
                    else:
                        print(f"  ⚠️ Log'da açık status pattern'i bulunamadı!")
                    
                    # Son 500 karakteri göster
                    print(f"\n  Log sonu (son 500 karakter):")
                    print("  " + "-" * 76)
                    last_part = content[-500:].replace('\n', '\\n')
                    print(f"  {last_part[:400]}...")
                    print("  " + "-" * 76)
                    
            except Exception as e:
                print(f"  [ERROR] Log okunamadı: {e}")
    
    # İstatistikler
    print("\n" + "=" * 80)
    print("ÖZET İSTATİSTİKLER")
    print("=" * 80)
    
    # Status dağılımı
    status_dist = defaultdict(lambda: {'count': 0, 'correct': 0, 'total_confidence': 0})
    for r in results:
        status = r.get('predicted_status', 'UNKNOWN')
        status_dist[status]['count'] += 1
        status_dist[status]['total_confidence'] += r.get('confidence', 0)
        if r.get('is_correct', False):
            status_dist[status]['correct'] += 1
    
    print("\nStatus Bazında Doğruluk:")
    for status in sorted(status_dist.keys()):
        data = status_dist[status]
        accuracy = (data['correct'] / data['count'] * 100) if data['count'] > 0 else 0
        avg_conf = (data['total_confidence'] / data['count'] * 100) if data['count'] > 0 else 0
        print(f"  {status:<12}: {data['count']:>5} adet, Doğruluk: {accuracy:>5.1f}%, Ort. Güven: {avg_conf:>5.1f}%")
    
    # Güven skorlarına göre analiz
    high_confidence = [r for r in results if r.get('confidence', 0) >= 0.9]
    medium_confidence = [r for r in results if 0.7 <= r.get('confidence', 0) < 0.9]
    low_confidence = [r for r in results if r.get('confidence', 0) < 0.7]
    
    print(f"\nGüven Skorlarına Göre:")
    print(f"  Yüksek Güven (>=90%): {len(high_confidence)} adet")
    high_correct = sum(1 for r in high_confidence if r.get('is_correct', False))
    if len(high_confidence) > 0:
        print(f"    Doğruluk: {high_correct/len(high_confidence)*100:.2f}%")
    
    print(f"  Orta Güven (70-90%): {len(medium_confidence)} adet")
    med_correct = sum(1 for r in medium_confidence if r.get('is_correct', False))
    if len(medium_confidence) > 0:
        print(f"    Doğruluk: {med_correct/len(medium_confidence)*100:.2f}%")
    
    print(f"  Düşük Güven (<70%): {len(low_confidence)} adet")
    low_correct = sum(1 for r in low_confidence if r.get('is_correct', False))
    if len(low_confidence) > 0:
        print(f"    Doğruluk: {low_correct/len(low_confidence)*100:.2f}%")
    
    # Yanlış tahminlerin güven skorları
    incorrect_confidences = [r.get('confidence', 0) for r in incorrect_results]
    if incorrect_confidences:
        print(f"\nYanlış Tahminlerin İstatistikleri:")
        print(f"  Ortalama Güven: {sum(incorrect_confidences)/len(incorrect_confidences)*100:.1f}%")
        print(f"  En yüksek: {max(incorrect_confidences)*100:.1f}%")
        print(f"  En düşük: {min(incorrect_confidences)*100:.1f}%")
    
    print("\n" + "=" * 80)
    print("SONUÇ")
    print("=" * 80)
    print(f"✅ Genel Doğruluk: {data['accuracy']:.2f}%")
    print(f"✅ Yüksek Güven Tahminler: {len(high_confidence)} adet ({len(high_confidence)/len(results)*100:.1f}%)")
    print(f"⚠️ UNKNOWN Status: {len(unknown_logs)} adet")
    print(f"⚠️ Yanlış Tahmin: {len(incorrect_results)} adet ({len(incorrect_results)/len(results)*100:.2f}%)")

if __name__ == '__main__':
    import glob
    # En son test sonuç dosyasını bul
    result_files = glob.glob('test_results_*.json')
    if result_files:
        latest = max(result_files, key=os.path.getmtime)
        print(f"Analiz ediliyor: {latest}\n")
        analyze_detailed_results(latest)
    else:
        print("Test sonuç dosyası bulunamadı!")

