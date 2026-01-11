import json
import os
from collections import defaultdict

# En son test sonucunu bul
files = [f for f in os.listdir('.') if f.startswith('test_results_') and f.endswith('.json')]
if not files:
    print("Test sonucu bulunamadi!")
    exit(1)

latest = max(files, key=lambda f: os.path.getmtime(f))
print("=" * 60)
print("SON TEST SONUCLARI")
print("=" * 60)
print(f"Dosya: {latest}")

with open(latest, 'r', encoding='utf-8') as f:
    data = json.load(f)

total = data.get('total_tested', 0)
correct = data.get('correct', 0)
incorrect = data.get('incorrect', 0)
accuracy = data.get('accuracy', 0)

print(f"Toplam Test: {total}")
print(f"Dogruluk: {accuracy:.2f}%")
print(f"Dogru: {correct}")
print(f"Yanlis: {incorrect}")
print()

# Status dagilimi
status_dist = defaultdict(lambda: {'count': 0, 'total_confidence': 0})
for r in data.get('results', []):
    status = r.get('predicted_status', 'UNKNOWN')
    confidence = r.get('confidence', 0)
    status_dist[status]['count'] += 1
    status_dist[status]['total_confidence'] += confidence

print("-" * 60)
print("STATUS DAGILIMI")
print("-" * 60)
for status, info in sorted(status_dist.items(), key=lambda x: x[1]['count'], reverse=True):
    avg_conf = info['total_confidence'] / info['count'] if info['count'] > 0 else 0
    print(f"{status:<12}: {info['count']:>5} adet (Ort. Guven: {avg_conf*100:.1f}%)")

# Hata matrisi
print()
print("-" * 60)
print("HATA MATRISI (Expected -> Predicted)")
print("-" * 60)
error_matrix = defaultdict(int)
for r in data.get('results', []):
    if not r.get('is_correct', True):
        expected = r.get('expected_status', 'UNKNOWN')
        predicted = r.get('predicted_status', 'UNKNOWN')
        error_matrix[f"{expected} -> {predicted}"] += 1

if error_matrix:
    for key, count in sorted(error_matrix.items(), key=lambda x: x[1], reverse=True):
        print(f"{key:<30}: {count:>5} adet")
else:
    print("Hata yok! Tum tahminler dogru.")

# UNKNOWN status kontrolu
unknown_count = status_dist.get('UNKNOWN', {}).get('count', 0)
if unknown_count > 0:
    print()
    print("-" * 60)
    print(f"UYARI: {unknown_count} adet UNKNOWN status var (cikti vermeyenler)")
    print("-" * 60)

