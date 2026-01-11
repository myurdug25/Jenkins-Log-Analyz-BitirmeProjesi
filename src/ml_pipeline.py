"""
Jenkins Log Analysis ML Pipeline
Production-ready ML pipeline for Jenkins log status prediction
"""

import pickle
import joblib
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Union
import logging
import warnings
from scipy.sparse import csr_matrix, hstack

# ML Libraries
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

# BERT
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_BERT_AVAILABLE = True
except ImportError:
    SENTENCE_BERT_AVAILABLE = False

warnings.filterwarnings('ignore')

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class LogPreprocessor:
    """Advanced log text preprocessing"""
    
    @staticmethod
    def clean_log_advanced(log_text: str) -> str:
        """
        Clean log text by removing:
        - ANSI escape codes
        - File paths (Unix/Windows)
        - IP addresses
        - Timestamps
        - Port numbers
        - Long numeric IDs
        - Hex values
        - Email addresses
        - URLs
        - Version numbers (to prevent overfitting)
        """
        import re
        
        if not log_text or pd.isna(log_text):
            return ""
        
        # ANSI escape codes
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        cleaned = ansi_escape.sub('', str(log_text))
        
        # File paths
        cleaned = re.sub(r'/[/\w\-\.]+', ' <PATH> ', cleaned)  # Unix
        cleaned = re.sub(r'[A-Z]:\\[\\\w\-\.]+', ' <PATH> ', cleaned)  # Windows
        
        # IP addresses
        cleaned = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', ' <IP> ', cleaned)
        
        # Timestamps
        cleaned = re.sub(r'\d{4}-\d{2}-\d{2}[T\s]\d{2}:\d{2}:\d{2}(\.\d+)?', ' <TIME> ', cleaned)
        cleaned = re.sub(r'\d{2}/\d{2}/\d{4}\s+\d{2}:\d{2}:\d{2}', ' <TIME> ', cleaned)
        
        # Port numbers
        cleaned = re.sub(r':\d{2,5}\b', ' <PORT> ', cleaned)
        
        # Long numeric IDs
        cleaned = re.sub(r'\b\d{5,}\b', ' <ID> ', cleaned)
        
        # Hex values
        cleaned = re.sub(r'0x[0-9a-fA-F]+', ' <HEX> ', cleaned)
        
        # Email addresses
        cleaned = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', ' <EMAIL> ', cleaned)
        
        # URLs
        cleaned = re.sub(r'https?://[^\s]+', ' <URL> ', cleaned)
        
        # Version numbers (prevent overfitting)
        cleaned = re.sub(r'\b\d+\.\d+\.\d+(?:-[A-Za-z0-9]+)?\b', ' <VERSION> ', cleaned)
        cleaned = re.sub(r'\b\d+\.\d+(?:\.\d+)?(?:-[A-Za-z0-9]+)?\b', ' <VERSION> ', cleaned)
        
        # Normalize whitespace
        cleaned = re.sub(r'\s+', ' ', cleaned)
        cleaned = cleaned.lower().strip()
        
        return cleaned


class JenkinsLogPredictor:
    """
    Production-ready Jenkins log status predictor
    Combines TF-IDF, BERT, and rule-based features
    """
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize predictor
        
        Args:
            model_path: Path to saved model pipeline (if loading existing model)
        """
        self.model = None
        self.tfidf_vectorizer = None
        self.svd = None
        self.bert_model = None
        self.label_encoder = None
        self.feature_names = None
        self.rule_based_features = [
            'compilation_errors', 'git_errors', 'network_errors', 'memory_errors',
            'timeout_errors', 'job_queue_errors', 'build_tool_errors', 
            'test_failures_count', 'has_test_error', 'snippet_length', 'snippet_word_count'
        ]
        self.preprocessor = LogPreprocessor()
        self.is_fitted = False
        
        if model_path:
            self.load(model_path)
    
    def fit(
        self,
        df_train: pd.DataFrame,
        target_column: str = 'status',
        use_bert: bool = True,
        use_smote: bool = True,
        tfidf_max_features: int = 10000,
        svd_components: int = 200,
        bert_model_name: str = 'all-MiniLM-L6-v2',
        xgb_params: Optional[Dict] = None
    ) -> 'JenkinsLogPredictor':
        """
        Train the model pipeline
        
        Args:
            df_train: Training dataframe
            target_column: Name of target column
            use_bert: Whether to use BERT embeddings
            use_smote: Whether to use SMOTE for class balancing
            tfidf_max_features: Max features for TF-IDF
            svd_components: Number of components for TruncatedSVD
            bert_model_name: BERT model name
            xgb_params: XGBoost parameters
        """
        try:
            logger.info("Starting model training pipeline...")
            
            # 1. Preprocess logs
            logger.info("Preprocessing logs...")
            df_train = df_train.copy()
            df_train['error_snippet_clean'] = df_train['error_snippet'].fillna('').apply(
                self.preprocessor.clean_log_advanced
            )
            
            # 2. Prepare target
            self.label_encoder = LabelEncoder()
            y_train = self.label_encoder.fit_transform(df_train[target_column])
            
            # 3. TF-IDF Vectorization
            logger.info("Fitting TF-IDF vectorizer...")
            self.tfidf_vectorizer = TfidfVectorizer(
                max_features=tfidf_max_features,
                ngram_range=(1, 3),
                min_df=2,
                max_df=0.95,
                sublinear_tf=True
            )
            X_train_tfidf = self.tfidf_vectorizer.fit_transform(
                df_train['error_snippet_clean'].fillna('')
            )
            
            # 4. TruncatedSVD
            logger.info("Applying TruncatedSVD...")
            self.svd = TruncatedSVD(n_components=svd_components, random_state=42, n_iter=7)
            X_train_tfidf_reduced = self.svd.fit_transform(X_train_tfidf)
            
            # 5. BERT Embeddings (if available)
            X_train_bert = None
            if use_bert and SENTENCE_BERT_AVAILABLE:
                logger.info("Generating BERT embeddings...")
                try:
                    import torch
                    device = 'cuda' if torch.cuda.is_available() else 'cpu'
                    self.bert_model = SentenceTransformer(bert_model_name, device=device)
                    
                    train_texts = df_train['error_snippet_clean'].fillna('').tolist()
                    X_train_bert = self.bert_model.encode(
                        train_texts,
                        show_progress_bar=False,
                        convert_to_numpy=True,
                        normalize_embeddings=True,
                        batch_size=32
                    )
                    logger.info(f"BERT embeddings generated: {X_train_bert.shape}")
                except Exception as e:
                    logger.warning(f"BERT embedding failed: {e}. Continuing without BERT.")
                    use_bert = False
            
            # 6. Rule-based features
            logger.info("Preparing rule-based features...")
            rule_features_available = [f for f in self.rule_based_features if f in df_train.columns]
            if rule_features_available:
                X_train_rule = df_train[rule_features_available].fillna(0).values
            else:
                X_train_rule = np.zeros((len(df_train), len(self.rule_based_features)))
                logger.warning("Rule-based features not found, using zeros")
            
            # 7. Combine features
            logger.info("Combining features...")
            feature_list = [csr_matrix(X_train_tfidf_reduced)]
            if X_train_bert is not None:
                feature_list.append(csr_matrix(X_train_bert))
            feature_list.append(csr_matrix(X_train_rule))
            
            X_train_combined = hstack(feature_list)
            
            # 8. SMOTE (if requested)
            if use_smote:
                try:
                    from imblearn.over_sampling import SMOTE
                    logger.info("Applying SMOTE...")
                    X_train_dense = X_train_combined.toarray()
                    smote = SMOTE(random_state=42, k_neighbors=min(3, np.min(np.bincount(y_train)) - 1))
                    X_train_combined, y_train = smote.fit_resample(X_train_dense, y_train)
                    X_train_combined = csr_matrix(X_train_combined)
                    logger.info(f"SMOTE applied. New shape: {X_train_combined.shape}")
                except Exception as e:
                    logger.warning(f"SMOTE failed: {e}. Continuing without SMOTE.")
            
            # 9. Train XGBoost model
            logger.info("Training XGBoost model...")
            if xgb_params is None:
                xgb_params = {
                    'n_estimators': 200,
                    'max_depth': 6,
                    'learning_rate': 0.1,
                    'subsample': 0.8,
                    'colsample_bytree': 0.8,
                    'random_state': 42,
                    'n_jobs': -1,
                    'eval_metric': 'mlogloss',
                    'verbosity': 0
                }
            
            self.model = XGBClassifier(**xgb_params)
            self.model.fit(X_train_combined, y_train)
            
            # 10. Store feature names
            self.feature_names = (
                [f'TF-IDF_{i}' for i in range(svd_components)] +
                ([f'BERT_{i}' for i in range(X_train_bert.shape[1])] if X_train_bert is not None else []) +
                rule_features_available
            )
            
            self.is_fitted = True
            logger.info("Model training completed successfully!")
            
            return self
            
        except Exception as e:
            logger.error(f"Model training failed: {e}", exc_info=True)
            raise
    
    def predict(self, df: pd.DataFrame, return_proba: bool = False) -> Union[np.ndarray, Tuple[np.ndarray, np.ndarray]]:
        """
        Predict status for given logs
        
        Args:
            df: DataFrame with 'error_snippet' column
            return_proba: Whether to return probability scores
            
        Returns:
            Predictions (and probabilities if return_proba=True)
        """
        if not self.is_fitted:
            raise ValueError("Model not fitted. Call fit() first or load a saved model.")
        
        try:
            # Preprocess
            df = df.copy()
            df['error_snippet_clean'] = df['error_snippet'].fillna('').apply(
                self.preprocessor.clean_log_advanced
            )
            
            # TF-IDF
            X_tfidf = self.tfidf_vectorizer.transform(df['error_snippet_clean'].fillna(''))
            X_tfidf_reduced = self.svd.transform(X_tfidf)
            
            # BERT
            feature_list = [csr_matrix(X_tfidf_reduced)]
            if self.bert_model is not None:
                texts = df['error_snippet_clean'].fillna('').tolist()
                X_bert = self.bert_model.encode(
                    texts,
                    show_progress_bar=False,
                    convert_to_numpy=True,
                    normalize_embeddings=True,
                    batch_size=32
                )
                feature_list.append(csr_matrix(X_bert))
            
            # Rule-based features
            rule_features_available = [f for f in self.rule_based_features if f in df.columns]
            if rule_features_available:
                X_rule = df[rule_features_available].fillna(0).values
            else:
                X_rule = np.zeros((len(df), len(self.rule_based_features)))
            
            feature_list.append(csr_matrix(X_rule))
            X_combined = hstack(feature_list)
            
            # Predict
            predictions = self.model.predict(X_combined)
            predictions_labels = self.label_encoder.inverse_transform(predictions)
            
            if return_proba:
                probabilities = self.model.predict_proba(X_combined)
                return predictions_labels, probabilities
            
            return predictions_labels
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}", exc_info=True)
            raise
    
    def save(self, filepath: str, bert_model_name: Optional[str] = None):
        """Save the entire pipeline"""
        try:
            # BERT modelini kaydetme (pickle sorunları nedeniyle)
            # Bunun yerine model adını kaydediyoruz
            bert_model_name_to_save = bert_model_name or 'all-MiniLM-L6-v2'
            
            pipeline = {
                'model': self.model,
                'tfidf_vectorizer': self.tfidf_vectorizer,
                'svd': self.svd,
                'bert_model_name': bert_model_name_to_save,  # BERT model adı (model objesi değil)
                'label_encoder': self.label_encoder,
                'feature_names': self.feature_names,
                'rule_based_features': self.rule_based_features,
                'use_bert': self.bert_model is not None,
                'version': '1.0.0',
                'trained_date': datetime.now().isoformat(),
                'is_fitted': self.is_fitted
            }
            
            Path(filepath).parent.mkdir(parents=True, exist_ok=True)
            joblib.dump(pipeline, filepath)
            logger.info(f"Model saved to {filepath}")
            
        except Exception as e:
            logger.error(f"Failed to save model: {e}", exc_info=True)
            raise
    
    def load(self, filepath: str):
        """Load a saved pipeline - BERT model pickle sorunlarını handle eder"""
        try:
            import joblib
            import io
            
            # BERT modeli pickle ile kaydedilmişse yükleme sorunu olabilir
            # Önce metadata'yı kontrol et
            try:
                # Standart yükleme dene
                pipeline = joblib.load(filepath)
            except (ModuleNotFoundError, AttributeError) as e:
                # BERT model pickle sorunu - BERT'i None yaparak yükle
                logger.warning(f"BERT model pickle sorunu tespit edildi: {e}")
                logger.info("BERT modelini None yaparak yükleniyor...")
                
                # Custom unpickler ile BERT'i atla
                class SkipBERTUnpickler(pickle.Unpickler):
                    def persistent_load(self, pid):
                        return None
                    
                    def find_class(self, module, name):
                        # BERT ile ilgili sınıfları atla
                        if 'sentence_transformers' in module or 'model_card' in module:
                            return type('Dummy', (), {})  # Dummy class
                        return super().find_class(module, name)
                
                with open(filepath, 'rb') as f:
                    # İlk önce BERT'i None yaparak yükle
                    try:
                        # joblib'in kendi unpickler'ını kullan ama BERT'i atla
                        pipeline = joblib.load(filepath)
                        # BERT modelini None yap
                        if 'bert_model' in pipeline:
                            pipeline['bert_model'] = None
                    except:
                        # Son çare: pickle ile yükle
                        f.seek(0)
                        pipeline = SkipBERTUnpickler(f).load()
                        if 'bert_model' in pipeline:
                            pipeline['bert_model'] = None
            
            # Model bileşenlerini yükle
            self.model = pipeline['model']
            self.tfidf_vectorizer = pipeline['tfidf_vectorizer']
            self.svd = pipeline.get('svd')
            
            # BERT modelini yeniden yükle (pickle sorunları nedeniyle ayrı yükle)
            use_bert = pipeline.get('use_bert', False)
            bert_model_name = pipeline.get('bert_model_name', 'all-MiniLM-L6-v2')
            
            if use_bert and SENTENCE_BERT_AVAILABLE:
                try:
                    logger.info(f"Loading BERT model separately: {bert_model_name}")
                    import torch
                    device = 'cuda' if torch.cuda.is_available() else 'cpu'
                    self.bert_model = SentenceTransformer(bert_model_name, device=device)
                    logger.info(f"✅ BERT model loaded on {device}")
                except Exception as e:
                    logger.warning(f"⚠️ Failed to load BERT model: {e}. Continuing without BERT.")
                    self.bert_model = None
            else:
                self.bert_model = None
            
            self.label_encoder = pipeline['label_encoder']
            self.feature_names = pipeline.get('feature_names')
            self.rule_based_features = pipeline.get('rule_based_features', self.rule_based_features)
            self.is_fitted = pipeline.get('is_fitted', True)
            
            logger.info(f"✅ Model loaded from {filepath}")
            logger.info(f"   Version: {pipeline.get('version', 'unknown')}")
            logger.info(f"   Trained: {pipeline.get('trained_date', 'unknown')}")
            logger.info(f"   BERT: {'✅' if self.bert_model is not None else '❌'}")
            
        except Exception as e:
            logger.error(f"❌ Failed to load model: {e}", exc_info=True)
            raise


# Convenience functions
def train_and_save_model(
    df_train: pd.DataFrame,
    model_path: str = 'models/jenkins_log_predictor.pkl',
    **kwargs
) -> JenkinsLogPredictor:
    """Train and save model in one step"""
    predictor = JenkinsLogPredictor()
    predictor.fit(df_train, **kwargs)
    predictor.save(model_path)
    return predictor


def load_predictor(model_path: str = 'models/jenkins_log_predictor.pkl') -> JenkinsLogPredictor:
    """Load a saved predictor"""
    return JenkinsLogPredictor(model_path=model_path)

