"""
SuraScript Yapay Zeka API Entegrasyon Motoru (AI Integration Engine).
Lead Architect & Creator: Supra

Oyun geliştirici herhangi bir AI sağlayıcısının API anahtarını ayarlardan girerek
oyunlarındaki NPC, düşman ve diyalog sistemlerinde yapay zekayı kullanabilir.

Desteklenen sağlayıcılar:
  - OpenAI         (gpt-4o, gpt-4o-mini, gpt-3.5-turbo, ...)
  - Anthropic      (claude-3-5-sonnet, claude-3-haiku, ...)
  - Google Gemini  (gemini-1.5-flash, gemini-1.5-pro, ...)
  - EVREN SAYZEK   (gemma-4-31b, deepseek-v4.1-flash, qwen3.8-flash-next, ...)
  - Özel / Yerel   (Ollama, LM Studio, herhangi OpenAI-uyumlu endpoint)

Mimari: Tamamen deterministik fallback + cache sistemi.
        API yanıt vermezse veya anahtar yanlışsa varsayılan metin kullanılır.

ZERO LLM KELİMESİ YOKTUR — bu bir ARAÇ entegrasyonudur, motor kendisi LLM değildir.
"""

import os
import re
import ssl
import json
import hashlib
import threading
import urllib.request
import urllib.error
from typing import Dict, Optional, Any
from surascript.config import settings_mgr


# ==============================================================================
# METİN TEMİZLEME VE GÜVENLİK YARDIMCILARI
# ==============================================================================

def _clean_ai_text(text: str) -> str:
    """
    AI çıktısını oyun diyalogları ve terminal render için temizler:
    - DeepSeek-R1 / Qwen <think>...</think> düşünme bloklarını temizler.
    - Markdown kod bloklarını (```) ve dış tırnakları ayıklar.
    - Satır sonu ve sekmeleri tek boşluğa çevirerek terminal tamponunu korur.
    """
    if not text:
        return ""
    # 1. Düşünme etiketlerini (DeepSeek reasoning) kaldır
    text = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.DOTALL)
    text = text.strip()
    # 2. Kod bloğu tırnaklarını temizle
    if text.startswith("```") and text.endswith("```"):
        text = text[3:-3].strip()
        if "\n" in text:
            text = text.split("\n", 1)[1].strip()
    # 3. Dıştaki çift veya tek tırnakları temizle
    if (text.startswith('"') and text.endswith('"')) or (text.startswith("'") and text.endswith("'")):
        if len(text) >= 2:
            text = text[1:-1].strip()
    # 4. Satır sonu ve sekmeleri temizle, tek boşluk yap
    text = " ".join(text.split())
    return text


def _safe_urlopen(req: urllib.request.Request, timeout: int):
    """
    Strict TLS URL opener wired to Sura Security Core (`strict_tls=True` by default).
    Never silently bypasses invalid or forged TLS certificates.
    """
    from surascript.security_shield.core import SecurityPolicyError, get_security_core
    core = get_security_core()
    try:
        return urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.URLError as e:
        err_str = str(e)
        if ("CERTIFICATE_VERIFY_FAILED" in err_str or "certificate verify failed" in err_str.lower()) and core.policy.strict_tls:
            core.audit.record("AI_GATE", "ai_engine", "tls_verify", str(req.full_url), False, "TLS sertifika doğrulaması reddedildi (downgrade engellendi)")
            raise SecurityPolicyError(f"TLS sertifika doğrulaması başarısız (güvensiz bağlantı düşürmesi engellendi): {e}") from e
        raise


# ==============================================================================
# PROVIDER TANIMLAMALARI
# ==============================================================================

PROVIDER_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "openai": {
        "base_url":       "https://api.openai.com/v1",
        "chat_endpoint":  "/chat/completions",
        "default_model":  "gpt-4o-mini",
        "auth_header":    "Authorization",
        "auth_prefix":    "Bearer ",
        "request_format": "openai",
    },
    "anthropic": {
        "base_url":       "https://api.anthropic.com/v1",
        "chat_endpoint":  "/messages",
        "default_model":  "claude-3-haiku-20240307",
        "auth_header":    "x-api-key",
        "auth_prefix":    "",
        "request_format": "anthropic",
    },
    "google": {
        "base_url":       "https://generativelanguage.googleapis.com/v1beta",
        "chat_endpoint":  "/models/{model}:generateContent",
        "default_model":  "gemini-1.5-flash",
        "auth_header":    "",           # Google key URL param kullanır
        "auth_prefix":    "",
        "request_format": "google",
    },
    # -------------------------------------------------------------------
    # EVREN SAYZEK — Türkiye'nin Yerli MLOps & LLM Çıkarım Platformu
    # e-Devlet ile giriş: https://evren.ssyz.org.tr
    # OpenAI uyumlu API — base_url: https://evren-llmapi.ssyz.org.tr/v1
    # -------------------------------------------------------------------
    "evren": {
        "base_url":       "https://evren-llmapi.ssyz.org.tr/v1",
        "chat_endpoint":  "/chat/completions",
        "default_model":  "gemma-4-31b",           # EVREN'in güncel önerilen modeli
        "auth_header":    "Authorization",
        "auth_prefix":    "Bearer ",
        "request_format": "openai",   # EVREN OpenAI uyumlu format kullanır
    },
    "custom": {
        "base_url":       "http://localhost:11434/v1",
        "chat_endpoint":  "/chat/completions",
        "default_model":  "local-model",
        "auth_header":    "Authorization",
        "auth_prefix":    "Bearer ",
        "request_format": "openai",    # Çoğu lokal model OpenAI formatı kullanır
    },
}


# ==============================================================================
# YARDIMCI: Basit In-Memory Cache
# ==============================================================================

class _ResponseCache:
    """Basit sözlük tabanlı yanıt önbelleği (aynı prompt → aynı yanıt)."""

    def __init__(self, max_entries: int = 256):
        self._cache: Dict[str, str] = {}
        self._max = max_entries
        self._lock = threading.Lock()

    def _key(self, provider: str, model: str, system: str, user: str, history_len: int = 0) -> str:
        raw = f"{provider}|{model}|{system}|{user}|{history_len}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def get(self, provider: str, model: str, system: str, user: str, history_len: int = 0) -> Optional[str]:
        with self._lock:
            return self._cache.get(self._key(provider, model, system, user, history_len))

    def set(self, provider: str, model: str, system: str, user: str, response: str, history_len: int = 0):
        with self._lock:
            if len(self._cache) >= self._max:
                oldest = next(iter(self._cache))
                del self._cache[oldest]
            self._cache[self._key(provider, model, system, user, history_len)] = response

    def clear(self):
        with self._lock:
            self._cache.clear()


_cache = _ResponseCache()


# ==============================================================================
# ANA AI ENGINE
# ==============================================================================

class SuraScriptAIEngine:
    """
    SuraScript Yapay Zeka Entegrasyon Motoru.

    Kullanıcının ayarlardan girdiği API anahtarı ve sağlayıcı seçimine göre
    HTTP isteği gönderir ve yanıtı döndürür. API erişimi olmadan veya hata
    durumunda fallback metin kullanılır — oyun asla çökmez.
    """

    def __init__(self):
        self._npc_personalities: Dict[str, str] = {}     # npc_id → kişilik prompt
        self._enemy_behaviors: Dict[str, str] = {}       # enemy_id → davranış prompt
        self._conversation_history: Dict[str, list] = {} # npc_id → mesaj geçmişi

    # ------------------------------------------------------------------
    # AYAR OKUMA & İZOLASYON
    # ------------------------------------------------------------------

    def _cfg(self, key: str, default=None):
        return settings_mgr.get("ai", key, default)

    def _is_enabled(self) -> bool:
        return bool(self._cfg("ai_enabled", False))

    def _provider(self) -> str:
        return str(self._cfg("ai_provider", "openai")).lower().strip()

    def _api_key(self) -> str:
        key = str(self._cfg("ai_api_key", "")).strip()
        if not key and self._provider() == "custom":
            return "local-custom-key"
        return key

    def _model(self) -> str:
        m = str(self._cfg("ai_model", "")).strip()
        prov = self._provider()
        pdef = PROVIDER_DEFAULTS.get(prov, PROVIDER_DEFAULTS["openai"])
        def_model = pdef.get("default_model", "gpt-4o-mini")
        if not m:
            return def_model

        # Google modelleri için 'models/' önekini temizle
        if prov == "google":
            if m.startswith("models/"):
                m = m[len("models/"):]
            if m.startswith(("gpt-", "claude-", "gemma-", "deepseek-", "qwen", "glm-")):
                return def_model
        elif prov == "anthropic":
            if m.startswith(("gpt-", "gemini-", "gemma-", "deepseek-", "qwen", "glm-")):
                return def_model
        elif prov == "openai":
            if m.startswith(("claude-", "gemini-", "gemma-", "deepseek-", "qwen", "glm-")):
                return def_model
        elif prov == "evren":
            if m.startswith(("gpt-", "claude-", "gemini-")):
                return def_model
        return m

    def _base_url(self) -> str:
        prov = self._provider()
        pdef = PROVIDER_DEFAULTS.get(prov, PROVIDER_DEFAULTS["openai"])
        if prov in ("custom", "evren"):
            url = str(self._cfg("ai_base_url", "")).strip().rstrip("/")
            if url:
                return url
        return pdef["base_url"].rstrip("/")

    def _max_tokens(self) -> int:
        return int(self._cfg("ai_max_tokens", 256))

    def _temperature(self) -> float:
        return float(self._cfg("ai_temperature", 0.7))

    def _timeout(self) -> int:
        return int(self._cfg("ai_timeout_sec", 10))

    def _use_cache(self) -> bool:
        return bool(self._cfg("ai_response_cache_enabled", True))

    def _fallback(self) -> bool:
        return bool(self._cfg("ai_fallback_on_error", True))

    # ------------------------------------------------------------------
    # HTTP İSTEK GÖNDERME (urllib — ek bağımlılık gerektirmez)
    # ------------------------------------------------------------------

    def _send_request(self, system_prompt: str, user_message: str,
                      history: Optional[list] = None) -> str:
        """
        Sağlayıcıya göre HTTP isteği gönderir.
        Başarısız olursa ValueError fırlatır.
        """
        def _http_error_msg(e: urllib.error.HTTPError, provider_name: str) -> str:
            """HTTP hata koduna göre açıklayıcı Türkçe mesaj üretir."""
            code = e.code
            try:
                body = e.read().decode("utf-8", errors="replace")[:500]
            except Exception:
                body = ""
            if code == 401:
                return (f"401 Yetkisiz — API anahtarı geçersiz veya süresi dolmuş. "
                        f"[{provider_name}] anahtarınızı kontrol edin.")
            if code == 403:
                if provider_name == "evren" and "terms_not_accepted" in body:
                    return (
                        "403 EVREN Kullanım Şartları — Şartlar henüz kabul edilmemiş. "
                        "Ayarlar → Yapay Zeka API → 'EVREN Şartlarını Kabul Et' düğmesine basın "
                        "veya evren.ssyz.org.tr adresine giriş yapın."
                    )
                return (f"403 Erişim Reddedildi — API anahtarı bu işlem için yetkisiz. "
                        f"Sağlayıcının panelinden anahtarı doğrulayın. ({body[:200]})")
            if code == 404:
                return (f"404 Bulunamadı — Endpoint veya model adı yanlış. "
                        f"Model adını kontrol edin. ({body[:200]})")
            if code == 429:
                return "429 İstek Limiti Aşıldı — Çok fazla istek gönderildi. Biraz bekleyin."
            if code == 500:
                return f"500 Sunucu Hatası — Sağlayıcı tarafında bir sorun var. ({body[:200]})"
            return f"HTTP {code} Hatası — {e.reason}. ({body[:200]})"

        def _evren_accept_terms(api_key_val: str, base_url_val: str) -> bool:
            """EVREN SAYZEK kullanım şartlarını otomatik kabul eder."""
            try:
                accept_url = base_url_val.rstrip("/") + "/terms/accept"
                payload_b = json.dumps({"version": 1}).encode("utf-8")
                auth_hdr = f"Bearer {api_key_val}"
                req_t = urllib.request.Request(
                    accept_url, data=payload_b,
                    headers={"Content-Type": "application/json",
                             "Authorization": auth_hdr},
                    method="POST"
                )
                with _safe_urlopen(req_t, timeout=10) as r:
                    r.read()
                return True
            except Exception:
                return False

        api_key = self._api_key()
        provider = self._provider()
        if not api_key and provider != "custom":
            raise ValueError("API anahtarı girilmemiş.")

        model = self._model()
        base_url = self._base_url()
        pdef = PROVIDER_DEFAULTS.get(provider, PROVIDER_DEFAULTS["openai"])
        req_format = pdef["request_format"]

        timeout = self._timeout()
        max_tokens = self._max_tokens()
        temperature = self._temperature()

        headers = {"Content-Type": "application/json"}
        auth_header = pdef.get("auth_header", "")
        auth_prefix = pdef.get("auth_prefix", "")
        if auth_header and api_key and api_key != "local-custom-key":
            headers[auth_header] = f"{auth_prefix}{api_key}"

        # ------ OPENAI / EVREN / Custom (OpenAI-uyumlu) formatı ------
        if req_format == "openai":
            endpoint = base_url + pdef["chat_endpoint"]
            messages = [{"role": "system", "content": system_prompt}]
            if history:
                messages.extend(history[-10:])
            messages.append({"role": "user", "content": user_message})
            payload = {
                "model": model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            }
            body = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
            try:
                with _safe_urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                # EVREN: Kullanım şartları kabul edilmemişse otomatik kabul et ve tekrar dene
                if provider == "evren" and e.code == 403:
                    try:
                        body_txt = e.read().decode("utf-8", errors="replace")
                    except Exception:
                        body_txt = ""
                    if "terms_not_accepted" in body_txt:
                        if _evren_accept_terms(api_key, base_url):
                            req2 = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
                            try:
                                with _safe_urlopen(req2, timeout=timeout) as resp2:
                                    data = json.loads(resp2.read().decode("utf-8"))
                                raw_res = data.get("choices", [{}])[0].get("message", {}).get("content", "")
                                return _clean_ai_text(raw_res)
                            except urllib.error.HTTPError as e2:
                                raise ValueError(_http_error_msg(e2, provider)) from e2
                        else:
                            raise ValueError(
                                "EVREN kullanım şartları kabul edilemedi. "
                                "evren.ssyz.org.tr adresine giriş yapıp şartları manuel olarak kabul edin."
                            )
                raise ValueError(_http_error_msg(e, provider)) from e

            raw_res = ""
            choices = data.get("choices", [])
            if choices and isinstance(choices, list):
                msg = choices[0].get("message", {})
                raw_res = msg.get("content", "") or ""
            return _clean_ai_text(raw_res)

        # ------ ANTHROPIC formatı ------
        elif req_format == "anthropic":
            endpoint = base_url + pdef["chat_endpoint"]
            headers["anthropic-version"] = "2023-06-01"
            messages = []
            if history:
                for h in history[-10:]:
                    if isinstance(h, dict) and h.get("role") in ("user", "assistant") and h.get("content"):
                        if not messages and h.get("role") != "user":
                            continue
                        if messages and messages[-1]["role"] == h.get("role"):
                            continue
                        messages.append({"role": h["role"], "content": str(h["content"])})
            if messages and messages[-1]["role"] == "user":
                messages.append({"role": "assistant", "content": "Anladım."})
            messages.append({"role": "user", "content": user_message})
            payload = {
                "model": model,
                "system": system_prompt,
                "messages": messages,
                "max_tokens": max_tokens,
            }
            body = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(endpoint, data=body, headers=headers, method="POST")
            try:
                with _safe_urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                raise ValueError(_http_error_msg(e, provider)) from e

            raw_res = ""
            content = data.get("content", [])
            if content and isinstance(content, list):
                for part in content:
                    if part.get("type") == "text":
                        raw_res += part.get("text", "")
            return _clean_ai_text(raw_res)

        # ------ GOOGLE GEMINI formatı ------
        elif req_format == "google":
            ep_tpl = pdef["chat_endpoint"].replace("{model}", model)
            endpoint = f"{base_url}{ep_tpl}?key={api_key}"
            combined = f"{system_prompt}\n\nKullanıcı: {user_message}"
            payload = {
                "contents": [{"parts": [{"text": combined}]}],
                "generationConfig": {
                    "maxOutputTokens": max_tokens,
                    "temperature": temperature,
                },
            }
            body = json.dumps(payload).encode("utf-8")
            req_headers = {"Content-Type": "application/json"}
            req = urllib.request.Request(endpoint, data=body, headers=req_headers, method="POST")
            try:
                with _safe_urlopen(req, timeout=timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                raise ValueError(_http_error_msg(e, provider)) from e

            raw_res = ""
            candidates = data.get("candidates", [])
            if candidates and isinstance(candidates, list):
                cand = candidates[0]
                content = cand.get("content", {})
                parts = content.get("parts", [])
                if parts and isinstance(parts, list):
                    raw_res = parts[0].get("text", "")
            return _clean_ai_text(raw_res)

        else:
            raise ValueError(f"Bilinmeyen sağlayıcı formatı: {req_format}")

    # ------------------------------------------------------------------
    # GENEL SORGU (PUBLIC API)
    # ------------------------------------------------------------------

    def ask(self, user_message: str, system_prompt: str = "",
            history: Optional[list] = None,
            fallback_text: str = "...") -> str:
        """
        Yapay zekaya genel sorgu gönderir.
        AI devre dışıysa veya hata oluşursa fallback_text döner.
        """
        if not self._is_enabled():
            return fallback_text
        if not self._api_key() and self._provider() != "custom":
            return fallback_text

        if not system_prompt:
            system_prompt = str(self._cfg(
                "ai_npc_system_prompt",
                "Sen bir oyun NPC'sisin. Kısa ve karakterine uygun cevaplar ver."
            ))

        hlen = len(history) if history else 0
        # Cache kontrolü
        if self._use_cache():
            cached = _cache.get(self._provider(), self._model(), system_prompt, user_message, hlen)
            if cached is not None and cached.strip():
                return cached

        try:
            response = self._send_request(system_prompt, user_message, history)
            if not response or not response.strip():
                return fallback_text
            if self._use_cache():
                _cache.set(self._provider(), self._model(), system_prompt, user_message, response, hlen)
            return response
        except Exception as exc:
            if self._fallback():
                return fallback_text
            raise RuntimeError(f"[SuraScript AI Hatası] {exc}") from exc

    # ------------------------------------------------------------------
    # NPC KİŞİLİK & SOHBET
    # ------------------------------------------------------------------

    def set_npc_personality(self, npc_id: str, personality: str):
        """NPC için kişilik/sistem talimatı tanımla."""
        self._npc_personalities[npc_id] = str(personality)
        if npc_id not in self._conversation_history:
            self._conversation_history[npc_id] = []

    def npc_say(self, npc_id: str, player_message: str,
                fallback_text: str = "...") -> str:
        """
        NPC'ye bir mesaj gönder, yanıtını al.
        Konuşma geçmişi NPC başına tutulur (hafıza).
        """
        system = self._npc_personalities.get(
            npc_id,
            str(self._cfg("ai_npc_system_prompt",
                          "Sen bir oyun NPC'sisin. Kısa ve karakterine uygun cevaplar ver."))
        )
        history = self._conversation_history.get(npc_id, [])
        response = self.ask(player_message, system_prompt=system,
                            history=history, fallback_text=fallback_text)
        # Geçmişe ekle
        if npc_id not in self._conversation_history:
            self._conversation_history[npc_id] = []
        self._conversation_history[npc_id].append({"role": "user", "content": player_message})
        self._conversation_history[npc_id].append({"role": "assistant", "content": response})
        # Geçmişi kıs (bellek tasarrufu)
        if len(self._conversation_history[npc_id]) > 40:
            self._conversation_history[npc_id] = self._conversation_history[npc_id][-40:]
        return response

    def npc_reset_history(self, npc_id: str):
        """NPC sohbet geçmişini sıfırla."""
        self._conversation_history[npc_id] = []

    # ------------------------------------------------------------------
    # DÜŞMAN DAVRANIŞI
    # ------------------------------------------------------------------

    def set_enemy_behavior(self, enemy_id: str, behavior_desc: str):
        """Düşman için davranış/strateji talimatı tanımla."""
        self._enemy_behaviors[enemy_id] = str(behavior_desc)

    def enemy_decision(self, enemy_id: str, game_context: str,
                       fallback_text: str = "Saldır!") -> str:
        """
        Düşman için taktik karar al.
        game_context: Oyun durumunu anlatan kısa metin (oyuncu HP, konum, vb.)
        """
        system = self._enemy_behaviors.get(
            enemy_id,
            str(self._cfg("ai_enemy_system_prompt",
                          "Sen bir oyun düşmanısın. Taktiksel ve tehdit edici, kısa cevaplar ver."))
        )
        return self.ask(game_context, system_prompt=system, fallback_text=fallback_text)

    # ------------------------------------------------------------------
    # BAĞLANTI TESTİ
    # ------------------------------------------------------------------

    def test_connection(self) -> Dict[str, Any]:
        """
        Mevcut API ayarlarıyla bağlantıyı test et.
        Döndürür: {"success": bool, "message": str, "latency_ms": float}
        """
        import time
        if not self._api_key() and self._provider() != "custom":
            return {"success": False, "message": "API anahtarı girilmemiş.", "latency_ms": 0}

        t0 = time.time()
        try:
            resp = self._send_request(
                "Yalnızca 'BAĞLANTI_TAMAM' yaz, başka hiçbir şey yazma.",
                "Test",
                history=[]
            )
            latency = round((time.time() - t0) * 1000, 1)
            msg = resp[:60] if resp else "Boş yanıt"
            return {
                "success": True,
                "message": f"Bağlantı başarılı! Yanıt: {msg}",
                "latency_ms": latency
            }
        except Exception as exc:
            latency = round((time.time() - t0) * 1000, 1)
            return {
                "success": False,
                "message": f"Hata: {exc}",
                "latency_ms": latency
            }

    def clear_cache(self):
        """Yanıt önbelleğini temizle."""
        _cache.clear()


# Singleton instance
ai_engine = SuraScriptAIEngine()


# ==============================================================================
# CANLI ETKİLEŞİMLİ YAPAY ZEKA CHATBOT
# ==============================================================================

def launch_ai_chatbot(personality: str = "", npc_name: str = "SuraScript Asistanı"):
    """
    SuraScript Canlı Terminal Yapay Zeka Chatbot Modu.
    Lead Architect & Creator: Supra
    """
    import sys

    # Terminal renkleri (ANSI)
    CYAN = "\x1b[36m"
    GREEN = "\x1b[32m"
    YELLOW = "\x1b[33m"
    B_YELLOW = "\x1b[93m"
    RESET = "\x1b[0m"
    BOLD = "\x1b[1m"
    DIM = "\x1b[2m"

    print("\n" + "=" * 68)
    print(f"  {BOLD}╔════════════════════════════════════════════════════════════════╗{RESET}")
    print(f"  {BOLD}║          SuraScript 2027.01 — Yapay Zeka Canlı Chatbot         ║{RESET}")
    print(f"  {BOLD}║                Lead Architect & Creator: Supra                 ║{RESET}")
    print(f"  {BOLD}╚════════════════════════════════════════════════════════════════╝{RESET}")
    print("=" * 68)

    prov = ai_engine._provider()
    model = ai_engine._model()
    is_en = ai_engine._is_enabled()
    api_key_set = bool(ai_engine._api_key())
    is_active = is_en and (api_key_set or prov == "custom")
    status_str = f"{GREEN}Aktif ✅{RESET}" if is_active else f"{YELLOW}Pasif ⚠️ (Fallback Modu){RESET}"

    print(f"  Sağlayıcı : {CYAN}{prov.upper()}{RESET}")
    print(f"  Model     : {YELLOW}{model}{RESET}")
    print(f"  Durum     : {status_str}")
    print("=" * 68)
    print(f"  {DIM}Komutlar  : /cikis veya 'q' (çıkış) | /temizle (hafızayı sıfırla){RESET}")
    print(f"  {DIM}            /rol <rol_adı>  (ör: demirci, buyucu, bilge, asistan){RESET}")
    print("=" * 68 + "\n")

    npc_id = "chatbot_asistan"
    if not personality:
        personality = (
            "Sen SuraScript 2027.01 oyun motorunun bilge, yardımsever ve samimi Türkçe yapay zeka asistanısın. "
            "Oyun geliştirme, kod yazma, hikaye kurgulama veya genel konularda kullanıcıya akıcı, net ve arkadaş canlısı Türkçe cevaplar ver. "
            "Yanıtların kısa ve öz olsun."
        )
    ai_engine.set_npc_personality(npc_id, personality)

    print(f"{GREEN}{npc_name}:{RESET} Merhaba! Ben SuraScript yapay zeka asistanıyım. Oyun geliştirme veya aklına gelen her şeyi sorabilirsin. Sana nasıl yardımcı olabilirim?\n")

    # Otomatik test veya tty olmayan ortamlarda (non-interactive) kilitlenmeden anında dön
    if not sys.stdin or not hasattr(sys.stdin, "isatty") or not sys.stdin.isatty():
        print(f"[{npc_name}] Canlı Chatbot hazır (Non-interactive / Test Modu).")
        return

    while True:
        try:
            user_msg = input(f"{B_YELLOW}Sen:{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print(f"\n{CYAN}{npc_name}:{RESET} Sohbet sonlandırıldı. İyi çalışmalar!\n")
            break

        if not user_msg:
            continue

        low = user_msg.lower()
        if low in ("q", "quit", "exit", "cikis", "çıkış", "/cikis", "/q"):
            print(f"\n{CYAN}{npc_name}:{RESET} Görüşmek üzere! SuraScript ile harika oyunlar geliştirmen dileğiyle.\n")
            break

        if low in ("/temizle", "/reset", "/clear"):
            ai_engine.npc_reset_history(npc_id)
            print(f"{GREEN}[SuraScript]{RESET} Sohbet hafızası sıfırlandı. Yeni bir konuya başlayabiliriz.\n")
            continue

        if low.startswith("/rol"):
            parts = user_msg.split(maxsplit=1)
            if len(parts) > 1:
                role_arg = parts[1].strip()
                r_low = role_arg.lower()
                if r_low in ("demirci", "borak"):
                    personality = "Sen zindanda çalışan bilge ve sert bir demir ustasısın. Silahlar, zırhlar ve zindan hakkında bilgece tavsiyeler ver."
                    npc_name = "Demir Ustası Borak"
                elif r_low in ("buyucu", "büyücü", "mira"):
                    personality = "Sen güçlü ve gizemli bir büyücüsün. Mistik ve felsefi bir üslupla konuş."
                    npc_name = "Büyücü Mira"
                elif r_low in ("goblin", "grimtooth"):
                    personality = "Sen kurnaz ve komik bir goblin şefisin. Kırık Türkçe ile goblin gibi konuş."
                    npc_name = "Goblin Grimtooth"
                elif r_low in ("filozof", "bilge"):
                    personality = "Sen derin düşüncelere sahip bilge bir filozofsun. Hayat, evren ve sanat hakkında konuş."
                    npc_name = "Bilge Filozof"
                else:
                    personality = f"Sen bir oyunda {role_arg} karakterisin. Karakterine bürünerek kısa Türkçe yanıtlar ver."
                    npc_name = role_arg.title()
                ai_engine.set_npc_personality(npc_id, personality)
                ai_engine.npc_reset_history(npc_id)
                print(f"{GREEN}[SuraScript]{RESET} Rol değiştirildi: {BOLD}{npc_name}{RESET}\n")
            else:
                print(f"{YELLOW}Kullanım:{RESET} /rol <demirci | buyucu | goblin | filozof | asistan>\n")
            continue

        # AI yanıtı al (Hafıza ile)
        reply = ai_engine.npc_say(
            npc_id, user_msg,
            fallback_text="[Çevrimdışı Mod] API yanıt vermedi veya anahtar girilmedi. Ayarlar'dan anahtarınızı kontrol ediniz."
        )
        print(f"{CYAN}{npc_name}:{RESET} {reply}\n")
