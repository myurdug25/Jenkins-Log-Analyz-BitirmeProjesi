# 📊 Model Karşılaştırma Test Sonuçları

## 🎯 Test Detayları
- **Dataset**: final_hybrid_clustered_FIXED.csv
- **Train Set**: 21,320 örnek
- **Test Set**: 5,331 örnek
- **TF-IDF**: max_features=10000, ngram_range=(1,3)

---

## 📈 SONUÇLAR

### Status (SUCCESS/FAILURE/ABORTED/UNSTABLE) Tahmini

| Model | Accuracy | Rank |
|-------|----------|------|
| **XGBoost** | **0.8921 (89.21%)** | 🥇 1. |
| Ensemble (Voting) | 0.8833 (88.33%) | 🥈 2. |
| LightGBM | 0.8702 (87.02%) | 🥉 3. |
| RandomForest | 0.8074 (80.74%) | 4. |

**En İyi:** XGBoost - %89.21 doğruluk

---

### Category (19 Kategori) Tahmini

| Model | Accuracy | Rank |
|-------|----------|------|
| **XGBoost** | **0.9848 (98.48%)** | 🥇 1. |
| RandomForest | 0.8905 (89.05%) | 🥈 2. |
| Ensemble (Voting) | 0.8968 (89.68%) | 🥉 3. |
| LightGBM | 0.2412 (24.12%) | ❌ 4. |

**En İyi:** XGBoost - %98.48 doğruluk

⚠️ **LightGBM Category'de sorun var** (0.2412) - muhtemelen class alignment problemi

---

## 🔍 ANALİZ

### Status Tahmini
- ✅ **XGBoost en iyi**: %89.21
- ✅ Ensemble, RandomForest'tan %9.41 daha iyi (%80.74 → %88.33)
- ⚠️ Ensemble, XGBoost'tan biraz kötü (%88.33 vs %89.21)

### Category Tahmini
- ✅ **XGBoost çok daha iyi**: %98.48 vs %89.05 (RandomForest)
- ✅ Ensemble, RandomForest'tan biraz daha iyi (%89.05 → %89.68)
- ❌ LightGBM'de ciddi sorun var (%24.12)

---

## 💡 ÖNERİLER

### 1. **XGBoost Tek Başına Kullan** (En İyi Seçenek)
```python
# Status için
status_model = XGBClassifier(n_estimators=200, max_depth=6, ...)

# Category için  
category_model = XGBClassifier(n_estimators=200, max_depth=6, ...)
```
**Avantajlar:**
- ✅ En yüksek doğruluk (Status: %89.21, Category: %98.48)
- ✅ Daha hızlı (tek model)
- ✅ Daha az bellek kullanımı

### 2. **RF + XGBoost Ensemble** (LightGBM Olmadan)
LightGBM'de sorun olduğu için sadece RF + XGBoost:
```python
ensemble = VotingClassifier(
    estimators=[
        ('rf', RandomForestClassifier(...)),
        ('xgb', XGBClassifier(...))
    ],
    voting='soft'
)
```
**Avantajlar:**
- ✅ İki modelin ortalaması (biraz daha stabil)
- ✅ LightGBM sorunundan kaçınır

### 3. **Mevcut Ensemble (RF + XGBoost + LightGBM)**
Eğer LightGBM'i düzeltirseniz:
- Status için: %88.33 (XGBoost'tan biraz kötü ama kabul edilebilir)
- Category için: %89.68 (XGBoost çok daha iyi: %98.48)

---

## 📊 İYİLEŞTİRME KARŞILAŞTIRMASI

### RandomForest (Baseline) → Ensemble
- **Status**: %80.74 → %88.33 = **+9.41% iyileştirme** ✅
- **Category**: %89.05 → %89.68 = **+0.72% iyileştirme** ✅

### RandomForest → XGBoost
- **Status**: %80.74 → %89.21 = **+10.50% iyileştirme** ✅✅
- **Category**: %89.05 → %98.48 = **+10.60% iyileştirme** ✅✅

---

## 🎯 SONUÇ ve TAVSİYE

### ⭐ **EN İYİ SEÇENEK: XGBoost Tek Başına**

**Neden?**
1. ✅ En yüksek doğruluk (Status: %89.21, Category: %98.48)
2. ✅ Ensemble'den daha hızlı
3. ✅ Daha az karmaşık
4. ✅ Category'de çok daha iyi (%98.48 vs %89.68)

**Önerilen Değişiklik:**
```python
# analyzer.py'de ensemble yerine sadece XGBoost kullan
if XGBOOST_AVAILABLE:
    self.status_model = XGBClassifier(...)
    self.category_model = XGBClassifier(...)
else:
    # Fallback: RandomForest
    self.status_model = RandomForestClassifier(...)
    self.category_model = RandomForestClassifier(...)
```

### 🥈 İkinci Seçenek: RF + XGBoost Ensemble (LightGBM Olmadan)

Eğer daha stabil bir sistem istiyorsanız, LightGBM'i kaldırıp sadece RF + XGBoost kullanın.

---

## ⚠️ LightGBM Sorunu

LightGBM Category tahmininde çok kötü sonuç verdi (%24.12). Muhtemel sebepler:
1. Class alignment problemi
2. Label encoding sorunu
3. Model parametreleri uygun değil

**Öneri**: LightGBM'i şimdilik kaldırın veya düzeltmeye çalışın.

---

## 📝 ÖZET TABLO

| Metrik | RandomForest | XGBoost | LightGBM | Ensemble |
|--------|--------------|---------|----------|----------|
| **Status Accuracy** | 80.74% | **89.21%** 🥇 | 87.02% | 88.33% |
| **Category Accuracy** | 89.05% | **98.48%** 🥇 | 24.12% ❌ | 89.68% |
| **Hız** | Orta | Hızlı | Çok Hızlı | Yavaş |
| **Öneri** | ❌ | ✅✅✅ | ❌ | ⚠️ |

**Kesin Sonuç: XGBoost tek başına kullanın!** 🎯

