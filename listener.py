import os
import select
import threading
import time
import evdev
from evdev import ecodes

class KeyboardListener(threading.Thread):
    def __init__(self, sound_engine):
        super().__init__(daemon=True)
        self.sound_engine = sound_engine
        self.running = True
        self.keyboards = []

    def refresh_keyboards(self):
        new_keyboards = []
        try:
            device_paths = evdev.list_devices()
            for path in device_paths:
                try:
                    dev = evdev.InputDevice(path)
                    caps = dev.capabilities()
                    if ecodes.EV_KEY in caps:
                        keys = caps[ecodes.EV_KEY]
                        # Look for alphanumeric / basic keyboard keys
                        if ecodes.KEY_A in keys and ecodes.KEY_SPACE in keys:
                            if "ydotool" not in dev.name.lower():
                                new_keyboards.append(dev)
                except Exception:
                    continue
        except Exception as e:
            print(f"Error enumerating devices: {e}")
        self.keyboards = new_keyboards

    def run(self):
        self.refresh_keyboards()
        last_refresh = time.time()

        while self.running:
            # Refresh devices list every 10 seconds for USB hotplugging
            if time.time() - last_refresh > 10:
                self.refresh_keyboards()
                last_refresh = time.time()

            if not self.keyboards:
                time.sleep(1)
                self.refresh_keyboards()
                continue

            try:
                # Poll input with 0.5s timeout so thread can exit or refresh
                r, _, _ = select.select(self.keyboards, [], [], 0.5)
                for dev in r:
                    try:
                        for event in dev.read():
                            if event.type == ecodes.EV_KEY and event.value == 1:  # Key down
                                self.handle_key(event.code)
                    except (OSError, IOError):
                        # Device disconnected or read error
                        self.refresh_keyboards()
                        break
            except Exception as e:
                time.sleep(0.1)

    def handle_key(self, code: int):
        if not self.sound_engine.enabled:
            return

        if code == ecodes.KEY_SPACE:
            key_type = "space"
        elif code in (ecodes.KEY_ENTER, ecodes.KEY_KPENTER):
            key_type = "enter"
        elif code == ecodes.KEY_BACKSPACE:
            key_type = "backspace"
        else:
            key_type = "press"

        self.sound_engine.play_key(key_type)

    def stop(self):
        self.running = False
