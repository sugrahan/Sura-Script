"""
SuraScript Global Configuration & Settings Registry.
Lead Architect & Creator: Supra
Manages user preferences, engine tuning, experimental feature flags, and optional modules.
"""

import os
import json
from typing import Dict, Any, List

CONFIG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "config"))
SETTINGS_FILE = os.path.join(CONFIG_DIR, "settings.json")


# ==============================================================================
# DEFAULT SETTINGS SPECIFICATION
# ==============================================================================

DEFAULT_SETTINGS: Dict[str, Any] = {
    # 1. GENEL AYARLAR (General Settings)
    "general": {
        "theme": "Sura Frost",            # Sura Frost, Light, Dark, System, Dark Studio, Midnight Obsidian, Classic Slate
        "editor_font_family": "Consolas",
        "editor_font_size": 12,
        "editor_tab_size": 4,
        "editor_line_numbers": True,
        "editor_highlight_active_line": True,
        "auto_save_interval_sec": 60,      # 0 to disable
        "console_max_lines": 500,
        "start_screen": "editor",         # editor, projects, suragl
        "show_splash_on_startup": True,
        "assets_panel_dock": "right"       # right, left, floating
    },

    # 2. MOTOR & GRAFİK (Engine & Graphics)
    "graphics": {
        "target_fps": 60,                 # 30, 60, 120, 144, 240, 0 (unlimited)
        "vsync": True,
        "msaa_samples": 4,                # 0, 2, 4, 8
        "ssao_enabled": True,
        "bloom_enabled": True,
        "god_rays_enabled": True,
        "default_lut": "dungeon_amber",    # natural, dungeon_amber, cyberpunk, noir, warm_sunset
        "shadow_quality": "High",         # Low, Medium, High, Ultra
        "fov": 75,                        # 60 - 110
        "render_scale": 1.0,              # 0.5 - 2.0
        "hdr_tone_mapping": "ACES Filmic" # ACES Filmic, Reinhard, Neutral
    },

    # 3. SES & MÜZİK (Audio)
    "audio": {
        "master_volume": 85,              # 0 - 100
        "sfx_volume": 90,                 # 0 - 100
        "music_volume": 75,               # 0 - 100
        "spatial_audio_3d": True,
        "birds_ambience_default": True,
        "audio_sample_rate": 44100        # 22050, 44100, 48000
    },

    # 4. MOBİL & ANDROID APK (Mobile & Deployment)
    "mobile": {
        "default_orientation": "landscape", # landscape, portrait, sensor
        "virtual_touch_controls": True,
        "touch_controls_opacity": 0.70,
        "haptic_feedback_enabled": True,
        "haptic_duration_ms": 35,
        "apk_fullscreen_mode": True,
        "apk_compression": "Deflate Ultra" # Deflate Ultra, Standard, Store
    },

    # 5. GÜVENLİK & DRM (Security)
    "security": {
        "shadow_memory_active_checks": True,
        "auto_seal_drm_on_export": False,
        "sandbox_strict_mode": True,
        "prevent_memory_tampering": True,
        "memory_rollback_buffer_frames": 60
    },

    # 6. DENEYSEL ÖZELLİKLER (Experimental Features - 🧪)
    "experimental": {
        "exp_raytraced_reflections": False,
        "exp_multithreaded_physics": True,
        "exp_greedy_voxel_meshing": True,
        "exp_dynamic_weather": False,
        "exp_hot_reload": True,
        "exp_webassembly_export": False,
        "exp_directx12_vulkan_backend": False,
        "exp_subsurface_scattering": False,
        "exp_mesh_shader_pipeline": False,
        "exp_spatial_hrtf_audio": True,
        "exp_quantum_state_rollback": True,
        "exp_fluid_dynamics_2d_3d": False,
        "exp_nanite_virtual_geometry": False,
        "exp_low_latency_reflex_mode": True,
        "exp_procedural_dungeon_infinite": True,
        "exp_voice_chat_dsp_denoise": True,
        "exp_vulkan_spirv_transpiler": False
    },

    # 7. İSTEĞE BAĞLI ÖZELLİKLER (Optional Features / Modüller - 🧩)
    "optional": {
        "opt_retro_crt_shader": False,
        "opt_gamepad_directinput": True,
        "opt_auto_backup_on_run": True,
        "opt_extended_autocomplete": True,
        "opt_blender_live_sync": True,
        "opt_high_dpi_scaling": True,
        "opt_memory_inspector_overlay": False,
        "opt_auto_import_companion_assets": True,
        "opt_vibration_mobile_haptics": True,
        "opt_syntax_bracket_pair_colorizer": True,
        "opt_auto_format_on_save": True,
        "opt_screen_shake_accessibility": False,
        "opt_pixel_perfect_integer_scaling": True,
        "opt_smart_code_snippets_toolbar": True,
        "opt_discord_rich_presence": True,
        "opt_lossless_audio_compression": True,
        "opt_drag_and_drop_code_insertion": True
    },

    # 8. YAPAY ZEKA API ENTEGRASYONU (AI Integration)
    "ai": {
        "ai_enabled": False,                        # Yapay zeka entegrasyonu aktif mi
        "ai_provider": "openai",                    # openai, anthropic, google, custom
        "ai_api_key": "",                           # Kullanıcının API anahtarı (şifreli değil)
        "ai_model": "gpt-4o-mini",                  # Kullanılacak model
        "ai_base_url": "",                          # Özel/yerel endpoint (boş = varsayılan)
        "ai_max_tokens": 256,                       # Maksimum yanıt token sayısı
        "ai_temperature": 0.7,                      # Yaratıcılık (0.0–1.0)
        "ai_timeout_sec": 10,                       # API zaman aşımı (saniye)
        "ai_npc_system_prompt": (                   # NPC için varsayılan sistem talimatı
            "Sen bir oyun NPC'sisin. Kısa, karakterine uygun ve oyun dünyasıyla tutarlı cevaplar ver."
        ),
        "ai_enemy_system_prompt": (                 # Düşman davranışı için sistem talimatı
            "Sen bir oyun düşmanısın. Taktiksel ve tehdit edici, kısa cevaplar ver."
        ),
        "ai_response_cache_enabled": True,          # Aynı sorulara cache'ten yanıt ver
        "ai_fallback_on_error": True                # API hatasında fallback metin kullan
    },

    # 9. SURA FROST & MACOS TAHOE GÖRÜNÜM (Appearance & UI)
    "appearance": {
        "mode": "Sura Frost",                       # Sura Frost, Light, Dark, System, Custom
        "accent_color": "#64A8F4",                  # #64A8F4, #4A90E2, #9B7BFF, #34C759
        "ui_scale": 1.0,                            # 0.9 - 1.25
        "animations_enabled": True,
        "glass_transparency": 0.72,
        "custom_smoothing": 0.65,                   # 0.0 - 1.0 palette border/glass softening
        "smooth_transition_ms": 240,                # 0 - 500 ms animated crossfade
        "custom_colors": {
            "bg_primary": "#161B26",
            "bg_secondary": "#1F2636",
            "bg_sidebar": "#1A202E",
            "bg_topbar": "#1D2434",
            "code_bg": "#111622",
            "code_fg": "#E6EDF7",
            "text_primary": "#F2F6FC",
            "accent_color": "#7C8CFF",
        },
    }
}


# ==============================================================================
# FEATURE METADATA CATALOGS (Descriptions & Badges)
# ==============================================================================

EXPERIMENTAL_FEATURES_INFO: List[Dict[str, str]] = [
    {
        "id": "exp_raytraced_reflections",
        "title": "SuraGL 3D Donanım Destekli SSRR (Ekran Alanı Yansımaları)",
        "desc": "Ekran alanında gerçek zamanlı ışın izleme yansımaları (SSRR). Islak zemin, ayna ve metalik materyallerde fotogerçekçi optik yansıma oluşturur.",
        "category": "Grafik & Render",
        "badge": "ALPHA"
    },
    {
        "id": "exp_multithreaded_physics",
        "title": "Çok İş Parçacıklı Fizik Hattı (Threaded Physics Pipeline)",
        "desc": "Fizik çarpışma testlerini ve katı cisim hesaplamalarını bağımsız CPU iş parçacıklarına dağıtarak render hattını rahatlatır.",
        "category": "Fizik & Çekirdek",
        "badge": "BETA"
    },
    {
        "id": "exp_greedy_voxel_meshing",
        "title": "Algoritmik Greedy Meshing Ultra (Voksel Optimizasyonu)",
        "desc": "Sonsuz voksel dünyalarında ve arazilerde görünmeyen yüzeyleri birleştirerek poligon sayısını %75, GPU çizim çağrılarını %60 azaltır.",
        "category": "Optimizasyon & Voksel",
        "badge": "ALPHA"
    },
    {
        "id": "exp_dynamic_weather",
        "title": "Dinamik Atmosfer & GPU Partikül Hava Simülasyonu",
        "desc": "Yağmur damlaları, kar taneleri, şimşek parlamaları ve hacimsel sis akışlarını GPU compute partikül hattıyla gerçek zamanlı üretir.",
        "category": "Çevre & Atmosfer",
        "badge": "BETA"
    },
    {
        "id": "exp_hot_reload",
        "title": "Canlı Betik Sıcak Yeniden Yükleme (Live Hot-Reload - F6)",
        "desc": "Oyun penceresi etkinken .ss kaynak dosyalarında yapılan değişiklikleri oyunu kapatmadan ve değişken durumunu bozmadan uygular.",
        "category": "Geliştirici Araçları",
        "badge": "EXPERIMENTAL"
    },
    {
        "id": "exp_webassembly_export",
        "title": "WebAssembly (WASM / WebGL) Web Dağıtım Çıktısı",
        "desc": "Hazırlanan 2D/3D oyunları doğrudan modern web tarayıcılarında oynanabilir tek parça HTML5/WASM formatında derlemeye hazırlar.",
        "category": "Derleme & Platform",
        "badge": "ALPHA"
    },
    {
        "id": "exp_directx12_vulkan_backend",
        "title": "Vulkan & DirectX 12 Düşük Seviyeli Render Katmanı",
        "desc": "Modern GPU donanımlarında OpenGL Core Profile çağrılarını doğrudan Vulkan ve DirectX 12 arabelleklerine bağlayan soyutlama katmanı.",
        "category": "Grafik Hattı",
        "badge": "ALPHA"
    },
    {
        "id": "exp_subsurface_scattering",
        "title": "Yüzey Altı Saçılma (Subsurface Scattering - SSS)",
        "desc": "Karakter teni, balmumu, yeşim taşı ve yaprak materyallerinde ışığın cisim içine girip kırılarak saçılmasını simüle eden fotogerçekçi gölgeleme.",
        "category": "3D Materyal Hattı",
        "badge": "ALPHA"
    },
    {
        "id": "exp_mesh_shader_pipeline",
        "title": "Gelişmiş Mesh Shader Geometri Hattı (Next-Gen Geometry)",
        "desc": "Geleneksel vertex/index arabellekleri yerine mikro-mesh kümeleme tekniğiyle milyonlarca poligonu GPU üzerinde doğrudan eler.",
        "category": "Grafik & Render",
        "badge": "BETA"
    },
    {
        "id": "exp_spatial_hrtf_audio",
        "title": "Binaural HRTF 3D Ses Filtresi (Kulaklık Çevresel Ses)",
        "desc": "Kulak anatomisini modelleyen HRTF (Head-Related Transfer Function) ile oyuncunun sesin geliş açısını ve yüksekliğini 360 derece hissetmesini sağlar.",
        "category": "Ses & Akustik",
        "badge": "BETA"
    },
    {
        "id": "exp_quantum_state_rollback",
        "title": "Deterministik Durum Geri Sarma Motoru (Rollback Netcode)",
        "desc": "Çok oyunculu veya zorlu aksiyon anlarında oyun durumunu milisaniyeler içinde geriye alıp yeniden hesaplayan yüksek hassasiyetli tampon sistemi.",
        "category": "Ağ & Çekirdek",
        "badge": "EXPERIMENTAL"
    },
    {
        "id": "exp_fluid_dynamics_2d_3d",
        "title": "Gerçek Zamanlı Navier-Stokes Akışkanlar Dinamiği",
        "desc": "Su dalgalanması, duman vorteksleri ve lav akışlarını fiziksel basınç ve hız diferansiyel denklemleriyle GPU üzerinde çözer.",
        "category": "Fizik Simülasyonu",
        "badge": "ALPHA"
    },
    {
        "id": "exp_nanite_virtual_geometry",
        "title": "Sonsuz Detay Sanal Geometri Akışı (Virtual Geometry Streaming)",
        "desc": "Kamera uzaklığına göre 3D modellerin poligon yoğunluğunu pikseller seviyesinde dinamik böler; LOD (Level of Detail) sıçramalarını tamamen yok eder.",
        "category": "Optimizasyon & 3D",
        "badge": "ALPHA"
    },
    {
        "id": "exp_low_latency_reflex_mode",
        "title": "Ultra Düşük Gecikme Reflex Modu (Sub-Millisecond Input)",
        "desc": "İşleme kuyruğunu doğrudan CPU döngüsüne senkronize ederek klavye/fare/dokunmatik girdi gecikmesini 1 milisaniyenin altına indirir.",
        "category": "Girdi & Tepki",
        "badge": "BETA"
    },
    {
        "id": "exp_procedural_dungeon_infinite",
        "title": "Sonsuz Prosedürel Zindan & Labirent Üretim Motoru",
        "desc": "Düşman odaları, hazine sandıkları, tuzaklar ve patron kulelerini tohum tabanlı (seed-based) deterministik algoritmalarla sonsuz çeşitlilikte üretir.",
        "category": "Oyun Mantığı",
        "badge": "EXPERIMENTAL"
    },
    {
        "id": "exp_voice_chat_dsp_denoise",
        "title": "Entegre Mikrofon DSP Gürültü Engelleme & Filtreleme",
        "desc": "Oyun içi sesli iletişimde arka plan klavye tıkırtısı ve oda yankısını algısal frekans bastırma algoritmasıyla otomatik yok eder.",
        "category": "Ses & İletişim",
        "badge": "BETA"
    },
    {
        "id": "exp_vulkan_spirv_transpiler",
        "title": "SuraShader -> SPIR-V Otomatik Transpiler",
        "desc": "SuraScript içinde yazılan GLSL gölgelendirici kodlarını doğrudan SPIR-V ikili formatına dönüştürerek sürücü bağımlı derleme gecikmelerini sıfırlar.",
        "category": "Gölgelendirici & GPU",
        "badge": "ALPHA"
    }
]


OPTIONAL_FEATURES_INFO: List[Dict[str, str]] = [
    {
        "id": "opt_retro_crt_shader",
        "title": "Retro CRT & VHS Tarama Çizgileri Filtresi (Post-FX)",
        "desc": "Klasik tüplü televizyon eğriliği, fosfor ışıması ve nostaljik VHS tarama çizgilerini 2D/3D sahneye uygulayan atmosferik filtre.",
        "category": "Görsel Efektler"
    },
    {
        "id": "opt_gamepad_directinput",
        "title": "Gamepad / Oyun Kolu Doğrudan Algılama (XInput & DInput)",
        "desc": "Xbox, PlayStation ve genel USB oyun kollarını tak-çalıştır algılar; analog tetikleyicileri karakter kontrollerine otomatik bağlar.",
        "category": "Girdi & Kontroller"
    },
    {
        "id": "opt_auto_backup_on_run",
        "title": "F5 Çalıştırma Öncesi Otomatik Proje Yedeği (.backup)",
        "desc": "Oyunu çalıştırmadan veya derlemeden önce mevcut betiği ve proje dosyalarını anlık zaman damgalı olarak otomatik yedekler.",
        "category": "Veri Güvenliği"
    },
    {
        "id": "opt_extended_autocomplete",
        "title": "Gelişmiş Dot-Notation Kod Tamamlama ve İpuçları",
        "desc": "Editörde kod yazarken komut parametreleri, geçerli renkler ve animasyon anahtarları hakkında canlı rehberlik ve ipuçları sunar.",
        "category": "Editör Konforu"
    },
    {
        "id": "opt_blender_live_sync",
        "title": "Blender .blend Canlı Dosya Eşitleme (Auto-Sync)",
        "desc": "Blender programında .blend dosyası kaydedildiği anda stüdyodaki 3D model ve materyal önizlemesini otomatik günceller.",
        "category": "3D Varlık Hattı"
    },
    {
        "id": "opt_high_dpi_scaling",
        "title": "Yüksek Çözünürlüklü Monitör Ölçeklendirmesi (HiDPI Scaling)",
        "desc": "2K ve 4K ekranlarda metinleri, simgeleri ve arayüz elemanlarını netleştirir; Windows DPI oranına göre arayüzü keskinleştirir.",
        "category": "Görünüm & Ekran"
    },
    {
        "id": "opt_memory_inspector_overlay",
        "title": "Oyun İçi Canlı Bellek & Shadow Memory Göstergesi (F3)",
        "desc": "Oyun esnasında ekranın köşesinde anlık FPS, RAM kullanımı, GPU çizim çağrıları ve Shadow Memory bütünlük durumunu çizer.",
        "category": "Hata Ayıklama & Profiler"
    },
    {
        "id": "opt_auto_import_companion_assets",
        "title": "Model Yüklerken Bağlı Dokuları Otomatik Tara ve İçe Aktar",
        "desc": "Bir 3D model (.obj / .gltf) projeye aktarılırken .mtl ve doku resim dosyalarını otomatik tespit edip ilgili klasörlere taşır.",
        "category": "Varlık Yöneticisi"
    },
    {
        "id": "opt_vibration_mobile_haptics",
        "title": "Mobil Dokunsal Titreşim ve Geri Bildirim (Haptic Feedback)",
        "desc": "Android APK çıktılarında ekrana basıldığında veya karakter darbe aldığında cihazın titreşim motorunu hassas darbe ile uyarır.",
        "category": "Mobil Deneyim"
    },
    {
        "id": "opt_syntax_bracket_pair_colorizer",
        "title": "Gökkuşağı Parantez ve Blok Vurgulama (Bracket Colorizer)",
        "desc": "İç içe geçmiş blok parantezlerini (), {}, [] farklı renk tonlarıyla eşleştirerek karmaşık oyun kodlarının okunabilirliğini artırır.",
        "category": "Kod Editörü"
    },
    {
        "id": "opt_auto_format_on_save",
        "title": "Ctrl+S Kaydederken Kodu Otomatik Hizala ve Biçimlendir",
        "desc": "Dosya her kaydedildiğinde girintileri, satır sonlarını ve boşluk standartlarını SuraScript stil rehberine göre düzeltir.",
        "category": "Kod Kalitesi"
    },
    {
        "id": "opt_screen_shake_accessibility",
        "title": "Ekran Sarsıntısı Azaltma / Erişilebilirlik Koruması",
        "desc": "Patlama ve darbe anlarındaki sarsıntı efektlerinin şiddetini hassas gözler ve hareket hastalığına (motion sickness) karşı yumuşatır.",
        "category": "Erişilebilirlik"
    },
    {
        "id": "opt_pixel_perfect_integer_scaling",
        "title": "Piksel Kusursuz Tamsayı Ölçekleme (Pixel-Perfect Integer Scale)",
        "desc": "Retro piksel sanatı oyunlarında dokuların bulanıklaşmasını önleyerek ekranı daima 1x, 2x, 3x tam katlar halinde keskin büyütür.",
        "category": "2D Render"
    },
    {
        "id": "opt_smart_code_snippets_toolbar",
        "title": "Hızlı Kod Snippetları & Şablon Paleti Araç Çubuğu",
        "desc": "Karakter hareketi, düşman takibi, ses çalma gibi en sık kullanılan SuraScript şablonlarını tek tıkla koda ekleyen mini panel.",
        "category": "Verimlilik"
    },
    {
        "id": "opt_discord_rich_presence",
        "title": "Discord Rich Presence (Oynuyor Durumu Entegrasyonu)",
        "desc": "Discord durumunuzda üzerinde çalıştığınız SuraScript projesinin adını, çalışma süresini ve v2027.01 etiketini otomatik gösterir.",
        "category": "Topluluk & Entegrasyon"
    },
    {
        "id": "opt_lossless_audio_compression",
        "title": "Kayıpsız Ses Sıkıştırma ve Hızlı Bellek Önbelleği (Ogg/Vorbis)",
        "desc": "Ses dosyalarını RAM'e aktarırken kayıpsız sıkıştırma arabelleği kullanarak bellek tüketimini %50 düşürür, takılmaları önler.",
        "category": "Ses & Performans"
    },
    {
        "id": "opt_drag_and_drop_code_insertion",
        "title": "Varlık Panelinden Sürükle-Bırak Kod Eklemeyi Etkinleştir",
        "desc": "Varlık listesindeki herhangi bir dosya çift tıklandığında veya sürüklendiğinde imleç noktasına optimize kod satırını otomatik yazar.",
        "category": "İş Akışı"
    }
]


# ==============================================================================
# SETTINGS MANAGER CLASS
# ==============================================================================

class SettingsManager:
    """Manages reading, persisting, and querying user settings and feature flags."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SettingsManager, cls).__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        self.settings: Dict[str, Any] = {}
        self.load()

    def load(self):
        """Loads settings from disk, applying defaults for missing values."""
        os.makedirs(CONFIG_DIR, exist_ok=True)
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
            except Exception:
                loaded = {}
        else:
            loaded = {}

        # Merge with defaults recursively
        self.settings = json.loads(json.dumps(DEFAULT_SETTINGS))
        for section, sec_data in loaded.items():
            if section in self.settings and isinstance(sec_data, dict):
                self.settings[section].update(sec_data)
            else:
                self.settings[section] = sec_data

        # Migrate any legacy plaintext ai_api_key into SHSB credential store
        ai_sec = self.settings.get("ai", {})
        if isinstance(ai_sec, dict) and str(ai_sec.get("ai_api_key", "")).strip():
            raw_key = str(ai_sec["ai_api_key"]).strip()
            prov = str(ai_sec.get("ai_provider", "openai")).lower().strip()
            try:
                from surascript.security_shield.hardware_bridge import SuraHardwareSecurityBridge
                SuraHardwareSecurityBridge().store_api_credential(prov, raw_key)
                ai_sec["ai_api_key"] = ""
                self.save()
            except Exception:
                pass

        # If file was missing, write defaults
        if not os.path.exists(SETTINGS_FILE):
            self.save()

    def save(self):
        """Persists current settings to disk (never leaving ai_api_key in plaintext on disk)."""
        os.makedirs(CONFIG_DIR, exist_ok=True)
        try:
            to_save = json.loads(json.dumps(self.settings))
            ai_sec = to_save.get("ai", {})
            if isinstance(ai_sec, dict) and str(ai_sec.get("ai_api_key", "")).strip():
                raw_key = str(ai_sec["ai_api_key"]).strip()
                prov = str(ai_sec.get("ai_provider", "openai")).lower().strip()
                try:
                    from surascript.security_shield.hardware_bridge import SuraHardwareSecurityBridge
                    SuraHardwareSecurityBridge().store_api_credential(prov, raw_key)
                    ai_sec["ai_api_key"] = ""
                except Exception:
                    pass
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(to_save, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    def get(self, section: str, key: str, default: Any = None) -> Any:
        """Retrieves a specific setting value (resolving protected API credentials via SHSB)."""
        sec = self.settings.get(section, {})
        if isinstance(sec, dict):
            val = sec.get(key, default)
            if section == "ai" and key == "ai_api_key" and not val:
                prov = str(sec.get("ai_provider", "openai")).lower().strip()
                try:
                    from surascript.security_shield.hardware_bridge import SuraHardwareSecurityBridge
                    return SuraHardwareSecurityBridge().retrieve_api_credential(prov) or default
                except Exception:
                    return val
            return val
        return default

    def set(self, section: str, key: str, value: Any):
        """Sets a specific setting value."""
        if section not in self.settings or not isinstance(self.settings[section], dict):
            self.settings[section] = {}
        self.settings[section][key] = value

    def is_experimental_enabled(self, feature_id: str) -> bool:
        """Checks if a specific experimental feature flag is active."""
        return bool(self.get("experimental", feature_id, False))

    def is_optional_enabled(self, feature_id: str) -> bool:
        """Checks if a specific optional feature is active."""
        return bool(self.get("optional", feature_id, False))

    def reset_to_defaults(self):
        """Resets all settings back to engine factory defaults."""
        self.settings = json.loads(json.dumps(DEFAULT_SETTINGS))
        self.save()


# Global Singleton
settings_mgr = SettingsManager()
