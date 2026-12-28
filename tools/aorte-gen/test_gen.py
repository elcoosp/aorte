#!/usr/bin/env python3
"""Self-check for tools/aorte-gen against the committed goldens."""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

CASES = [
    ("examples/greet/main.blood", "Greet", "examples/greet/fast.blood"),
    ("examples/config-layered/main.blood", "Serve", "tools/aorte-gen/golden/config-layered-Serve.blood"),
    ("examples/todo/main.blood", "Todo", "tools/aorte-gen/golden/todo-Todo.blood"),
    ("examples/multicall/main.blood", "CallArgs", "tools/aorte-gen/golden/multicall-CallArgs.blood"),
    ("examples/orm/main.blood", "Cmd", "tools/aorte-gen/golden/orm-Cmd.blood"),
    ("tools/aorte-gen/testdata/types.blood", "Types", "tools/aorte-gen/golden/types-Types.blood"),
    ("tools/aorte-gen/testdata/types.blood", "Mode", "tools/aorte-gen/golden/types-Mode.blood"),
]


class GeneratorDrift(unittest.TestCase):
    def setUp(self):
        self._old = os.getcwd()
        os.chdir(ROOT)

    def tearDown(self):
        os.chdir(self._old)

    def test_generated_matches_committed(self):
        for source, name, golden in CASES:
            with self.subTest(source=source, name=name):
                got = gen.generate(source, name, None)
                want = (ROOT / golden).read_text(encoding="utf-8")
                self.assertEqual(got, want, "drift in %s" % golden)

    def test_string_defaults_escape(self):
        output = gen.generate("tools/aorte-gen/testdata/types.blood", "Types", None)
        self.assertIn('s.text(table, argv, "name") ?? "a\\"b\\\\c\\n"', output)


if __name__ == "__main__":
    unittest.main()
