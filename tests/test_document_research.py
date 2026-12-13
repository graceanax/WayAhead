import json
import unittest

from backend.services.document_research import research_document, validate_research_input

COMPONENT = {"name": "Tema ficticio", "version": "2.1", "component_type": "theme"}
SOURCE = "Tema ficticio 2.1 supports Moodle 4.5 and includes the updated course pages."

class FakeBedrock:
    def __init__(self, claim="compatible", evidence=SOURCE):
        self.claim = claim
        self.evidence = evidence
        self.calls = []

    def converse(self, **kwargs):
        self.calls.append(kwargs)
        return {"output": {"message": {"content": [{"text": json.dumps({
            "claim": self.claim, "evidence": self.evidence, "explanation": "El texto lo indica."
        })}]}}}

class DocumentResearchTests(unittest.TestCase):
    def test_requires_public_text_and_returns_unverified_claim(self):
        bedrock = FakeBedrock()
        result = research_document(bedrock, COMPONENT, "4.5.17", "https://example.org/docs", SOURCE)
        self.assertEqual("compatible", result["claim"])
        self.assertEqual("user_supplied_unverified", result["verification"])
        self.assertEqual("us.amazon.nova-micro-v1:0", bedrock.calls[0]["modelId"])
        self.assertNotIn("server_id", bedrock.calls[0]["messages"][0]["content"][0]["text"])

    def test_rejects_unquoted_or_unrelated_model_answer(self):
        result = research_document(FakeBedrock(evidence="Tema ficticio 2.1 supports Moodle 4.5!"),
                                   COMPONENT, "4.5.17", "https://example.org/docs", SOURCE)
        self.assertEqual("insufficient", result["claim"])
        result = research_document(FakeBedrock(evidence="Another theme 3.0 supports Moodle 4.5"),
                                   COMPONENT, "4.5.17", "https://example.org/docs", SOURCE)
        self.assertEqual("insufficient", result["claim"])

    def test_rejects_private_or_unsafe_link_before_model_call(self):
        for url in ("http://example.org/docs", "https://127.0.0.1/docs", "https://intranet.local/docs"):
            with self.assertRaises(ValueError):
                validate_research_input(COMPONENT, "4.5.17", url, SOURCE)
