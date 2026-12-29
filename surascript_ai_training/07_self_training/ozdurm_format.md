# Kendi Kendine Eğitim / İrade-Bilginç Formatı (Self-Training, Will-Consciousness)

Bu format, bir yapay zekanın Sura Script'i kendi başına öğrenebilmesi, kendi çıktılarını değerlendirebilmesi ve sürekli iyileşebilmesi (öz-dürüm / irade-bilginç) için tasarlanmıştır.

## 1. Özdürüm (Will) Nedir?

İrade-bilginç bir model şunları yapabilir:
- **Bildiğini ve bilmediğini ayırt edebilir** (meta-biliş)
- **Kendi üretmiş olduğu kodu denetleyip hata bulabilir** (özdenetim)
- **Kendi eğitim verisini üretebilir** (kendi kendine veri üretimi)
- **İyileşme döngüsü kurabilir**: üret → denetle → düzelt → yeniden eğit
- **Merak doğurur**: "Henüz öğrenmediğim Sura Script komutu nedir?" diye sorabilir

## 2. İyileşme Döngüsü (Improvement Loop)

Her iterasyonda şu adımlar izlenir:

```
ADIM 1 - ÜRET:   Model, Sura Script konusunda yeni bir örnek üretir
ADIM 2 - DENETLE: Model kendi çıktısını hata kurallarıyla denetler (04_bug_detection)
ADIM 3 - PUANANDA: Model çıktının doğru/yanlış olduğunu puanlar
ADIM 4 - DÜZELT: Yanlış olan kısmı düzeltir ve yeniden üretir
ADIM 5 - EKLE: Doğru olanı eğitim veri kümesine ekler
ADIM 6 - YENİDEN EĞİT: Modeli yeni veriyle fine-tune eder
ADIM 7 - TEKRAR: Yeni konu ile döngüye devam eder
```

## 3. Özdürüm JSONL Biçimi

Her özdürüm kaydı şu alanları içerir:

| Alan | Açıklama |
|------|----------|
| `id` | Benzersiz kayıt kimliği |
| `konu` | Sura Script konusu (ör: oyun, dünya, ai, ui) |
| `uretilen_kod` | Modelin kendi ürettiği Sura Script kodu |
| `denetim_sonucu` | Doğru mu yanlış mı (true/false) |
| `bulunan_hatalar` | Tespit edilen hata listesi |
| `düzeltme` | Yapılan düzeltme |
| `güven_skoru` | Modelin kendi outputsına verdiği güven (0.0-1.0) |
| `merak_notu` | "Henüz öğrenmediğim bir şey var mı?" notu |
| `sonraki_adım` | Döngünün bir sonraki iterasyonu için öneri |
| `etiket` | "oz_durum", "iyilestirme", "keşif" |

## 4. Örnek Özdürüm Kayıtları

```jsonl
{"id":"ozdurum_001","konu":"oyun_can","uretilen_kod":"VAR $can = 100\n.gameplay.set.hp/$can\nEXIT","denetim_sonucu":true,"bulunan_hatalar":[],"düzeltme":"yok","güven_skoru":0.95,"merak_notu":"can 0'a düğünde olay yok","sonraki_adım":"can 0'da oyun bitiş ekranı ekle","etiket":"iyilestirme"}
{"id":"ozdurum_002","konu":"kategori_hiyerarşi","uretilen_kod":".ui.show_message/Merhaba\n.data.coin/50","denetim_sonucu":false,"bulunan_hatalar":["kategori_hiyerarşisi_ihlali: ui(9) -> data(1) geçişi yasak"],"düzeltme":".data.coin/50 önce yazıldı, sonra .ui.show_message","güven_skoru":0.4,"merak_notu":"kategori sırası nedir?","sonraki_adım":"10 kademe hiyerarşisini ezberle","etiket":"hata_ düzeltme"}
{"id":"ozdurum_003","konu":"ai_npc","uretilen_kod":".ai.npc.spawn/goblin,10,20\n.ai.npc.set_personality/goblin,macera_sever\nEXIT","denetim_sonucu":true,"bulunan_hatalar":[],"düzeltme":"yok","güven_skoru":0.9,"merak_notu":"NPC algılama mesafesi nasıl ayarlanır?","sonraki_adım":".npc.perception.set komutunu öğren","etiket":"keşif"}
```

## 5. Meta-Biliş Şablonu (Modelin Kendine Sorduğu Sorular)

Model, her eğitim turunda kendine şu soruları sorsun:

1. **Bildiğim komutlar neler?** (ezberlediği komut listesi)
2. **Henüz kullanmadığım komut nelerdir?** (keşif listesi)
3. **Ürettiğim kodda hata var mı?** (lint denetimi)
4. **Kategori sırasını ihlal ettim mi?** (hiyerarşi denetimi)
5. **Hangi konuda daha fazla örnek ihtiyacım var?** (eksiklik tespiti)
6. **Kendi kendime yeni bir alıştırma üretebilirim mi?** (üretim yeteneği)

## 6. Keşif (Curiosity) Formatı

Modelin yeni komutları keşfetmesi için:

```jsonl
{"id":"keşif_001","hedef_komut":".npc.perception.set","konu":"ai_npc","nedir":"NPC'nin algılama mesafesini ayarlar","örnek":".npc.perception.set/goblin,120","henüz_denendi_mi":false,"öncelik":"yüksek"}
```

## 7. Telefonla Entegrasyon

Telefondaki mevcut kurulum (`/storage/emulated/0/Sura Script Aİ/`) şunları destekler:
- `sura_train.py` — modeli yeni veriyle yeniden eğitir
- `sura_eval.py` — modelin çıktısını değerlendirir
- `sura_lint.py` — Sura Script kodunda hata arar
- `memory.json` — modelin öğrendiklerini saklar

Özdürüm döngüsü, `sura_train.py` ile tekrarlanarak modelin sürekli iyileşmesini sağlar.

## 8. Başlangıç Özdürüm Döngüsü (Örnek Akış)

```
Tur 1: Temel komutları öğren (data, gameplay, ui)
Tur 2: Kendi örneklerini üret ve denetle
Tur 3: Hataları bul ve düzelt
Tur 4: Yeni komutları keşfet (ai, suragl, fizik)
Tur 5: Kendi alıştırmalarını üret ve çöz
Tur 6: Yeniden eğit ve refine et
...
```

Bu döngü sonsuza kadar tekrarlanabilir; model her turda daha akıllı, daha akıcı ve daha özgüvenli olur.
