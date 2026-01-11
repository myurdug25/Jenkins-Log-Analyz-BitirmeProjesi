"""
Test sonuçlarını analiz et ve içerikle örtüşmeyi kontrol et
"""

import json
import os
from collections import defaultdict

def analyze_results(json_file):
    """Test sonuçlarını analiz et"""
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
    
    # Yanlış tahminleri kategorize et
    incorrect_results = [r for r in results if not r['is_correct']]
    
    print("-" * 80)
    print("YANLIŞ TAHMİN EDİLEN LOGLAR")
    print("-" * 80)
    print(f"Toplam yanlış: {len(incorrect_results)}")
    print()
    
    # Hata tiplerine göre grupla
    error_types = defaultdict(list)
    for r in incorrect_results:
        key = f"{r['expected_status']} -> {r['predicted_status']}"
        error_types[key].append(r)
    
    # Her hata tipi için örnekleri göster
    for error_type, examples in error_types.items():
        print(f"\n{error_type}: {len(examples)} adet")
        print("-" * 80)
        
        # İlk 3 örneği göster
        for i, example in enumerate(examples[:3], 1):
            print(f"\nÖrnek {i}:")
            print(f"  Dosya: {os.path.basename(example['filepath'])}")
            print(f"  Beklenen: {example['expected_status']}")
            print(f"  Tahmin: {example['predicted_status']}")
            print(f"  Güven: {example['confidence']*100:.1f}%")
            print(f"  Kategori: {example['category']}")
            print(f"  Hata Sayısı: {example['total_errors']}")
            
            # Log içeriğini oku ve kontrol et
            try:
                with open(example['filepath'], 'r', encoding='utf-8', errors='ignore') as f:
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
                    print(f"  Log'da bulunan pattern'ler: {', '.join(patterns_found)}")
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
    
    # Doğru tahminler için örnekler
    print("\n" + "=" * 80)
    print("DOĞRU TAHMİN EDİLEN LOGLAR (Örnekler)")
    print("=" * 80)
    
    correct_results = [r for r in results if r['is_correct']]
    
    # Her status için bir örnek göster
    status_examples = defaultdict(list)
    for r in correct_results:
        if r['predicted_status'] not in status_examples:
            status_examples[r['predicted_status']].append(r)
    
    for status, examples in status_examples.items():
        if examples:
            example = examples[0]
            print(f"\n{status} (Doğru Tahmin):")
            print(f"  Dosya: {os.path.basename(example['filepath'])}")
            print(f"  Güven: {example['confidence']*100:.1f}%")
            print(f"  Kategori: {example['category']}")
            
            try:
                with open(example['filepath'], 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                
                content_lower = content.lower()
                patterns_found = []
                if 'finished: failure' in content_lower:
                    patterns_found.append("'finished: failure'")
                if 'finished: unstable' in content_lower:
                    patterns_found.append("'finished: unstable'")
                if 'finished: success' in content_lower:
                    patterns_found.append("'finished: success'")
                if 'build result to unstable' in content_lower:
                    patterns_found.append("'build result to unstable'")
                
                if patterns_found:
                    print(f"  Log'da bulunan pattern: {patterns_found[0]}")
            except:
                pass
    
    # İstatistikler
    print("\n" + "=" * 80)
    print("ÖZET İSTATİSTİKLER")
    print("=" * 80)
    
    # Güven skorlarına göre analiz
    high_confidence = [r for r in results if r['confidence'] >= 0.9]
    medium_confidence = [r for r in results if 0.7 <= r['confidence'] < 0.9]
    low_confidence = [r for r in results if r['confidence'] < 0.7]
    
    print(f"\nYüksek Güven (>=90%): {len(high_confidence)} adet")
    high_correct = sum(1 for r in high_confidence if r['is_correct'])
    if len(high_confidence) > 0:
        print(f"  Doğruluk: {high_correct/len(high_confidence)*100:.2f}%")
    
    print(f"\nOrta Güven (70-90%): {len(medium_confidence)} adet")
    med_correct = sum(1 for r in medium_confidence if r['is_correct'])
    if len(medium_confidence) > 0:
        print(f"  Doğruluk: {med_correct/len(medium_confidence)*100:.2f}%")
    
    print(f"\nDüşük Güven (<70%): {len(low_confidence)} adet")
    low_correct = sum(1 for r in low_confidence if r['is_correct'])
    if len(low_confidence) > 0:
        print(f"  Doğruluk: {low_correct/len(low_confidence)*100:.2f}%")
    
    # Yanlış tahminlerin güven skorları
    incorrect_confidences = [r['confidence'] for r in incorrect_results]
    if incorrect_confidences:
        print(f"\nYanlış Tahminlerin Ortalama Güven Skoru: {sum(incorrect_confidences)/len(incorrect_confidences)*100:.1f}%")
        print(f"  En yüksek: {max(incorrect_confidences)*100:.1f}%")
        print(f"  En düşük: {min(incorrect_confidences)*100:.1f}%")

if __name__ == '__main__':
    import glob
    # En son test sonuç dosyasını bul
    result_files = glob.glob('test_results_*.json')
    if result_files:
        latest = max(result_files, key=os.path.getmtime)
        print(f"Analiz ediliyor: {latest}\n")
        analyze_results(latest)
    else:
        print("Test sonuç dosyası bulunamadı!")

