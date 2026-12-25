import unittest
from unittest.mock import patch

from app.reply_graph import read_query_image


class ImageSkillTests(unittest.TestCase):
    def test_text_only_query_skips_image_reading(self):
        with patch("app.reply_graph.read_image") as mocked:
            state = read_query_image(
                {
                    "query": "Please draft a reply.",
                    "history": [],
                    "image_name": None,
                    "image_base64": None,
                    "image_type": None,
                    "image_facts": "",
                    "image_read": False,
                    "language": "",
                    "template": "",
                    "greeting": "Hello",
                    "passages": [],
                    "action": "draft",
                    "question": "",
                }
            )
        mocked.assert_not_called()
        self.assertFalse(state["image_read"])
        self.assertEqual(state["image_facts"], "")

    def test_image_query_uses_image_reading(self):
        with patch("app.reply_graph.read_image", return_value="Status: waiting for documents") as mocked:
            state = read_query_image(
                {
                    "query": "Please draft a reply from this screenshot.",
                    "history": [],
                    "image_name": "status.png",
                    "image_base64": "abc123",
                    "image_type": "image/png",
                    "image_facts": "",
                    "image_read": False,
                    "language": "",
                    "template": "",
                    "greeting": "Hello",
                    "passages": [],
                    "action": "draft",
                    "question": "",
                }
            )
        mocked.assert_called_once_with(
            "abc123",
            "image/png",
            "Please draft a reply from this screenshot.",
        )
        self.assertTrue(state["image_read"])
        self.assertIn("waiting for documents", state["image_facts"])


if __name__ == "__main__":
    unittest.main()
