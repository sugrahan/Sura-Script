# === Sura Script — Kullanıcı Arayüzü ve HUD ===
# Öğrenme hedefi: panel, mesaj, HUD, envanter, bildirim, yazı tipi efekti.

LABEL başla

# 9. Kademe: UI
.ui.show_panel/hud
.ui.show_panel/envanter_paneli

# Can ve altın etiketleri
.ui.set_text/can_label,$hp
.ui.set_text/altin_label,$altin

# Hoş geldiniz mesajı
.ui.show_message/Hoş geldiniz, kahraman!

# Bildirim
.ui.show.notification/Yeni eşya elde edildi: kırmızı elixir

# Envanter
.ui.show.inventory

# Söyleşi seçeneği
.ui.dialogue.show/köylü_01,Merhaba! Yardıma ihtiyacım var.
.ui.dialogue.choice/Evet,Evet,Evet,Hayır

# Makine yazısı efekti
.ui.typewriter.text/Sistem hazır...

# Ekran sallama efekti
.ui.shake.screen/şiddet,8

# 10. Kademe
.runtime.loop/60
EXIT
