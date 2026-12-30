"""A Blu-ray player without a screen: drives a disc's menus through libbluray like a remote control.

Needs libbluray.so.2.
"""
import ctypes as C
import time

NAMES = {1: "ERROR", 2: "READ_ERROR", 3: "ENCRYPTED", 5: "TITLE", 6: "PLAYLIST", 8: "CHAPTER", 10: "END",
         11: "AUDIO", 13: "SUBTITLE", 17: "SUBTITLE_ON", 25: "STILL", 30: "MENU"}
KEYS = {"up": 12, "down": 13, "left": 14, "right": 15, "ok": 16, "menu": 10}


class Event(C.Structure):
    _fields_ = [("event", C.c_uint32), ("param", C.c_uint32)]


lib = C.CDLL("libbluray.so.2")
OVERLAY = C.CFUNCTYPE(None, C.c_void_p, C.c_void_p)
for name, res, args in (("bd_open", C.c_void_p, [C.c_char_p, C.c_char_p]),
                        ("bd_register_overlay_proc", None, [C.c_void_p, C.c_void_p, OVERLAY]),
                        ("bd_play", C.c_int, [C.c_void_p]),
                        ("bd_read_ext", C.c_int, [C.c_void_p, C.c_char_p, C.c_int, C.POINTER(Event)]),
                        ("bd_get_event", C.c_int, [C.c_void_p, C.POINTER(Event)]),
                        ("bd_user_input", C.c_int, [C.c_void_p, C.c_int64, C.c_uint32]),
                        ("bd_seek_time", C.c_int64, [C.c_void_p, C.c_uint64]),
                        ("bd_tell_time", C.c_uint64, [C.c_void_p]), ("bd_close", None, [C.c_void_p])):
    getattr(lib, name).restype, getattr(lib, name).argtypes = res, args


class Player:
    def __init__(self, path):
        self.bd = lib.bd_open(str(path).encode(), None)
        assert self.bd, "the disc does not open"
        self.drawn, self.state = 0, {}
        self.proc = OVERLAY(self._overlay)
        lib.bd_register_overlay_proc(self.bd, None, self.proc)
        assert lib.bd_play(self.bd), "the disc does not play"
        self.buf = C.create_string_buffer(6144 * 16)

    def _overlay(self, _handle, _overlay):
        self.drawn += 1

    def run(self, seconds=0.5, until=None):
        """Play for a while, or until playlist `until` starts; `state` keeps the last value of each event."""
        end, event = time.monotonic() + (8 if until else seconds), Event()
        while time.monotonic() < end:
            n = lib.bd_read_ext(self.bd, self.buf, 6144, C.byref(event))
            assert n >= 0, "read failed"
            while True:
                name = NAMES.get(event.event)
                assert name not in ("ERROR", "READ_ERROR", "ENCRYPTED"), (name, event.param)
                if name:
                    self.state[name] = event.param
                    if until and name == "PLAYLIST" and event.param == until:
                        end, until = time.monotonic() + 0.15, None
                if not lib.bd_get_event(self.bd, C.byref(event)):
                    break
            time.sleep(0.0004 if n else 0.003)      # some ten times faster than a real player
        assert not until, f"wanted playlist {until}, got {self.state}"
        return self.state

    def press(self, *keys, until=None, seconds=0.3):
        for k in keys[:-1]:
            lib.bd_user_input(self.bd, -1, KEYS[k])
            self.run(0.15)
        lib.bd_user_input(self.bd, -1, KEYS[keys[-1]])
        return self.run(seconds, until)

    def end(self):
        """Go to just before the end of what is playing."""
        lib.bd_seek_time(self.bd, 1 << 40)

    def close(self):
        lib.bd_close(self.bd)
