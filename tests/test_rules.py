"""What may be written on which disc."""
import unittest

from common import DISC, FOLDER, choices, film, server

GB = 10**9


class Plan(unittest.TestCase):
    def plan(self, seconds, room=0, bps=40_000_000):
        files = {"film": {"info": film(seconds=seconds, bps=bps), "subs": []}}
        return server.author.Project(choices("film", room=room), files).plan()

    def test_fits_the_room(self):
        for hours in (0.5, 2, 4):
            for room in (0, 23 * GB, 12 * GB):
                with self.subTest(hours=hours, room=room):
                    self.assertLessEqual(self.plan(hours * 3600, room)[1], room or server.author.CAPACITY)

    def test_smaller_disc_lowers_the_quality(self):
        self.assertLess(self.plan(7200, 12 * GB)[0][0], self.plan(7200)[0][0])

    def test_room_never_exceeds_one_layer(self):
        self.assertEqual(self.plan(14400, 100 * GB), self.plan(14400))

    def test_short_film_keeps_the_best_quality(self):
        self.assertEqual(self.plan(600)[0], [server.author.BEST])


class Discs(unittest.TestCase):
    def refused(self, code, drive, size=GB):
        with self.assertRaises(server.media.MediaError) as e:
            server.check_disc(drive, size)
        self.assertEqual(e.exception.code, code)

    def test_accepted(self):
        server.check_disc(DISC, GB)                 # a BD-RE is written again, blank or not
        server.check_disc({**DISC, "media": 0x12, "blank": True}, GB)

    def test_refused(self):
        self.refused("no_drive", None)
        self.refused("no_disc", {**DISC, "ok": False})
        self.refused("not_bluray", {**DISC, "media": 0x0A})
        self.refused("not_blank", {**DISC, "media": 0x12, "blank": False})

    def test_size(self):
        room = DISC["total"] * 2048
        server.check_disc(DISC, room)
        self.refused("too_big", DISC, room + 1)
        self.refused("too_big", {**DISC, "media": 0x12, "blank": True, "free": 1000}, 1000 * 2048 + 1)

    def test_same_disc(self):
        self.assertTrue(server.same_disc(DISC, dict(DISC)))
        self.assertTrue(server.same_disc(DISC, {**DISC, "speed": 1}))
        for key, value in (("media", 0x12), ("blank", True), ("label", "NEW"), ("held", 0), ("total", 1)):
            with self.subTest(key):
                self.assertFalse(server.same_disc(DISC, {**DISC, key: value}))
        self.assertFalse(server.same_disc(DISC, {}))


class Image(unittest.TestCase):
    def look(self, data):
        path = FOLDER / "some.iso"
        path.write_bytes(data)
        return server.ask_image({"chosen": server.offer(path)})

    def test_blu_ray(self):
        data = bytearray(64 * 2048)
        data[17 * 2048 + 1:17 * 2048 + 6] = b"NSR03"
        self.assertEqual(self.look(data)["size"], len(data))
        with self.assertRaises(server.media.MediaError):
            self.look(data + b"cut")                # not whole sectors

    def test_others(self):
        for mark in (b"NSR02", b"CD001"):           # a DVD, a CD
            data = bytearray(64 * 2048)
            data[17 * 2048 + 1:17 * 2048 + 6] = mark
            with self.subTest(mark), self.assertRaises(server.media.MediaError) as e:
                self.look(data)
            self.assertEqual(e.exception.code, "not_disc")


if __name__ == "__main__":
    unittest.main()
