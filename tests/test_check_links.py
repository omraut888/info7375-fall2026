"""tools/check_links.py must fail closed: wrong quotes, missing quotes and
links it cannot parse all fail (FRICTIONAL.md entry 12)."""
import importlib.util
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_links", ROOT / "tools/check_links.py")
CL = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CL)


def run(md, target_text='He said "fictional": true here.'):
    d = Path(tempfile.mkdtemp())
    (d / "t.txt").write_text(target_text)
    (d / "a.md").write_text(md)
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = CL.main([str(d / "a.md")])
    return code, buf.getvalue()


class Fails(unittest.TestCase):
    def test_good_quote_with_escaped_quotes_passes(self):
        self.assertEqual(run('[x](t.txt "quote: \\"fictional\\": true")')[0], 0)

    def test_wrong_quote_fails(self):
        self.assertEqual(run('[x](t.txt "quote: fictional: false")')[0], 1)

    def test_missing_quote_fails(self):
        self.assertEqual(run('[x](t.txt)')[0], 1)

    def test_unparseable_link_is_not_skipped(self):
        code, out = run('[x](t.txt "quote: unterminated)')
        self.assertEqual(code, 1)
        self.assertIn("unparsed link", out)

    def test_missing_target_and_external_fail(self):
        self.assertEqual(run('[x](nope.txt "quote: a")')[0], 1)
        self.assertEqual(run('[x](https://example.invalid "quote: a")')[0], 1)
