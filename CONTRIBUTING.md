# Katkıda Bulunma Rehberi

Jenkins Log Analyzer AI projesine katkıda bulunmak istediğiniz için teşekkürler! 🎉

## 🚀 Nasıl Katkıda Bulunabilirsiniz?

### Hata Bildirimi (Bug Reports)

1. **Issue oluşturun**: [GitHub Issues](https://github.com/yourusername/jenkins-log-analyzer-ai/issues) sayfasından yeni bir issue açın
2. **Açıklayıcı başlık**: Sorunu kısa ve net bir şekilde açıklayın
3. **Detaylı açıklama**: 
   - Ne oldu?
   - Ne olması gerekiyordu?
   - Adımları tekrarlayabilir misiniz?
   - Hangi ortamda çalışıyorsunuz? (OS, Python versiyonu, vb.)

### Özellik İstekleri (Feature Requests)

1. Yeni bir özellik önerisi için issue açın
2. Özelliğin neden gerekli olduğunu açıklayın
3. Mümkünse örnek kullanım senaryoları ekleyin

### Kod Katkısı

1. **Fork edin**: Projeyi fork edin
2. **Branch oluşturun**: 
   ```bash
   git checkout -b feature/amazing-feature
   ```
3. **Değişikliklerinizi yapın**: 
   - Kod standartlarına uyun (PEP 8)
   - Test yazın
   - Dokümantasyonu güncelleyin
4. **Commit edin**: 
   ```bash
   git commit -m 'Add amazing feature'
   ```
5. **Push edin**: 
   ```bash
   git push origin feature/amazing-feature
   ```
6. **Pull Request açın**: GitHub'da pull request oluşturun

## 📝 Kod Standartları

### Python

- **PEP 8** kod stilini takip edin
- Maksimum satır uzunluğu: 100 karakter
- Docstring'leri kullanın (Google style)
- Type hints kullanın (mümkünse)

### Commit Mesajları

- Açıklayıcı ve kısa olmalı
- Format: `[Tür] Kısa açıklama`
- Örnekler:
  - `[FEATURE] Add batch analysis endpoint`
  - `[FIX] Resolve memory leak in analyzer`
  - `[DOCS] Update API documentation`
  - `[TEST] Add unit tests for jenkins_client`

### Test Yazma

- Yeni özellikler için test yazın
- Mevcut testleri bozmayın
- Test coverage'ı artırın

```python
# Test örneği
def test_analyzer_status_prediction():
    analyzer = LogAnalyzer()
    result = analyzer.analyze("BUILD FAILED\nError: compilation error")
    assert result['status'] == 'FAILURE'
```

## 🏗️ Proje Yapısı

```
src/              # Ana kaynak kod
tests/            # Test dosyaları
docs/             # Dokümantasyon
scripts/          # Yardımcı scriptler
```

## 🔍 Pull Request Süreci

1. **Kod incelemesi**: En az bir maintainer kodunuzu inceleyecek
2. **CI/CD**: Tüm testler geçmeli
3. **Onay**: Maintainer onayladıktan sonra merge edilecek

## ❓ Sorularınız mı var?

- Issue açabilirsiniz
- Dokümantasyonu inceleyebilirsiniz
- Mevcut PR'ları inceleyebilirsiniz

## 🙏 Teşekkürler

Katkılarınız için teşekkür ederiz! Her katkı projeyi daha iyi hale getirir.

