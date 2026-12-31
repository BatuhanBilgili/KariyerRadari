import unittest
from unittest.mock import MagicMock, patch

from ai import gemini


def reply(ok=True, status=200, **body):
    return MagicMock(ok=ok, status_code=status, json=MagicMock(return_value=body))


class GeminiTest(unittest.TestCase):
    def generate(self, response):
        with patch.object(gemini.requests, "post", return_value=response) as self.post:
            return gemini.generate_text("soru", " anahtar ")

    def test_returns_text_without_thoughts(self):
        parts = [{"text": "düşünce", "thought": True}, {"text": "Öz"}, {"text": "et"}]
        text = self.generate(
            reply(candidates=[{"content": {"parts": parts}, "finishReason": "STOP"}])
        )
        self.assertEqual(text, "Özet")
        self.assertEqual(self.post.call_args.kwargs["headers"]["x-goog-api-key"], "anahtar")
        self.assertNotIn("anahtar", self.post.call_args.args[0])

    def test_cut_off_text_is_an_error(self):
        parts = [{"text": "Yarım"}]
        with self.assertRaises(RuntimeError):
            self.generate(
                reply(candidates=[{"content": {"parts": parts}, "finishReason": "MAX_TOKENS"}])
            )

    def test_api_error_is_explained(self):
        with self.assertRaisesRegex(RuntimeError, "404 model yok"):
            self.generate(reply(ok=False, status=404, error={"message": "model yok"}))


if __name__ == "__main__":
    unittest.main()
