"""The interface says the same things in every language."""
import json
import subprocess
import unittest

from common import APP
import menus                                        # noqa: E402

# these files are made for a browser: node runs them and tells the shape of each language's texts
SHAPES = """
const shape = (x) => Array.isArray(x) ? x.map(shape) : x && typeof x == "object" ?
  Object.fromEntries(Object.entries(x).map(([k, v]) => [k, shape(v)])) : typeof x;
const source = process.argv.slice(1).map((f) => require("fs").readFileSync(f, "utf8")).join("\\n");
console.log(JSON.stringify(shape(require("vm").runInNewContext(source + "\\n;T"))));
"""


def flat(x, at=""):
    """{"err.space": "string", "steps.0": "string", ...}"""
    if not isinstance(x, (dict, list)):
        return {at: x}
    items = x.items() if isinstance(x, dict) else enumerate(x)
    return {k: v for name, inner in items for k, v in flat(inner, f"{at}.{name}".lstrip(".")).items()}


class Texts(unittest.TestCase):
    def test_same_in_every_language(self):
        out = subprocess.run(["node", "-e", SHAPES, *map(str, sorted((APP / "ui").glob("text-*.js"), key=lambda f: f.stem != "text-en"))], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(out.returncode, 0, out.stderr)
        texts = json.loads(out.stdout)
        self.assertEqual(set(texts), set(menus.TEXT))
        self.assertGreater(len(flat(texts["en"])), 100)
        for lang in texts:
            with self.subTest(lang):
                self.assertEqual(flat(texts["en"]), flat(texts[lang]))

    def test_menus_in_every_language(self):
        for lang, text in menus.TEXT.items():
            with self.subTest(lang):
                self.assertEqual(set(text), set(menus.TEXT["en"]))
                self.assertEqual(set(menus.KIND[lang]), set(menus.KIND["en"]))
        self.assertEqual({len(names) for names in menus.NAMES.values()}, {len(menus.TEXT)})


if __name__ == "__main__":
    unittest.main()
