# === Sura Script — Dünya ve Harita Yükleme ===
# Öğrenme hedefi: dünya yükleme, parça oluşturma, biyom ayarı.

LABEL başla

# 4. Kademe: Dünya
.world.load.2d/maze_01

# Parçaları oluştur
.chunk.create/0,0
.chunk.create/1,0
.chunk.create/0,1
.chunk.create/1,1

# Özellikleri üret ve biyom ata
.chunk.generate.features/0,0
.chunk.set.biome/0,0,karınca_köyü
.chunk.set.render_distance/16
.chunk.set.water_level/10

# 3. Kademe: Varlık — harita kaydı
.assets.load.map/maze_01,dungeon.tmx
.tileset.load/dungeon_kareler

# 9. Kademe: UI
.ui.show_message/Dünya yüklendi: maze_01

# 10. Kademe: Çalışma zamanı
.runtime.loop/60
EXIT
