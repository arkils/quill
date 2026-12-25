import unittest
from unittest.mock import patch

from app.storage import apply_language_instruction


class LanguageUpdateTests(unittest.TestCase):
    def test_missing_token_reports_setup_incomplete(self):
        with patch("app.models.client", return_value=None):
            with self.assertRaises(RuntimeError) as raised:
                apply_language_instruction("Keep the language more polite.")
        self.assertEqual(str(raised.exception), "Setup incomplete")

    def test_instruction_rewrites_the_markdown(self):
        with (
            patch("app.models.client", return_value=object()),
            patch("app.storage.load_language", return_value="Keep replies clear.\n"),
            patch(
                "app.models.complete_chat",
                return_value="Keep replies clear.\nKeep the language more polite.\n",
            ) as mocked,
            patch("app.storage.save_language", side_effect=lambda text: text) as saved,
        ):
            updated = apply_language_instruction("From now on keep the language more polite")
        mocked.assert_called_once()
        saved.assert_called_once()
        self.assertIn("Keep the language more polite.", updated)
        self.assertNotIn("Updated preference:", updated)


if __name__ == "__main__":
    unittest.main()
