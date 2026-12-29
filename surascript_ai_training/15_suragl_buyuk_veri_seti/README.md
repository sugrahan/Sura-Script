# SuraGL Büyük Veri Kümesi

**Hedef:** SuraScript 2027.01 (Genesis Edition) motorunun SuraGL 3D alt sistemini öğrenen, akıcı kod yazabilen, hata tespit edebilen ve kendi kendine eğitilebilen bir yapay zekaya yönelik büyük veri kümesi.

## Dizin Yapısı

| Klasör | İçerik |
|--------|--------|
| `01_kamera/` | Kamera ayarları, pozisyon, takip, sinematik hareket |
| `02_istasyon_ve_3d_nesne/` | Tam 3D sahne örnekleri, sinematik kamera, volumetrik mağara |
| `03_isiklandirma/` | Işık türleri, renk, güneş ışığı, komut özeti |
| `04_malzeme_pbr/` | PBR malzeme, emissive, tessellation |
| `05_post_isleme/` | Bloom, SSAO, god rays, LUT, kalite, render ölçeği, tüm post efektleri |
| `06_gokyuzu_ve_cevre/` | Gökyüzü, sahne modu, sis, gölge yumuşaklığı |
| `07_golge_ve_ssao/` | Gölge yumuşaklığı, SSAO, SSR, yansıma |
| `08_volumetrik/` | Hacimsel sis, hacimsel ışık, sıvı havzaları |
| `09_shader_enjeksiyonu/` | Özel shader, ASCII modu, global illumination |
| `10_calisma_dongusu_ve_kalite/` | Init, render frame, run loop, kalite, render scale |
| `11_model_ve_animasyon/` | Model import, spawn, dönüşümler, animasyon kontrolü |
| `12_gi_ssr_ve_ileri/` | Global illumination, SSR, VHS glitch, ASCII modu |
| `13_durum_ve_hata_tespiti/` | Yaygın hatalar, düzeltmeler, kontrol listesi |
| `14_finetune_jsonl/` | Instruction tuning, code completion, reasoning JSONL dosyaları |
| `15_referans/` | Tüm SuraGL komutları kapsamlı referansı, hiyerarşi, şablon |

## Toplam İçerik

- **15 ana kategori klasörü**
- **~25 ayrıntılı rehber dosyası** (.md)
- **4 akıcı .ss örnek dosyası**
- **3 JSONL fine-tune dosyası** (instruction, code completion, reasoning)
- **1 kapsamlı komut referansı**

## Kullanım

Bu veri kümesi, `surascript_ai_training/08_finetune_format/` içindeki diğer JSONL dosyalarıyla birleştirilerek bir LLM'nin SuraGL'ı öğrenmesi için fine-tuning'e kullanılabilir. Telefon üzerindeki mevcut Sura Script AI ortamı (`/storage/emulated/0/Sura Script Aİ/`) ile uyumludur.
