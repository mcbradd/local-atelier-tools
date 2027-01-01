"""Offline contract tests for the agent CLI. No service or model required."""
import base64
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

import atelier
from scripts import local_agent

MODEL = "synthetic:tiny"
DIGEST = "a" * 64
PATHS = ["tags", "show", "chat", "tags", "show"]


class LocalAgentTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.out = self.root / "run"
        self.brief = self.root / "brief.txt"
        self.brief.write_bytes(b"Review this")
        self.calls = []
        self.tag = {"name": MODEL, "digest": DIGEST}
        self.info = {"capabilities": ["completion"]}
        self.reply = {"proposal": "print('synthetic')", "checks": "Read the code"}
        self.result = {"model": MODEL, "done": True, "done_reason": "stop",
                       "prompt_eval_count": 42, "eval_count": 12,
                       "message": {"content": json.dumps(self.reply)}}
        self.responses = {}
        connection = patch("http.client.HTTPConnection")
        self.connection = connection.start()
        self.addCleanup(connection.stop)
        self.client = self.connection.return_value
        self.client.request.side_effect = self.capture
        self.client.getresponse.side_effect = self.respond

    def capture(self, method, path, data, headers):
        self.calls.append((method, path, data, headers))

    def respond(self):
        index = len(self.calls) - 1
        responses = [{"models": [self.tag]}, self.info, self.result,
                     {"models": [self.tag]}, self.info]
        value = self.responses.get(index, responses[index])
        if isinstance(value, Exception):
            raise value
        if isinstance(value, Mock):
            return value
        raw = value if isinstance(value, bytes) else json.dumps(value).encode()
        return Mock(status=200, read=io.BytesIO(raw).read)

    def invoke(self, *args, status=0, model=MODEL, digest=DIGEST):
        argv = ["atelier.py", "agent", "--model", model, "--digest", digest,
                "--brief", str(self.brief), "--out", str(self.out), *map(str, args)]
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", argv), redirect_stdout(stdout), redirect_stderr(stderr):
            if status:
                with self.assertRaises(SystemExit) as exit_info:
                    atelier.main()
                self.assertEqual(exit_info.exception.code, status)
                self.assertEqual(stdout.getvalue(), "")
            else:
                atelier.main()
                self.assertEqual(stderr.getvalue(), "")
                self.assertEqual(stdout.getvalue(), "Saved an unexecuted proposal in response.json\n")
        return stderr.getvalue()

    def check_paths(self, count, port=11439):
        self.assertEqual([call[1] for call in self.calls], ["/api/" + p for p in PATHS[:count]])
        self.assertEqual(self.connection.call_count, count)
        for call in self.connection.call_args_list:
            self.assertEqual(call.args, ("127.0.0.1", port))
        self.assertEqual(self.client.close.call_count, count)

    def fail_run(self, count, *args, error="ValueError", **kwargs):
        self.invoke(*args, status=1, **kwargs)
        self.check_paths(count)
        self.assertEqual(list(self.out.iterdir()), [self.out / "failure.json"])
        self.assertEqual(json.loads((self.out / "failure.json").read_bytes()), {"error": error})
        self.out = self.root / f"run-{len(list(self.root.iterdir()))}"
        self.calls.clear()
        self.connection.reset_mock()

    def test_cli_pins_model_and_saves_inert_data_even_with_proxies(self):
        marker = self.root / "executed"
        self.reply["proposal"] = f"open({str(marker)!r}, 'w').close()"
        self.result["message"]["content"] = json.dumps(self.reply)
        proxy = "http://proxy.invalid:3128"
        with patch.dict(os.environ, HTTP_PROXY=proxy, HTTPS_PROXY=proxy,
                        ALL_PROXY=proxy, NO_PROXY=""):
            self.invoke()
        self.check_paths(5)
        self.assertFalse(marker.exists())
        self.assertEqual(self.brief.read_bytes(), b"Review this")
        for method, path, data, headers in self.calls:
            self.assertEqual(headers, {"Content-Type": "application/json"})
            self.assertEqual(method, "GET" if path.endswith("tags") else "POST")
            if path.endswith("tags"):
                self.assertIsNone(data)
            elif path.endswith("show"):
                self.assertEqual(json.loads(data), {"model": MODEL})
        raw = self.calls[2][2]
        options = {"num_ctx": 8192, "num_predict": 2048, "seed": 42, "temperature": 0,
               "presence_penalty": 0, "repeat_penalty": 1.0}
        self.assertEqual(json.loads(raw), {
            "model": MODEL, "stream": False, "truncate": False, "keep_alive": 0,
            "options": options, "format": local_agent.SCHEMA,
            "messages": [{"role": "system", "content": local_agent.SYSTEM},
                         {"role": "user", "content": "Review this"}],
        })
        self.assertEqual(list(self.out.iterdir()), [self.out / "response.json"])
        record = json.loads((self.out / "response.json").read_bytes())
        self.assertGreaterEqual(record.pop("seconds"), 0)
        self.assertEqual(record, {
            "schema": 1, "model": MODEL, "digest": DIGEST, "options": options,
            "inputs": [{"bytes": 11, "sha256": hashlib.sha256(b"Review this").hexdigest()}],
            "request_sha256": hashlib.sha256(raw).hexdigest(),
            "prompt_eval_count": 42, "eval_count": 12, "eval_duration": None,
            "load_duration": None, "total_duration": None, **self.reply,
        })

    def test_ordered_snapshots_and_images_bind_original_bytes(self):
        self.info["capabilities"] += ["vision", "thinking"]
        inputs = [b"\xef\xbb\xbfReview this", "é\r\n".encode(), b'"second"\n',
                  b"\x89PNG\r\n\x1a\nfake", b"\xff\xd8\xfffake"]
        paths = [self.brief] + [self.root / str(i) for i in range(4)]
        for path, data in zip(paths, inputs):
            path.write_bytes(data)
        self.invoke("--warm", "--port", 12345, "--source", paths[1], "--source", paths[2],
                    "--image", paths[3], "--image", paths[4])
        self.check_paths(5, 12345)
        body = json.loads(self.calls[2][2])
        self.assertEqual(body["keep_alive"], "2m")
        self.assertIs(body["think"], False)
        self.assertEqual(body["messages"][1], {
            "role": "user",
            "content": 'Review this\nSource snapshots in order:\n["é\\r\\n", "\\"second\\"\\n"]',
            "images": [base64.b64encode(data).decode() for data in inputs[3:]],
        })
        record = json.loads((self.out / "response.json").read_bytes())
        self.assertEqual(record["inputs"], [
            {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()} for data in inputs
        ])

    def test_rejects_bad_inputs_before_http(self):
        for data, error in [(b"", "ValueError"), (b"\xff", "UnicodeDecodeError"),
                            (b"x" * 12001, "ValueError")]:
            self.brief.write_bytes(data)
            self.fail_run(0, error=error)
        self.brief.write_bytes(b"x" * 6001)
        self.fail_run(0, "--source", self.brief)
        self.fail_run(0, "--source", self.root)
        self.fail_run(0, "--image", self.brief)
        self.fail_run(0, *(["--source", self.brief] * 7))
        self.fail_run(0, *(["--image", self.brief] * 3))
        image = self.root / "image"
        image.write_bytes(b"\xff\xd8\xff" + b"x" * local_agent.LIMIT)
        self.fail_run(0, "--image", image)
        image.write_bytes(b"\xff\xd8\xff")
        self.fail_run(2, "--image", image)

    def test_refuses_remote_destinations_and_unpinned_names(self):
        for model in ["https://remote.invalid:1234", "host/name:tag", "a:cloud", "tiny"]:
            self.fail_run(0, model=model)
        for digest in [DIGEST[:12], DIGEST.upper(), "z" * 64]:
            self.fail_run(0, digest=digest)
        for port in [0, 1023, 65536]:
            self.fail_run(0, "--port", port)
        self.invoke("--host", "remote.invalid", status=2)
        self.check_paths(0)
        self.assertFalse(self.out.exists())

    def test_installed_model_and_digest_must_match_before_and_after_chat(self):
        for index in [0, 3]:
            for models in [[], [self.tag, self.tag], [dict(self.tag, name="synthetic:other")],
                           [dict(self.tag, digest="b" * 64)]]:
                self.responses[index] = {"models": models}
                self.fail_run(index + 1)
            self.responses.clear()
        for field in ["remote_host", "remote_model"]:
            for index in [0, 1, 3, 4]:
                remote = {field: "remote.invalid"}
                self.responses[index] = ({"models": [dict(self.tag, **remote)]}
                                         if index in (0, 3) else dict(self.info, **remote))
                self.fail_run(index + 1)
                self.responses.clear()

    def test_no_redirect_retry_or_unbounded_read(self):
        for index in range(5):
            redirect = Mock(status=307, getheader=Mock(return_value="https://remote.invalid"))
            self.responses[index] = redirect
            self.fail_run(index + 1)
            redirect.read.assert_not_called()
            self.responses.clear()
        self.responses[2] = TimeoutError("synthetic")
        self.fail_run(3, error="TimeoutError")
        self.responses[2] = Mock(status=503)
        self.fail_run(3)
        overflow = Mock(status=200, read=Mock(return_value=b"x" * (local_agent.LIMIT + 1)))
        self.responses[2] = overflow
        self.fail_run(3)
        overflow.read.assert_called_once_with(local_agent.LIMIT + 1)

    def test_rejects_incomplete_or_wrong_model_and_context_overflow(self):
        for change in [{"model": "synthetic:other"}, {"done": False}, {"done": 1},
                       {"done_reason": "length"}, {"prompt_eval_count": 0},
                       {"prompt_eval_count": 6144}, {"prompt_eval_count": True},
                       {"message": dict(self.result["message"], tool_calls=[{}])}]:
            self.responses[2] = dict(self.result, **change)
            self.fail_run(3)

    def test_rejects_invalid_reply_schema(self):
        for reply in [[], {}, {"proposal": "only"}, dict(self.reply, extra=True),
                      dict(self.reply, proposal="  "), dict(self.reply, checks=None)]:
            self.result["message"]["content"] = json.dumps(reply)
            self.fail_run(3)
        self.result["message"]["content"] = "truncated"
        self.fail_run(3, error="JSONDecodeError")

    def test_code_replies_are_inert_and_exclude_reasoning(self):
        self.info["capabilities"].append("thinking")
        self.result["message"] = {"content": "```js\nconst a = 1\n```", "thinking": "private"}
        self.invoke("--code", "--source", self.brief, "--think")
        body = json.loads(self.calls[2][2])
        self.assertNotIn("format", body)
        self.assertTrue(body["think"])
        self.assertIn("Review this", body["messages"][1]["content"])
        record = json.loads((self.out / "response.json").read_bytes())
        self.assertEqual(record["proposal"], "const a = 1")
        self.assertNotIn("private", json.dumps(record))

    def test_refuses_other_worktrees_and_network_paths(self):
        project = self.root / "another"
        project.mkdir()
        (project / ".git").write_text("gitdir: fixture")
        self.out = project / "subdirectory" / "run"
        self.invoke(status=2)
        self.assertFalse(self.out.exists())
        self.out = self.root / "private"
        # No actual network paths should reach resolution or an input file check.
        with patch.object(Path, "resolve", side_effect=AssertionError):
            with self.assertRaises(ValueError):
                local_agent.local_path(Path("//server.invalid/share/file"))
        self.invoke("--source", "//server.invalid/share/file", status=2)
        self.check_paths(0)

    def test_refuses_checkout_and_existing_directories(self):
        self.out = Path(atelier.__file__).parent / "scripts" / self.root.name
        self.invoke(status=2)
        self.assertFalse(self.out.exists())
        self.out = self.root / "existing"
        self.out.mkdir()
        sentinel = self.out / "response.json"
        sentinel.write_bytes(b"original")
        self.invoke(status=2)
        self.assertEqual(sentinel.read_bytes(), b"original")
        self.assertEqual(list(self.out.iterdir()), [sentinel])
        self.check_paths(0)


if __name__ == "__main__":
    unittest.main()
