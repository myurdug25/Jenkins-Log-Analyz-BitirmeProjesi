#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Bu script, belirtilen klasörlerdeki log dosyalarını rastgele seçerek
LogAnalyzer ile test eder ve sonuçları değerlendirir.
"""

import os
import glob
import random
from typing import List, Dict
from analyzer import LogAnalyzer

def get_all_log_files() -> List[str]:
    """Tüm log dosyalarını topla"""
    log_files = []
    
    # İki klasördeki tüm log dosyalarını bul
    log_dirs = [
        "c:/Users/MURAT/Desktop/dsadsa/logs/**/*/*.log",
        "c:/Users/MURAT/Desktop/dsadsa/sample_logs/*.log"
    ]
    
    for log_pattern in log_dirs:
        files = glob.glob(log_pattern, recursive=True)
        log_files.extend(files)
    
    print(f"Toplam {len(log_files)} log dosyası bulundu")
    return log_files

def read_log_file(file_path: str) -> str:
    """Bir log dosyasını güvenli bir şekilde oku"""
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    except Exception as e:
        print(f"Dosya okuma hatası {file_path}: {e}")
        return ""

def test_random_logs(analyzer: LogAnalyzer, log_files: List[str], num_tests: int = 300):
    """Rastgele log dosyalarını test et"""
    if len(log_files) < num_tests:
        print(f"Uyarı: Sadece {len(log_files)} log dosyası var, {num_tests} test yapılamaz")
        selected_files = log_files
    else:
        selected_files = random.sample(log_files, num_tests)
    
    print(f"{num_tests} rastgele log dosyası seçildi, test başlıyor...")
    
    results = []
    correct_predictions = 0
    total_tests = len(selected_files)
    
    for i, file_path in enumerate(selected_files, 1):
        try:
            log_content = read_log_file(file_path)
            
            if not log_content.strip():
                print(f"{i}/{total_tests} - Boş dosya atlandı: {file_path}")
                continue
            
            # Analyzer ile analiz yap
            result = analyzer.analyze_log(log_content)
            
            # Basitçe sonuçları kaydet
            result_info = {
                'file_path': file_path,
                'status': result.get('status', 'UNKNOWN'),
                'category': result.get('category', 'Unknown'),
                'confidence': result.get('confidence', 0),
                'total_errors': result.get('total_errors', 0),
                'error_types': result.get('error_types', {}),
                'success': result.get('status') in ['SUCCESS', 'FAILURE', 'ABORTED', 'UNSTABLE']
            }
            
            results.append(result_info)
            
            if result_info['success']:
                correct_predictions += 1
            
            print(f"{i}/{total_tests} - {os.path.basename(file_path)} - Status: {result_info['status']}, Category: {result_info['category']}, Confidence: {result_info['confidence']:.2f}")
            
        except Exception as e:
            print(f"{i}/{total_tests} - Hata {file_path}: {e}")
            continue
    
    # Sonuçları özetle
    print("\n" + "="*60)
    print("TEST SONUÇLARI ÖZETİ")
    print("="*60)
    print(f"Toplam test edilen log: {len(results)}")
    print(f"Başarılı analiz: {correct_predictions}")
    if len(results) > 0:
        success_rate = correct_predictions/len(results)*100
        print(f"Başarı oranı: {success_rate:.2f}%")
    else:
        print("Başarı oranı: 0%")
    
    # Kategori dağılımı
    if results:
        categories = {}
        statuses = {}
        
        for result in results:
            cat = result['category']
            status = result['status']
            categories[cat] = categories.get(cat, 0) + 1
            statuses[status] = statuses.get(status, 0) + 1
        
        print(f"\nDurum Dağılımı:")
        for status, count in sorted(statuses.items()):
            print(f"  {status}: {count}")
        
        print(f"\nKategori Dağılımı (ilk 10):")
        for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True)[:10]:
            print(f"  {category}: {count}")
    
    return results

def main():
    print("Log Analyzer Test Script'i Başlatılıyor...")
    
    # Analyzer'ı başlat
    print("Analyzer başlatılıyor...")
    analyzer = LogAnalyzer()
    print("Analyzer başarıyla başlatıldı!")
    
    # Tüm log dosyalarını topla
    log_files = get_all_log_files()
    
    if not log_files:
        print("Hiç log dosyası bulunamadı!")
        return
    
    # Rastgele logları test et
    results = test_random_logs(analyzer, log_files, 300)
    
    print("\nTest tamamlandı!")

if __name__ == "__main__":
    main()