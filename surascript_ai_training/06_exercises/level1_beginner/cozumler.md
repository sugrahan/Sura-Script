# Başlangıç Seviyesi — Çözümler

## Alıştırma 1: Değişken ve Temel Can
```ss
LABEL başla
VAR $can = 100
.gameplay.set.hp/$can
.ui.show_message/Can: $can
EXIT
```

## Alıştırma 2: UI Mesajı
```ss
LABEL başla
.ui.show_message/Hoş geldiniz!
SLEEP 2000
EXIT
```

## Alıştırma 3: Ses Oynatma
```ss
LABEL başla
.audio.play.sfx/zil
.audio.play.bgm/ana_tezahürat
EXIT
```
