import unittest

from app.quality import prefer_newer_passages, recency_stamp
from app.reply_graph import _draft_messages


class QualityRuleTests(unittest.TestCase):
    def test_missing_fact_wording_is_in_the_draft_prompt(self):
        messages = _draft_messages(
            {
                "query": "What is the application status for APP-404?",
                "history": [],
                "image_name": None,
                "image_base64": None,
                "image_type": None,
                "image_facts": "",
                "image_read": False,
                "language": "Keep replies clear.",
                "template": "Hello\n\nReply body\n\nBest regards",
                "guardrails": (
                    "Do not mention the screenshot, image, attachment. "
                    "Do not tell the recipient that a fact came from a document."
                ),
                "greeting": "Hello",
                "passages": [],
                "action": "draft",
                "question": "",
            }
        )
        prompt = messages[0]["content"]
        self.assertIn("Do not invent record status", prompt)
        self.assertIn("say that the information is missing", prompt)
        self.assertIn("prefer the newer source", prompt)
        self.assertIn("Follow the reply guardrails", prompt)
        context = messages[1]["content"]
        self.assertIn("Do not mention the screenshot, image, attachment", context)
        self.assertIn("Do not tell the recipient that a fact came from a document", context)

    def test_saved_guardrails_are_used_in_the_draft_prompt(self):
        messages = _draft_messages(
            {
                "query": "Thanks for the update.",
                "history": [],
                "image_name": None,
                "image_base64": None,
                "image_type": None,
                "image_facts": "",
                "image_read": False,
                "language": "Keep replies clear.",
                "template": "Hello\n\nReply body\n\nBest regards",
                "guardrails": "Always end with GUARDRAIL-CHECK.",
                "greeting": "Hello",
                "passages": [],
                "action": "draft",
                "question": "",
            }
        )
        self.assertIn("Always end with GUARDRAIL-CHECK.", messages[1]["content"])

    def test_conflicting_sources_prefer_the_newer_one(self):
        older = {
            "sourceId": "old",
            "text": "Admissions desk is closed on Friday afternoon.",
            "addedAt": "2026-12-20T10:00:00+00:00",
            "editedAt": "2026-12-20T10:00:00+00:00",
            "lastReadAt": "2026-12-20T10:00:00+00:00",
        }
        newer = {
            "sourceId": "new",
            "text": "Admissions desk is open only on Monday.",
            "addedAt": "2026-12-25T10:00:00+00:00",
            "editedAt": "2026-12-25T10:00:00+00:00",
            "lastReadAt": "2026-12-25T10:00:00+00:00",
        }
        kept = prefer_newer_passages([older, newer])
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0]["sourceId"], "new")
        self.assertGreater(recency_stamp(newer), recency_stamp(older))


if __name__ == "__main__":
    unittest.main()
