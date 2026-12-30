"""Projects are saved, opened again and forgotten."""
import unittest
from unittest import mock

from common import film, server

STATE = {"film": "abc123", "extras": [], "file": {}, "title": "Città & co", "step": 2}


class Projects(unittest.TestCase):
    def setUp(self):
        info = film()
        entry = {"path": info["path"], "kind": "film", "info": info, "subs": [], "out": {"id": "abc123", "name": "film.mkv", "scenes": [2]}}
        for change in (mock.patch.dict(server.FILES, {"abc123": entry}, clear=True), mock.patch.object(server, "CURRENT", None),
                       mock.patch.object(server, "cover")):     # (its picture would need a real film)
            change.start()
            self.addCleanup(change.stop)

    def test_round_trip(self):
        server.ask_keep({"id": "project1", "state": STATE})
        server.ask_leave({})
        self.assertEqual(server.ask_kept({}), {"none": True})
        self.assertEqual([(p["id"], p["title"]) for p in server.ask_projects({})["projects"]], [("project1", STATE["title"])])
        back = server.ask_kept({"open": "project1"})
        self.assertEqual(back["state"], STATE)
        self.assertEqual(back["files"]["abc123"]["name"], "film.mkv")
        self.assertEqual(back["lost"], 0)
        server.ask_forget({"id": "project1"})
        self.assertEqual(server.ask_projects({})["projects"], [])

    def test_bad_names(self):
        for name in ("../prefs", "a/b/c/d", "short", "UPPERCASE", "with.dot", "project1\n", "", None, "x" * 21):
            for ask in (lambda q: server.ask_keep({**q, "state": STATE}), server.ask_forget):
                with self.subTest(name), self.assertRaises(server.media.MediaError):
                    ask({"id": name})
        with self.assertRaises(server.media.MediaError):
            server.ask_kept({"open": "../prefs"})


if __name__ == "__main__":
    unittest.main()
