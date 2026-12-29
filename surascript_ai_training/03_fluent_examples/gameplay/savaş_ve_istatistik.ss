# === Sura Script — Savaş ve İstatistik Sistemi ===
# Öğrenme hedefi: can, para, envanter, XP, büf, hasar işlemleri.

LABEL başlangıç

# 1. Kademe: Veri — başlangıç istatistikleri
.data.player/kahraman,100,1
.data.coin/50
.data.item/sıhlaç_potu
.data.item/kılıç

# 2. Kademe: Oyun — can ve para ayarı
.gameplay.set.hp/100
.gameplay.set.max.hp/100
.gameplay.add.coin/50

# Düşmanla karşılaşma
.ui.show_message/Bir orc çıktı!
.gameplay.take.damage/20
.gameplay.heal/15
.gameplay.add.xp/75
.gameplay.add.buff/güç,60

# Eşya kullan
.gameplay.use.item/sıhlaç_potu

# 9. Kademe: UI — HUD güncelle
.ui.show_panel/hud
.ui.set_text/can_label,$can
.ui.set_text/altin_label,$altin

# 10. Kademe: Çalışma zamanı
.runtime.loop/60
EXIT
