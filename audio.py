import os
import random
import subprocess
from pathlib import Path
from config import SOUNDS_DIR

class SoundEngine:
    def __init__(self, sounds_dir=SOUNDS_DIR):
        self.sounds_dir = Path(sounds_dir)
        self.volume = 75  # 0 to 100
        self.enabled = True
        self.current_profile = "cherrymx-blue"
        self.last_variation = None
        self.active_procs = []
        self._cache = {}
        self._load_cache()

    def _load_cache(self):
        """Pre-scan and cache audio files for all profiles to avoid filesystem overhead during typing."""
        self._cache.clear()
        if not self.sounds_dir.exists():
            return

        for p_dir in self.sounds_dir.iterdir():
            if not p_dir.is_dir():
                continue
            
            p_name = p_dir.name
            # Numeric variations (1.wav, 2.wav, etc.)
            variations = sorted(
                [f for f in p_dir.glob("*.wav") if f.stem.isdigit()],
                key=lambda x: int(x.stem)
            )
            
            # Special keys
            space_file = p_dir / "space.wav"
            enter_file = p_dir / "enter.wav"
            backspace_file = p_dir / "backspace.wav"
            press_file = p_dir / "press.wav"

            # Fallbacks
            if not variations and press_file.exists():
                variations = [press_file]

            self._cache[p_name] = {
                "variations": variations,
                "space": space_file if space_file.exists() else (variations[0] if variations else None),
                "enter": enter_file if enter_file.exists() else (variations[-1] if variations else None),
                "backspace": backspace_file if backspace_file.exists() else (variations[min(1, len(variations)-1)] if variations else None),
                "press": press_file if press_file.exists() else (variations[0] if variations else None),
            }

    def set_volume(self, volume: int):
        self.volume = max(0, min(100, volume))

    def set_enabled(self, enabled: bool):
        self.enabled = bool(enabled)
        if not self.enabled:
            # Immediately silence any currently active audio processes
            for p in self.active_procs:
                try:
                    p.kill()
                except Exception:
                    pass
            self.active_procs.clear()

    def set_profile(self, profile: str):
        self.current_profile = profile
        self.last_variation = None

    def play_key(self, key_type: str = "press"):
        if not self.enabled or self.volume <= 0:
            return

        profile_data = self._cache.get(self.current_profile)
        if not profile_data:
            # Try reloading cache if profile was added dynamically
            self._load_cache()
            profile_data = self._cache.get(self.current_profile)
            if not profile_data:
                return

        # Determine target sound file
        target_file = None
        if key_type == "space":
            target_file = profile_data["space"]
        elif key_type == "enter":
            target_file = profile_data["enter"]
        elif key_type == "backspace":
            target_file = profile_data["backspace"]

        if not target_file:
            variations = profile_data["variations"]
            if not variations:
                target_file = profile_data.get("press")
            elif len(variations) == 1:
                target_file = variations[0]
            else:
                # Anti-machine-gun selection: pick a variation different from the last one
                pool = [v for v in variations if v != self.last_variation]
                target_file = random.choice(pool) if pool else random.choice(variations)
                self.last_variation = target_file

        if not target_file or not target_file.exists():
            return

        # Clean up reaped child processes to prevent zombies and monitor concurrency
        self.active_procs = [p for p in self.active_procs if p.poll() is None]
        if len(self.active_procs) >= 6:
            # Bound polyphony to prevent audio buffer saturation / popping
            try:
                oldest = self.active_procs.pop(0)
                oldest.kill()
            except Exception:
                pass

        pa_vol = int((self.volume / 100.0) * 65536)

        try:
            p = subprocess.Popen(
                ["paplay", f"--volume={pa_vol}", str(target_file)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True
            )
            self.active_procs.append(p)
        except Exception:
            try:
                p = subprocess.Popen(
                    ["pw-play", f"--volume={self.volume / 100.0}", str(target_file)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True
                )
                self.active_procs.append(p)
            except Exception:
                pass
