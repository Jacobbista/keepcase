"""The interface says the same things in every language."""
import json
import subprocess
import unittest

from common import APP

# text.js is made for a browser: node runs it and tells the shape of each language's texts
SHAPES = """
const shape = (x) => Array.isArray(x) ? x.map(shape) : x && typeof x == "object" ?
  Object.fromEntries(Object.entries(x).map(([k, v]) => [k, shape(v)])) : typeof x;
const source = require("fs").readFileSync(process.argv[1], "utf8");
console.log(JSON.stringify(shape(require("vm").runInNewContext(source + "\\n;T"))));
"""


def flat(x, at=""):
    """{"err.space": "string", "steps.0": "string", ...}"""
    if not isinstance(x, (dict, list)):
        return {at: x}
    items = x.items() if isinstance(x, dict) else enumerate(x)
    return {k: v for name, inner in items for k, v in flat(inner, f"{at}.{name}".lstrip(".")).items()}


class Texts(unittest.TestCase):
    def test_same_in_both_languages(self):
        out = subprocess.run(["node", "-e", SHAPES, str(APP / "ui" / "text.js")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(out.returncode, 0, out.stderr)
        texts = json.loads(out.stdout)
        self.assertEqual(set(texts), {"en", "it"})
        self.assertGreater(len(flat(texts["en"])), 100)
        self.assertEqual(flat(texts["en"]), flat(texts["it"]))


if __name__ == "__main__":
    unittest.main()
