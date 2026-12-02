
import pytest

from analysis.llm_service import validate_analysis


VALID_ANALYSIS = {
    "incident_title": "Decline in website visits",
    "executive_summary": "Website visits declined over three days.",
    "key_findings": [
        "Website visits decreased across all three dates."
    ],
    "possible_explanations": [
        "Traffic acquisition issues are a possible explanation."
    ],
    "recommendations": [
        "Investigate website traffic sources."
    ]
}


def test_valid_analysis():
    result = validate_analysis(VALID_ANALYSIS)

    assert result == VALID_ANALYSIS


def test_empty_possible_explanations_are_allowed():
    analysis = VALID_ANALYSIS.copy()
    analysis["possible_explanations"] = []

    assert validate_analysis(analysis) == analysis


def test_non_dictionary_response():
    with pytest.raises(ValueError, match="JSON object"):
        validate_analysis("invalid response")


def test_missing_field():
    analysis = VALID_ANALYSIS.copy()
    del analysis["incident_title"]

    with pytest.raises(ValueError, match="missing fields"):
        validate_analysis(analysis)


def test_unexpected_field():
    analysis = VALID_ANALYSIS.copy()
    analysis["extra_field"] = "Unexpected"

    with pytest.raises(ValueError, match="unexpected fields"):
        validate_analysis(analysis)


def test_text_field_cannot_be_empty():
    analysis = VALID_ANALYSIS.copy()
    analysis["executive_summary"] = "   "

    with pytest.raises(ValueError, match="cannot be empty"):
        validate_analysis(analysis)


def test_text_field_must_be_string():
    analysis = VALID_ANALYSIS.copy()
    analysis["incident_title"] = 123

    with pytest.raises(ValueError, match="must be a string"):
        validate_analysis(analysis)


def test_list_field_must_be_a_list():
    analysis = VALID_ANALYSIS.copy()
    analysis["key_findings"] = "Website visits declined"

    with pytest.raises(ValueError, match="must be a list"):
        validate_analysis(analysis)


def test_findings_cannot_be_empty():
    analysis = VALID_ANALYSIS.copy()
    analysis["key_findings"] = []

    with pytest.raises(ValueError, match="cannot be an empty list"):
        validate_analysis(analysis)


def test_recommendations_cannot_be_empty():
    analysis = VALID_ANALYSIS.copy()
    analysis["recommendations"] = []

    with pytest.raises(ValueError, match="cannot be an empty list"):
        validate_analysis(analysis)


def test_list_items_must_be_strings():
    analysis = VALID_ANALYSIS.copy()
    analysis["key_findings"] = [123]

    with pytest.raises(ValueError, match="must be a string"):
        validate_analysis(analysis)


def test_list_items_cannot_be_empty():
    analysis = VALID_ANALYSIS.copy()
    analysis["recommendations"] = ["   "]

    with pytest.raises(ValueError, match="cannot be empty"):
        validate_analysis(analysis)

from types import SimpleNamespace
import analysis.llm_service as llm


class FakeAPIError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(f"Simulated HTTP {code}")


class FakeInteractions:
    def __init__(self, responses):
        self.responses = responses
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1

        response = self.responses.pop(0)

        if isinstance(response, Exception):
            raise response

        return response


class FakeClient:
    def __init__(self, responses):
        self.interactions = FakeInteractions(responses)


def test_retry_after_temporary_api_error(monkeypatch):
    monkeypatch.setattr(llm, "APIError", FakeAPIError)
    monkeypatch.setattr(llm.time, "sleep", lambda delay: None)

    expected = SimpleNamespace(output_text='{"result": "success"}')

    client = FakeClient([
        FakeAPIError(503),
        expected
    ])

    result = llm.generate_with_retries(client, "test prompt")

    assert result == expected
    assert client.interactions.calls == 2


def test_no_retry_for_permanent_api_error(monkeypatch):
    monkeypatch.setattr(llm, "APIError", FakeAPIError)

    client = FakeClient([
        FakeAPIError(400)
    ])

    with pytest.raises(llm.GeminiServiceError):
        llm.generate_with_retries(client, "test prompt")

    assert client.interactions.calls == 1


def test_failure_after_maximum_attempts(monkeypatch):
    monkeypatch.setattr(llm, "APIError", FakeAPIError)
    monkeypatch.setattr(llm.time, "sleep", lambda delay: None)

    client = FakeClient([
        FakeAPIError(503),
        FakeAPIError(503),
        FakeAPIError(503)
    ])

    with pytest.raises(llm.GeminiServiceError):
        llm.generate_with_retries(client, "test prompt")

    assert client.interactions.calls == 3