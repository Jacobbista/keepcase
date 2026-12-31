"""What is answered when looking for a newer version."""
import io
import json
import unittest
import urllib.error
from unittest import mock

from common import server


class Look(unittest.TestCase):
    def ask(self, **answer):
        with mock.patch.object(server.update.urllib.request, "urlopen", **answer):
            return server.ask_update({})

    def refused(self, code):
        return self.ask(side_effect=urllib.error.HTTPError("https://example.org", code, "", {}, io.BytesIO()))

    def released(self, tag):
        return self.ask(return_value=io.BytesIO(json.dumps({"tag_name": tag, "assets": []}).encode()))

    def test_no_official_release_is_up_to_date(self):
        self.assertFalse(self.refused(404).get("offline"))
        self.assertIsNone(server.NEWS["found"])

    def test_other_refusals_are_not_up_to_date(self):
        self.assertTrue(self.refused(403)["offline"])

    def test_newer_and_same_version(self):
        self.released("v99.0")
        self.assertEqual(server.NEWS["found"]["version"], "99.0")
        self.released("v" + server.VERSION)
        self.assertIsNone(server.NEWS["found"])


if __name__ == "__main__":
    unittest.main()
