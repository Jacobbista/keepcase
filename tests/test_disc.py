"""From a film to the image of its disc, with the real ffmpeg."""
import subprocess
import unittest
from unittest import mock

from common import FOLDER, choices, server

SRT = "1\n00:00:02,000 --> 00:00:05,000\nHello\n\n2\n00:00:16,000 --> 00:00:19,000\nGoodbye\n"
INSIDE = ("BDMV", "index.bdmv", "MovieObject.bdmv", "PLAYLIST", "CLIPINF", "STREAM", "BACKUP")


def make_film(path):
    """20 seconds with two audio tracks and subtitles."""
    srt = path.with_suffix(".txt")                  # (a .srt would also be found beside the film)
    srt.write_text(SRT, encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24", "-f", "lavfi", "-i", "sine=440",
                    "-f", "lavfi", "-i", "sine=880", "-f", "srt", "-i", srt, "-map", "0", "-map", "1", "-map", "2", "-map", "3", "-t", "20",
                    "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "ac3", "-c:s", "srt", "-metadata:s:a:0", "language=eng",
                    "-metadata:s:a:1", "language=ita", "-metadata:s:s:0", "language=eng", path], check=True)


class Disc(unittest.TestCase):
    def test_film_to_image(self):
        source, iso, work = FOLDER / "film.mkv", FOLDER / "disc.iso", FOLDER / "job"
        work.mkdir()
        make_film(source)
        stages = []
        with mock.patch.dict(server.FILES, clear=True):
            film = server.add_file(str(source), "film")
            self.assertEqual([a["lang"] for a in film["info"]["audios"]], ["eng", "ita"])
            self.assertEqual(len(film["subs"]), 1)
            proj = server.author.Project(choices(film["id"], audios=[0, 1], subs=[0], test=True), server.FILES)
            size = server.author.build(server.media.Runner(), proj, server.pages_of(proj), iso, work, lambda stage, _: stages.append(stage))
        self.assertEqual(list(dict.fromkeys(stages)), ["prepare", "video", "menus", "image"])
        self.assertEqual(size, iso.stat().st_size)
        self.assertEqual(size % 2048, 0)
        # the program itself takes it as a disc
        self.assertEqual(server.ask_image({"chosen": server.offer(iso)})["size"], size)
        data = iso.read_bytes()
        for name in INSIDE:                         # (in the disc's file system a name is written as it is)
            self.assertIn(name.encode(), data, f"{name} is not on the disc")


if __name__ == "__main__":
    unittest.main()
