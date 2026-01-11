import pandas as pd
import numpy as np
import re
from typing import Dict, List, Tuple, Optional
import pickle
import os
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier, VotingClassifier
from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score, precision_recall_fscore_support
from scipy.sparse import hstack, csr_matrix

# Gelişmiş ML modelleri (opsiyonel)
try:
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    print("[WARNING] XGBoost yuklu degil. 'pip install xgboost' ile yukleyebilirsiniz.")

try:
    from lightgbm import LGBMClassifier
    LIGHTGBM_AVAILABLE = True
except ImportError:
    LIGHTGBM_AVAILABLE = False
    print("[WARNING] LightGBM yuklu degil. 'pip install lightgbm' ile yukleyebilirsiniz.")

# Sentence-BERT (Transformers) - opsiyonel
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_BERT_AVAILABLE = True
except ImportError:
    SENTENCE_BERT_AVAILABLE = False
    print("[WARNING] sentence-transformers yuklu degil. BERT embedding kullanilamayacak.")
    print("[WARNING] Yuklemek icin: pip install sentence-transformers torch")

class LogAnalyzer:
    """Jenkins log analiz sınıfı - TF-IDF ve Machine Learning tabanlı"""
    
    def __init__(self):
        """Analyzer'ı başlat"""
        # Dataset yolu - birden fazla konumu kontrol et
        possible_paths = [
            'data/processed/final_hybrid_clustered_FIXED.csv',
            'final_hybrid_clustered_FIXED.csv',
            '../data/processed/final_hybrid_clustered_FIXED.csv'
        ]
        self.dataset_path = None
        for path in possible_paths:
            if os.path.exists(path):
                self.dataset_path = path
                break
        
        self.df = None
        self.status_model = None
        self.category_model = None
        self.tfidf_vectorizer = None
        self.bert_model = None  # Sentence-BERT model
        self.le_status = None  # LabelEncoder (XGBoost için)
        self.le_category = None  # LabelEncoder (XGBoost için)
        self.use_bert = False  # BERT embedding kullanılsın mı?
        
        # YENİ: Production-ready model pipeline
        self.new_predictor = None
        self.use_new_model = False
        
        # Önbellek dosyaları
        self.model_cache_dir = 'model_cache'
        self.status_model_path = os.path.join(self.model_cache_dir, 'status_model.pkl')
        self.category_model_path = os.path.join(self.model_cache_dir, 'category_model.pkl')
        self.tfidf_vectorizer_path = os.path.join(self.model_cache_dir, 'tfidf_vectorizer.pkl')
        self.label_encoders_path = os.path.join(self.model_cache_dir, 'label_encoders.pkl')
        
        # YENİ: Production model path
        self.new_model_path = 'models/jenkins_log_predictor_complete.pkl'
        
        # Önbellek dizinini oluştur
        os.makedirs(self.model_cache_dir, exist_ok=True)
        
        # ÖNCE: Yeni production modelini yüklemeyi dene
        if self._load_new_model():
            print("[NEW MODEL] OK: Production-ready model yuklendi!")
            self.use_new_model = True
        # SONRA: Eski modeli yükle veya eğit
        elif self._load_from_cache():
            print("[CACHE] Modeller ve vektörler önbellekten yüklendi")
        else:
            # Dataset yoksa ve model de yoksa hata ver
            if not self.dataset_path:
                print("[WARNING] Dataset bulunamadı ve model de yok!")
                print("[WARNING] Lütfen model dosyasını yükleyin veya dataset'i sağlayın.")
                print("[WARNING] Uygulama sınırlı modda çalışacak.")
            else:
                print("[CACHE] Önbellekten model bulunamadı, yeniden eğitiliyor...")
                self._load_dataset()
                self._train_models()
                self._save_to_cache()
        
    def _load_dataset(self):
        """Dataset'i yükle"""
        if not self.dataset_path:
            raise FileNotFoundError("Dataset dosyası bulunamadı. Lütfen dataset dosyasını sağlayın.")
        
        if os.path.exists(self.dataset_path):
            self.df = pd.read_csv(self.dataset_path)
            # NaN değerleri doldur
            self.df['error_snippet'] = self.df['error_snippet'].fillna('')
            self.df['status'] = self.df['status'].fillna('UNKNOWN')
            self.df['predicted_category'] = self.df['predicted_category'].fillna('Other/Mixed')
        else:
            raise FileNotFoundError(f"Dataset bulunamadı: {self.dataset_path}")
    
    def _load_new_model(self):
        """Yeni production-ready modeli yükle - BERT pickle sorunlarını handle eder"""
        try:
            if not os.path.exists(self.new_model_path):
                return False
            
            # Modeli direkt joblib ile yükle (BERT pickle sorunları için)
            try:
                import joblib
                import warnings
                warnings.filterwarnings('ignore')
                
                # BERT model pickle sorununu çözmek için özel yükleme
                print(f"[NEW MODEL] Model yükleniyor: {self.new_model_path}")
                
                # Önce pipeline'ı yükle (BERT hatası olabilir)
                try:
                    pipeline = joblib.load(self.new_model_path)
                except (ModuleNotFoundError, AttributeError) as e:
                    # BERT pickle sorunu - Modeli yeniden kaydetmek gerekiyor
                    print(f"[NEW MODEL] BERT pickle sorunu tespit edildi!")
                    print(f"[NEW MODEL] COZUM: Notebook'dan modeli yeniden kaydedin (Cell 47)")
                    print(f"[NEW MODEL] Simdilik eski model kullanilacak...")
                    return False
                
                # Pipeline'dan bileşenleri al
                self.status_model = pipeline.get('model')
                self.tfidf_vectorizer = pipeline.get('tfidf_vectorizer')
                self.svd = pipeline.get('svd')
                self.le_status = pipeline.get('label_encoder')
                
                # BERT modelini ayrı yükle
                use_bert = pipeline.get('use_bert', False)
                bert_model_name = pipeline.get('bert_model_name', 'all-MiniLM-L6-v2')
                
                if use_bert and SENTENCE_BERT_AVAILABLE:
                    try:
                        print(f"[NEW MODEL] BERT modeli ayri yukleniyor: {bert_model_name}")
                        import torch
                        device = 'cuda' if torch.cuda.is_available() else 'cpu'
                        self.bert_model = SentenceTransformer(bert_model_name, device=device)
                        self.use_bert = True
                        print(f"[NEW MODEL] OK: BERT modeli yuklendi ({device})")
                    except Exception as e:
                        print(f"[NEW MODEL] WARNING: BERT yuklenemedi: {e}")
                        self.bert_model = None
                        self.use_bert = False
                else:
                    self.bert_model = None
                    self.use_bert = False
                
                print(f"[NEW MODEL] OK: Model yuklendi!")
                print(f"[NEW MODEL]   Versiyon: {pipeline.get('version', 'N/A')}")
                print(f"[NEW MODEL]   Tarih: {pipeline.get('trained_date', 'N/A')}")
                print(f"[NEW MODEL]   Model: {pipeline.get('best_model_name', 'N/A')}")
                if 'performance' in pipeline:
                    perf = pipeline['performance']
                    print(f"[NEW MODEL]   Balanced Accuracy: {perf.get('balanced_accuracy', 0)*100:.2f}%")
                
                return True
                
            except Exception as e:
                print(f"[NEW MODEL] ERROR: Model yukleme hatasi: {e}")
                # Hata detaylarını sadece debug modunda göster
                import traceback
                if os.getenv('DEBUG', '0') == '1':
                    traceback.print_exc()
                return False
                
        except Exception as e:
            print(f"[NEW MODEL] ERROR: Yeni model yukleme hatasi: {e}")
            return False
    
    def _load_from_cache(self):
        """Model ve vektörleri diskten yükle"""
        try:
            # Status model
            if os.path.exists(self.status_model_path):
                with open(self.status_model_path, 'rb') as f:
                    self.status_model = pickle.load(f)
            else:
                return False
            
            # Category model
            if os.path.exists(self.category_model_path):
                with open(self.category_model_path, 'rb') as f:
                    self.category_model = pickle.load(f)
            else:
                return False
            
            # TF-IDF vectorizer
            if os.path.exists(self.tfidf_vectorizer_path):
                with open(self.tfidf_vectorizer_path, 'rb') as f:
                    self.tfidf_vectorizer = pickle.load(f)
            else:
                return False
            
            # Label encoders (eğer varsa)
            if os.path.exists(self.label_encoders_path):
                with open(self.label_encoders_path, 'rb') as f:
                    encoders = pickle.load(f)
                    self.le_status = encoders.get('le_status')
                    self.le_category = encoders.get('le_category')
            
            return True
        except Exception as e:
            print(f"[CACHE] Önbellekten yükleme hatası: {e}")
            return False
    
    def _save_to_cache(self):
        """Model ve vektörleri diske kaydet"""
        try:
            # Status model
            with open(self.status_model_path, 'wb') as f:
                pickle.dump(self.status_model, f)
            
            # Category model
            with open(self.category_model_path, 'wb') as f:
                pickle.dump(self.category_model, f)
            
            # TF-IDF vectorizer
            with open(self.tfidf_vectorizer_path, 'wb') as f:
                pickle.dump(self.tfidf_vectorizer, f)
            
            # Label encoders
            encoders = {
                'le_status': self.le_status,
                'le_category': self.le_category
            }
            with open(self.label_encoders_path, 'wb') as f:
                pickle.dump(encoders, f)
            
            print("[CACHE] Modeller ve vektörler başarıyla önbelleğe kaydedildi")
        except Exception as e:
            print(f"[CACHE] Önbelleğe kaydetme hatası: {e}")
    
    def _train_models(self):
        """XGBoost + Sentence-BERT model eğit - TF-IDF + BERT embedding kombinasyonu"""
        try:
            # İyileştirilmiş TF-IDF
            self.tfidf_vectorizer = TfidfVectorizer(
                max_features=10000,      # 5000 → 10000 (daha fazla feature)
                ngram_range=(1, 3),       # (1, 2) → (1, 3) (üçlü kombinasyonlar)
                min_df=2,
                max_df=0.95,              # Çok yaygın kelimeleri filtrele
                sublinear_tf=True         # Log scaling (TF-IDF iyileştirmesi)
            )
            
            # TF-IDF vektörleri
            print("[FEATURE] TF-IDF vektorleri olusturuluyor...")
            X_tfidf = self.tfidf_vectorizer.fit_transform(self.df['error_snippet_clean'].fillna(''))
            
            y_status = self.df['status']
            y_category = self.df['predicted_category']
            
            # Sentence-BERT embedding (eğer yüklüyse)
            X_bert = None
            if SENTENCE_BERT_AVAILABLE:
                try:
                    print("[FEATURE] Sentence-BERT model yukleniyor...")
                    # Hızlı ve verimli model (all-MiniLM-L6-v2: 384 boyutlu embedding)
                    # Alternatif: 'paraphrase-multilingual-MiniLM-L12-v2' (çok dilli, daha yavaş)
                    self.bert_model = SentenceTransformer('all-MiniLM-L6-v2')
                    self.use_bert = True
                    
                    print("[FEATURE] BERT embedding'leri olusturuluyor...")
                    # Log metinlerini embedding'e çevir
                    log_texts = self.df['error_snippet_clean'].fillna('').tolist()
                    # Batch processing için (bellek tasarrufu)
                    batch_size = 32
                    embeddings = []
                    for i in range(0, len(log_texts), batch_size):
                        batch = log_texts[i:i+batch_size]
                        batch_embeddings = self.bert_model.encode(batch, show_progress_bar=False, convert_to_numpy=True)
                        embeddings.append(batch_embeddings)
                    
                    X_bert = np.vstack(embeddings)
                    print(f"[FEATURE] BERT embedding'leri hazir ({X_bert.shape[1]} boyut)")
                    
                    # TF-IDF (sparse) ve BERT (dense) birleştir
                    print("[FEATURE] TF-IDF + BERT embedding'leri birlestiriliyor...")
                    # BERT'i sparse matrix'e çevir (hstack için)
                    X_bert_sparse = csr_matrix(X_bert)
                    X = hstack([X_tfidf, X_bert_sparse])
                    print(f"[FEATURE] Birlesik feature matrisi: {X.shape} (TF-IDF: {X_tfidf.shape[1]}, BERT: {X_bert.shape[1]})")
                    
                except Exception as e:
                    print(f"[WARNING] BERT embedding olusturulamadi: {e}")
                    print("[WARNING] Sadece TF-IDF kullanilacak")
                    X = X_tfidf
                    self.use_bert = False
                    self.bert_model = None
            else:
                # Sadece TF-IDF
                X = X_tfidf
                print("[FEATURE] Sadece TF-IDF kullaniliyor (BERT yuklu degil)")
                self.use_bert = False
            
            # LabelEncoder (XGBoost string labels kabul etmez)
            from sklearn.preprocessing import LabelEncoder
            self.le_status = LabelEncoder()
            self.le_category = LabelEncoder()
            y_status_encoded = self.le_status.fit_transform(y_status)
            y_category_encoded = self.le_category.fit_transform(y_category)
            
            # Train-Test Split ekle (%80 train, %20 test)
            print("[SPLIT] Train-test split yapiliyor...")
            X_train, X_test, y_status_train, y_status_test = train_test_split(
                X, y_status_encoded, test_size=0.2, random_state=42, stratify=y_status_encoded
            )
            _, _, y_category_train, y_category_test = train_test_split(
                X, y_category_encoded, test_size=0.2, random_state=42, stratify=y_category_encoded
            )
            print(f"[SPLIT] Train: {X_train.shape[0]:,} örnek, Test: {X_test.shape[0]:,} örnek")
            
            # XGBoost modeli (eğer yüklüyse)
            if XGBOOST_AVAILABLE:
                if self.use_bert:
                    print("[MODEL] XGBoost + Sentence-BERT model kullaniliyor (TF-IDF + BERT embedding)")
                else:
                    print("[MODEL] XGBoost model kullaniliyor (sadece TF-IDF)")
                
                # Status Model
                self.status_model = XGBClassifier(
                    n_estimators=200,
                    max_depth=6,
                    learning_rate=0.1,
                    subsample=0.8,
                    colsample_bytree=0.8,
                    random_state=42,
                    n_jobs=-1,
                    eval_metric='mlogloss'
                )
                
                # Category Model
                self.category_model = XGBClassifier(
                    n_estimators=200,
                    max_depth=6,
                    learning_rate=0.1,
                    subsample=0.8,
                    colsample_bytree=0.8,
                    random_state=42,
                    n_jobs=-1,
                    eval_metric='mlogloss'
                )
                
                # Model eğitimi
                print("[TRAINING] Status model egitiliyor...")
                self.status_model.fit(X_train, y_status_train)
                
                print("[TRAINING] Category model egitiliyor...")
                self.category_model.fit(X_train, y_category_train)
                
                # Model değerlendirme
                print("\n[EVALUATION] Model performans metrikleri hesaplaniyor...")
                self._evaluate_models(
                    X_train, X_test, 
                    y_status_train, y_status_test,
                    y_category_train, y_category_test
                )
                
                # Feature Importance analizi
                print("\n[ANALYSIS] Feature importance analizi yapiliyor...")
                self._analyze_feature_importance(X_train.shape[1])
                
                # Cross-Validation
                print("\n[CV] Cross-validation yapiliyor...")
                self._cross_validate_models(X_train, y_status_train, y_category_train)
                
                print("[OK] XGBoost model egitimi tamamlandi!")
                
            else:
                # Fallback: RandomForest (XGBoost yoksa)
                print("[WARNING] XGBoost yuklu degil, RandomForest kullaniliyor")
                print("[WARNING] XGBoost yuklemek icin: pip install xgboost")
                
                # RandomForest için train-test split (string labels)
                print("[SPLIT] Train-test split yapiliyor (RandomForest)...")
                X_train_rf, X_test_rf, y_status_train_rf, y_status_test_rf = train_test_split(
                    X, y_status, test_size=0.2, random_state=42, stratify=y_status
                )
                _, _, y_category_train_rf, y_category_test_rf = train_test_split(
                    X, y_category, test_size=0.2, random_state=42, stratify=y_category
                )
                print(f"[SPLIT] Train: {X_train_rf.shape[0]:,} örnek, Test: {X_test_rf.shape[0]:,} örnek")
                
                self.status_model = RandomForestClassifier(
                    n_estimators=100,
                    max_depth=15,
                    min_samples_split=5,
                    min_samples_leaf=2,
                    random_state=42,
                    n_jobs=-1
                )
                self.category_model = RandomForestClassifier(
                    n_estimators=100,
                    max_depth=15,
                    min_samples_split=5,
                    min_samples_leaf=2,
                    random_state=42,
                    n_jobs=-1
                )
                
                # LabelEncoder'a gerek yok (RandomForest string kabul eder)
                self.le_status = None
                self.le_category = None
                
                # Model eğitimi
                print("[TRAINING] Status model egitiliyor...")
                self.status_model.fit(X_train_rf, y_status_train_rf)
                
                print("[TRAINING] Category model egitiliyor...")
                self.category_model.fit(X_train_rf, y_category_train_rf)
                
                # Model değerlendirme
                print("\n[EVALUATION] Model performans metrikleri hesaplaniyor...")
                self._evaluate_models_rf(
                    X_train_rf, X_test_rf,
                    y_status_train_rf, y_status_test_rf,
                    y_category_train_rf, y_category_test_rf
                )
                
                print("[OK] RandomForest model egitimi tamamlandi!")
            
        except Exception as e:
            print(f"[ERROR] Model egitimi sirasinda hata: {e}")
            import traceback
            traceback.print_exc()
            self.status_model = None
            self.category_model = None
            self.le_status = None
            self.le_category = None
    
    def _evaluate_models(self, X_train, X_test, y_status_train, y_status_test, 
                        y_category_train, y_category_test):
        """Model performans metriklerini hesapla ve göster"""
        try:
            # Status Model Evaluation
            print("\n" + "="*60)
            print("STATUS MODEL PERFORMANS METRIKLERI")
            print("="*60)
            
            y_status_train_pred = self.status_model.predict(X_train)
            y_status_test_pred = self.status_model.predict(X_test)
            
            train_acc = accuracy_score(y_status_train, y_status_train_pred)
            test_acc = accuracy_score(y_status_test, y_status_test_pred)
            
            print(f"\n[ACCURACY]")
            print(f"  Training: {train_acc*100:.2f}%")
            print(f"  Test:     {test_acc*100:.2f}%")
            print(f"  Fark:     {abs(train_acc - test_acc)*100:.2f}%")
            
            # Classification Report
            y_status_test_labels = self.le_status.inverse_transform(y_status_test)
            y_status_test_pred_labels = self.le_status.inverse_transform(y_status_test_pred)
            
            print(f"\n[CLASSIFICATION REPORT - TEST SET]")
            print(classification_report(y_status_test_labels, y_status_test_pred_labels, 
                                      target_names=self.le_status.classes_))
            
            # Category Model Evaluation
            print("\n" + "="*60)
            print("CATEGORY MODEL PERFORMANS METRIKLERI")
            print("="*60)
            
            y_category_train_pred = self.category_model.predict(X_train)
            y_category_test_pred = self.category_model.predict(X_test)
            
            train_acc_cat = accuracy_score(y_category_train, y_category_train_pred)
            test_acc_cat = accuracy_score(y_category_test, y_category_test_pred)
            
            print(f"\n[ACCURACY]")
            print(f"  Training: {train_acc_cat*100:.2f}%")
            print(f"  Test:     {test_acc_cat*100:.2f}%")
            print(f"  Fark:     {abs(train_acc_cat - test_acc_cat)*100:.2f}%")
            
            # Classification Report
            y_category_test_labels = self.le_category.inverse_transform(y_category_test)
            y_category_test_pred_labels = self.le_category.inverse_transform(y_category_test_pred)
            
            print(f"\n[CLASSIFICATION REPORT - TEST SET]")
            print(classification_report(y_category_test_labels, y_category_test_pred_labels, 
                                      target_names=self.le_category.classes_))
            
        except Exception as e:
            print(f"[WARNING] Model değerlendirme hatası: {e}")
    
    def _evaluate_models_rf(self, X_train, X_test, y_status_train, y_status_test,
                           y_category_train, y_category_test):
        """RandomForest modelleri için değerlendirme"""
        try:
            # Status Model
            print("\n" + "="*60)
            print("STATUS MODEL PERFORMANS METRIKLERI (RandomForest)")
            print("="*60)
            
            y_status_train_pred = self.status_model.predict(X_train)
            y_status_test_pred = self.status_model.predict(X_test)
            
            train_acc = accuracy_score(y_status_train, y_status_train_pred)
            test_acc = accuracy_score(y_status_test, y_status_test_pred)
            
            print(f"\n[ACCURACY]")
            print(f"  Training: {train_acc*100:.2f}%")
            print(f"  Test:     {test_acc*100:.2f}%")
            print(f"  Fark:     {abs(train_acc - test_acc)*100:.2f}%")
            
            print(f"\n[CLASSIFICATION REPORT - TEST SET]")
            print(classification_report(y_status_test, y_status_test_pred))
            
            # Category Model
            print("\n" + "="*60)
            print("CATEGORY MODEL PERFORMANS METRIKLERI (RandomForest)")
            print("="*60)
            
            y_category_train_pred = self.category_model.predict(X_train)
            y_category_test_pred = self.category_model.predict(X_test)
            
            train_acc_cat = accuracy_score(y_category_train, y_category_train_pred)
            test_acc_cat = accuracy_score(y_category_test, y_category_test_pred)
            
            print(f"\n[ACCURACY]")
            print(f"  Training: {train_acc_cat*100:.2f}%")
            print(f"  Test:     {test_acc_cat*100:.2f}%")
            print(f"  Fark:     {abs(train_acc_cat - test_acc_cat)*100:.2f}%")
            
            print(f"\n[CLASSIFICATION REPORT - TEST SET]")
            print(classification_report(y_category_test, y_category_test_pred))
            
        except Exception as e:
            print(f"[WARNING] Model değerlendirme hatası: {e}")
    
    def _analyze_feature_importance(self, total_features):
        """Feature importance analizi yap ve göster"""
        try:
            if not XGBOOST_AVAILABLE or self.status_model is None:
                print("[SKIP] Feature importance analizi sadece XGBoost için yapilabilir")
                return
            
            print("\n" + "="*60)
            print("FEATURE IMPORTANCE ANALIZI")
            print("="*60)
            
            # Status Model Feature Importance
            status_importances = self.status_model.feature_importances_
            top_20_status = np.argsort(status_importances)[-20:][::-1]
            
            print("\n[STATUS MODEL] Top 20 En Önemli Feature:")
            print("-" * 60)
            
            tfidf_feature_names = self.tfidf_vectorizer.get_feature_names_out()
            tfidf_feature_count = len(tfidf_feature_names)
            
            for i, idx in enumerate(top_20_status, 1):
                if idx < tfidf_feature_count:
                    feature_name = tfidf_feature_names[idx]
                    importance = status_importances[idx]
                    print(f"{i:2d}. TF-IDF: {feature_name:<30} | Importance: {importance:.6f}")
                else:
                    bert_dim = idx - tfidf_feature_count
                    importance = status_importances[idx]
                    print(f"{i:2d}. BERT:   Embedding Dim {bert_dim:<25} | Importance: {importance:.6f}")
            
            # Category Model Feature Importance
            category_importances = self.category_model.feature_importances_
            top_20_category = np.argsort(category_importances)[-20:][::-1]
            
            print("\n[CATEGORY MODEL] Top 20 En Önemli Feature:")
            print("-" * 60)
            
            for i, idx in enumerate(top_20_category, 1):
                if idx < tfidf_feature_count:
                    feature_name = tfidf_feature_names[idx]
                    importance = category_importances[idx]
                    print(f"{i:2d}. TF-IDF: {feature_name:<30} | Importance: {importance:.6f}")
                else:
                    bert_dim = idx - tfidf_feature_count
                    importance = category_importances[idx]
                    print(f"{i:2d}. BERT:   Embedding Dim {bert_dim:<25} | Importance: {importance:.6f}")
            
            # Toplam importance dağılımı
            print("\n[IMPORTANCE DAĞILIMI]")
            print("-" * 60)
            tfidf_total_importance_status = status_importances[:tfidf_feature_count].sum()
            bert_total_importance_status = status_importances[tfidf_feature_count:].sum()
            
            print(f"Status Model:")
            print(f"  TF-IDF Toplam Importance: {tfidf_total_importance_status:.4f} ({tfidf_total_importance_status*100:.2f}%)")
            print(f"  BERT Toplam Importance:   {bert_total_importance_status:.4f} ({bert_total_importance_status*100:.2f}%)")
            
            tfidf_total_importance_cat = category_importances[:tfidf_feature_count].sum()
            bert_total_importance_cat = category_importances[tfidf_feature_count:].sum()
            
            print(f"\nCategory Model:")
            print(f"  TF-IDF Toplam Importance: {tfidf_total_importance_cat:.4f} ({tfidf_total_importance_cat*100:.2f}%)")
            print(f"  BERT Toplam Importance:   {bert_total_importance_cat:.4f} ({bert_total_importance_cat*100:.2f}%)")
            
        except Exception as e:
            print(f"[WARNING] Feature importance analizi hatası: {e}")
            import traceback
            traceback.print_exc()
    
    def _cross_validate_models(self, X_train, y_status_train, y_category_train):
        """Cross-validation yap ve sonuçları göster"""
        try:
            if not XGBOOST_AVAILABLE or self.status_model is None:
                print("[SKIP] Cross-validation sadece XGBoost için yapilabilir")
                return
            
            print("\n" + "="*60)
            print("CROSS-VALIDATION ANALIZI")
            print("="*60)
            
            # 5-fold stratified cross-validation
            cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
            
            # Status Model CV
            print("\n[STATUS MODEL] 5-Fold Cross-Validation:")
            print("-" * 60)
            cv_scores_status = cross_val_score(
                self.status_model, X_train, y_status_train, 
                cv=cv, scoring='accuracy', n_jobs=-1
            )
            print(f"  CV Accuracy: {cv_scores_status.mean():.4f} (+/- {cv_scores_status.std() * 2:.4f})")
            print(f"  Fold Scores: {[f'{s:.4f}' for s in cv_scores_status]}")
            
            # Category Model CV
            print("\n[CATEGORY MODEL] 5-Fold Cross-Validation:")
            print("-" * 60)
            cv_scores_category = cross_val_score(
                self.category_model, X_train, y_category_train,
                cv=cv, scoring='accuracy', n_jobs=-1
            )
            print(f"  CV Accuracy: {cv_scores_category.mean():.4f} (+/- {cv_scores_category.std() * 2:.4f})")
            print(f"  Fold Scores: {[f'{s:.4f}' for s in cv_scores_category]}")
            
        except Exception as e:
            print(f"[WARNING] Cross-validation hatası: {e}")
            import traceback
            traceback.print_exc()
    
    def _clean_log(self, log_text: str) -> str:
        """Log metnini temizle"""
        if not log_text:
            return ""
        
        # ANSI escape kodlarını temizle
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        cleaned = ansi_escape.sub('', log_text)
        
        # Fazla boşlukları temizle
        cleaned = re.sub(r'\s+', ' ', cleaned)
        
        # Küçük harfe çevir
        cleaned = cleaned.lower()
        
        return cleaned.strip()
    
    def _extract_features(self, log_text: str, return_details: bool = False) -> Dict:
        """Log'tan özellik çıkar - Tüm 19 kategoriyi destekler
        
        Args:
            log_text: Log metni
            return_details: True ise, her feature için match detayları (satır numaraları, pattern'ler) döndürür
        
        Returns:
            features dict veya (features, details) tuple
        """
        features = {
            'compilation_errors': 0,
            'git_errors': 0,
            'network_errors': 0,
            'memory_errors': 0,
            'timeout_errors': 0,
            'build_tool_errors': 0,
            'test_failures_count': 0,
            'test_errors_count': 0,
            'test_framework_grinder': 0,
            'library_dependency': 0,
            'jenkins_workspace': 0,
            'docker_container': 0,
            'shell_build_execution': 0,
            'disk_space': 0,
            'gradle_build': 0,
            'ssl_certificate': 0,
            'file_not_found': 0,
            'kafka': 0,
            'kubernetes': 0,
            'error_lines': 0,
            'total_error_patterns': 0
        }
        
        # Detay bilgileri için dict
        feature_details = {} if return_details else None
        
        log_lower = log_text.lower()
        lines = log_text.split('\n')
        
        # Compilation errors - Syntax, compilation, build errors - ÖNEMLİ: Öncelikli pattern'ler
        compilation_patterns = [
            r'compilation\s+(?:error|failed|exception|failure)',  # Compilation error/failed/exception/failure
            r'compilation\s+error\s+job',  # COMPILATION_ERROR_JOB gibi
            r'syntax\s+(?:error|exception|failed)',  # Syntax error/exception/failed
            r'syntax\s+error\s+job',  # SYNTAX_ERROR_JOB gibi
            r'cannot\s+(?:resolve|find)\s+symbol',  # Cannot resolve/find symbol
            r'error:\s+cannot\s+find',  # Error: cannot find
            r'package\s+\w+\s+does\s+not\s+exist',  # Package ... does not exist
            r'class\s+\w+\s+not\s+found',  # Class ... not found
            r'compilation\s+unit',  # Compilation unit
            r'compile\s+(?:error|failed|exception)',  # Compile error/failed/exception
            r'javac.*error',  # javac error
            r'compiler\s+(?:error|exception)',  # Compiler error/exception
            r'parse\s+(?:error|exception)',  # Parse error/exception
            r'parsing\s+(?:error|failed)',  # Parsing error/failed
            r'unexpected\s+token',  # Unexpected token
            r'missing\s+(?:semicolon|brace|bracket)',  # Missing semicolon/brace/bracket
            r'illegal\s+character',  # Illegal character
            r'cannot\s+resolve\s+symbol',  # Cannot resolve symbol
            r'symbol\s+not\s+found',  # Symbol not found
            r'type\s+.*cannot\s+be\s+resolved',  # Type ... cannot be resolved
            r'compilation\s+failure',  # Compilation failure
            r'build.*compilation.*error',  # Build compilation error
            r'compilation.*failed',  # Compilation failed
            r'error.*compilation',  # Error compilation
            r'compilation.*exception'  # Compilation exception
        ]
        compilation_count = sum(len(re.findall(p, log_lower)) for p in compilation_patterns)
        features['compilation_errors'] = compilation_count
        
        if return_details and compilation_count > 0:
            feature_details['compilation_errors'] = []
            for line_idx, line in enumerate(lines, 1):
                line_lower = line.lower()
                for pattern in compilation_patterns:
                    matches = re.finditer(pattern, line_lower)
                    for match in matches:
                        feature_details['compilation_errors'].append({
                            'line': line_idx,
                            'pattern': pattern,
                            'match': match.group(),
                            'context': line.strip()[:200]
                        })
        
        # Git/SCM errors - ÖNEMLİ: SCM_ERROR_JOB için güçlendirildi
        git_patterns = [
            r'git\s+(?:error|exception|failed)',  # Git error/exception/failed
            r'hudson\.plugins\.git\.git\w+exception',  # Hudson Git exception
            r'error\s+(?:fetching|cloning|pulling)\s+remote\s+repo',  # Error fetching/cloning/pulling remote repo
            r'git\s+reset\s+--hard.*status\s+code\s+\d+',  # Git reset --hard ... status code
            r'fatal:\s+(?:not\s+a\s+git|repository)',  # Fatal: not a git/repository
            r'scm\s+(?:error|exception|failed)',  # SCM error/exception/failed
            r'scm\s+error\s+job',  # SCM_ERROR_JOB gibi
            r'error:\s*pull\s+request.*not\s+mergeable',  # ERROR: Pull request 165 : Not mergeable
            r'pull\s+request.*not\s+mergeable',  # Pull request ... not mergeable
            r'not\s+mergeable',  # Not mergeable (genel)
            r'pr-?\d+.*not\s+mergeable',  # PR-165 not mergeable gibi
            r'source\s+control\s+(?:error|exception|failed)',  # Source control error/exception/failed
            r'version\s+control\s+(?:error|exception|failed)',  # Version control error/exception/failed
            r'repository\s+(?:error|exception|failed|not\s+found)',  # Repository error/exception/failed/not found
            r'git.*clone.*failed',  # Git clone ... failed
            r'git.*pull.*failed',  # Git pull ... failed
            r'git.*fetch.*failed',  # Git fetch ... failed
            r'git.*checkout.*failed'  # Git checkout ... failed
        ]
        git_count = sum(len(re.findall(p, log_lower)) for p in git_patterns)
        features['git_errors'] = git_count
        
        if return_details and git_count > 0:
            feature_details['git_errors'] = []
            for line_idx, line in enumerate(lines, 1):
                line_lower = line.lower()
                for pattern in git_patterns:
                    matches = re.finditer(pattern, line_lower)
                    for match in matches:
                        feature_details['git_errors'].append({
                            'line': line_idx,
                            'pattern': pattern,
                            'match': match.group(),
                            'context': line.strip()[:200]
                        })
        
        # Network errors - Connection timeout'ları network olarak say (test/build timeout değil)
        # ÖNEMLİ: Authentication, Authorization, Proxy, DNS, Rate Limit gibi hatalar Network kategorisinde
        network_patterns = [
            r'network\s+(?:error|unreachable|failed)',
            r'connection\s+(?:refused|reset|failed|error|timed\s+out)',  # Connection refused/reset/failed/error/timed out
            r'connection\s+timed\s+out',  # Connection timeout (network)
            r'failed\s+to\s+(?:connect|fetch|download|reach)',  # Failed to connect/fetch/download/reach
            r'socket\s+(?:exception|closed|error)',  # Socket exception/closed/error
            r'connection\s+reset\s+by\s+peer',  # Connection reset by peer
            r'curl:.*connection\s+timed\s+out',  # curl connection timeout
            r'connection\s+timeout\s+after\s+\d+',  # Connection timeout after X ms
            r'connect.*timeout',  # Connect timeout
            r'unreachable|dns\s+error|host\s+not\s+found',  # Unreachable, DNS error, host not found
            r'authentication\s+(?:error|failed|exception)',  # Authentication error/failed/exception
            r'authorization\s+(?:error|failed|exception|denied)',  # Authorization error/failed/exception/denied
            r'proxy\s+(?:error|failed|exception|connection)',  # Proxy error/failed/exception/connection
            r'api\s+rate\s+limit',  # API rate limit
            r'rate\s+limit\s+(?:exceeded|error)',  # Rate limit exceeded/error
            r'too\s+many\s+requests',  # Too many requests (HTTP 429)
            r'http\s+429',  # HTTP 429 (rate limit)
            r'dns\s+(?:error|failed|exception)',  # DNS error/failed/exception
            r'host\s+not\s+found',  # Host not found
            r'name\s+resolution\s+(?:failed|error)',  # Name resolution failed/error
            r'could\s+not\s+resolve\s+host',  # Could not resolve host
            r'connection\s+refused',  # Connection refused (özel olarak)
            r'connection\s+refused\s+error',  # Connection refused error
            r'errno\s+111',  # errno 111 (connection refused)
            r'connection\s+to\s+.*refused'  # Connection to ... refused
        ]
        network_count = sum(len(re.findall(p, log_lower)) for p in network_patterns)
        features['network_errors'] = network_count
        
        if return_details and network_count > 0:
            feature_details['network_errors'] = []
            for line_idx, line in enumerate(lines, 1):
                line_lower = line.lower()
                for pattern in network_patterns:
                    matches = re.finditer(pattern, line_lower)
                    for match in matches:
                        feature_details['network_errors'].append({
                            'line': line_idx,
                            'pattern': pattern,
                            'match': match.group(),
                            'context': line.strip()[:200]
                        })
        
        # Memory/OOM errors
        memory_patterns = [
            r'outofmemoryerror',
            r'java\.lang\.outofmemoryerror',
            r'memory\s+(?:error|overflow|exceeded|leak)',
            r'heap\s+space',
            r'gc\s+overhead\s+limit\s+exceeded'
        ]
        memory_count = sum(len(re.findall(p, log_lower)) for p in memory_patterns)
        features['memory_errors'] = memory_count
        
        if return_details and memory_count > 0:
            feature_details['memory_errors'] = []
            for line_idx, line in enumerate(lines, 1):
                line_lower = line.lower()
                for pattern in memory_patterns:
                    matches = re.finditer(pattern, line_lower)
                    for match in matches:
                        feature_details['memory_errors'].append({
                            'line': line_idx,
                            'pattern': pattern,
                            'match': match.group(),
                            'context': line.strip()[:200]
                        })
        
        # Timeout errors - Test/build timeout'ları, connection timeout değil
        # ÖNEMLİ: "# timeout=10" veya "timeout=10" gibi Git komut parametrelerini HİÇ yakalama
        timeout_patterns = [
            r'(?:read|request|execution|operation|test|build)\s+timeout(?!\s*[=:])',  # timeout= veya timeout: parametrelerini hariç tut
            r'timed\s+out(?!\s*[=:])',  # Connection timed out hariç tutulacak (yukarıda)
            r'sockettimeoutexception(?!.*connection)',  # SocketTimeoutException ama connection timeout değilse
            r'build\s+timed\s+out',
            r'test.*timed\s+out',
            r'test\s+execution.*timeout',
            r'timeout\s+(?:error|exception|failed|occurred)',
            r'timeout\s+after\s+\d+',  # "timeout after 300 seconds" gibi
            r'exceeded.*timeout',
            r'timeout.*exceeded',
            r'pipeline.*timeout',  # Pipeline timeout
            r'timeout\s+set\s+to\s+expire',  # Pipeline timeout set
            r'build\s+timed\s+out.*after.*minutes',  # Build timed out after X minutes
            r'test\s+execution\s+exceeded.*timeout',  # Test execution exceeded timeout
            r'execution.*timed\s+out'  # Execution timed out
        ]
        # "timeout=" veya "timeout:10" veya "# timeout=10" gibi parametreleri hariç tut
        # ÖNCE: Tüm satırları kontrol et, eğer satırda "# timeout=" veya "timeout=" varsa o satırı tamamen atla
        lines = log_text.split('\n')
        timeout_matches = []
        for line_idx, line in enumerate(lines):
            line_lower = line.lower()
            # Eğer satırda "# timeout=" veya "timeout=" veya "timeout:" parametresi varsa, bu satırı tamamen atla
            if re.search(r'#\s*timeout\s*[=:]|timeout\s*[=:]\s*\d+', line_lower):
                continue  # Bu satır parametre içeriyor, atla
            
            # Connection timeout'u hariç tut (network olarak sayılacak)
            if 'connection' in line_lower and 'timed out' in line_lower:
                continue  # Connection timeout, network kategorisinde sayılacak
            
            # Bu satırda timeout hatalarını ara
            for pattern in timeout_patterns:
                matches = re.finditer(pattern, line_lower)
                for match in matches:
                    # Connection timeout'u atla (network olarak sayılacak)
                    if 'connection' in match.group().lower():
                        continue
                    
                    # Eğer "# timeout=" veya "timeout=" veya "timeout:" ile başlıyorsa parametre, hata değil
                    start = match.start()
                    end = match.end()
                    # Önceki karakterleri kontrol et - "# timeout=" veya "timeout=" veya "timeout:" olmamalı
                    if start > 0:
                        # "# timeout=" pattern'ini kontrol et
                        before_text = line_lower[max(0, start-10):start]
                        if re.search(r'(?:#\s*)?timeout\s*[=:]', before_text):
                            continue  # Parametre, atla
                        if line_lower[start-1] in ['=', ':']:
                            continue  # Parametre, atla
                    # Sonraki karakterleri kontrol et
                    if end < len(line_lower) and line_lower[end] in ['=', ':']:
                        continue  # Parametre, atla
                    timeout_matches.append(match.group())
        features['timeout_errors'] = len(timeout_matches)
        
        # Build tool errors (Maven/Gradle generic) - ÖNEMLİ: Archiving, build tool hataları dahil
        # Genel "build failed" pattern'leri çok geniş, daha spesifik olmalı
        build_patterns = [
            r'build\s+(?:failed|failure|error)(?!.*file|.*network|.*ssl|.*docker|.*kubernetes)',  # Build failed ama file/network/ssl/docker/kubernetes değilse
            r'build\s+tool\s+(?:error|exception|failed)',  # Build tool error/exception/failed
            r'build\s+tool\s+error\s+job',  # BUILD_TOOL_ERROR_JOB gibi
            r'maven\s+(?:error|failed|exception)(?!.*network|.*ssl|.*file)',  # Maven error ama network/ssl/file değilse
            r'build\s+process\s+(?:failed|error)',  # Build process failed/error
            r'build\s+execution\s+(?:failed|error)',  # Build execution failed/error
            r'archiving\s+(?:error|failed|exception)',  # Archiving error/failed/exception
            r'archiving\s+error\s+job',  # ARCHIVING_ERROR_JOB gibi
            r'archive.*failed',  # Archive ... failed
            r'failed\s+to\s+archive',  # Failed to archive
            r'archiving.*error',  # Archiving ... error
            r'archive.*error',  # Archive ... error
            r'archiving.*exception',  # Archiving ... exception
            r'failed.*archive',  # Failed ... archive
            r'archive.*exception'  # Archive ... exception
        ]
        # ÖNEMLİ: Eğer network, ssl, file_not_found, docker, kubernetes hatası varsa build_tool_errors'a ekleme
        # AMA: Archiving hatası varsa ve disk space hatası yoksa build_tool_errors'a ekle
        build_tool_count = 0
        has_archiving = False
        for pattern in build_patterns:
            matches = re.finditer(pattern, log_lower)
            for match in matches:
                match_text = match.group()
                # Archiving pattern'i kontrol et
                if 'archiving' in match_text.lower() or 'archive' in match_text.lower():
                    has_archiving = True
                # Eğer match içinde network, ssl, file, docker, kubernetes kelimeleri varsa atla
                if not any(word in match_text for word in ['network', 'ssl', 'file', 'docker', 'kubernetes', 'connection', 'certificate']):
                    build_tool_count += 1
        
        # Archiving hatası varsa ama disk space hatası yoksa build_tool_errors'a ekle
        if has_archiving and features.get('disk_space', 0) == 0:
            build_tool_count += 1
        
        features['build_tool_errors'] = build_tool_count
        
        # Gradle Build specific - "> Task :" pattern'leri önemli
        gradle_patterns = [
            r'>\s*task\s*:',  # "> Task :buildSrc:..." pattern'i
            r'task\s*:.*checkkotlingradlepluginconfigurationerrors',  # Kotlin Gradle plugin errors
            r'gradle\s+(?:error|exception|failed)',
            r'gradlew.*error',
            r'build\.gradle.*error',
            r'gradle.*build.*failed',
            r'gradle.*wrapper.*error'
            r'gradle\s+(?:error|failed|exception|build\s+failed)',
            r'gradle\s+wrapper\s+(?:error|failed)',
            r'build\.gradle.*error',
            r'gradle\s+daemon.*error'
        ]
        features['gradle_build'] = sum(len(re.findall(p, log_lower)) for p in gradle_patterns)
        
        # Test failures - Assertion error'ları öncelikli - ÖNEMLİ: Güçlendirildi
        test_patterns = [
            r'tests?\s+run:.*failures?:\s*\d+',  # Tests run: X, Failures: Y
            r'test\s+(?:failed|failure|error)',  # Test failed/failure/error
            r'test\s+failure\s+job',  # TEST_FAILURE_JOB gibi
            r'assertion\s+(?:failed|error)',  # Assertion failed/error
            r'assertion\s+failed\s+as\s+expected',  # "Assertion failed as expected"
            r'assertion\s+error\s+job',  # ASSERTION_ERROR_JOB gibi
            r'write-error.*assertion',  # PowerShell Write-Error + assertion
            r'write-error.*assertion.*failed',  # PowerShell Write-Error + assertion failed
            r'assertion.*failed',  # Assertion ... failed
            r'assertion.*error',  # Assertion ... error
            r'assertion\s+failed',  # Assertion failed (daha spesifik)
            r'assertion\s+error',  # Assertion error (daha spesifik)
            r'junit.*failed',  # JUnit ... failed
            r'testcase.*failed',  # TestCase ... failed
            r'\[fail\]\s+test',  # [FAIL] test
            r'test.*failed.*\(',  # Test ... failed (
            r'failed\s+tests?:',  # Failed tests:
            r'test.*\b(failed|failure)\b',  # Test ... failed/failure
            r'coverage\s+(?:error|failed|exception)',  # Coverage error/failed/exception
            r'coverage\s+error\s+job',  # COVERAGE_ERROR_JOB gibi
            r'test\s+coverage.*failed',  # Test coverage ... failed
            r'test.*assertion',  # Test ... assertion
            r'assertion.*test',  # Assertion ... test
            r'powershell.*assertion.*failed',  # PowerShell ... assertion ... failed
            r'if\s+.*assertion.*failed',  # if ... assertion ... failed
            r'assertion.*scenario',  # Assertion scenario
            r'assertion.*fail',  # Assertion fail
            r'assertion.*write-error'  # Assertion write-error
        ]
        # "Tests run: X, Failures: Y" pattern'ini yakala
        test_matches = re.findall(r'tests?\s+run:\s*\d+.*failures?:\s*(\d+)', log_lower)
        features['test_failures_count'] = sum(int(m) if m.isdigit() else 0 for m in test_matches)
        
        # Eğer "Tests run" varsa ama count 0 ise, başka pattern'leri kontrol et
        if features['test_failures_count'] == 0 and 'tests run:' in log_lower:
            # "Tests run: X, Failures: Y" pattern'ini daha esnek yakala
            flexible_match = re.search(r'tests?\s+run:\s*\d+[^,]*,\s*failures?:\s*(\d+)', log_lower, re.IGNORECASE)
            if flexible_match:
                features['test_failures_count'] = int(flexible_match.group(1)) if flexible_match.group(1).isdigit() else 0
        
        # "FAIL]" veya "testXXX - FAILED" gibi pattern'ler
        if features['test_failures_count'] == 0:
            fail_count = len(re.findall(r'\[fail\]|test.*-?\s*failed', log_lower, re.IGNORECASE))
            if fail_count > 0:
                features['test_failures_count'] = fail_count
        
        # Assertion ve coverage pattern'lerini de say
        assertion_count = len(re.findall(r'assertion.*(?:failed|error|fail)', log_lower, re.IGNORECASE))
        coverage_count = len(re.findall(r'coverage.*(?:error|failed|exception)', log_lower, re.IGNORECASE))
        if assertion_count > 0 or coverage_count > 0:
            features['test_failures_count'] = max(features['test_failures_count'], assertion_count + coverage_count)
        
        features['test_errors_count'] = len(re.findall(r'test.*error|test.*exception', log_lower, re.IGNORECASE))
        
        # Test Framework (Grinder) - En büyük kategori, geniş pattern'ler
        grinder_patterns = [
            r'\bgrinder\b',  # Grinder kelimesi
            r'test\s+framework.*grinder',
            r'grinder\s+(?:error|exception|failed|agent)',
            r'performance\s+test.*grinder',
            r'grinder.*agent',
            r'grinder.*worker',
            r'build.*kogito.*nightly',  # Kogito nightly build'leri (Grinder test kategorisinde)
            r'job.*finished\s+with\s+result\s+failure',  # Job failure pattern'leri
            r'build.*completed:\s*failure',  # Build completed: FAILURE
            r'installing.*libgpg-error|installing.*perl-error',  # Docker build pattern'leri (Grinder kategorisinde)
            r'picky\s+compiler\s+options',  # Compiler option pattern'leri
            r'#\d+\s+\d+\.\d+.*installing'  # Docker layer installation pattern (#6 12.58 Installing...)
        ]
        features['test_framework_grinder'] = sum(len(re.findall(p, log_lower)) for p in grinder_patterns)
        
        # Library Dependency - ÖNEMLİ: NPM, package manager, artifact hataları da dahil
        dependency_patterns = [
            r'dependency.*not\s+found',  # Dependency ... not found
            r'dependency\s+error\s+job',  # DEPENDENCY_ERROR_JOB gibi
            r'cannot\s+resolve\s+dependency',  # Cannot resolve dependency
            r'could\s+not\s+resolve\s+dependencies',  # Could not resolve dependencies
            r'missing\s+(?:library|dependency|jar|package)',  # Missing library/dependency/jar/package
            r'required\s+library.*not\s+found',  # Required library ... not found
            r'classpath.*not\s+found',  # Classpath ... not found
            r'maven\s+dependency.*error',  # Maven dependency error
            r'failed\s+to\s+download.*dependency',  # Failed to download ... dependency
            r'failed\s+to\s+download\s+artifact',  # Failed to download artifact
            r'artifact\s+(?:error|failed|exception)',  # Artifact error/failed/exception
            r'artifact\s+error\s+job',  # ARTIFACT_ERROR_JOB gibi
            r'could\s+not\s+transfer\s+artifact',  # Could not transfer artifact
            r'failed\s+to\s+read\s+artifact\s+descriptor',  # Failed to read artifact descriptor
            r'artifactnotfoundexception',  # ArtifactNotFoundException
            r'artifact.*could\s+not\s+be\s+resolved',  # Artifact ... could not be resolved
            r'dependency\s+resolution\s+failed',  # Dependency resolution failed
            r'cannot\s+build\s+project\s+due\s+to\s+missing\s+dependencies',  # Cannot build project due to missing dependencies
            r'npm\s+(?:error|failed|exception)',  # NPM error/failed/exception
            r'npm\s+error\s+job',  # NPM_ERROR_JOB gibi
            r'npm\s+install.*failed',  # npm install ... failed
            r'package.*not\s+found',  # Package ... not found
            r'package\s+manager\s+(?:error|failed)',  # Package manager error/failed
            r'package\s+manager\s+error\s+job',  # PACKAGE_MANAGER_ERROR_JOB gibi
            r'version\s+mismatch',  # Version mismatch
            r'version\s+mismatch\s+error\s+job',  # VERSION_MISMATCH_ERROR_JOB gibi
            r'version.*not\s+found',  # Version ... not found
            r'package.*version.*mismatch',  # Package ... version mismatch
            r'failed\s+to\s+install.*package',  # Failed to install ... package
            r'cannot\s+find\s+module',  # Cannot find module
            r'module.*not\s+found'  # Module ... not found
        ]
        features['library_dependency'] = sum(len(re.findall(p, log_lower)) for p in dependency_patterns)
        
        # Jenkins Workspace / Agent errors - ÖNEMLİ: Permission, workspace lock, agent error dahil
        # ÖNEMLİ: Sadece "workspace" kelimesi değil, gerçek workspace hatası olmalı!
        # "Running on Jenkins in ... workspace\JOB_NAME" gibi satırlar workspace hatası DEĞİL!
        workspace_patterns = [
            r'jenkins\s+workspace.*error',  # Jenkins workspace error
            r'workspace.*(?:not\s+found|permission\s+denied|locked|error|failed|exception)',  # Workspace not found/permission denied/locked/error/failed/exception
            r'hudson\.util\.IOExceptionWithContext',  # Hudson IOExceptionWithContext
            r'workspace\s+(?:cleanup|access).*failed',  # Workspace cleanup/access failed
            r'cannot\s+access\s+workspace',  # Cannot access workspace
            r'downstreamPipelineTriggerRunListener.*failure',  # Build step introspect hatası
            r'failure\s+to\s+introspect\s+build\s+steps',  # Build step hatası
            r'did\s+not\s+yet\s+start',  # Build başlamadı hatası
            r'ioexception.*did\s+not\s+yet\s+start',  # IOException + build başlamadı
            r"doesn't\s+have\s+label",  # Agent label hatası
            r'still\s+waiting\s+to\s+schedule\s+task',  # Agent scheduling hatası
            r'agent.*not\s+found',  # Agent not found
            r'no\s+available\s+node',  # No available node
            r'label.*not\s+found',  # Label not found
            r'agent.*offline',  # Agent offline
            r'permission\s+(?:denied|error|exception|failed)',  # Permission denied/error/exception/failed
            r'permission\s+error\s+job',  # PERMISSION_ERROR_JOB gibi
            r'access\s+denied',  # Access denied
            r'workspace\s+lock\s+(?:error|failed|exception)',  # Workspace lock error/failed/exception
            r'workspace\s+lock\s+error\s+job',  # WORKSPACE_LOCK_ERROR_JOB gibi
            r'agent\s+error\s+job',  # AGENT_ERROR_JOB gibi
            r'jenkins\s+agent\s+error\s+job',  # JENKINS_AGENT_ERROR_JOB gibi
            r'distributed\s+build\s+error\s+job',  # DISTRIBUTED_BUILD_ERROR_JOB gibi
            r'workspace.*locked',  # Workspace locked
            r'workspace.*permission',  # Workspace permission
            r'permission.*workspace'  # Permission workspace
        ]
        # ÖNEMLİ: "Running on Jenkins in ... workspace\JOB_NAME" gibi satırları filtrele
        # Sadece gerçek workspace hatalarını say
        workspace_count = 0
        for pattern in workspace_patterns:
            matches = re.finditer(pattern, log_lower)
            for match in matches:
                match_text = match.group()
                # "Running on Jenkins in ... workspace\JOB_NAME" gibi satırları atla
                if not (re.search(r'running\s+on\s+jenkins\s+in.*workspace', match_text, re.IGNORECASE) or 
                        re.search(r'workspace[\\/][a-z0-9_]+', match_text, re.IGNORECASE)):
                    workspace_count += 1
        features['jenkins_workspace'] = workspace_count
        
        # Docker/Container - ÖNEMLİ: Docker network, login, image pull, runtime, Dockerfile syntax dahil
        docker_patterns = [
            r'docker\s+(?:error|exception|failed)',  # Docker error/exception/failed
            r'docker\s+error\s+job',  # DOCKER_ERROR_JOB gibi
            r'docker:.*error',  # "docker: error pulling image"
            r'container.*(?:error|failed|died)',  # Container error/failed/died
            r'cannot\s+(?:connect|start)\s+docker',  # Cannot connect/start docker
            r'docker\s+daemon.*error',  # Docker daemon error
            r'container.*exit\s+code\s+[1-9]',  # Container exit code
            r'image.*not\s+found',  # Image not found
            r'docker\s+pull.*failed',  # Docker pull ... failed
            r'docker.*pull.*error',  # docker pull error
            r'docker\s+network\s+(?:error|failed|exception)',  # Docker network error/failed/exception
            r'docker\s+network\s+error\s+job',  # DOCKER_NETWORK_ERROR_JOB gibi
            r'docker\s+login\s+(?:error|failed|exception)',  # Docker login error/failed/exception
            r'docker\s+login\s+error\s+job',  # DOCKER_LOGIN_ERROR_JOB gibi
            r'docker\s+image\s+pull\s+(?:error|failed)',  # Docker image pull error/failed
            r'docker\s+image\s+pull\s+error\s+job',  # DOCKER_IMAGE_PULL_ERROR_JOB gibi
            r'docker\s+runtime\s+(?:error|failed|exception)',  # Docker runtime error/failed/exception
            r'docker\s+runtime\s+error\s+job',  # DOCKER_RUNTIME_ERROR_JOB gibi
            r'dockerfile\s+(?:error|syntax\s+error|failed)',  # Dockerfile error/syntax error/failed
            r'dockerfile\s+syntax\s+error\s+job',  # DOCKERFILE_SYNTAX_ERROR_JOB gibi
            r'docker.*network.*error',  # Docker ... network ... error
            r'docker.*login.*error',  # Docker ... login ... error
            r'docker.*image.*pull.*error',  # Docker ... image ... pull ... error
            r'docker.*runtime.*error',  # Docker ... runtime ... error
            r'dockerfile.*syntax.*error'  # Dockerfile ... syntax ... error
        ]
        features['docker_container'] = sum(len(re.findall(p, log_lower)) for p in docker_patterns)
        
        # Shell/Build Execution - ÖNEMLİ: Pipeline script, build script hataları da dahil
        shell_patterns = [
            r'build\s+step\s+[\'"]execute\s+shell[\'"].*marked\s+build\s+as\s+failure',  # "Build step 'Execute shell' marked build as failure"
            r'shell\s+script.*error',  # Shell script error
            r'execution\s+failed.*shell',  # Execution failed ... shell
            r'/bin/sh.*error',  # /bin/sh ... error
            r'/bin/bash.*error',  # /bin/bash ... error
            r'command\s+not\s+found',  # Command not found
            r'permission\s+denied.*script',  # Permission denied ... script
            r'build\s+step.*failed',  # Build step ... failed
            r'execute\s+shell.*failed',  # Execute shell ... failed
            r'build\s+step\s+[\'"]execute',  # Build step "execute
            r'build\s+failed\s+with\s+an\s+exception',  # Gradle/Script execution exception
            r'step.*failed:\s*no\s+test\s+report',  # Step failed: No test report files
            r'pipeline\s+script\s+(?:error|failed|exception)',  # Pipeline script error/failed/exception
            r'build\s+script\s+(?:error|failed|exception)',  # Build script error/failed/exception
            r'build\s+script\s+error\s+job',  # BUILD_SCRIPT_ERROR_JOB gibi
            r'pipeline\s+script\s+error\s+job',  # PIPELINE_SCRIPT_ERROR_JOB gibi
            r'script\s+execution\s+(?:failed|error)',  # Script execution failed/error
            r'shell\s+command\s+(?:failed|error)',  # Shell command failed/error
            r'bash.*error',  # bash ... error
            r'sh.*error',  # sh ... error
            r'build.*script.*error',  # Build ... script ... error
            r'pipeline.*script.*error',  # Pipeline ... script ... error
            r'script.*build.*error'  # Script ... build ... error
        ]
        shell_count = sum(len(re.findall(p, log_lower)) for p in shell_patterns)
        features['shell_build_execution'] = shell_count
        
        if return_details and shell_count > 0:
            feature_details['shell_build_execution'] = []
            for line_idx, line in enumerate(lines, 1):
                line_lower = line.lower()
                for pattern in shell_patterns:
                    matches = re.finditer(pattern, line_lower)
                    for match in matches:
                        feature_details['shell_build_execution'].append({
                            'line': line_idx,
                            'pattern': pattern,
                            'match': match.group(),
                            'context': line.strip()[:200]
                        })
        
        # Disk Space
        disk_patterns = [
            r'disk\s+(?:space|full|quota)',
            r'no\s+space\s+left\s+on\s+device',
            r'insufficient\s+disk\s+space',
            r'disk\s+quota\s+exceeded',
            r'filesystem\s+full'
        ]
        disk_count = sum(len(re.findall(p, log_lower)) for p in disk_patterns)
        features['disk_space'] = disk_count
        
        if return_details and disk_count > 0:
            feature_details['disk_space'] = []
            for line_idx, line in enumerate(lines, 1):
                line_lower = line.lower()
                for pattern in disk_patterns:
                    matches = re.finditer(pattern, line_lower)
                    for match in matches:
                        feature_details['disk_space'].append({
                            'line': line_idx,
                            'pattern': pattern,
                            'match': match.group(),
                            'context': line.strip()[:200]
                        })
        
        # SSL/Certificate - ÖNEMLİ: Security hataları da dahil
        ssl_patterns = [
            r'ssl\s+(?:error|exception|handshake|failure)',  # SSL error/exception/handshake/failure
            r'javax\.net\.ssl\.sslexception',  # Lowercase
            r'javax\.net\.ssl\.SSLException',  # Original case (if not converted)
            r'certificate\s+(?:error|exception|invalid|expired|chain)',  # Certificate error/exception/invalid/expired/chain
            r'untrusted\s+certificate',  # Untrusted certificate
            r'pkix.*path\s+validation.*failed',  # PKIX path validation failed
            r'ssl.*handshake.*failure',  # SSL handshake failure
            r'ssl.*certificate.*error',  # SSL certificate error
            r'security\s+(?:error|exception|failed)',  # Security error/exception/failed
            r'certificate\s+chain',  # Certificate chain
            r'ssl.*connection.*failed',  # SSL connection failed
            r'tls\s+(?:error|exception|handshake)',  # TLS error/exception/handshake
            r'certificate\s+validation\s+(?:failed|error)',  # Certificate validation failed/error
            r'self.*signed\s+certificate',  # Self-signed certificate
            r'certificate\s+authority',  # Certificate authority
            r'ca\s+certificate',  # CA certificate
            r'keystore.*error',  # Keystore error
            r'truststore.*error'  # Truststore error
        ]
        ssl_count = sum(len(re.findall(p, log_lower)) for p in ssl_patterns)
        features['ssl_certificate'] = ssl_count
        
        if return_details and ssl_count > 0:
            feature_details['ssl_certificate'] = []
            for line_idx, line in enumerate(lines, 1):
                line_lower = line.lower()
                for pattern in ssl_patterns:
                    matches = re.finditer(pattern, line_lower)
                    for match in matches:
                        feature_details['ssl_certificate'].append({
                            'line': line_idx,
                            'pattern': pattern,
                            'match': match.group(),
                            'context': line.strip()[:200]
                        })
        
        # File Not Found - ÖNEMLİ: Path, file system hataları da dahil
        file_not_found_patterns = [
            r'file\s+not\s+found',  # File not found
            r'no\s+such\s+file\s+or\s+directory',  # No such file or directory
            r'cannot\s+find\s+file',  # Cannot find file
            r'java\.io\.filenotfoundexception',  # Lowercase
            r'java\.io\.FileNotFoundException',  # Original case (if not converted)
            r'path.*does\s+not\s+exist',  # Path ... does not exist
            r'file.*not.*found',  # Daha esnek
            r'file.*does.*not.*exist',  # File ... does not exist
            r'file\s+system\s+(?:error|exception)',  # File system error/exception
            r'path\s+(?:error|exception|not\s+found)',  # Path error/exception/not found
            r'file\s+path\s+(?:error|not\s+found)',  # File path error/not found
            r'cannot\s+access\s+file',  # Cannot access file
            r'file\s+access\s+(?:denied|error)',  # File access denied/error
            r'no\s+such\s+file',  # No such file
            r'file\s+does\s+not\s+exist',  # File does not exist
            r'path\s+not\s+found',  # Path not found
            r'invalid\s+path',  # Invalid path
            r'path\s+does\s+not\s+exist'  # Path does not exist
        ]
        file_not_found_count = sum(len(re.findall(p, log_lower)) for p in file_not_found_patterns)
        features['file_not_found'] = file_not_found_count
        
        if return_details and file_not_found_count > 0:
            feature_details['file_not_found'] = []
            for line_idx, line in enumerate(lines, 1):
                line_lower = line.lower()
                for pattern in file_not_found_patterns:
                    matches = re.finditer(pattern, line_lower)
                    for match in matches:
                        feature_details['file_not_found'].append({
                            'line': line_idx,
                            'pattern': pattern,
                            'match': match.group(),
                            'context': line.strip()[:200]
                        })
        
        # Kafka
        kafka_patterns = [
            r'kafka\s+(?:error|exception|failed)',
            r'org\.apache\.kafka.*exception',
            r'kafka\s+broker.*error',
            r'kafka\s+producer.*error',
            r'kafka\s+consumer.*error'
        ]
        kafka_count = sum(len(re.findall(p, log_lower)) for p in kafka_patterns)
        features['kafka'] = kafka_count
        
        if return_details and kafka_count > 0:
            feature_details['kafka'] = []
            for line_idx, line in enumerate(lines, 1):
                line_lower = line.lower()
                for pattern in kafka_patterns:
                    matches = re.finditer(pattern, line_lower)
                    for match in matches:
                        feature_details['kafka'].append({
                            'line': line_idx,
                            'pattern': pattern,
                            'match': match.group(),
                            'context': line.strip()[:200]
                        })
        
        # Kubernetes - ÖNEMLİ: kubectl komutları build_tool_errors'a yakalanmadan önce kontrol et
        k8s_patterns = [
            r'kubernetes\s+(?:error|exception|failed)',
            r'k8s.*error',
            r'kubectl\s+(?:apply|get|delete|create|patch).*error',  # kubectl komutları + error
            r'error:\s*error\s+validating.*yaml',  # "error: error validating ...yaml"
            r'error\s+validating.*openapi',  # "error validating data: failed to download openapi"
            r'kubectl.*apply.*failed',
            r'pod.*(?:error|failed|crash)',
            r'deployment.*failed',
            r'kubeconfig.*error',
            r'cluster.*not\s+reachable'
        ]
        k8s_count = sum(len(re.findall(p, log_lower)) for p in k8s_patterns)
        features['kubernetes'] = k8s_count
        
        if return_details and k8s_count > 0:
            feature_details['kubernetes'] = []
            for line_idx, line in enumerate(lines, 1):
                line_lower = line.lower()
                for pattern in k8s_patterns:
                    matches = re.finditer(pattern, line_lower)
                    for match in matches:
                        feature_details['kubernetes'].append({
                            'line': line_idx,
                            'pattern': pattern,
                            'match': match.group(),
                            'context': line.strip()[:200]
                        })
        
        # Error lines
        error_keywords = ['error', 'exception', 'failed', 'failure', 'fatal']
        features['error_lines'] = sum(1 for line in log_text.split('\n') 
                                      if any(kw in line.lower() for kw in error_keywords))
        
        # Exit code errors (script/build failures)
        exit_code_patterns = [
            r'error:\s*script\s+returned\s+exit\s+code\s+[1-9]\d*',  # ERROR: script returned exit code 1
            r'exit\s+code\s+[1-9]\d*',  # exit code 1
            r'exit\s+/b\s+[1-9]\d*',  # exit /b 1 (batch)
            r'returned\s+non-zero\s+exit\s+status',
            r'build\s+step.*marked\s+build\s+as\s+failure'
        ]
        exit_code_errors = sum(len(re.findall(p, log_lower)) for p in exit_code_patterns)
        # ÖNEMLİ: Eğer kubectl komutu varsa ve exit code hatası varsa Kubernetes'e say
        # kubectl komutlarını kontrol et (apply, get, delete, create, patch, etc.)
        has_kubectl_command = bool(re.search(r'kubectl\s+(?:apply|get|delete|create|patch|describe|logs|exec)', log_lower))
        if has_kubectl_command and exit_code_errors > 0:
            # kubectl komutu varsa ve exit code hatası varsa Kubernetes'e ekle
            features['kubernetes'] += exit_code_errors
        elif features['kubernetes'] > 0:
            # Kubernetes hatası zaten varsa exit code'u ekle
            features['kubernetes'] += exit_code_errors
        else:
            features['build_tool_errors'] += exit_code_errors  # Exit code hataları build tool errors'e ekle
        
        # Total error patterns
        features['total_error_patterns'] = (
            features['compilation_errors'] +
            features['git_errors'] +
            features['network_errors'] +
            features['memory_errors'] +
            features['timeout_errors'] +
            features['build_tool_errors'] +
            features['gradle_build'] +
            features['test_failures_count'] +
            features['test_framework_grinder'] +
            features['library_dependency'] +
            features['jenkins_workspace'] +
            features['docker_container'] +
            features['shell_build_execution'] +
            features['disk_space'] +
            features['ssl_certificate'] +
            features['file_not_found'] +
            features['kafka'] +
            features['kubernetes']
        )
        
        if return_details:
            return features, feature_details
        return features
    
    def _extract_exceptions(self, log_text: str) -> List[Dict]:
        """Exception'ları çıkar"""
        exceptions = []
        
        # Exception pattern'leri - mesajı da yakala
        exception_pattern = r'([a-zA-Z][a-zA-Z0-9._]*Exception)(?::\s*([^\n]+))?'
        matches = re.finditer(exception_pattern, log_text, re.IGNORECASE)
        
        exception_data = {}  # {exc_name: {'count': int, 'messages': [str]}}
        for match in matches:
            exc_name = match.group(1).strip()
            exc_message = match.group(2).strip() if match.group(2) else ''
            
            if exc_name not in exception_data:
                exception_data[exc_name] = {'count': 0, 'messages': []}
            exception_data[exc_name]['count'] += 1
            if exc_message and exc_message not in exception_data[exc_name]['messages']:
                exception_data[exc_name]['messages'].append(exc_message[:200])  # İlk 200 karakter
        
        # En yaygın exception'ları bul
        sorted_exceptions = sorted(exception_data.items(), key=lambda x: x[1]['count'], reverse=True)
        
        for exc_name, exc_info in sorted_exceptions[:5]:
            # Exception mesajlarını birleştir (kategorizasyon için)
            full_context = exc_name + ' ' + ' '.join(exc_info['messages'])
            exceptions.append({
                'name': exc_name,
                'count': exc_info['count'],
                'type': self._classify_exception(exc_name, full_context)
            })
        
        return exceptions
    
    def _classify_exception(self, exc_name: str, context: str = '') -> str:
        """Exception tipini sınıflandır - AI destekli"""
        exc_lower = exc_name.lower()
        context_lower = context.lower() if context else ''
        
        if 'outofmemory' in exc_lower or 'heap' in exc_lower or 'oom' in exc_lower:
            return 'Memory/OOM'
        elif 'timeout' in exc_lower or 'timedout' in exc_lower or 'timeout' in exc_lower:
            return 'Timeout'
        elif 'network' in exc_lower or 'socket' in exc_lower or 'connection' in exc_lower or 'connect' in exc_lower:
            return 'Network'
        elif 'git' in exc_lower or 'scm' in exc_lower:
            return 'Git/SCM'
        elif 'compile' in exc_lower or 'compilation' in exc_lower or 'classnotfound' in exc_lower or 'noclassdeffound' in exc_lower:
            return 'Compilation'
        elif 'test' in exc_lower or 'assertion' in exc_lower or 'junit' in exc_lower:
            return 'Test Failures'
        elif 'docker' in exc_lower or 'container' in exc_lower:
            return 'Docker/Container'
        elif 'file' in exc_lower and 'not' in exc_lower and 'found' in exc_lower:
            return 'File Not Found'
        elif 'ssl' in exc_lower or 'certificate' in exc_lower or 'cert' in exc_lower:
            return 'SSL/Certificate'
        elif 'kafka' in exc_lower:
            return 'Kafka'
        elif 'kubernetes' in exc_lower or 'k8s' in exc_lower:
            return 'Kubernetes'
        elif 'dependency' in exc_lower or 'library' in exc_lower:
            return 'Library Dependency'
        elif 'workspace' in exc_lower or 'hudson' in exc_lower or 'jenkins' in exc_lower:
            return 'Jenkins Workspace'
        # IOException için context'e bak - eğer Jenkins/build/build step ile ilgiliyse
        elif 'ioexception' in exc_lower:
            if any(word in context_lower for word in ['jenkins', 'workspace', 'build', 'step', 'did not yet start', 'introspect']):
                return 'Jenkins Workspace'
            elif 'file' in context_lower and ('not found' in context_lower or 'cannot find' in context_lower):
                return 'File Not Found'
            elif 'network' in context_lower or 'connection' in context_lower or 'socket' in context_lower:
                return 'Network'
            else:
                return 'Jenkins Workspace'  # Default olarak Jenkins Workspace (IOException çoğunlukla workspace/build ile ilgili)
        elif 'gradle' in exc_lower:
            return 'Gradle Build'
        elif 'nullpointer' in exc_lower or 'indexoutofbound' in exc_lower or 'illegalargument' in exc_lower:
            return 'Runtime'
        elif 'disk' in exc_lower or 'space' in exc_lower or 'quota' in exc_lower:
            return 'Disk Space'
        else:
            return 'General'
    
    def _predict_status(self, log_text: str) -> Tuple[str, float]:
        """Status tahmini yap"""
        cleaned_log = self._clean_log(log_text)
        log_lower = log_text.lower()
        
        # ÖNCE: "Finished: X" pattern'lerini kontrol et (en yüksek öncelik)
        # Log'un sonuna bak (en güvenilir bilgi orada)
        log_end = log_text[-2000:].lower() if len(log_text) > 2000 else log_lower
        
        # "Finished:" pattern'leri - Log sonunda öncelikli
        if 'finished: failure' in log_end:
            return 'FAILURE', 0.98
        elif 'finished: unstable' in log_end or 'build result to unstable' in log_end:
            return 'UNSTABLE', 0.95
        elif 'finished: aborted' in log_end:
            # ABORTED durumunda timeout hataları normal, FAILURE'a çevirme
            # AMA: Eğer log içinde "build successful" varsa ve log sonunda ABORTED varsa
            # Build başarılı olmuş ama sonra abort edilmiş olabilir - SUCCESS'e çevir
            if 'build successful' in log_lower or 'build success' in log_lower:
                # Build başarılı ama sonra abort - SUCCESS say
                return 'SUCCESS', 0.90
            return 'ABORTED', 0.90
        elif 'finished: success' in log_end:
            # SUCCESS durumunda timeout parametreleri normal
            return 'SUCCESS', 0.95
        
        # Tüm log'da kontrol (fallback)
        if 'finished: failure' in log_lower:
            return 'FAILURE', 0.98
        
        if 'finished: unstable' in log_lower or 'build result to unstable' in log_lower:
            return 'UNSTABLE', 0.95
        
        if 'finished: aborted' in log_lower:
            return 'ABORTED', 0.90
        
        # Test failure kontrolü - BUILD SUCCESS olsa bile test fail varsa FAILURE
        if re.search(r'tests?\s+run:.*failures?:\s*[1-9]\d*', log_lower, re.IGNORECASE):
            # Test failure varsa FAILURE
            return 'FAILURE', 0.90
        
        # "ERROR: Tests failed" gibi mesajlar
        if re.search(r'error:.*tests?\s+failed|tests?\s+failed.*error', log_lower, re.IGNORECASE):
            return 'FAILURE', 0.90
        
        # BUILD SUCCESS kontrolü - ML'den önce
        # ÖNEMLİ: Log sonunda açık bir "finished:" pattern'i yoksa BUILD SUCCESS'e öncelik ver
        if 'build successful' in log_lower or 'build success' in log_lower or 'finished: success' in log_lower:
            # BUILD SUCCESS varsa ve FAILURE yoksa direkt SUCCESS döndür
            if 'build failure' not in log_lower and 'build failed' not in log_lower and 'finished: failure' not in log_lower:
                # Log sonunda açık bir "finished:" pattern'i yoksa BUILD SUCCESS'e öncelik ver
                if 'finished: failure' not in log_end and 'finished: unstable' not in log_end and 'finished: aborted' not in log_end:
                    # BUILD SUCCESS varsa ve log sonunda açık bir FAILURE/UNSTABLE/ABORTED yoksa SUCCESS
                    return 'SUCCESS', 0.95
                # Timeout parametrelerini (timeout=10) gerçek hata olarak sayma
                timeout_param_count = len(re.findall(r'timeout\s*=', log_lower))
                features = self._extract_features(log_text)
                real_errors = max(0, features['total_error_patterns'] - timeout_param_count)
                # Test failure yoksa ve gerçek hata yoksa SUCCESS
                if real_errors <= 0:
                    return 'SUCCESS', 0.95
                elif real_errors <= 3:
                    return 'SUCCESS', 0.85  # Az hata varsa yine SUCCESS
        
        # YENİ: Production-ready model kullan (öncelikli)
        if self.use_new_model and self.status_model and self.tfidf_vectorizer:
            try:
                # Feature extraction
                features = self._extract_features(log_text)
                
                # TF-IDF vektörü
                X_tfidf = self.tfidf_vectorizer.transform([cleaned_log])
                
                # TruncatedSVD (eğer varsa)
                if self.svd is not None:
                    X_tfidf_reduced = self.svd.transform(X_tfidf)
                else:
                    X_tfidf_reduced = X_tfidf
                
                # BERT embedding (eğer kullanılıyorsa)
                feature_list = [csr_matrix(X_tfidf_reduced)]
                if self.use_bert and self.bert_model:
                    try:
                        X_bert = self.bert_model.encode([cleaned_log], show_progress_bar=False, convert_to_numpy=True, normalize_embeddings=True)
                        feature_list.append(csr_matrix(X_bert))
                    except:
                        pass  # BERT başarısız olursa devam et
                
                # Rule-based features
                rule_features = [
                    features.get('compilation_errors', 0),
                    features.get('git_errors', 0),
                    features.get('network_errors', 0),
                    features.get('memory_errors', 0),
                    features.get('timeout_errors', 0),
                    features.get('job_queue_errors', 0),
                    features.get('build_tool_errors', 0),
                    features.get('test_failures_count', 0),
                    1 if features.get('test_errors_count', 0) > 0 else 0,
                    len(log_text),
                    len(log_text.split())
                ]
                feature_list.append(csr_matrix([rule_features]))
                
                # Birleştir
                X_combined = hstack(feature_list)
                
                # Tahmin yap
                if self.le_status is not None:
                    # XGBoost: encoded prediction
                    probabilities = self.status_model.predict_proba(X_combined)[0]
                    encoded_pred = self.status_model.predict(X_combined)[0]
                    ml_status = self.le_status.inverse_transform([encoded_pred])[0]
                    ml_confidence = float(probabilities[np.argmax(probabilities)])
                else:
                    # RandomForest: direkt string classes
                    probabilities = self.status_model.predict_proba(X_combined)[0]
                    classes = self.status_model.classes_
                    max_idx = np.argmax(probabilities)
                    ml_status = classes[max_idx]
                    ml_confidence = float(probabilities[max_idx])
                
                # ML FAILURE döndürdüyse ama BUILD SUCCESS varsa override et
                if ml_status == 'FAILURE' and ('build success' in log_lower or 'finished: success' in log_lower):
                    if 'build failure' not in log_lower and 'build failed' not in log_lower:
                        return 'SUCCESS', 0.90
                
                return ml_status, ml_confidence
            except Exception as e:
                print(f"[NEW MODEL] Tahmin hatası: {e}, eski model kullanılıyor")
                import traceback
                traceback.print_exc()
                # Hata durumunda eski modele geç
        
        # ESKİ: ML Model ile tahmin (fallback)
        if self.status_model and self.tfidf_vectorizer:
            try:
                # TF-IDF vektörü
                X_tfidf = self.tfidf_vectorizer.transform([cleaned_log])
                
                # BERT embedding (eğer kullanılıyorsa)
                if self.use_bert and self.bert_model:
                    try:
                        X_bert = self.bert_model.encode([cleaned_log], show_progress_bar=False, convert_to_numpy=True)
                        X_bert_sparse = csr_matrix(X_bert)
                        X = hstack([X_tfidf, X_bert_sparse])
                    except:
                        # BERT embedding başarısız olursa sadece TF-IDF kullan
                        X = X_tfidf
                else:
                    X = X_tfidf
                
                # XGBoost için LabelEncoder decode gerekli
                if self.le_status is not None:
                    # XGBoost: encoded prediction yap, sonra decode et
                    probabilities = self.status_model.predict_proba(X)[0]
                    encoded_pred = self.status_model.predict(X)[0]
                    ml_status = self.le_status.inverse_transform([encoded_pred])[0]
                    ml_confidence = float(probabilities[np.argmax(probabilities)])
                else:
                    # RandomForest: direkt string classes
                    probabilities = self.status_model.predict_proba(X)[0]
                    classes = self.status_model.classes_
                    max_idx = np.argmax(probabilities)
                    ml_status = classes[max_idx]
                    ml_confidence = float(probabilities[max_idx])
                
                # ML FAILURE döndürdüyse ama BUILD SUCCESS varsa override et
                if ml_status == 'FAILURE' and ('build success' in log_lower or 'finished: success' in log_lower):
                    if 'build failure' not in log_lower and 'build failed' not in log_lower:
                        return 'SUCCESS', 0.90
                
                return ml_status, ml_confidence
            except:
                pass
        
        # Fallback: Rule-based
        features = self._extract_features(log_text)
        
        # Log sonunu kontrol et (en güvenilir bilgi)
        log_end = log_text[-2000:].lower() if len(log_text) > 2000 else log_lower
        
        # "Finished:" pattern'leri öncelikli
        if 'finished: aborted' in log_end:
            return 'ABORTED', 0.90
        
        # Failure patterns
        if features['total_error_patterns'] > 0:
            if features['compilation_errors'] > 0 or features['build_tool_errors'] > 0:
                return 'FAILURE', 0.85
            elif features['test_failures_count'] > 0:
                return 'UNSTABLE', 0.75
            elif features['git_errors'] > 0 or features['network_errors'] > 0:
                return 'FAILURE', 0.8
        
        # Timeout/Aborted - ama log sonunda ABORTED yoksa dikkatli ol
        if features['timeout_errors'] > 0:
            if 'finished: aborted' in log_end:
                return 'ABORTED', 0.90
            elif 'aborted' in log_end:
                return 'ABORTED', 0.75
            # Sadece timeout varsa ama ABORTED pattern'i yoksa FAILURE olabilir
            elif features['timeout_errors'] >= 10:
                return 'FAILURE', 0.80
        
        return 'UNKNOWN', 0.5
    
    def _predict_category(self, log_text: str, job_name: str = None) -> tuple:
        """Hata kategorisi tahmini - AI/ML + Feature-based hybrid
        
        Returns:
            (category, reason) tuple - category: str, reason: str (kategori seçiminin nedeni)
        """
        cleaned_log = self._clean_log(log_text)
        features = self._extract_features(log_text)
        log_lower = log_text.lower()
        reason_parts = []
        
        # EN ÖNCE: Job adından kategori çıkar (çok güçlü bir indicator)
        # ÖNEMLİ: Job adı kontrolü tüm feature extraction'dan ÖNCE yapılmalı!
        if job_name:
            job_lower = job_name.lower()
            # Other/Mixed kategorileri - EN ÖNCE kontrol et (migration, cache, configuration, etc.)
            if any(keyword in job_lower for keyword in ['cache', 'configuration', 'environment', 'general', 'unknown', 'database', 'healthcheck', 'integration', 'notification', 'migration', 'parallelization', 'parallel_execution', 'query']) and ('error' in job_lower or 'failure' in job_lower):
                # CACHE_ERROR_JOB, CONFIGURATION_ERROR_JOB, ENVIRONMENT_ERROR_JOB, GENERAL_FAILURE_JOB, UNKNOWN_ERROR_JOB
                # DATABASE_ERROR_JOB, HEALTHCHECK_ERROR_JOB, INTEGRATION_ERROR_JOB, NOTIFICATION_ERROR_JOB
                # MIGRATION_ERROR_JOB, PARALLELIZATION_ERROR_JOB, PARALLEL_EXECUTION_ERROR_JOB, QUERY_ERROR_JOB
                # -> Other/Mixed
                return 'Other/Mixed', f"Job adından ('{job_name}') kategori belirlendi: Other/Mixed kategorisi (migration, cache, configuration, database, vb. genel hatalar)."
            # Job adından kategori tahmini - ÖNEMLİ: Job adı çok güçlü bir indicator, direkt döndür
            elif 'assertion' in job_lower and 'error' in job_lower:
                # ASSERTION_ERROR_JOB -> Test Failures
                return 'Test Failures', f"Job adından ('{job_name}') kategori belirlendi: Assertion error pattern'i tespit edildi."
            elif 'test' in job_lower and 'failure' in job_lower:
                # TEST_FAILURE_JOB -> Test Failures
                return 'Test Failures'
            elif 'coverage' in job_lower and 'error' in job_lower:
                # COVERAGE_ERROR_JOB -> Test Failures
                return 'Test Failures'
            elif 'dockerfile' in job_lower and 'syntax' in job_lower:
                # DOCKERFILE_SYNTAX_ERROR_JOB -> Docker/Container (ÖNEMLİ: Compilation'dan önce!)
                return 'Docker/Container'
            elif 'docker' in job_lower and ('network' in job_lower or 'login' in job_lower or 'image' in job_lower or 'runtime' in job_lower):
                # DOCKER_*_ERROR_JOB -> Docker/Container
                return 'Docker/Container'
            elif 'permission' in job_lower and 'error' in job_lower:
                # PERMISSION_ERROR_JOB -> Jenkins Workspace (ÖNEMLİ: Compilation'dan önce!)
                return 'Jenkins Workspace'
            elif 'workspace' in job_lower and 'lock' in job_lower:
                # WORKSPACE_LOCK_ERROR_JOB -> Jenkins Workspace (ÖNEMLİ: Compilation'dan önce!)
                return 'Jenkins Workspace'
            elif 'build' in job_lower and 'script' in job_lower and 'error' in job_lower:
                # BUILD_SCRIPT_ERROR_JOB -> Shell/Build Execution (ÖNEMLİ: Compilation'dan önce!)
                return 'Shell/Build Execution', f"Job adından ('{job_name}') kategori belirlendi: Build script error pattern'i tespit edildi."
            elif 'pipeline' in job_lower and 'script' in job_lower and 'error' in job_lower:
                # PIPELINE_SCRIPT_ERROR_JOB -> Shell/Build Execution (ÖNEMLİ: Compilation'dan önce!)
                return 'Shell/Build Execution', f"Job adından ('{job_name}') kategori belirlendi: Pipeline script error pattern'i tespit edildi."
            elif 'distributed' in job_lower and 'build' in job_lower:
                # DISTRIBUTED_BUILD_ERROR_JOB -> Jenkins Workspace (ÖNEMLİ: Compilation'dan önce!)
                return 'Jenkins Workspace'
            elif 'resource' in job_lower and 'limit' in job_lower:
                # RESOURCE_LIMIT_ERROR_JOB -> Memory/OOM
                return 'Memory/OOM'
            elif 'compilation' in job_lower and 'error' in job_lower:
                # COMPILATION_ERROR_JOB -> Compilation
                return 'Compilation'
            elif 'syntax' in job_lower and 'error' in job_lower and 'dockerfile' not in job_lower:
                # SYNTAX_ERROR_JOB -> Compilation (Dockerfile değilse)
                return 'Compilation'
            elif 'scm' in job_lower and 'error' in job_lower:
                # SCM_ERROR_JOB -> Git/SCM
                return 'Git/SCM'
            elif 'archiving' in job_lower and 'error' in job_lower:
                # ARCHIVING_ERROR_JOB -> Build Finished Failure
                return 'Build Finished Failure'
        
        # EN ÖNCE: BUILD SUCCESS kontrolü - Eğer BUILD SUCCESS varsa ve gerçek hata yoksa direkt Other/Mixed
        if ('build successful' in log_lower or 'build success' in log_lower or 'finished: success' in log_lower):
            if 'build failure' not in log_lower and 'build failed' not in log_lower and 'finished: failure' not in log_lower:
                # BUILD SUCCESS varsa, timeout parametrelerini say (# timeout=10 veya timeout=10 gibi)
                timeout_param_count = len(re.findall(r'#\s*timeout\s*[=:]|timeout\s*[=:]\s*\d+', log_lower))
                # Eğer BUILD SUCCESS varsa ve sadece timeout parametreleri varsa (veya gerçek hata yoksa) Other/Mixed
                # BUILD SUCCESS loglarında genelde timeout parametreleri olur ama gerçek hata olmaz
                if features['total_error_patterns'] == 0:
                    return 'Other/Mixed', "BUILD SUCCESS tespit edildi ve hiç gerçek hata bulunamadı. Kategori: Other/Mixed."
                # Eğer toplam hata sayısı timeout parametrelerinden fazla değilse (sadece parametreler var)
                if features['total_error_patterns'] <= timeout_param_count:
                    return 'Other/Mixed', f"BUILD SUCCESS tespit edildi. Sadece timeout parametreleri bulundu ({timeout_param_count} adet), gerçek hata yok. Kategori: Other/Mixed."
                # Eğer timeout hataları 0 ise ve BUILD SUCCESS varsa direkt Other/Mixed
                if features['timeout_errors'] == 0 and features['total_error_patterns'] <= 3:
                    return 'Other/Mixed', f"BUILD SUCCESS tespit edildi. Az sayıda hata var ({features['total_error_patterns']} adet) ve timeout hatası yok. Kategori: Other/Mixed."
                # BUILD SUCCESS varsa ama az sayıda gerçek hata varsa yine de Other/Mixed
                if features['total_error_patterns'] <= 5 and features['timeout_errors'] <= 2:
                    return 'Other/Mixed', f"BUILD SUCCESS tespit edildi. Az sayıda hata var ({features['total_error_patterns']} adet). Kategori: Other/Mixed."
        
        # Önce feature-based kontrol - Eğer çok güçlü bir feature varsa ML'i override et
        # Bu kritik hatalar için ML model'i override et
        
        # Timeout vs Test Failures: Timeout sayısı test failures'dan fazlaysa Timeout öncelikli
        if features['timeout_errors'] > features['test_failures_count'] and features['timeout_errors'] >= 5:
            return 'Timeout', f"Timeout hatası öncelikli: {features['timeout_errors']} adet timeout hatası, {features['test_failures_count']} adet test failure. Timeout kategorisi seçildi."
        
        # Güçlü indicator'lar - Dataset sırasına göre (en çok görünen önce)
        # ÖNEMLİ: Öncelik sırası çok kritik! SSL, File Not Found, Library Dependency Jenkins Workspace'den ÖNCE!
        strong_indicators = {
            'Kubernetes': features['kubernetes'] >= 1,  # Kubernetes hatası varsa öncelikli
            'Docker/Container': features['docker_container'] >= 1,  # Docker hatası varsa öncelikli (Compilation'dan önce!)
            'Shell/Build Execution': features['shell_build_execution'] >= 1,  # Shell/Build Execution hatası varsa (Compilation'dan önce!)
            'SSL/Certificate': features['ssl_certificate'] >= 1,  # SSL/Certificate hatası varsa öncelikli (Jenkins Workspace'den ÖNCE!)
            'File Not Found': features['file_not_found'] >= 1,  # File Not Found hatası varsa öncelikli (Jenkins Workspace'den ÖNCE!)
            'Library Dependency': features['library_dependency'] >= 1,  # Library Dependency hatası varsa öncelikli (Jenkins Workspace'den ÖNCE!)
            'Test Failures': (features['test_failures_count'] >= 1 and ('assertion' in log_lower or 'coverage' in log_lower)) or (features['test_failures_count'] >= 1 and ('test failure' in log_lower or 'test_failure_job' in log_lower)) or (features['test_failures_count'] >= 3 and features['test_failures_count'] > features['timeout_errors']),  # Assertion, coverage error'ları öncelikli
            'Git/SCM': features['git_errors'] >= 1,  # Git hatası varsa öncelikli
            'Compilation': features['compilation_errors'] >= 1 and features['docker_container'] == 0 and features['shell_build_execution'] == 0 and features['jenkins_workspace'] == 0,  # Compilation hatası varsa ama Docker/Shell/Workspace yoksa
            'Network': features['network_errors'] >= 1,  # Network hatası varsa öncelikli (authentication, authorization, connection refused, proxy, dns, rate limit)
            'Jenkins Workspace': features['jenkins_workspace'] >= 1 and 'assertion' not in log_lower and features['network_errors'] == 0 and features['compilation_errors'] == 0 and features['ssl_certificate'] == 0 and features['file_not_found'] == 0 and features['library_dependency'] == 0,  # Jenkins Workspace (SSL/File/Library yoksa!)
            'Test Framework (Grinder)': features['test_framework_grinder'] >= 1,  # En büyük kategori, herhangi bir match yeterli
            'Timeout': features['timeout_errors'] >= 5 and features['timeout_errors'] > features['test_failures_count'],
            'Memory/OOM': features['memory_errors'] >= 1,  # Memory hatası varsa
            'Disk Space': features['disk_space'] >= 1,  # Disk space hatası varsa
            'Gradle Build': features['gradle_build'] >= 1,  # Gradle hatası varsa
        }
        
        # Güçlü indicator varsa direkt döndür
        for category, condition in strong_indicators.items():
            if condition:
                feature_name = category.lower().replace('/', '_').replace(' ', '_')
                feature_count = features.get(feature_name, 0)
                return category, f"Güçlü indicator tespit edildi: '{category}' kategorisi için {feature_count} adet pattern match bulundu. Bu kategori öncelikli olarak seçildi."
        
        # AI/ML Model ile tahmin
        ml_category = None
        if self.category_model and self.tfidf_vectorizer:
            try:
                # TF-IDF vektörü
                X_tfidf = self.tfidf_vectorizer.transform([cleaned_log])
                
                # BERT embedding (eğer kullanılıyorsa)
                if self.use_bert and self.bert_model:
                    try:
                        X_bert = self.bert_model.encode([cleaned_log], show_progress_bar=False, convert_to_numpy=True)
                        X_bert_sparse = csr_matrix(X_bert)
                        X = hstack([X_tfidf, X_bert_sparse])
                    except:
                        # BERT embedding başarısız olursa sadece TF-IDF kullan
                        X = X_tfidf
                else:
                    X = X_tfidf
                
                # XGBoost için LabelEncoder decode gerekli
                if self.le_category is not None:
                    # XGBoost: encoded prediction yap, sonra decode et
                    encoded_pred = self.category_model.predict(X)[0]
                    ml_category = self.le_category.inverse_transform([encoded_pred])[0]
                else:
                    # RandomForest: direkt string classes
                    ml_category = self.category_model.predict(X)[0]
            except Exception as e:
                pass
        
        # Feature-based fallback (öncelik sırasına göre)
        # ÖNEMLİ: Dataset'teki kategori dağılımına göre öncelik (en çok görünen önce)
        # Dataset: Test Framework (Grinder): 22.14%, Timeout: 14.57%, Library Dependency: 11.86%, etc.
        
        # 0. Kubernetes - ÖNEMLİ: kubectl hataları öncelikli (build_tool_errors'dan önce)
        if features['kubernetes'] > 0:
            return 'Kubernetes', f"Kubernetes hatası tespit edildi: {features['kubernetes']} adet pattern match bulundu (kubectl komutları, pod/deployment hataları, kubeconfig sorunları)."
        # 1. Docker/Container - ÖNEMLİ: Docker network, login, image pull, runtime, Dockerfile syntax öncelikli (Compilation'dan ÖNCE!)
        elif features['docker_container'] > 0:
            return 'Docker/Container', f"Docker/Container hatası tespit edildi: {features['docker_container']} adet pattern match bulundu (Docker network, login, image pull, runtime, Dockerfile syntax hataları)."
        # 2. Shell/Build Execution - ÖNEMLİ: Pipeline script, build script öncelikli (Compilation'dan ÖNCE!)
        elif features['shell_build_execution'] > 0:
            return 'Shell/Build Execution', f"Shell/Build Execution hatası tespit edildi: {features['shell_build_execution']} adet pattern match bulundu (build script, pipeline script, shell command hataları)."
        # 3. SSL/Certificate - ÖNEMLİ: Security hataları öncelikli (Jenkins Workspace'den önce!)
        elif features['ssl_certificate'] > 0:
            return 'SSL/Certificate', f"SSL/Certificate hatası tespit edildi: {features['ssl_certificate']} adet pattern match bulundu (SSL handshake, certificate validation, security hataları)."
        # 4. File Not Found - ÖNEMLİ: Path, file system hataları öncelikli (Jenkins Workspace'den önce!)
        elif features['file_not_found'] > 0:
            return 'File Not Found', f"File Not Found hatası tespit edildi: {features['file_not_found']} adet pattern match bulundu (dosya bulunamadı, path hataları, file system sorunları)."
        # 5. Library Dependency - ÖNEMLİ: Artifact/transfer pattern'leri öncelikli (Jenkins Workspace'den önce!)
        elif features['library_dependency'] > 0:
            return 'Library Dependency', f"Library Dependency hatası tespit edildi: {features['library_dependency']} adet pattern match bulundu (artifact transfer, dependency resolution, npm/package manager hataları)."
        # 6. Jenkins Workspace - ÖNEMLİ: Permission, workspace lock öncelikli (Compilation'dan ÖNCE ama SSL/File/Library'den SONRA!)
        elif features['jenkins_workspace'] > 0 and 'assertion' not in log_lower and features['compilation_errors'] == 0 and features['ssl_certificate'] == 0 and features['file_not_found'] == 0 and features['library_dependency'] == 0:
            return 'Jenkins Workspace', f"Jenkins Workspace hatası tespit edildi: {features['jenkins_workspace']} adet pattern match bulundu (permission denied, workspace lock, agent hataları)."
        # 7. Test Failures - ÖNEMLİ: Assertion, coverage error'ları öncelikli (Network'ten önce)
        elif features['test_failures_count'] > 0 or ('tests run:' in log_lower and re.search(r'failures?:\s*[1-9]\d*', log_lower)) or ('assertion' in log_lower and ('failed' in log_lower or 'error' in log_lower)) or ('coverage' in log_lower and ('error' in log_lower or 'failed' in log_lower)) or ('test failure' in log_lower or 'test_failure_job' in log_lower):
            return 'Test Failures', f"Test Failures tespit edildi: {features['test_failures_count']} adet test failure bulundu (assertion errors, coverage errors, test execution failures)."
        # 8. Git/SCM - ÖNEMLİ: SCM error'ları öncelikli (Network'ten önce)
        elif features['git_errors'] > 0:
            return 'Git/SCM', f"Git/SCM hatası tespit edildi: {features['git_errors']} adet pattern match bulundu (repository erişim, branch/commit sorunları, SCM hataları)."
        # 9. Network - ÖNEMLİ: Authentication, Authorization, Connection Refused, Proxy, DNS, Rate Limit
        elif features['network_errors'] > 0:
            return 'Network', f"Network hatası tespit edildi: {features['network_errors']} adet pattern match bulundu (connection refused, authentication/authorization, proxy, DNS, rate limit hataları)."
        # 10. Compilation - ÖNEMLİ: Syntax, compilation hataları öncelikli (Docker/Shell/Workspace yoksa)
        elif features['compilation_errors'] > 0 and features['docker_container'] == 0 and features['shell_build_execution'] == 0 and features['jenkins_workspace'] == 0:
            return 'Compilation', f"Compilation hatası tespit edildi: {features['compilation_errors']} adet pattern match bulundu (syntax errors, compilation failures, symbol resolution hataları)."
        # 11. Test Framework (Grinder) - EN BÜYÜK KATEGORİ (22.14%) - ÖNCELİKLİ!
        elif features['test_framework_grinder'] > 0:
            return 'Test Framework (Grinder)', f"Test Framework (Grinder) tespit edildi: {features['test_framework_grinder']} adet pattern match bulundu (Grinder test framework, performance test hataları)."
        # 12. Timeout - İkinci en büyük (14.57%)
        elif features['timeout_errors'] > features['test_failures_count'] and features['timeout_errors'] > 2:
            return 'Timeout', f"Timeout hatası tespit edildi: {features['timeout_errors']} adet pattern match bulundu (build/test timeout, execution timeout hataları)."
        # 13. Jenkins Workspace - Dördüncü en büyük (9.17%) - Network, SSL, File Not Found, Library Dependency yoksa
        elif features['jenkins_workspace'] > 0 and 'assertion' not in log_lower and features['network_errors'] == 0 and features['ssl_certificate'] == 0 and features['file_not_found'] == 0 and features['library_dependency'] == 0:
            return 'Jenkins Workspace', f"Jenkins Workspace hatası tespit edildi: {features['jenkins_workspace']} adet pattern match bulundu (workspace access, permission, agent hataları)."
        # 12. Shell/Build Execution - Sekizinci en büyük (4.20%) - Pipeline script, build script
        elif features['shell_build_execution'] > 0:
            return 'Shell/Build Execution', f"Shell/Build Execution hatası tespit edildi: {features['shell_build_execution']} adet pattern match bulundu (build script, pipeline script, shell command hataları)."
        # 13. Build Finished Failure - Yedinci en büyük (4.55%) - Sadece gerçek build tool hataları
        elif features['build_tool_errors'] > 0 and features['kubernetes'] == 0 and features['network_errors'] == 0 and features['ssl_certificate'] == 0 and features['file_not_found'] == 0 and features['compilation_errors'] == 0:
            return 'Build Finished Failure', f"Build Finished Failure tespit edildi: {features['build_tool_errors']} adet pattern match bulundu (build tool, archiving, Maven/Gradle generic hataları)."
        # 14. Disk Space - Dokuzuncu en büyük (3.00%)
        elif features['disk_space'] > 0:
            return 'Disk Space', f"Disk Space hatası tespit edildi: {features['disk_space']} adet pattern match bulundu (disk full, quota exceeded, insufficient disk space)."
        # 15. Gradle Build - Onuncu en büyük (2.98%)
        elif features['gradle_build'] > 0:
            return 'Gradle Build', f"Gradle Build hatası tespit edildi: {features['gradle_build']} adet pattern match bulundu (Gradle build, wrapper, daemon hataları)."
        # 16. Memory/OOM - Çok kritik ama nadir (0.08%)
        elif features['memory_errors'] > 0:
            return 'Memory/OOM', f"Memory/OOM hatası tespit edildi: {features['memory_errors']} adet pattern match bulundu (OutOfMemoryError, heap space, GC overhead)."
        # 17. Timeout (genel fallback)
        elif features['timeout_errors'] > 2:
            return 'Timeout', f"Timeout hatası tespit edildi: {features['timeout_errors']} adet pattern match bulundu (timeout hataları)."
        # 19. Kafka (0.09%)
        elif features['kafka'] > 0:
            return 'Kafka', f"Kafka hatası tespit edildi: {features['kafka']} adet pattern match bulundu (Kafka broker, topic, consumer group hataları)."
        # 20. Kubernetes (fallback - yukarıda kontrol edildi ama tekrar kontrol)
        elif features['kubernetes'] > 0:
            return 'Kubernetes', f"Kubernetes hatası tespit edildi: {features['kubernetes']} adet pattern match bulundu (kubectl, pod/deployment, kubeconfig hataları)."
        # 21. ML model tahmini (son çare)
        elif ml_category:
            return ml_category, f"ML model tahmini: '{ml_category}' kategorisi ML model tarafından önerildi (TF-IDF + BERT embeddings kullanılarak)."
        else:
            return 'Other/Mixed', "Kategori belirlenemedi: Hiçbir spesifik pattern veya ML tahmini bulunamadı. 'Other/Mixed' kategorisi seçildi."
    
    def _generate_recommendations(self, status: str, category: str, features: Dict, exceptions: List[Dict]) -> List[str]:
        """Çözüm önerileri üret - AI destekli ve kapsamlı"""
        recommendations = []
        
        # Kategori bazlı öneriler (en öncelikli)
        category_recs = {
            'Test Framework (Grinder)': "Grinder test script'lerini kontrol edin. Agent bağlantılarını ve test yapılandırmasını doğrulayın.",
            'Library Dependency': "pom.xml/build.gradle dosyalarındaki bağımlılıkları kontrol edin. Maven repository erişimini test edin.",
            'Jenkins Workspace': "Workspace dizin izinlerini kontrol edin. Disk alanını temizleyin ve 'Clean before checkout' seçeneğini kullanın.",
            'Docker/Container': "Docker daemon'un çalıştığını kontrol edin. Container image'ının mevcut olduğunu doğrulayın.",
            'Shell/Build Execution': "Shell script'lerinin syntax'ını kontrol edin. Komutların PATH'de olduğunu ve execute permission'ı olduğunu doğrulayın.",
            'Disk Space': "Disk kullanımını kontrol edin (df -h). Gereksiz dosyaları ve log'ları temizleyin. Artifact retention policy ayarlayın.",
            'Gradle Build': "build.gradle dosyasını syntax kontrolünden geçirin. Gradle wrapper versiyonunu güncelleyin.",
            'SSL/Certificate': "Sertifikanın geçerli olduğunu kontrol edin. Self-signed cert ise truststore'a ekleyin.",
            'File Not Found': "Dosya yollarını kontrol edin. Relative path yerine absolute path kullanmayı düşünün.",
            'Kafka': "Kafka broker bağlantısını test edin. Topic'lerin mevcut olduğunu ve consumer group ayarlarını kontrol edin.",
            'Kubernetes': "kubectl cluster bağlantısını test edin. kubeconfig dosyasını ve resource quota'larını kontrol edin."
        }
        
        if category in category_recs:
            recommendations.append(category_recs[category])
        
        # Status bazlı öneriler
        if status == 'FAILURE':
            if features['compilation_errors'] > 0:
                recommendations.append("🔴 Derleme hatalarını düzeltin: Kod sözdizimi, import'lar ve bağımlılıkları kontrol edin.")
            if features['git_errors'] > 0:
                recommendations.append("🔴 Git erişim sorunlarını çözün: Credentials ve repository URL'sini doğrulayın.")
            if features['build_tool_errors'] > 0 or features['gradle_build'] > 0:
                recommendations.append("🔴 Build tool yapılandırmasını kontrol edin: pom.xml/build.gradle dosyalarını gözden geçirin.")
            if features['docker_container'] > 0:
                recommendations.append("🔴 Docker container sorunlarını çözün: Docker daemon ve image durumunu kontrol edin.")
        
        elif status == 'UNSTABLE':
            if features['test_failures_count'] > 0:
                recommendations.append(f"🟡 {features['test_failures_count']} test hatası var. Test kodlarını, verilerini ve ortamını kontrol edin.")
            if features['test_framework_grinder'] > 0:
                recommendations.append("🟡 Grinder test framework sorunlarını kontrol edin. Test script'lerini ve agent durumunu gözden geçirin.")
        
        elif status == 'ABORTED':
            if features['timeout_errors'] > 0:
                recommendations.append("⚠️ Zaman aşımı: Build süresini artırın veya işlemi optimize edin.")
            if features['disk_space'] > 0:
                recommendations.append("⚠️ Disk alanı hatası: Disk kullanımını temizleyin.")
            recommendations.append("⚠️ Build kesintiye uğramış. Yeniden çalıştırmayı deneyin.")
        
        # Feature bazlı öncelikli öneriler
        if features['memory_errors'] > 0:
            recommendations.append("💾 Bellek hatası: JVM heap boyutunu artırın (-Xmx4096m). Memory leak kaynaklarını bulun.")
        
        if features['network_errors'] > 0:
            recommendations.append("🌐 Ağ sorunu: Proxy ayarlarını kontrol edin (-Dhttp.proxyHost). Bağlantıyı test edin.")
        
        if features['library_dependency'] > 0:
            recommendations.append("📚 Bağımlılık sorunu: Maven/Gradle dependency'lerini kontrol edin. Repository erişimini test edin.")
        
        if features['jenkins_workspace'] > 0:
            recommendations.append("📁 Workspace sorunu: Jenkins workspace izinlerini ve disk alanını kontrol edin.")
        
        if features['ssl_certificate'] > 0:
            recommendations.append("🔒 SSL/Sertifika sorunu: Sertifika geçerliliğini kontrol edin. Truststore'a ekleyin.")
        
        # Exception-based öneriler
        for exc in exceptions[:3]:
            exc_type = exc.get('type', '')
            exc_name = exc.get('name', '')
            
            if exc_type == 'Memory/OOM':
                recommendations.append(f"💾 {exc_name}: JVM bellek ayarlarını artırın ve memory leak analizi yapın.")
            elif exc_type == 'Timeout':
                recommendations.append(f"⏱️ {exc_name}: Timeout değerlerini artırın veya retry mekanizması ekleyin.")
            elif exc_type == 'Network':
                recommendations.append(f"🌐 {exc_name}: Ağ bağlantısını ve proxy ayarlarını kontrol edin.")
            elif exc_type == 'Docker/Container':
                recommendations.append(f"🐳 {exc_name}: Docker daemon ve container durumunu kontrol edin.")
            elif exc_type == 'Library Dependency':
                recommendations.append(f"📚 {exc_name}: Bağımlılık versiyonlarını ve repository erişimini kontrol edin.")
        
        # Genel öneri
        if not recommendations:
            recommendations.append("📋 Log dosyasını detaylı inceleyin. Hata mesajlarını ve stack trace'leri analiz edin.")
        
        # En önemli 7 öneriyi döndür
        return recommendations[:7]
    
    def analyze_log(self, log_text: str, job_name: str = None) -> Dict:
        """Ana analiz fonksiyonu"""
        if not log_text or len(log_text.strip()) == 0:
            return {
                'status': 'UNKNOWN',
                'confidence': 0.0,
                'errors': [],
                'recommendations': ['Log içeriği bulunamadı.']
            }
        
        # Özellik çıkarımı (detaylı bilgilerle)
        features, feature_details = self._extract_features(log_text, return_details=True)
        exceptions = self._extract_exceptions(log_text)
        
        # Tahminler
        status, confidence = self._predict_status(log_text)
        category, category_reason = self._predict_category(log_text, job_name=job_name)
        
        # Hata listesi oluştur
        errors = []
        
        # Exception hataları
        for exc in exceptions:
            errors.append({
                'type': f"Exception: {exc['name']}",
                'severity': 'Yüksek' if exc['count'] > 5 else 'Orta',
                'count': exc['count'],
                'category': exc['type'],
                'message': f"{exc['name']} exception'ı {exc['count']} kez görüldü",
                'explanation': self._get_exception_explanation(exc['name'], exc['type'])
            })
        
        # Feature-based hatalar - Tüm 19 kategori
        error_type_map = {
            'compilation_errors': ('Derleme Hatası', 'Compilation'),
            'git_errors': ('Git/SCM Hatası', 'Git/SCM'),
            'network_errors': ('Ağ Hatası', 'Network'),
            'memory_errors': ('Bellek Hatası', 'Memory/OOM'),
            'timeout_errors': ('Zaman Aşımı', 'Timeout'),
            'build_tool_errors': ('Build Tool Hatası', 'Build Finished Failure'),
            'test_failures_count': ('Test Hatası', 'Test Failures'),
            'test_framework_grinder': ('Test Framework (Grinder)', 'Test Framework (Grinder)'),
            'library_dependency': ('Kütüphane Bağımlılık Hatası', 'Library Dependency'),
            'jenkins_workspace': ('Jenkins Workspace Hatası', 'Jenkins Workspace'),
            'docker_container': ('Docker/Container Hatası', 'Docker/Container'),
            'shell_build_execution': ('Shell/Build Execution Hatası', 'Shell/Build Execution'),
            'disk_space': ('Disk Alanı Hatası', 'Disk Space'),
            'gradle_build': ('Gradle Build Hatası', 'Gradle Build'),
            'ssl_certificate': ('SSL/Sertifika Hatası', 'SSL/Certificate'),
            'file_not_found': ('Dosya Bulunamadı', 'File Not Found'),
            'kafka': ('Kafka Hatası', 'Kafka'),
            'kubernetes': ('Kubernetes Hatası', 'Kubernetes')
        }
        
        for feature_key, (error_name, error_cat) in error_type_map.items():
            count = features.get(feature_key, 0)
            if count > 0:
                # Detaylı bilgileri ekle
                details = feature_details.get(feature_key, [])
                matched_lines = sorted(set([d['line'] for d in details]))[:10]  # İlk 10 satır
                matched_patterns = list(set([d['pattern'] for d in details]))[:5]  # İlk 5 pattern
                matched_examples = [d['match'] for d in details[:3]]  # İlk 3 örnek match
                
                error_entry = {
                    'type': error_name,
                    'severity': 'Yüksek' if count > 10 else 'Orta' if count > 3 else 'Düşük',
                    'count': count,
                    'category': error_cat,
                    'message': f"{error_name}: {count} adet tespit edildi",
                    'explanation': self._get_error_explanation(feature_key, count),
                    'matched_lines': matched_lines,
                    'matched_patterns': matched_patterns,
                    'matched_examples': matched_examples,
                    'detailed_reason': f"**{count} adet** {error_name.lower()} tespit edildi. **Satırlar:** {', '.join(map(str, matched_lines)) if matched_lines else 'N/A'}. **Pattern'ler:** {', '.join([p[:50] + '...' if len(p) > 50 else p for p in matched_patterns]) if matched_patterns else 'N/A'}. **Örnekler:** {', '.join(matched_examples) if matched_examples else 'N/A'}."
                }
                errors.append(error_entry)
        
        # Öneriler
        recommendations = self._generate_recommendations(status, category, features, exceptions)
        
        # Snippet (ilk 2000 karakter)
        snippet = log_text[:2000] if len(log_text) > 2000 else log_text
        
        # Top exception
        top_exception = exceptions[0]['name'] if exceptions else 'Yok'
        
        # BUILD SUCCESS durumunda hata sayısını düzelt - ÇOK ÖNEMLİ
        log_lower = log_text.lower()
        if status == 'SUCCESS' and ('build success' in log_lower or 'build successful' in log_lower or 'finished: success' in log_lower):
            # BUILD SUCCESS varsa, timeout parametrelerini say (# timeout=10 veya timeout=10 gibi)
            timeout_param_count = len(re.findall(r'#\s*timeout\s*[=:]|timeout\s*[=:]\s*\d+', log_lower))
            
            # BUILD SUCCESS durumunda, eğer sadece timeout parametreleri varsa veya gerçek hata yoksa
            # tüm hataları temizle ve kategoriyi Other/Mixed yap
            if features['total_error_patterns'] == 0:
                # Hiç gerçek hata yok, her şeyi temizle
                features['timeout_errors'] = 0
                features['total_error_patterns'] = 0
                errors = []
                category = 'Other/Mixed'
            elif timeout_param_count > 0:
                # Timeout parametreleri var, kontrol et
                if features['total_error_patterns'] <= timeout_param_count * 3:
                    # Sadece parametreler var, gerçek hata yok veya çok az
                    features['timeout_errors'] = 0
                    features['total_error_patterns'] = 0
                    errors = []
                    category = 'Other/Mixed'
                elif features['timeout_errors'] > 0 and features['total_error_patterns'] <= timeout_param_count:
                    # Timeout hataları varsa ama sadece parametrelerden kaynaklanıyorsa
                    features['timeout_errors'] = 0
                    # Timeout hatalarını errors listesinden çıkar
                    errors = [e for e in errors if e['category'] != 'Timeout']
                    # Total error patterns'i yeniden hesapla (timeout hariç)
                    features['total_error_patterns'] = (
                        features['compilation_errors'] +
                        features['git_errors'] +
                        features['network_errors'] +
                        features['memory_errors'] +
                        features['build_tool_errors'] +
                        features['gradle_build'] +
                        features['test_failures_count'] +
                        features['test_framework_grinder'] +
                        features['library_dependency'] +
                        features['jenkins_workspace'] +
                        features['docker_container'] +
                        features['shell_build_execution'] +
                        features['disk_space'] +
                        features['ssl_certificate'] +
                        features['file_not_found'] +
                        features['kafka'] +
                        features['kubernetes']
                    )
                    if features['total_error_patterns'] == 0:
                        category = 'Other/Mixed'
            # Eğer toplam hata sayısı çok azsa ve BUILD SUCCESS varsa, yine de temizle
            if features['total_error_patterns'] <= 3 and features['timeout_errors'] == 0:
                errors = [e for e in errors if e['category'] != 'Timeout']
                if len(errors) == 0:
                    category = 'Other/Mixed'
        
        # Error types summary
        error_types = {}
        for err in errors:
            err_type = err['category']
            error_types[err_type] = error_types.get(err_type, 0) + err['count']
        
        # BUILD SUCCESS ve hata yoksa kategoriyi düzelt
        if status == 'SUCCESS' and len(errors) == 0:
            category = 'Other/Mixed'
        
        return {
            'status': status,
            'confidence': confidence,
            'category': category,
            'category_reason': category_reason,  # Kategori seçiminin nedeni
            'top_exception': top_exception,
            'total_errors': max(0, features['total_error_patterns'] + len(errors)),  # Exception'ları da dahil et
            'error_type_count': len(set(err['category'] for err in errors)),
            'errors': errors[:10],  # En fazla 10 hata
            'error_types': error_types,
            'recommendations': recommendations,
            'error_snippet': snippet,
            'features': features
        }
    
    def _get_exception_explanation(self, exc_name: str, exc_type: str) -> str:
        """Exception açıklaması - Detaylı ve kapsamlı"""
        explanations = {
            'Memory/OOM': f'{exc_name} exception\'ı **bellek yetersizliği** göstermektedir. **Sebep:** JVM heap boyutu yetersiz, memory leak veya çok büyük veri işleniyor. **Çözüm:** -Xmx ve -Xms parametrelerini artırın (örn: -Xmx4096m -Xms2048m), memory profiler ile leak kaynaklarını bulun, kod optimizasyonu yapın.',
            
            'Timeout': f'{exc_name} exception\'ı **zaman aşımı** göstermektedir. **Sebep:** İşlem çok uzun sürüyor, network timeout değerleri düşük veya sunucu yanıt vermiyor. **Çözüm:** Timeout değerlerini artırın (Maven: -Dmaven.wagon.http.readTimeout=600000), işlemi optimize edin, retry mekanizması ekleyin.',
            
            'Network': f'{exc_name} exception\'ı **ağ bağlantı sorunu** göstermektedir. **Sebep:** Sunucuya erişilemiyor, proxy ayarları yanlış, DNS çözümlemesi başarısız veya firewall engellemesi. **Çözüm:** Ağ bağlantısını test edin, proxy ayarlarını kontrol edin (-Dhttp.proxyHost), DNS sunucularını doğrulayın.',
            
            'Git/SCM': f'{exc_name} exception\'ı **Git/SCM işlem hatası** göstermektedir. **Sebep:** Repository erişim izinleri yok, ağ bağlantı sorunu, branch/commit bulunamadı veya kimlik doğrulama hatası. **Çözüm:** Git credentials\'ları kontrol edin, repository URL\'sini doğrulayın, branch adını kontrol edin.',
            
            'Compilation': f'{exc_name} exception\'ı **derleme hatası** göstermektedir. **Sebep:** Kod sözdizimi hatası, eksik bağımlılık, sürüm uyumsuzluğu veya classpath problemi. **Çözüm:** Kod sözdizimini kontrol edin, pom.xml/build.gradle\'daki bağımlılıkları gözden geçirin, clean ve rebuild yapın.',
            
            'Test Failures': f'{exc_name} exception\'ı **test hatası** göstermektedir. **Sebep:** Test kodunda mantık hatası, test verileri yanlış, test ortamı eksik veya flaky test. **Çözüm:** Test kodlarını inceleyin, test verilerini kontrol edin, test ortamını doğrulayın.',
            
            'Runtime': f'{exc_name} exception\'ı **çalışma zamanı hatası** göstermektedir. **Sebep:** Null pointer, array index out of bounds, illegal argument veya logic hatası. **Çözüm:** Stack trace\'i inceleyin, null check\'ler ekleyin, array boundary kontrolü yapın.',
            
            'Docker/Container': f'{exc_name} exception\'ı **Docker/Container hatası** göstermektedir. **Sebep:** Docker daemon çalışmıyor, container image bulunamadı, port çakışması veya container kaynak limiti. **Çözüm:** Docker daemon durumunu kontrol edin, image\'ın mevcut olduğunu doğrulayın, port çakışmalarını çözün.',
            
            'File Not Found': f'{exc_name} exception\'ı **dosya bulunamadı hatası** göstermektedir. **Sebep:** Dosya yolu yanlış, dosya silinmiş veya file permission hatası. **Çözüm:** Dosya yolunu kontrol edin, dosyanın varlığını doğrulayın, permission\'ları kontrol edin.',
            
            'SSL/Certificate': f'{exc_name} exception\'ı **SSL/Sertifika hatası** göstermektedir. **Sebep:** Geçersiz/süresi dolmuş sertifika, self-signed certificate veya sertifika zinciri eksik. **Çözüm:** Sertifika geçerliliğini kontrol edin, truststore\'a ekleyin, CA certificate\'leri güncelleyin.',
            
            'Kafka': f'{exc_name} exception\'ı **Kafka hatası** göstermektedir. **Sebep:** Broker\'a bağlanılamıyor, topic yok veya consumer group problemi. **Çözüm:** Kafka broker durumunu kontrol edin, topic\'in mevcut olduğunu doğrulayın, consumer group ayarlarını gözden geçirin.',
            
            'Kubernetes': f'{exc_name} exception\'ı **Kubernetes hatası** göstermektedir. **Sebep:** Cluster\'a erişilemiyor, kubectl yapılandırması hatalı veya resource quota aşıldı. **Çözüm:** kubectl bağlantısını test edin, kubeconfig\'i kontrol edin, resource quota\'larını gözden geçirin.',
            
            'Library Dependency': f'{exc_name} exception\'ı **kütüphane bağımlılık hatası** göstermektedir. **Sebep:** Gerekli jar dosyası eksik, repository\'den indirilemiyor veya versiyon çakışması. **Çözüm:** Dependency\'leri kontrol edin, Maven Central erişimini test edin, versiyonları güncelleyin.',
            
            'Jenkins Workspace': f'{exc_name} exception\'ı **Jenkins workspace hatası** göstermektedir. **Sebep:** Workspace erişim izni yok, disk dolu veya workspace locked. **Çözüm:** File permission\'ları kontrol edin, disk alanını temizleyin, workspace\'i unlock edin.',
            
            'Gradle Build': f'{exc_name} exception\'ı **Gradle build hatası** göstermektedir. **Sebep:** build.gradle sözdizimi hatası, wrapper versiyonu uyumsuz veya plugin hatası. **Çözüm:** build.gradle dosyasını kontrol edin, Gradle wrapper versiyonunu güncelleyin.',
            
            'Disk Space': f'{exc_name} exception\'ı **disk alanı hatası** göstermektedir. **Sebep:** Disk dolu, quota limit aşıldı veya temp dosyalar temizlenmemiş. **Çözüm:** Disk kullanımını kontrol edin, gereksiz dosyaları temizleyin, log rotation yapılandırın.'
        }
        return explanations.get(exc_type, f'{exc_name} exception\'ı tespit edildi. **Detaylı analiz:** Stack trace\'i inceleyin, exception mesajını analiz edin ve ilgili dokümantasyonu kontrol edin.')
    
    def _get_error_explanation(self, error_type: str, count: int) -> str:
        """Hata açıklaması - Detaylı root cause açıklamaları"""
        explanations = {
            'compilation_errors': f'{count} derleme hatası tespit edildi. **Sebep:** Kod sözdizimi hataları, eksik import/package tanımları, sürüm uyumsuzlukları veya eksik bağımlılıklar olabilir. **Çözüm:** Kod sözdizimini kontrol edin, pom.xml/build.gradle dosyalarındaki bağımlılıkları gözden geçirin, IDE\'deki hata mesajlarını inceleyin.',
            
            'git_errors': f'{count} Git/SCM hatası var. **Sebep:** Repository erişim izinleri, ağ bağlantı sorunları, branch/commit referansı bulunamaması veya kimlik doğrulama hatası olabilir. **Çözüm:** Git credentials\'ları kontrol edin, repository URL\'sini doğrulayın, ağ bağlantısını test edin, branch adının doğru olduğundan emin olun.',
            
            'network_errors': f'{count} ağ hatası tespit edildi. **Sebep:** Sunucuya bağlantı kurulamıyor, proxy ayarları yanlış, DNS çözümlemesi başarısız veya güvenlik duvarı engellemesi olabilir. **Çözüm:** Ağ bağlantısını test edin, proxy ayarlarını kontrol edin (JAVA_OPTS ile -Dhttp.proxyHost), DNS sunucularını doğrulayın, firewall kurallarını gözden geçirin.',
            
            'memory_errors': f'{count} bellek hatası var. **Sebep:** JVM heap boyutu yetersiz, memory leak, büyük veri setleri işlenirken bellek taşması veya GC overhead limit aşımı olabilir. **Çözüm:** -Xmx ve -Xms parametrelerini artırın (örn: -Xmx4096m), memory leak kaynaklarını bulun, kodu optimize edin, GC loglarını analiz edin.',
            
            'timeout_errors': f'{count} zaman aşımı hatası. **Sebep:** İşlem çok uzun sürüyor, network timeout değerleri düşük, sunucu yanıt vermiyor veya deadlock durumu olabilir. **Çözüm:** Timeout değerlerini artırın (Maven: -Dmaven.wagon.http.readTimeout=600000), işlemi optimize edin veya parçalara ayırın, deadlock olup olmadığını kontrol edin.',
            
            'build_tool_errors': f'{count} build tool hatası. **Sebep:** Maven/Gradle yapılandırma hataları, pom.xml/build.gradle dosyalarında sözdizimi hatası, plugin versiyonu uyumsuzluğu veya build lifecycle hataları olabilir. **Çözüm:** pom.xml/build.gradle dosyalarını XML/Groovy syntax kontrolünden geçirin, plugin versiyonlarını güncelleyin, clean ve rebuild yapın.',
            
            'test_failures_count': f'{count} test hatası var. **Sebep:** Test kodunda mantık hatası, test verileri yanlış, test ortamı eksik, flaky testler veya bağımlılık sorunları olabilir. **Çözüm:** Test kodlarını inceleyin, test verilerini kontrol edin, test ortamını doğrulayın, flaky testleri düzeltin veya retry mekanizması ekleyin.',
            
            'test_framework_grinder': f'{count} Test Framework (Grinder) hatası tespit edildi. **Sebep:** Grinder test script\'lerinde hata, test agent\'larında sorun, performans test yapılandırması hatalı veya yük test ortamı hazır değil. **Çözüm:** Grinder script\'lerini kontrol edin, agent bağlantılarını doğrulayın, test yapılandırma dosyalarını gözden geçirin, network latency\'yi kontrol edin.',
            
            'library_dependency': f'{count} kütüphane bağımlılık hatası var. **Sebep:** Gerekli jar dosyası eksik, Maven/Gradle repository\'den indirilemiyor, versiyon çakışması, scope tanımı yanlış veya transitive dependency problemi olabilir. **Çözüm:** pom.xml/build.gradle\'da bağımlılıkları kontrol edin, Maven Central\'a erişimi test edin, dependency tree\'yi inceleyin (mvn dependency:tree), versiyonları güncelleyin.',
            
            'jenkins_workspace': f'{count} Jenkins Workspace hatası tespit edildi. **Sebep:** Workspace dizinine erişim izni yok, disk dolu, workspace locked, file permission hatası veya workspace cleanup başarısız. **Çözüm:** Jenkins kullanıcısının dosya izinlerini kontrol edin, disk alanını temizleyin, locked workspace\'i manuel temizleyin, "Clean before checkout" seçeneğini kullanın.',
            
            'docker_container': f'{count} Docker/Container hatası var. **Sebep:** Docker daemon çalışmıyor, container image bulunamadı, port çakışması, container memory limit aşıldı veya Dockerfile hatası olabilir. **Çözüm:** Docker daemon\'un çalıştığını kontrol edin (docker ps), image\'ın mevcut olduğunu doğrulayın, port çakışmalarını çözün, memory limit\'lerini artırın, Dockerfile\'ı kontrol edin.',
            
            'shell_build_execution': f'{count} Shell/Build Execution hatası tespit edildi. **Sebep:** Shell script sözdizimi hatası, komut bulunamadı, PATH tanımlı değil, script execution permission yok veya script içinde hata var. **Çözüm:** Script sözdizimini kontrol edin, komutların PATH\'de olduğunu doğrulayın, script\'e execute permission verin (chmod +x), script\'i manuel çalıştırarak test edin.',
            
            'disk_space': f'{count} disk alanı hatası var. **Sebep:** Disk dolu, quota limit aşıldı, temp dosyalar temizlenmemiş, log dosyaları çok büyük veya artifact\'ler çok yer kaplıyor. **Çözüm:** Disk kullanımını kontrol edin (df -h), gereksiz dosyaları temizleyin, log rotation yapılandırın, artifact retention policy ayarlayın, temp dizinlerini temizleyin.',
            
            'gradle_build': f'{count} Gradle Build hatası tespit edildi. **Sebep:** build.gradle dosyasında sözdizimi hatası, Gradle wrapper versiyonu uyumsuz, plugin yapılandırması hatalı, daemon problemi veya dependency resolution hatası olabilir. **Çözüm:** build.gradle dosyasını syntax kontrolünden geçirin, Gradle wrapper versiyonunu güncelleyin (./gradlew wrapper --gradle-version X.X), Gradle daemon\'ı durdurun (./gradlew --stop), dependency\'leri kontrol edin.',
            
            'ssl_certificate': f'{count} SSL/Sertifika hatası var. **Sebep:** Geçersiz veya süresi dolmuş sertifika, self-signed certificate, sertifika zinciri eksik, CA certificate store\'a eklenmemiş veya SSL handshake hatası olabilir. **Çözüm:** Sertifikanın geçerli olduğunu kontrol edin, self-signed cert ise truststore\'a ekleyin, CA certificate\'leri güncelleyin, SSL debugging yapın (-Djavax.net.debug=ssl).',
            
            'file_not_found': f'{count} dosya bulunamadı hatası tespit edildi. **Sebep:** Dosya yolu yanlış, dosya silinmiş, relative path hatalı, workspace içinde dosya yok veya file system erişim izni yok. **Çözüm:** Dosya yolunun doğru olduğunu kontrol edin, dosyanın varlığını doğrulayın (ls/Test-Path), relative path yerine absolute path kullanın, file permission\'ları kontrol edin.',
            
            'kafka': f'{count} Kafka hatası var. **Sebep:** Kafka broker\'a bağlanılamıyor, topic yok, consumer group problemi, partition assignment hatası veya serialization hatası olabilir. **Çözüm:** Kafka broker\'ın çalıştığını kontrol edin, topic\'in mevcut olduğunu doğrulayın, consumer group ayarlarını gözden geçirin, network bağlantısını test edin, serialization format\'ını kontrol edin.',
            
            'kubernetes': f'{count} Kubernetes hatası tespit edildi. **Sebep:** Kubernetes cluster\'a erişilemiyor, kubectl yapılandırması hatalı, pod schedule edilemiyor, resource quota aşıldı veya image pull hatası olabilir. **Çözüm:** kubectl cluster bağlantısını test edin (kubectl get nodes), kubeconfig dosyasını kontrol edin, resource quota\'larını gözden geçirin, image registry erişimini doğrulayın, pod loglarını inceleyin (kubectl logs).'
        }
        return explanations.get(error_type, f'{count} adet {error_type} tespit edildi. Detaylı log mesajlarını inceleyerek root cause analizi yapın.')
