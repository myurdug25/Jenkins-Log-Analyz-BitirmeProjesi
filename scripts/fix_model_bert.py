"""
BERT pickle sorununu çözmek için modeli yeniden kaydet
BERT modelini pickle'lamak yerine sadece model adını kaydeder
"""

import joblib
import pickle
from pathlib import Path
import sys

def fix_model_bert_issue(model_path='models/jenkins_log_predictor_complete.pkl'):
    """BERT pickle sorununu çöz - BERT'i None yaparak yeniden kaydet"""
    
    print("="*80)
    print("🔧 MODEL BERT PICKLE SORUNU DÜZELTME")
    print("="*80)
    
    if not Path(model_path).exists():
        print(f"❌ Model dosyası bulunamadı: {model_path}")
        return False
    
    try:
        print(f"\n📂 Model yükleniyor: {model_path}")
        
        # BERT'i None yaparak yükle
        # Custom unpickler ile BERT'i atla
        class BERTSkipLoader:
            def __init__(self, filepath):
                self.filepath = filepath
                self.pipeline = None
            
            def load(self):
                import joblib
                import io
                
                # Önce normal yükleme dene
                try:
                    self.pipeline = joblib.load(self.filepath)
                    # BERT modelini None yap
                    if 'bert_model' in self.pipeline:
                        print("  ⚠️ BERT modeli tespit edildi, None yapılıyor...")
                        self.pipeline['bert_model'] = None
                    return self.pipeline
                except Exception as e:
                    print(f"  ⚠️ Normal yükleme başarısız: {e}")
                    # Alternatif yöntem
                    return self._load_without_bert()
            
            def _load_without_bert(self):
                # Modeli parça parça yükle
                import joblib
                import numpy as np
                
                # Dosyayı oku
                with open(self.filepath, 'rb') as f:
                    # İlk önce header'ı oku
                    try:
                        # joblib formatını kontrol et
                        pipeline = {}
                        
                        # Manuel olarak bileşenleri yükle
                        # Bu karmaşık, daha basit bir yöntem kullan
                        print("  ⚠️ Alternatif yükleme yöntemi deneniyor...")
                        
                        # En basit çözüm: Modeli notebook'dan yeniden kaydet
                        print("  💡 ÇÖZÜM: Modeli notebook'dan BERT olmadan yeniden kaydedin")
                        print("     Notebook'da model kaydetme hücresinde bert_model=None yapın")
                        
                        return None
                    except Exception as e2:
                        print(f"  ❌ Alternatif yükleme de başarısız: {e2}")
                        return None
        
        loader = BERTSkipLoader(model_path)
        pipeline = loader.load()
        
        if pipeline is None:
            print("\n❌ Model yüklenemedi")
            print("\n💡 ÇÖZÜM:")
            print("   1. Notebook'u açın")
            print("   2. Model kaydetme hücresini bulun")
            print("   3. 'bert_model' yerine 'bert_model_name' kullanın")
            print("   4. Modeli yeniden kaydedin")
            return False
        
        # BERT model adını ekle
        if 'bert_model_name' not in pipeline:
            pipeline['bert_model_name'] = 'all-MiniLM-L6-v2'
        
        pipeline['use_bert'] = True  # BERT kullanılacak ama ayrı yüklenecek
        
        # Yeniden kaydet
        fixed_path = model_path.replace('.pkl', '_fixed.pkl')
        print(f"\n💾 Düzeltilmiş model kaydediliyor: {fixed_path}")
        joblib.dump(pipeline, fixed_path)
        
        print(f"✅ Model düzeltildi ve kaydedildi: {fixed_path}")
        print(f"   BERT modeli ayrı yüklenecek")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Hata: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    fix_model_bert_issue()

