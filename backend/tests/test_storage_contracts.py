import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import storage


class StorageContractTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        storage._ensure_db(self.root)
        (self.root / "notes").mkdir(exist_ok=True)
        self.patcher = patch("app.storage.data_dir", return_value=self.root)
        self.patcher.start()

    def tearDown(self):
        self.patcher.stop()
        self.folder.cleanup()

    def test_bare_domain_is_saved_as_https(self):
        sources = storage.add_url("example.ac.uk")
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0]["url"], "https://example.ac.uk")
        self.assertEqual(sources[0]["name"], "https://example.ac.uk")

    def test_edited_draft_stays_with_the_conversation(self):
        conversation = storage.create_conversation()
        storage.save_conversation(
            conversation["id"],
            {
                "title": "Tier question",
                "messages": [
                    {"id": "m1", "role": "user", "text": "Which tier is Bangalore University?"},
                    {
                        "id": "m2",
                        "role": "assistant",
                        "kind": "draft",
                        "text": "Saved edit after design fixes.",
                    },
                ],
            },
        )
        loaded = storage.get_conversation(conversation["id"])
        self.assertIsNotNone(loaded)
        draft = next(message for message in loaded["messages"] if message.get("kind") == "draft")
        self.assertEqual(draft["text"], "Saved edit after design fixes.")

    def test_guardrails_can_be_saved_and_loaded(self):
        saved = storage.save_guardrails("Always end with GUARDRAIL-CHECK.\n")
        self.assertEqual(saved, "Always end with GUARDRAIL-CHECK.\n")
        self.assertEqual(storage.load_guardrails(), "Always end with GUARDRAIL-CHECK.\n")


if __name__ == "__main__":
    unittest.main()
