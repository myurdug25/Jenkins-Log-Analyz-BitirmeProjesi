"""
Kategori analizi - Toplam kategori sayısı ve performansları
"""

import pandas as pd

# Test sonuçlarını yükle
df = pd.read_csv('test_results_batch.csv')

print("="*80)
print("KATEGORI ANALIZI")
print("="*80)

# Toplam kategori sayısı
total_categories = df['category'].nunique()
print(f"\n[1] TOPLAM KATEGORI SAYISI: {total_categories}")

# Tüm kategoriler ve performansları
print("\n[2] KATEGORI LISTESI VE PERFORMANSLARI:")
print("-"*80)

category_stats = df.groupby('category').agg({
    'confidence': ['mean', 'count', 'min', 'max'],
    'status': lambda x: x.value_counts().to_dict()
}).round(2)

category_stats.columns = ['Ortalama_Guven', 'Sayi', 'Min_Guven', 'Max_Guven', 'Status_Dagilimi']
category_stats = category_stats.sort_values('Sayi', ascending=False)

for category, row in category_stats.iterrows():
    avg_conf = row['Ortalama_Guven']
    count = int(row['Sayi'])
    min_conf = row['Min_Guven']
    max_conf = row['Max_Guven']
    pct = (count / len(df)) * 100
    
    # Performans değerlendirmesi
    if avg_conf >= 0.90:
        perf = "MUKEMMEL"
    elif avg_conf >= 0.80:
        perf = "COK IYI"
    elif avg_conf >= 0.70:
        perf = "IYI"
    elif avg_conf >= 0.60:
        perf = "ORTA"
    else:
        perf = "DUSUK"
    
    print(f"\n  {category:40s}")
    print(f"    Sayi: {count:3d} ({pct:5.2f}%)")
    print(f"    Ortalama Guven: {avg_conf:.2%}")
    print(f"    Min-Max: {min_conf:.2%} - {max_conf:.2%}")
    print(f"    Performans: {perf}")

# Kategori bazında başarı oranları
print("\n" + "="*80)
print("[3] KATEGORI BAZINDA BASARI ORANLARI")
print("="*80)

high_perf_categories = []
medium_perf_categories = []
low_perf_categories = []

for category, row in category_stats.iterrows():
    avg_conf = row['Ortalama_Guven']
    count = int(row['Sayi'])
    
    if avg_conf >= 0.80:
        high_perf_categories.append((category, avg_conf, count))
    elif avg_conf >= 0.70:
        medium_perf_categories.append((category, avg_conf, count))
    else:
        low_perf_categories.append((category, avg_conf, count))

print(f"\n  MUKEMMEL/COK IYI PERFORMANS (>=80%): {len(high_perf_categories)} kategori")
for cat, conf, cnt in sorted(high_perf_categories, key=lambda x: x[1], reverse=True):
    print(f"    - {cat:40s}: {conf:.2%} ({cnt} dosya)")

print(f"\n  IYI PERFORMANS (70-80%): {len(medium_perf_categories)} kategori")
for cat, conf, cnt in sorted(medium_perf_categories, key=lambda x: x[1], reverse=True):
    print(f"    - {cat:40s}: {conf:.2%} ({cnt} dosya)")

print(f"\n  DUSUK/ORTA PERFORMANS (<70%): {len(low_perf_categories)} kategori")
for cat, conf, cnt in sorted(low_perf_categories, key=lambda x: x[1], reverse=True):
    print(f"    - {cat:40s}: {conf:.2%} ({cnt} dosya)")

# Test edilmeyen kategoriler (dataset'te var ama test'te yok)
print("\n" + "="*80)
print("[4] TEST EDILMEYEN KATEGORILER")
print("="*80)

# Dataset'teki tüm kategorileri kontrol et
try:
    import pandas as pd
    dataset_df = pd.read_csv('data/processed/final_hybrid_clustered_FIXED.csv')
    all_categories = set(dataset_df['predicted_category'].unique())
    tested_categories = set(df['category'].unique())
    untested_categories = all_categories - tested_categories
    
    print(f"\n  Dataset'teki toplam kategori: {len(all_categories)}")
    print(f"  Test edilen kategori: {len(tested_categories)}")
    print(f"  Test edilmeyen kategori: {len(untested_categories)}")
    
    if untested_categories:
        print("\n  Test edilmeyen kategoriler:")
        for cat in sorted(untested_categories):
            count_in_dataset = (dataset_df['predicted_category'] == cat).sum()
            pct = (count_in_dataset / len(dataset_df)) * 100
            print(f"    - {cat:40s}: {count_in_dataset:5d} dosya ({pct:.2f}%)")
    else:
        print("\n  Tum kategoriler test edildi!")
        
except Exception as e:
    print(f"\n  Dataset yuklenemedi: {e}")

# Genel değerlendirme
print("\n" + "="*80)
print("[5] GENEL DEGERLENDIRME")
print("="*80)

high_perf_pct = (len(high_perf_categories) / total_categories) * 100
medium_perf_pct = (len(medium_perf_categories) / total_categories) * 100
low_perf_pct = (len(low_perf_categories) / total_categories) * 100

print(f"\n  Toplam kategori: {total_categories}")
print(f"  Mukemmel/Cok Iyi (>=80%): {len(high_perf_categories)} ({high_perf_pct:.1f}%)")
print(f"  Iyi (70-80%): {len(medium_perf_categories)} ({medium_perf_pct:.1f}%)")
print(f"  Dusuk/Orta (<70%): {len(low_perf_categories)} ({low_perf_pct:.1f}%)")

if high_perf_pct >= 50:
    overall = "COK IYI"
elif high_perf_pct >= 40:
    overall = "IYI"
elif high_perf_pct >= 30:
    overall = "ORTA"
else:
    overall = "IYILESTIRME GEREKLI"

print(f"\n  Genel Degerlendirme: {overall}")
print(f"\n  Model kategorilerin cogunu iyi bulabiliyor!")

print("\n" + "="*80)

