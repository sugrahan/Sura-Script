"""
Asynchronous Non-Blocking Input Listener Engine for SuraScript.
Captures keyboard events continuously on a background thread without blocking the game loop.
"""

import sys
import os
import threading
import time
from collections import deque
from typing import Optional, Callable, Dict, Set, List

try:
    import msvcrt
    IS_WINDOWS = True
except ImportError:
    IS_WINDOWS = False
    import select
    import termios
    import tty


class InputEngine:
    """
    Non-blocking Input Listener.
    Monitors keyboard input in a daemon thread and pushes normalized keys to a thread-safe queue.
    """

    def __init__(self):
        self.key_queue: deque = deque(maxlen=64)
        self.pressed_keys_current_frame: Set[str] = set()
        self.bindings: Dict[str, Callable] = {}
        self.running: bool = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        # Key normalization table for Windows extended keys (0x00 or 0xe0 prefix)
        self._win_extended_keys = {
            'H': 'UP',
            'P': 'DOWN',
            'K': 'LEFT',
            'M': 'RIGHT',
            'G': 'HOME',
            'O': 'END',
            'I': 'PAGEUP',
            'Q': 'PAGEDOWN',
            'S': 'DELETE',
            ';': 'F1',
            '<': 'F2',
            '=': 'F3',
            '>': 'F4',
            '?': 'F5',
            '@': 'F6',
            'A': 'F7',
            'B': 'F8',
            'C': 'F9',
            'D': 'F10',
        }

    def start(self):
        """Start non-blocking input listener thread."""
        if self.running:
            return
        self.running = True
        self._thread = threading.Thread(target=self._listener_loop, daemon=True)
        self._thread.start()

    def stop(self):
        """Stop non-blocking input listener thread."""
        self.running = False

    def _listener_loop(self):
        """Background thread loop polling keys without blocking main thread."""
        while self.running:
            try:
                if IS_WINDOWS:
                    if msvcrt.kbhit():
                        ch = msvcrt.getwch()
                        if ch in ('\x00', '\xe0'):
                            # Extended key prefix
                            ch2 = msvcrt.getwch()
                            key = self._win_extended_keys.get(ch2, f"EXT_{ord(ch2)}")
                        elif ch == '\r':
                            key = 'ENTER'
                        elif ch == '\x1b':
                            key = 'ESCAPE'
                        elif ch == ' ':
                            key = 'SPACE'
                        elif ch == '\t':
                            key = 'TAB'
                        elif ch == '\x08':
                            key = 'BACKSPACE'
                        else:
                            key = ch.lower()

                        with self._lock:
                            self.key_queue.append(key)
                    else:
                        time.sleep(0.005)
                else:
                    # POSIX implementation using select
                    dr, _, _ = select.select([sys.stdin], [], [], 0.01)
                    if dr:
                        ch = sys.stdin.read(1)
                        if ch == '\x1b':
                            # Check escape sequence
                            seq = sys.stdin.read(2)
                            if seq == '[A':
                                key = 'UP'
                            elif seq == '[B':
                                key = 'DOWN'
                            elif seq == '[D':
                                key = 'LEFT'
                            elif seq == '[C':
                                key = 'RIGHT'
                            else:
                                key = 'ESCAPE'
                        elif ch in ('\n', '\r'):
                            key = 'ENTER'
                        elif ch == ' ':
                            key = 'SPACE'
                        else:
                            key = ch.lower()

                        with self._lock:
                            self.key_queue.append(key)
                    else:
                        time.sleep(0.005)
            except Exception:
                time.sleep(0.01)

    def update(self):
        """
        Called once per game tick.
        Drains newly arrived keys into the current frame's pressed set and triggers bindings.
        """
        self.pressed_keys_current_frame.clear()
        with self._lock:
            while self.key_queue:
                k = self.key_queue.popleft()
                self.pressed_keys_current_frame.add(k)
                # Check direct or lowercase bindings
                callback = self.bindings.get(k) or self.bindings.get(k.lower()) or self.bindings.get(k.upper())
                if callback:
                    try:
                        callback(k)
                    except Exception as e:
                        print(f"[InputEngine Error] Binding '{k}': {e}", file=sys.stderr)

    def is_key_pressed(self, key_name: str) -> bool:
        """Check if a specific key was pressed in the current frame."""
        k = key_name.lower()
        if k in self.pressed_keys_current_frame or key_name.upper() in self.pressed_keys_current_frame:
            return True
        return False

    def poll_key(self) -> Optional[str]:
        """Pop and return the earliest pressed key from the queue, or None."""
        with self._lock:
            if self.key_queue:
                return self.key_queue.popleft()
        return None

    def get_pressed_keys(self) -> List[str]:
        """Return list of all keys pressed during current frame."""
        return list(self.pressed_keys_current_frame)

    def bind_action(self, key: str, action: Callable):
        """Bind a key name (e.g. 'w', 'UP', 'SPACE') to a callable action."""
        self.bindings[key.lower()] = action
        self.bindings[key.upper()] = action

    def unbind_action(self, key: str):
        """Remove binding for a given key."""
        self.bindings.pop(key.lower(), None)
        self.bindings.pop(key.upper(), None)

    def clear(self):
        """Flush the input queue."""
        with self._lock:
            self.key_queue.clear()
            self.pressed_keys_current_frame.clear()
