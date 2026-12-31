"""ask.py against a small fake llama-server."""
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1] / "eval"))
import ask

QS = [{"id": i, "cat": "til", "q": f"savol {i}"} for i in (1, 2, 3)]


class Server(BaseHTTPRequestHandler):
    asked, fail = [], 0

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if Server.fail:
            Server.fail -= 1
            self.send_error(503)
            return
        q = body["messages"][1]["content"]
        Server.asked.append(q)
        data = json.dumps({"choices": [{"message": {"content": f" javob: {q} "}, "finish_reason": "stop"}],
                           "usage": {"completion_tokens": 10}, "timings": {"predicted_ms": 100}}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


class Ask(unittest.TestCase):
    def setUp(self):
        Server.asked, Server.fail = [], 0
        self.server = HTTPServer(("127.0.0.1", 0), Server)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1/chat/completions"
        self.dir = tempfile.TemporaryDirectory()
        self.out = Path(self.dir.name) / "answers-x.jsonl"
        p = mock.patch.object(ask.time, "sleep")
        p.start()
        self.addCleanup(p.stop)

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.dir.cleanup()

    def lines(self):
        return [json.loads(line) for line in self.out.read_text(encoding="utf-8").splitlines()]

    def test_answers_are_saved(self):
        res = ask.run(QS, self.out, self.url)
        self.assertEqual(self.lines(), res)
        self.assertEqual(res[0]["a"], "javob: savol 1")
        self.assertIn("3 savol, 30 token, generatsiya 100 tok/s", ask.summary("x", res))

    def test_short_failure_is_tried_again(self):
        Server.fail = 2
        self.assertEqual(len(ask.run(QS, self.out, self.url)), 3)

    def test_stopped_test_goes_on(self):
        ask.run(QS[:2], self.out, self.url)
        Server.fail = ask.TRIES
        with self.assertRaises(OSError):
            ask.run(QS, self.out, self.url, resume=True)
        self.assertEqual(len(self.lines()), 2)  # nothing is lost
        res = ask.run(QS, self.out, self.url, resume=True)
        self.assertEqual([r["id"] for r in res], [1, 2, 3])
        self.assertEqual(Server.asked, ["savol 1", "savol 2", "savol 3"])

    def test_without_resume_it_starts_again(self):
        ask.run(QS, self.out, self.url)
        ask.run(QS[:1], self.out, self.url)
        self.assertEqual(len(self.lines()), 1)


if __name__ == "__main__":
    unittest.main()
