import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import trial


class Trial(unittest.TestCase):
    def test_preview(self):
        with patch.object(trial, "send") as send, patch.object(sys, "argv", ["trial.py", "M10087"]):
            with contextlib.redirect_stdout(io.StringIO()) as stream:
                self.assertEqual(trial.main(), 0)
            send.assert_not_called()
            self.assertIn("SM46", stream.getvalue())
            self.assertNotIn("Code Interpreter", stream.getvalue())
            self.assertNotIn("OpenAI", stream.getvalue())
            self.assertNotIn("assessments.csv", stream.getvalue())

    def test_user_input(self):
        with self.assertRaises(ValueError):
            trial.prepare("P10068", [])
        with tempfile.TemporaryDirectory() as temp:
            f = Path(temp) / "input.csv"
            f.write_text("id,value\na,1\n", encoding="utf-8")
            data = trial.prepare("P10068", [f])
            self.assertEqual(data["records"], {"input.csv": f.read_bytes().decode("utf-8")})
            self.assertEqual(set(data), {"doi", "case", "question", "records"})
            f.write_bytes(b"x" * (trial.LIMIT + 1))
            with self.assertRaises(ValueError):
                trial.prepare("P10068", [f])

    def test_missing_trace(self):
        output = [{"type": "message", "content": [{"type": "output_text", "text": "0.58"}]}]
        self.assertFalse(trial.extract({"output": output})["execution_trace_present"])

    def test_transport(self):
        call = dict(type="code_interpreter_call", code="print(1)", status="completed",
                    outputs=[{"type": "logs", "logs": "1"}])
        reply = dict(type="message", content=[{"type": "output_text", "text": "test"}])
        response = dict(model="test", status="completed", output=[call, reply])
        with tempfile.TemporaryDirectory() as temp, patch("http.client.HTTPSConnection") as connection:
            path = Path(temp) / "trial.json"
            conn = connection.return_value
            raw = io.BytesIO(json.dumps(response).encode())
            raw.status = 200
            conn.getresponse.return_value = raw
            argv = ["trial.py", "R30075", "--send", "--model", "test", "--out", str(path)]
            with patch.dict(os.environ, OPENAI_API_KEY="temporary-test-value"), patch.object(sys, "argv", argv):
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(trial.main(), 0)
                with self.assertRaises(FileExistsError):
                    trial.main()
            conn.request.assert_called_once()
            self.assertEqual(conn.request.call_args.args, ("POST", "/v1/responses"))
            payload = json.loads(conn.request.call_args.kwargs["body"])
            self.assertFalse(payload["store"])
            self.assertEqual(payload["tools"][0]["type"], "code_interpreter")
            self.assertIn("S-TS1III", payload["input"])
            report = path.read_text(encoding="utf-8")
            self.assertTrue(json.loads(report)["execution_trace_present"])
            for text in (report, json.dumps(payload)):
                self.assertNotIn("temporary-test-value", text)


if __name__ == "__main__":
    unittest.main()
