# 📓 Notebook Dokümantasyonu

Bu klasör, projedeki Jupyter notebook'ların detaylı analizlerini içermektedir.

---

## 📁 İçindekiler

### `NOTEBOOK_DETAYLI_ANALIZ.md`
**Veri_Bilimi_FINAL_GEMINI_COMPLETE_main.ipynb** notebook'unun en baştan en sona kadar adım adım detaylı analizi.

**İçerik:**
- Dataset yükleme ve ilk inceleme
- Veri temizleme ve ön işleme
- Feature analizi (49 öznitelik)
- Train-test split (time-series aware)
- TF-IDF analizi (5 süperparametre)
- BERT analizi (4 süperparametre)
- Feature birleştirme
- Multicollinearity ve outlier yönetimi
- Model eğitimi ve performans karşılaştırması
- Sonuçlar ve değerlendirme

**Önemli Bulgular:**
- Başlangıç: 49 öznitelik → Final: 605 feature (TF-IDF + BERT + Rule-Based)
- En iyi model: TF-IDF Only (Balanced Accuracy: 71.08%)
- Toplam süperparametre: 17 (TF-IDF: 5 + BERT: 4 + XGBoost: 8)

---

## 📊 Notebook Özeti

### Veri_Bilimi_FINAL_GEMINI_COMPLETE_main.ipynb

**Amaç:** Jenkins log analizi için kapsamlı veri bilimi analizi

**Ana Bölümler:**
1. Dataset yükleme (26,651 log, 49 öznitelik)
2. Veri temizleme (ANSI kodları, IP, path, version, vb.)
3. Feature analizi (19 rule-based feature)
4. TF-IDF vektörizasyonu (10,000 → 200 boyut)
5. BERT embedding (384 boyut)
6. Feature birleştirme (605 boyut)
7. Model eğitimi (4 farklı model)
8. Performans karşılaştırması

**Sonuçlar:**
- Hybrid model: %93.88 accuracy, %93.78 F1-score
- TF-IDF Only: %71.08 balanced accuracy (en iyi)
- Model kaydedildi: `models/jenkins_log_predictor_complete.pkl` (104.29 MB)

---

## 🔍 Detaylı Analiz

Detaylı analiz için `NOTEBOOK_DETAYLI_ANALIZ.md` dosyasına bakın.

---

**Son Güncelleme:** 2026-01-04

