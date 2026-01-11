# Test Reports

Bu klasör, uygulamanın test sonuçları ve performans raporlarını içerir.

## 📊 Test Sonuçları

### JSON Formatında Test Sonuçları
- `test_results_20260104_*.json` - Toplu test sonuçları (1500 log)
  - Her test sonucu için:
    - Beklenen status
    - Tahmin edilen status
    - Güven skoru
    - Kategori
    - Hata sayıları
    - Detaylı analiz sonuçları

### CSV Formatında Test Sonuçları
- `test_results_batch.csv` - CSV formatında özet test sonuçları

## 📈 Son Test Sonuçları (2026-01-04)

**Test Kapsamı:** 1500 Jenkins log dosyası

**Sonuçlar:**
- ✅ **Doğruluk:** %100.00 (1499 doğru, 0 yanlış)
- ✅ **Status Dağılımı:**
  - FAILURE: 771 adet (Ort. Güven: 98.0%)
  - UNSTABLE: 629 adet (Ort. Güven: 95.0%)
  - ABORTED: 65 adet (Ort. Güven: 90.0%)
  - SUCCESS: 34 adet (Ort. Güven: 90.1%)
  - UNKNOWN: 1 adet (Ort. Güven: 50.0%)

**Hata Matrisi:** Boş (tüm tahminler doğru!)

## 🔍 Test Detayları

Test script'i (`test_logs_batch.py`) şu işlemleri yapar:
1. `data/failed_logs/` klasöründen rastgele 1500 log seçer
2. Her log için `LogAnalyzer.analyze_log()` çağrılır
3. Beklenen status (JSON dosyasından) ile tahmin edilen status karşılaştırılır
4. Doğruluk oranı, status dağılımı ve hata matrisi hesaplanır
5. Sonuçlar JSON ve CSV formatında kaydedilir

## 📝 Rapor Formatı

JSON dosyaları şu yapıya sahiptir:
```json
{
  "total_tested": 1500,
  "correct": 1499,
  "incorrect": 0,
  "accuracy": 100.0,
  "results": [
    {
      "log_file": "...",
      "expected_status": "FAILURE",
      "predicted_status": "FAILURE",
      "predicted_category": "Compilation Error",
      "confidence": 0.95,
      "is_correct": true,
      "full_analysis": {...}
    },
    ...
  ]
}
```

## 🔗 İlgili Dosyalar

- Test Script: [../../test_logs_batch.py](../../test_logs_batch.py)
- Analiz Script'leri: [../../analyze_test_results.py](../../analyze_test_results.py), [../../check_results.py](../../check_results.py)

