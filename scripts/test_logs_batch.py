"""
Rastgele 300 log dosyasını test et ve sonuçları analiz et
"""

import os
import sys
import random
from pathlib import Path
import pandas as pd
from collections import defaultdict
import traceback

# src klasörünü path'e ekle
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from analyzer import LogAnalyzer

def find_log_files(failed_logs_dir='data/failed_logs', logs_dir='logs', max_files=300):
    """Tüm log dosyalarını bul"""
    print("="*80)
    print("LOG DOSYALARI ARANIYOR...")
    print("="*80)
    
    log_files = []
    
    # Failed logs klasöründen
    if os.path.exists(failed_logs_dir):
        failed_logs = list(Path(failed_logs_dir).rglob('*.log')) + list(Path(failed_logs_dir).rglob('*.txt'))
        log_files.extend(failed_logs)
        print(f"[OK] Failed logs bulundu: {len(failed_logs)}")
    
    # Logs klasöründen
    if os.path.exists(logs_dir):
        logs = list(Path(logs_dir).rglob('*.log')) + list(Path(logs_dir).rglob('*.txt'))
        log_files.extend(logs)
        print(f"[OK] Logs bulundu: {len(logs)}")
    
    print(f"[INFO] Toplam log dosyasi: {len(log_files)}")
    
    # Rastgele seç
    if len(log_files) > max_files:
        selected = random.sample(log_files, max_files)
        print(f"[INFO] Rastgele {max_files} dosya secildi")
    else:
        selected = log_files
        print(f"[INFO] Tum dosyalar kullanilacak ({len(selected)})")
    
    return selected

def read_log_file(filepath):
    """Log dosyasını oku"""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        return content
    except Exception as e:
        print(f"⚠️ Dosya okunamadı {filepath}: {e}")
        return None

def test_logs_batch(log_files, analyzer):
    """Log dosyalarını toplu test et"""
    print("\n" + "="*80)
    print("LOG DOSYALARI TEST EDİLİYOR...")
    print("="*80)
    
    results = []
    errors = []
    
    for i, log_file in enumerate(log_files, 1):
        try:
            # Log içeriğini oku
            log_content = read_log_file(log_file)
            if log_content is None or len(log_content.strip()) == 0:
                continue
            
            # Analiz et
            analysis = analyzer.analyze_log(log_content)
            
            # Sonuçları kaydet
            result = {
                'file': str(log_file),
                'file_name': log_file.name,
                'file_size': len(log_content),
                'status': analysis.get('status', 'UNKNOWN'),
                'confidence': analysis.get('confidence', 0.0),
                'category': analysis.get('category', 'Unknown'),
                'error_count': analysis.get('error_count', 0),
                'warning_count': analysis.get('warning_count', 0),
                'test_failures': analysis.get('test_failures', 0),
                'compilation_errors': analysis.get('compilation_errors', 0),
                'git_errors': analysis.get('git_errors', 0),
                'network_errors': analysis.get('network_errors', 0),
                'timeout_errors': analysis.get('timeout_errors', 0),
            }
            
            results.append(result)
            
            # İlerleme göster
            if i % 50 == 0:
                print(f"  [OK] {i}/{len(log_files)} dosya islendi...")
                
        except Exception as e:
            error_info = {
                'file': str(log_file),
                'error': str(e),
                'traceback': traceback.format_exc()
            }
            errors.append(error_info)
            print(f"  [ERROR] Hata ({log_file.name}): {e}")
    
    return results, errors

def analyze_results(results):
    """Sonuçları analiz et"""
    print("\n" + "="*80)
    print("SONUÇ ANALİZİ")
    print("="*80)
    
    if not results:
        print("[ERROR] Analiz edilecek sonuc yok!")
        return
    
    df = pd.DataFrame(results)
    
    # Temel istatistikler
    print("\n[STATS] TEMEL ISTATISTIKLER:")
    print(f"  Toplam test edilen log: {len(df)}")
    print(f"  Ortalama dosya boyutu: {df['file_size'].mean():.0f} karakter")
    print(f"  Ortalama guven skoru: {df['confidence'].mean():.2%}")
    
    # Status dağılımı
    print("\n[STATUS] STATUS DAGILIMI:")
    status_counts = df['status'].value_counts()
    for status, count in status_counts.items():
        percentage = (count / len(df)) * 100
        print(f"  {status:15s}: {count:4d} ({percentage:5.2f}%)")
    
    # Category dağılımı
    print("\n[CATEGORY] KATEGORI DAGILIMI:")
    category_counts = df['category'].value_counts().head(10)
    for category, count in category_counts.items():
        percentage = (count / len(df)) * 100
        print(f"  {category:30s}: {count:4d} ({percentage:5.2f}%)")
    
    # Hata türleri
    print("\n[ERRORS] HATA TURLERI ANALIZI:")
    print(f"  Toplam hata sayisi: {df['error_count'].sum():,}")
    print(f"  Ortalama hata/log: {df['error_count'].mean():.2f}")
    print(f"  Compilation errors: {df['compilation_errors'].sum():,}")
    print(f"  Git errors: {df['git_errors'].sum():,}")
    print(f"  Network errors: {df['network_errors'].sum():,}")
    print(f"  Timeout errors: {df['timeout_errors'].sum():,}")
    print(f"  Test failures: {df['test_failures'].sum():,}")
    
    # Güven skoru analizi
    print("\n[CONFIDENCE] GUVEN SKORU ANALIZI:")
    print(f"  Ortalama: {df['confidence'].mean():.2%}")
    print(f"  Medyan: {df['confidence'].median():.2%}")
    print(f"  Min: {df['confidence'].min():.2%}")
    print(f"  Max: {df['confidence'].max():.2%}")
    print(f"  Yuksek guven (>0.8): {(df['confidence'] > 0.8).sum()} ({(df['confidence'] > 0.8).mean()*100:.1f}%)")
    print(f"  Dusuk guven (<0.5): {(df['confidence'] < 0.5).sum()} ({(df['confidence'] < 0.5).mean()*100:.1f}%)")
    
    # Status ve kategori kombinasyonları
    print("\n[COMBINATIONS] STATUS-KATEGORI KOMBINASYONLARI (Top 10):")
    status_category = df.groupby(['status', 'category']).size().sort_values(ascending=False).head(10)
    for (status, category), count in status_category.items():
        print(f"  {status:15s} + {category:30s}: {count:4d}")
    
    # Dosya boyutu vs güven skoru
    print("\n[SIZE] DOSYA BOYUTU vs GUVEN SKORU:")
    df['size_category'] = pd.cut(df['file_size'], bins=[0, 1000, 10000, 100000, float('inf')], 
                                  labels=['Cok Kucuk', 'Kucuk', 'Orta', 'Buyuk'])
    size_confidence = df.groupby('size_category')['confidence'].agg(['mean', 'count'])
    for size_cat, row in size_confidence.iterrows():
        print(f"  {size_cat:15s}: Ortalama guven {row['mean']:.2%} ({int(row['count'])} dosya)")
    
    return df

def main():
    """Ana fonksiyon"""
    print("="*80)
    print("BATCH LOG TEST SİSTEMİ")
    print("="*80)
    
    # Analyzer'ı yükle
    print("\n[INFO] Analyzer yukleniyor...")
    try:
        analyzer = LogAnalyzer()
        print("[OK] Analyzer yuklendi!")
    except Exception as e:
        print(f"[ERROR] Analyzer yuklenemedi: {e}")
        traceback.print_exc()
        return
    
    # Log dosyalarını bul
    log_files = find_log_files()
    
    if not log_files:
        print("[ERROR] Log dosyasi bulunamadi!")
        return
    
    # Test et
    results, errors = test_logs_batch(log_files, analyzer)
    
    # Sonuçları analiz et
    df = analyze_results(results)
    
    # Hataları göster
    if errors:
        print("\n" + "="*80)
        print("HATALAR")
        print("="*80)
        print(f"Toplam hata: {len(errors)}")
        for error in errors[:10]:  # İlk 10 hatayı göster
            print(f"  [ERROR] {error['file']}: {error['error']}")
    
    # Sonuçları kaydet
    if df is not None and len(df) > 0:
        output_file = 'test_results_batch.csv'
        df.to_csv(output_file, index=False, encoding='utf-8-sig')
        print(f"\n[SAVE] Sonuclar kaydedildi: {output_file}")
    
    print("\n" + "="*80)
    print("TEST TAMAMLANDI!")
    print("="*80)

if __name__ == '__main__':
    main()

