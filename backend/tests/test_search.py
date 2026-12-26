import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.search import _merge_passages, keyword_rank, query_tokens, rebuild_index, search


NAMED_ROW = "Bangalore University (BU) Tier 1 Banaras Hindu University (BHU) Tier 1"
SIMILAR_ROWS = [
    "Baddi University of Emerging Sciences and Technology Tier 3",
    "Tumkur University Tier 2 Amity University, Noida Tier 2",
    "Punjab University Tier 2 Delhi University Tier 1",
    "Mumbai University Tier 2 Pune University Tier 2",
    "Osmania University Tier 2 Andhra University Tier 2",
    "Mysore University Tier 2 Mangalore University Tier 3",
    NAMED_ROW,
]


class SearchLookupTests(unittest.TestCase):
    def test_query_tokens_keep_institution_names(self):
        tokens = query_tokens(
            "Hi Shreya I'm Ankit here I have degree from Bangalore University (BU) "
            "may I know in which tier my University belongs"
        )
        self.assertIn("bangalore", tokens)
        self.assertIn("university", tokens)
        self.assertIn("bu", tokens)
        self.assertIn("tier", tokens)
        self.assertNotIn("which", tokens)

    def test_keyword_rank_prefers_the_named_institution_row(self):
        passages = [
            {"sourceId": "tier", "text": "Baddi University of Emerging Sciences and Technology Tier 3"},
            {"sourceId": "tier", "text": "Tumkur University Tier 2 Amity University, Noida Tier 2"},
            {"sourceId": "tier", "text": NAMED_ROW},
            {"sourceId": "other", "text": "The admissions desk is open on Monday."},
        ]
        ranked = keyword_rank("Bangalore University (BU) tier", passages, limit=3)
        self.assertTrue(ranked)
        self.assertIn("Bangalore University (BU) Tier 1", ranked[0]["text"])

    def test_merge_keeps_keyword_hits_ahead_of_vector_hits(self):
        keyword_hit = {"sourceId": "tier", "text": NAMED_ROW}
        vector_hit = {"sourceId": "tier", "text": SIMILAR_ROWS[0]}
        merged = _merge_passages([keyword_hit], [vector_hit], limit=2)
        self.assertEqual(merged[0]["text"], NAMED_ROW)
        self.assertEqual(len(merged), 2)

    def test_search_returns_the_named_institution_row(self):
        self._assert_named_row_is_found(
            "Hi, I have a degree from Bangalore University (BU). Which tier is my university?"
        )

    def test_follow_up_search_still_finds_the_named_institution_row(self):
        self._assert_named_row_is_found(
            "Please check the India PG Institution Tier document for Bangalore University (BU)."
        )

    def _assert_named_row_is_found(self, query: str):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            extracted = root / "extracted"
            extracted.mkdir()
            source = {
                "id": "tier-pdf",
                "included": True,
                "addedAt": "2026-12-26T00:00:00+00:00",
                "editedAt": "2026-12-26T00:00:00+00:00",
                "lastReadAt": "2026-12-26T00:00:00+00:00",
            }
            (extracted / "tier-pdf.txt").write_text("\n".join(SIMILAR_ROWS), encoding="utf-8")
            with (
                patch("app.search.db_path", return_value=root / "quill.sqlite"),
                patch("app.search.load_sources", return_value=[source]),
                patch("app.search.extracted_file", side_effect=lambda source_id: extracted / f"{source_id}.txt"),
                patch("app.search.client", return_value=None),
            ):
                rebuild_index()
                hits = search(query, limit=6)
        texts = [hit["text"] for hit in hits]
        self.assertTrue(any("Bangalore University (BU) Tier 1" in text for text in texts), texts)


if __name__ == "__main__":
    unittest.main()
