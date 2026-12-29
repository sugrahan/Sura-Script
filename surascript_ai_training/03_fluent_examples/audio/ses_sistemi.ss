# === Sura Script — Ses ve Müzik Sistemi ===
# Öğrenme hedefi: BGM, ses efekti, 3D ses, ortam sesi, ses ayarı.

LABEL başla

# 5. Kademe: Ses
# Arka plan müziği
.audio.play.bgm/ana_tezahürat
.music.set.volume/0.6

# Ses efektleri
.audio.play.sfx/ayak_basısı
.audio.play.sfx/kılıç_vurusu

# Uzaysal 3D ses (x, y, z koordinatında)
.audio.play.3dsfx/derin_ses,100,200,300

# Ortam kuş sesleri
.audio.play.birds/döngü
.music.ambient.birds

# Ses seviyesi ayarı
.audio.set.volume/0.7

# BGM durdur / söndür
.audio.fade.bgm/2
.audio.stop.bgm

# 10. Kademe
.runtime.loop/60
EXIT
