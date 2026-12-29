# Test Dosyaları — Tam Referans

**Dizin:** `tests/`  
**Sürüm:** SuraScript 2027.01 (Genesis Edition)  
**Yazar:** Supra  
**Amaç:** Tüm test dosyalarının kapsamını ve amaçlarını öğrenmek.

---

## 1. Test Listesi

| Dosya | Kategori | Açıklama |
|-------|----------|----------|
| `test_advanced_behavior_studio.py` | AI | Gelişmiş davranış stüdyosu testleri |
| `test_araba_game.py` | Gameplay | Araba oyunu testleri |
| `test_behavior_binding.py` | AI | Davranış bağlama testleri |
| `test_engine2d_pro.py` | Engine | Engine2D Pro testleri |
| `test_engine2d_v2.py` | Engine | Engine2D v2 testleri |
| `test_engine2d_v3_upgrades.py` | Engine | Engine2D v3 iyileştirmeleri |
| `test_engines.py` | Engine | Tüm motor testleri |
| `test_external_bridges.py` | External | Harici köprü testleri |
| `test_gis_importer.py` | GIS | GIS içe aktarıcı testleri |
| `test_human_creator_infrastructure.py` | Humanoid | İnsan oluşturucu altyapı testleri |
| `test_humanoid_pipeline.py` | Humanoid | İnsan boru hattı testleri |
| `test_legacy_compatibility.py` | Compatibility | Eski uyumluluk testleri |
| `test_model_importer_validator.py` | Model | Model içe aktarıcı doğrulayıcı testleri |
| `test_model_studio_advanced.py` | Model | Model stüdyo gelişmiş testleri |
| `test_npc3d_studio.py` | AI/NPC | NPC3D stüdyo testleri |
| `test_prisma_modeling.py` | Model | Prisma modelleme testleri |
| `test_sart_logger_linux_apple.py` | SART/Logger | SART ve logger testleri (Linux/Apple) |
| `test_sculpt_studio_pro.py` | Editor | Heykelleşme stüdyo pro testleri |
| `test_substance_painter_3d.py` | Editor | Substance Painter 3D testleri |
| `test_super_game_frameworks.py` | Frameworks | Süper oyun çerçeveleri testleri |
| `test_sura_file_registry_and_studio.py` | File Registry | Dosya kayıt ve stüdyo testleri |
| `test_sura_intelligence.py` | AI | Sura zeka testleri |
| `test_sura_shield.py` | Security | Sura shield testleri |
| `test_swift_compatibility.py` | Swift | Swift uyumluluk testleri |
| `test_ui_and_mega_upgrades.py` | UI | Arayüz ve mega iyileştirme testleri |
| `test_vroid_creator.py` | External | VRoid oluşturucu testleri |
| `test_world_builder.py` | World | Dünya yapıcı testleri |

---

## 2. Test Kategori Haritası (test_engine.py)

| Kategori | Test Sınıfları |
|----------|---------------|
| `core` | TestCommandsHub, TestGameplayEngine, TestSuraScriptRunner, TestModernSuraScriptCommands, TestAllSystemCommandsAndCLI |
| `render2d` | TestANSIRenderer, TestAnimationAndPixelEditor, TestAssetEngine |
| `render3d` | TestSuraGLEngine, TestModelAndAnimationEngine, TestBlendModelSupport, TestModelMultiTextureAndCompanionAnimations, TestSuraScriptModelEditor |
| `ai` | TestEnemyEngine, TestNPC3D, TestBehaviorTree |
| `security` | TestSuraShield, TestSecurityLab, TestTrustManager |
| `mobile` | TestMobileControls, TestTouchZone, TestVirtualDPad |
| `editor` | TestCodeEditor, TestPixelEditor, TestAPKBuilder, TestEXEBuilder |
| `audio` | TestAudioEngine, TestSoundPresets |
| `healer` | TestBugEngine, TestDeterministicRepair |
| `all` | Tüm testler |

---

## 3. Test Çalıştırma Komutları

| Komut | Açıklama | Örnek |
|-------|----------|-------|
| `.test.run/<kategori>` | Belirli kategoriyi çalıştır | `.test.run/core` |
| `.test.run.all` | Tüm testleri çalıştır | `.test.run.all` |
| `.test.run.<dosya>` | Belirli dosyayı çalıştır | `.test.run.test_engines.py` |
| `.test.report/<dosya>` | Rapor oluştur | `.test.report/sonuc.json` |
| `.test.html/<dosya>` | HTML rapor oluştur | `.test.html/rapor.html` |

---

## 4. Test Sonuç Formatı

```json
{
  "test_name": "TestCommandsHub",
  "category": "core",
  "passed": true,
  "duration_ms": 45.2,
  "assertions": 12,
  "failures": []
}
```
