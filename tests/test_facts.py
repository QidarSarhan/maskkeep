"""Every number in product.json `facts` must be true, and the demo output must be real."""
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(REPO, "tools"))
sys.path.insert(0, os.path.join(REPO, "skills", "maskkeep", "scripts"))
import build  # noqa: E402
import maskkeep  # noqa: E402

SCRIPT = os.path.join("skills", "maskkeep", "scripts", "maskkeep.py")
DEMO = ["mask", "examples/sample-input.txt"]


def _rd(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


class Facts(unittest.TestCase):
    def test_input_contract_evidence(self):
        evidence = build.load_sources(REPO)["product"]["evidence"]["input_contract"]
        self.assertEqual(evidence["max_input_bytes"], maskkeep.MAX_INPUT_BYTES)
        self.assertEqual(evidence["max_input_bytes"], 5 * 1024 * 1024)
        for phrase in ("INPUT '-' reads stdin", "Success exits 0",
                       "scan --fail-on-find exits 1", "guard exits 1",
                       "usage/input errors exit 2"):
            self.assertIn(phrase, evidence["detail"])
        for source in evidence["sources"]:
            self.assertTrue(os.path.isfile(os.path.join(REPO, source)), source)
        for command, data, expected in (
                (["scan", "-"], b"ordinary text", 0),
                (["scan", "-", "--fail-on-find"], b"fake@example.com", 1),
                (["guard", "-"], b"fake@example.com", 1),
                (["guard", "-"], b"ordinary text", 0),
                (["unknown"], b"", 2)):
            result = subprocess.run([sys.executable, "-I", SCRIPT] + command,
                                    cwd=REPO, input=data, capture_output=True)
            self.assertEqual(result.returncode, expected, result.stderr)

    def test_reported_python_scope_evidence(self):
        evidence = build.load_sources(REPO)["product"]["evidence"]["reported_test_scope"]
        reference = _rd(os.path.join(REPO, evidence["sources"][0]))
        skill = _rd(os.path.join(REPO, "skills", "maskkeep", "SKILL.md"))
        versions = "3.8, 3.10 and 3.13"
        for text in (evidence["detail"], reference, skill):
            self.assertIn(versions, text)
            for platform in ("3.10", "Windows", "macOS", "Linux"):
                self.assertIn(platform, text)
        workflow = _rd(os.path.join(REPO, evidence["sources"][1]))
        self.assertIn('python: ["3.8", "3.10", "3.13"]', workflow)
        self.assertIn("os: [ubuntu-latest, windows-latest]", workflow)
        self.assertEqual(workflow.count("os: macos-latest"), 2)
        self.assertIn("CI targets", skill)

    def test_numbers(self):
        facts = build.load_sources(REPO)["product"]["facts"]
        scripts = [f for f in os.listdir(os.path.join(REPO, "skills", "maskkeep", "scripts")) if f.endswith(".py")]
        self.assertEqual(facts["scripts"]["value"], len(scripts))
        self.assertEqual(facts["detectors"]["value"], len(maskkeep.DETECTORS))
        self.assertEqual(facts["dependencies"]["value"], 0)

    def test_every_detector_is_documented(self):
        self.assertEqual(set(maskkeep.DETECTORS), set(maskkeep.DOCS))
        self.assertEqual(set(maskkeep.DETECTORS), set(maskkeep.RISK))

    def test_demo_output_is_real(self):
        out = subprocess.run([sys.executable, "-I", SCRIPT] + DEMO, cwd=REPO, capture_output=True,
                             text=True, encoding="utf-8").stdout
        saved = _rd(os.path.join(REPO, "docs", "demo", "maskkeep-output.txt"))
        self.assertEqual(out.replace("\r\n", "\n"), saved)
        for readme in ("README.md", "README.ar.md"):
            block = _rd(os.path.join(REPO, readme)).split("```text\n")[1].split("```")[0]
            self.assertEqual(block.rstrip("\n"), saved.rstrip("\n"))

    def test_output_is_utf8_even_when_the_pipe_defaults_to_cp1252(self):
        code = ("import io, runpy, sys\n"
                "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='cp1252')\n"
                "sys.argv = %r\n"
                "try:\n    runpy.run_path(%r, run_name='__main__')\nexcept SystemExit:\n    pass\n"
                "sys.stdout.flush()\n")
        script = os.path.join(REPO, SCRIPT)
        out = subprocess.run([sys.executable, "-I", "-c", code % ([script] + DEMO, script)], cwd=REPO,
                             capture_output=True).stdout.decode("utf-8")
        self.assertIn("SECRET", out)


if __name__ == "__main__":
    unittest.main()
