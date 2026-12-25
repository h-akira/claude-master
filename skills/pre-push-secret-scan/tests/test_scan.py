import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/scan_unpushed.py"
TOKEN = "ghp_" + "Q" * 36


class ScannerTest(unittest.TestCase):
  def setUp(self):
    temp = tempfile.TemporaryDirectory()
    self.addCleanup(temp.cleanup)
    self.repo = Path(temp.name)
    self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    self.git("init", "-b", "main")
    self.git("config", "user.name", "Tester")
    self.git("config", "user.email", "test@example.org")

  def git(self, *args):
    subprocess.run(["git", *args], cwd=self.repo, env=self.env, check=True, capture_output=True)

  def commit(self, msg="safe"):
    self.git("add", ".")
    self.git("commit", "--allow-empty", "-m", msg)

  def scan(self, *args, code=1):
    result = subprocess.run([sys.executable, str(SCRIPT), *args], env=self.env,
                            cwd=self.repo, capture_output=True, text=True, timeout=15)
    self.assertEqual(result.returncode, code, result.stderr)
    return result.stdout

  def findings(self, *args):
    return json.loads(self.scan("--json", *args))["findings"]

  def test_reports(self):
    (self.repo / "file").write_text(TOKEN + " 123456789012")
    self.commit(TOKEN + "\n\n" + TOKEN)
    for args in [(), ("--json",)]:
      with self.subTest(args=args):
        self.assertNotIn(TOKEN, self.scan(*args))

  def test_body_lines(self):
    self.commit("safe\n\n123456789012\n234567890123")
    self.assertEqual([f["line"] for f in self.findings()], [3, 4])

  def test_merge(self):
    self.commit()
    self.git("checkout", "-b", "side")
    self.commit()
    self.git("checkout", "main")
    self.git("merge", "--no-ff", "--no-commit", "side")
    (self.repo / ".env").write_text(TOKEN)
    self.commit(TOKEN)
    hits = self.findings("--base", "HEAD^")
    self.assertEqual({f["path"] for f in hits if f["rule"] == "github-token"},
                     {"<commit message>", ".env"})
    self.assertIn("path:dotenv", [f["rule"] for f in hits])

  def test_json_and_long_lines(self):
    value = "aB98zY7dV6w"
    (self.repo / "config.json").write_text(json.dumps({"password": value}))
    self.commit("x" * 10000 + " " + TOKEN)
    hits = self.findings()
    self.assertNotIn(value, str(hits))
    self.assertEqual({f["rule"] for f in hits}, {"generic-secret-assignment", "github-token"})

  def test_limit(self):
    self.commit(TOKEN)
    for limit in ("0", "-1"):
      self.scan("--limit", limit, code=2)

  def test_identity(self):
    self.git("config", "user.email", "person@private.invalid.local")
    self.commit()
    self.assertEqual({f["path"] for f in self.findings()}, {"<author>", "<committer>"})

  def test_extra_rules(self):
    (self.repo / ".envrc").write_text("Bearer " + "z"*24)
    (self.repo / "a.tfvars.json").write_text("glpat-" + "a"*20)
    self.commit("https://discord.com/api/webhooks/1234/" + "a"*40)
    rules = {f["rule"] for f in self.findings()}
    self.assertTrue({"path:dotenv", "path:terraform-vars", "bearer-token", "gitlab-token",
                     "discord-webhook"} <= rules)

  def test_remote_scope(self):
    self.commit()
    self.git("remote", "add", "public", ".")
    self.git("remote", "add", "private", ".")
    self.git("update-ref", "refs/remotes/public/main", "HEAD")
    self.commit(TOKEN)
    self.git("update-ref", "refs/remotes/private/main", "HEAD")
    self.assertIn("--base", self.scan(code=0))
    self.assertEqual(len(self.findings("--base", "public/main")), 1)

  def test_merge_does_not_repeat_unchanged_side_file(self):
    self.commit()
    self.git("checkout", "-b", "side")
    (self.repo / "file").write_text(TOKEN)
    self.commit()
    self.git("checkout", "main")
    self.git("merge", "--no-ff", "-m", "merge", "side")
    self.assertEqual(len(self.findings()), 1)

  def test_quoted_and_database_credentials(self):
    self.commit('{"password": "a b c d e f g h"}\n\npostgres://:two:parts@localhost/db')
    self.assertEqual({f["rule"] for f in self.findings()},
                     {"generic-secret-assignment", "basic-auth-url"})

  def test_token_in_filename(self):
    (self.repo / (TOKEN + ".key")).write_text(TOKEN)
    self.commit()
    self.assertNotIn(TOKEN, self.scan("--json"))

  def test_patch_header_like_content(self):
    (self.repo / "file").write_text("++ " + TOKEN)
    self.commit()
    self.assertEqual(self.findings()[0]["path"], "file")

  def test_empty_destination(self):
    self.commit(TOKEN)
    self.git("remote", "add", "private", ".")
    self.git("update-ref", "refs/remotes/private/main", "HEAD")
    self.scan(code=0)
    self.assertEqual(len(self.findings("--all-history")), 1)
    self.scan("--all-history", "--base", "HEAD", code=2)

  def test_short_url_password(self):
    self.commit("postgres://user:QzX@db")
    self.assertNotIn("QzX", self.scan("--json"))
