# 🚀 GPU Desteği İçin Sanal Ortam Kullanımı

## ✅ Sanal Ortam Oluşturuldu!

Sanal ortam başarıyla oluşturuldu ve tüm gerekli paketler yüklendi:

- **Sanal Ortam:** `venv_gpu`
- **Python:** 3.10.11
- **PyTorch:** 2.5.1+cu121 (CUDA destekli)
- **GPU:** NVIDIA GeForce RTX 4050 Laptop GPU ✅

## 📝 Notebook'u Sanal Ortamda Çalıştırma

### VS Code'da:
1. Notebook'u açın
2. Sağ üstteki kernel seçiciye tıklayın
3. **"Python (venv_gpu - GPU)"** seçeneğini seçin
4. Cell 1'i çalıştırın - GPU tanınacak! 🎉

### Jupyter Notebook'da:
1. Jupyter Notebook'u sanal ortamdan başlatın:
   ```powershell
   .\venv_gpu\Scripts\Activate.ps1
   jupyter notebook
   ```
2. Notebook'u açın ve kernel'in "Python (venv_gpu - GPU)" olduğundan emin olun

## 🔧 Sanal Ortamı Aktif Etme

PowerShell'de:
```powershell
.\venv_gpu\Scripts\Activate.ps1
```

## 📦 Yüklü Paketler

- PyTorch 2.5.1+cu121 (CUDA destekli)
- Sentence-Transformers
- XGBoost
- Pandas, NumPy, Matplotlib, Seaborn
- Scikit-learn
- Jupyter, ipykernel
- Ve diğer tüm gerekli paketler

## ✅ GPU Kontrolü

Sanal ortamda GPU kontrolü için:
```python
import torch
print(f"CUDA available: {torch.cuda.is_available()}")
print(f"GPU: {torch.cuda.get_device_name(0)}")
```

Artık BERT embedding'leri GPU'da çok daha hızlı çalışacak! 🚀

