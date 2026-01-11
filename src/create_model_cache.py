#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Bu script, LogAnalyzer sınıfını başlatır ve modelleri diskte önbelleğe alır.
Bu sayede, Streamlit uygulaması her başlatıldığında model eğitimi tekrar yapılmaz.
"""

import os
import sys
from analyzer import LogAnalyzer

def main():
    print("LogAnalyzer model önbellekleme scripti başlatılıyor...")
    print("Bu işlem ilk kez çalıştırıldığında uzun sürebilir (10-30 dakika)...")
    
    try:
        # LogAnalyzer sınıfını başlat (bu işlem model eğitimi yapar ve önbelleğe alır)
        analyzer = LogAnalyzer()
        
        print("\n✅ Model eğitimi tamamlandı ve önbelleğe alındı!")
        print("model_cache/ klasöründe şu dosyalar oluşturuldu:")
        cache_dir = 'model_cache'
        for file in os.listdir(cache_dir):
            file_path = os.path.join(cache_dir, file)
            size = os.path.getsize(file_path)
            print(f"  - {file} ({size / (1024*1024):.2f} MB)")
        
        print("\nArtık streamlit run app.py komutu çok daha hızlı çalışacak!")
        print("Çünkü modeller diskten yüklenecek, her seferinde eğitilmeyecek.")
        
    except FileNotFoundError as e:
        print(f"❌ Hata: {e}")
        print("Lütfen 'final_hybrid_clustered_FIXED.csv' dosyasının mevcut olduğundan emin olun.")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Beklenmeyen bir hata oluştu: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()