"""
Integrated Synthesizer & Audio Engine for SuraScript.
Provides non-blocking 8-bit chiptune audio via built-in Windows sound generator
and optional pygame.mixer integration for WAV/MP3/OGG sound effects and background music.
"""

import os
import sys
import time
import math
import wave
import struct
import random
import threading
from typing import List, Tuple, Optional

# Optional Pygame mixer for file-based audio
HAVE_PYGAME_MIXER = False
try:
    import pygame
    pygame.mixer.init()
    HAVE_PYGAME_MIXER = True
except Exception:
    HAVE_PYGAME_MIXER = False

# Windows winsound synthesizer
try:
    import winsound
    HAVE_WINSOUND = True
except ImportError:
    HAVE_WINSOUND = False


class AudioEngine:
    """
    Modular Audio Engine with 8-bit synthesizer and background music playback.
    All sounds are played asynchronously so frame rates are never blocked.
    """

    def __init__(self):
        self.enabled: bool = True
        self.volume: float = 1.0  # 0.0 to 1.0
        self._bgm_thread: Optional[threading.Thread] = None
        self._bgm_stop_event = threading.Event()
        self._sound_queue = []
        self._lock = threading.Lock()

        # Preset 8-bit sound effects (list of (frequency_hz, duration_ms))
        self.presets = {
            "COIN": [(988, 60), (1319, 120)],
            "HIT": [(220, 50), (140, 70), (80, 80)],
            "JUMP": [(300, 40), (450, 40), (600, 60)],
            "EXPLOSION": [(150, 60), (110, 80), (70, 100), (50, 120)],
            "VICTORY": [(523, 100), (659, 100), (784, 100), (1046, 300)],
            "GAME_OVER": [(400, 120), (370, 120), (340, 150), (300, 350)],
            "STEP": [(180, 25)],
            "DOOR": [(220, 80), (260, 90), (320, 100)],
            "ATTACK": [(440, 40), (350, 50), (260, 60)],
            "LEVEL_UP": [(523, 80), (659, 80), (784, 80), (988, 80), (1046, 250)],
            "POTION": [(600, 50), (750, 60), (900, 80)],
            "BIRDS": [(3200, 50), (4100, 70), (4600, 90), (3500, 60), (4300, 80)],
        }

    def beep(self, frequency: int, duration_ms: int):
        """Emit an asynchronous single frequency tone."""
        if not self.enabled:
            return

        def _worker():
            if HAVE_WINSOUND:
                try:
                    winsound.Beep(max(37, min(32767, int(frequency))), max(10, int(duration_ms)))
                except Exception:
                    pass

        threading.Thread(target=_worker, daemon=True).start()

    def play_sequence(self, sequence: List[Tuple[int, int]]):
        """Play a list of (frequency, duration_ms) tones asynchronously."""
        if not self.enabled:
            return

        def _worker():
            if HAVE_WINSOUND:
                for freq, dur in sequence:
                    try:
                        winsound.Beep(max(37, min(32767, int(freq))), max(10, int(dur)))
                    except Exception:
                        break

        threading.Thread(target=_worker, daemon=True).start()

    def play_sfx(self, sfx_name: str):
        """Play a named 8-bit sound effect or sound file."""
        if not self.enabled:
            return

        name_upper = sfx_name.upper().strip()
        if name_upper in self.presets:
            self.play_sequence(self.presets[name_upper])
        elif HAVE_PYGAME_MIXER:
            try:
                # Try loading as audio file path
                sound = pygame.mixer.Sound(sfx_name)
                sound.set_volume(self.volume)
                sound.play()
            except Exception:
                # Fallback to simple blip
                self.beep(440, 80)
        else:
            self.beep(440, 80)

    def play_bgm(self, bgm_source: str, loop: bool = True):
        """
        Play background music.
        Can be a path to a file (MP3/OGG/WAV) or a built-in chiptune melody name.
        """
        self.stop_bgm()

        if HAVE_PYGAME_MIXER and (bgm_source.endswith('.mp3') or bgm_source.endswith('.ogg') or bgm_source.endswith('.wav')):
            try:
                pygame.mixer.music.load(bgm_source)
                pygame.mixer.music.set_volume(self.volume)
                pygame.mixer.music.play(-1 if loop else 0)
                return
            except Exception as e:
                print(f"[AudioEngine BGM File Error]: {e}", file=sys.stderr)

        # Procedural retro 8-bit background melody
        melody = [
            (261, 150), (293, 150), (329, 150), (261, 150),
            (329, 150), (349, 150), (392, 300),
            (392, 150), (440, 150), (392, 150), (349, 150), (329, 150), (261, 300)
        ]

        self._bgm_stop_event.clear()

        def _bgm_worker():
            while not self._bgm_stop_event.is_set():
                if HAVE_WINSOUND and self.enabled:
                    for freq, dur in melody:
                        if self._bgm_stop_event.is_set():
                            break
                        try:
                            winsound.Beep(int(freq), int(dur))
                        except Exception:
                            pass
                        time.sleep(0.05)
                else:
                    time.sleep(0.5)
                if not loop:
                    break

        self._bgm_thread = threading.Thread(target=_bgm_worker, daemon=True)
        self._bgm_thread.start()

    def stop_bgm(self):
        """Stop currently playing background music."""
        self._bgm_stop_event.set()
        if HAVE_PYGAME_MIXER:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
        self._bgm_thread = None

    def pause_bgm(self):
        """Pause background music."""
        if HAVE_PYGAME_MIXER:
            try:
                pygame.mixer.music.pause()
            except Exception:
                pass

    def resume_bgm(self):
        """Resume paused background music."""
        if HAVE_PYGAME_MIXER:
            try:
                pygame.mixer.music.unpause()
            except Exception:
                pass

    def set_volume(self, vol: float):
        """Set master audio volume (0.0 to 1.0)."""
        self.volume = max(0.0, min(1.0, float(vol)))
        if HAVE_PYGAME_MIXER:
            try:
                pygame.mixer.music.set_volume(self.volume)
            except Exception:
                pass

    def play_birds(self, loop: bool = True):
        """Plays high-fidelity ambient forest songbird chirping in the background."""
        candidate_paths = [
            os.path.join(os.getcwd(), "assets", "audio", "birds_ambient.wav"),
            os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "assets", "audio", "birds_ambient.wav"),
            "assets/audio/birds_ambient.wav"
        ]
        target = None
        for p in candidate_paths:
            if os.path.exists(p):
                target = p
                break
        if not target:
            target = os.path.join(os.getcwd(), "assets", "audio", "birds_ambient.wav")
            try:
                generate_birds_ambient_wav(target)
            except Exception:
                target = None

        if target and os.path.exists(target):
            self.play_bgm(target, loop=loop)
        else:
            self.play_sequence(self.presets["BIRDS"])


def generate_birds_ambient_wav(file_path: str, duration: float = 10.0) -> str:
    """Synthesizes a realistic looping songbird ambient audio WAV with soft breeze."""
    os.makedirs(os.path.dirname(os.path.abspath(file_path)), exist_ok=True)
    sample_rate = 44100
    num_samples = int(sample_rate * duration)
    audio = [0.0] * num_samples
    rnd = random.Random(1337)

    def add_chirp(start_time, f_start, f_end, dur, mod_freq=0, mod_amp=0, vol=0.35):
        start_idx = int(start_time * sample_rate)
        chirp_samples = int(dur * sample_rate)
        for i in range(chirp_samples):
            if start_idx + i >= num_samples:
                break
            t = i / sample_rate
            env = math.sin(math.pi * (i / chirp_samples)) ** 1.5
            f = f_start + (f_end - f_start) * (t / dur)
            if mod_freq > 0:
                f += mod_amp * math.sin(2 * math.pi * mod_freq * t)
            phase = 2 * math.pi * f * t
            val = math.sin(phase) * env * vol
            val += math.sin(phase * 2.0) * env * (vol * 0.15)
            audio[start_idx + i] += val

    chirps = [
        (0.3, 2600, 3800, 0.09, 30, 250, 0.32),
        (0.48, 3800, 4900, 0.13, 40, 350, 0.38),
        (0.68, 4900, 3100, 0.15, 25, 280, 0.30),
        (1.5, 3300, 4200, 0.08, 35, 180, 0.28),
        (1.65, 4200, 4700, 0.11, 40, 220, 0.32),
        (2.4, 2900, 3500, 0.07, 20, 150, 0.25),
        (3.1, 2700, 3900, 0.10, 30, 200, 0.35),
        (3.28, 3900, 4600, 0.12, 35, 250, 0.40),
        (3.48, 4600, 3200, 0.16, 25, 300, 0.30),
        (4.5, 4200, 5400, 0.08, 50, 450, 0.34),
        (4.65, 5300, 3900, 0.13, 45, 380, 0.36),
        (5.8, 3000, 4400, 0.10, 25, 220, 0.30),
        (6.0, 4400, 4900, 0.09, 30, 240, 0.34),
        (6.18, 4800, 3400, 0.17, 20, 270, 0.32),
        (7.2, 3400, 4300, 0.09, 30, 200, 0.28),
        (7.38, 4300, 4800, 0.11, 35, 250, 0.32),
        (8.2, 2800, 3700, 0.08, 20, 180, 0.26),
        (8.8, 3900, 5100, 0.12, 40, 320, 0.35),
        (9.0, 5000, 3700, 0.15, 30, 280, 0.30)
    ]
    for c in chirps:
        add_chirp(*c)

    # Soft breeze
    pink = 0.0
    for i in range(num_samples):
        white = (rnd.random() * 2.0 - 1.0) * 0.015
        pink = pink * 0.96 + white * 0.04
        audio[i] += pink

    with wave.open(file_path, 'wb') as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        for sample in audio:
            val = max(-1.0, min(1.0, sample))
            wav_file.writeframes(struct.pack('<h', int(val * 32767.0)))

    return file_path
