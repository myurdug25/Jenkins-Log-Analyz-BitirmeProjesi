#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Basit test scripti - 300 rasgele log dosyasını analiz eder
"""

import os
import glob
import random
from analyzer import LogAnalyzer

def main():
    print("Basit log testi başlatılıyor...")
    
    # Analyzer'ı başlat
    print("Analyzer başlatılıyor...")
    analyzer = LogAnalyzer()
    print("Analyzer başarıyla başlatıldı!")
    
    # Tüm log dosyalarını topla
    log_dirs = [
        "c:/Users/MURAT/Desktop/dsadsa/logs/**/*/*.log",
        "c:/Users/MURAT/Desktop/dsadsa/sample_logs/*.log"
    ]
    
    all_files = []
    for log_pattern in log_dirs:
        files = glob.glob(log_pattern, recursive=True)
        all_files.extend(files)
    
    print(f"Toplam {len(all_files)} log dosyası bulundu")
    
    # Rasgele 300 dosya seç
    if len(all_files) > 300:
        selected_files = random.sample(all_files, 300)
    else:
        selected_files = all_files
    
    print(f"{len(selected_files)} rasgele dosya seçildi, test başlıyor...")
    
    results = []
    success_count = 0
    
    for i, file_path in enumerate(selected_files, 1):
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                log_content = f.read()
            
            if not log_content.strip():
                continue
            
            # Analyzer ile analiz yap
            result = analyzer.analyze_log(log_content)
            
            # Basit kontrol: status bilgisi var mı?
            status = result.get('status', 'UNKNOWN')
            category = result.get('category', 'Unknown')
            confidence = result.get('confidence', 0)
            
            if status in ['SUCCESS', 'FAILURE', 'ABORTED', 'UNSTABLE']:
                success_count += 1
                
            results.append({
                'status': status,
                'category': category,
                'confidence': confidence
            })
            
            if i % 50 == 0:
                print(f"{i}/300 tamamlandı")
                
        except Exception as e:
            print(f"Hata {file_path}: {e}")
            continue
    
    # Sonuçları yazdır
    print(f"\nTest tamamlandı!")
    print(f"Başarılı analiz sayısı: {success_count}/{len(results)}")
    print(f"Başarı oranı: {success_count/len(results)*100:.2f}%")
    
    # Örnek birkaç sonuç göster
    print(f"\nÖrnek sonuçlar:")
    for i, result in enumerate(results[:10]):
        print(f"{i+1}. Status: {result['status']}, Category: {result['category']}, Confidence: {result['confidence']:.2f}")

if __name__ == "__main__":
    main()