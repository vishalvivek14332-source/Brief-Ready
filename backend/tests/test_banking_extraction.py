from app.validators import validate_analysis_payload

BANKING_REQUEST = (
    "We want to build a banking web application using React and Python Flask. "
    "Customers should be able to register and log in, view account balances, "
    "check transaction history, and transfer money between accounts. "
    "However, the app must work 100% offline with zero internet connection while also "
    "supporting remote internet access from anywhere. It must run on a single-user local SQLite file "
    "while supporting 10,000 concurrent users on cloud hosting. "
    "Budget is $15,000 and launch deadline is October 1."
)


def _banking_valid_payload() -> dict:
    return {
        "project_title": "Banking Web Application",
        "project_overview": "A banking web application with customer account features; offline/remote access and hosting/concurrency contradictions are To be confirmed.",
        "confirmed_requirements": [
            {
                "requirement": "Customer registration and login",
                "evidence": "register and log in",
                "category": "functional",
                "explanation": "Explicitly requested customer authentication capability.",
            },
            {
                "requirement": "View account balances",
                "evidence": "view account balances",
                "category": "functional",
                "explanation": "Explicitly requested customer capability.",
            },
            {
                "requirement": "Check transaction history",
                "evidence": "check transaction history",
                "category": "functional",
                "explanation": "Explicitly requested customer capability.",
            },
            {
                "requirement": "Transfer money between accounts",
                "evidence": "transfer money between accounts",
                "category": "functional",
                "explanation": "Explicitly requested customer capability.",
            },
            {
                "requirement": "Use React and Python Flask technology stack",
                "evidence": "using React and Python Flask",
                "category": "technical",
                "explanation": "Explicitly specified frontend and backend stack.",
            },
            {
                "requirement": "Budget of $15,000 and launch deadline of October 1",
                "evidence": "Budget is $15,000 and launch deadline is October 1.",
                "category": "constraint",
                "explanation": "Explicitly stated budget and deadline.",
            },
        ],
        "unclear_requirements": [
            {
                "requirement": "Contradiction: 100% offline vs remote internet access",
                "evidence": "work 100% offline with zero internet connection while also supporting remote internet access from anywhere",
                "ambiguity": "Mutually exclusive connectivity requirements: offline-only conflicts with remote internet access.",
                "clarification_needed": "Clarify whether the application requires internet connectivity or offline support.",
            },
            {
                "requirement": "Contradiction: Single-user local SQLite vs 10,000 concurrent cloud users",
                "evidence": "run on a single-user local SQLite file while supporting 10,000 concurrent users on cloud hosting",
                "ambiguity": "Mutually exclusive hosting and concurrency requirements.",
                "clarification_needed": "Clarify the target hosting architecture and expected concurrent user load.",
            },
        ],
        "missing_requirements": [
            {
                "field": "Compliance and Security Standards",
                "reason": "Banking applications require explicit regulatory, encryption, and audit requirements (e.g. MFA, KYC).",
                "importance": "high",
            }
        ],
        "vague_terms": [],
        "deliverables": [
            {
                "item": "Customer registration and login flow",
                "source_requirement": "Customer registration and login",
                "status": "pending",
            },
            {
                "item": "Account balance viewing screen",
                "source_requirement": "View account balances",
                "status": "pending",
            },
            {
                "item": "Transaction history view",
                "source_requirement": "Check transaction history",
                "status": "pending",
            },
            {
                "item": "Account-to-account money transfer workflow",
                "source_requirement": "Transfer money between accounts",
                "status": "pending",
            },
        ],
        "clarification_questions": [
            {
                "question": "Should the banking application operate offline-only or support remote internet access?",
                "priority": "high",
                "reason": "Resolves mutually exclusive connectivity requirements.",
                "related_requirement": "Contradiction: 100% offline vs remote internet access",
            },
            {
                "question": "Should the application target single-user local SQLite or cloud hosting for 10,000 concurrent users?",
                "priority": "high",
                "reason": "Resolves mutually exclusive hosting and scalability requirements.",
                "related_requirement": "Contradiction: Single-user local SQLite vs 10,000 concurrent cloud users",
            },
        ],
    }


def test_banking_customer_features_extracted_with_contradictions_isolated():
    result, errors = validate_analysis_payload(_banking_valid_payload(), BANKING_REQUEST)
    assert errors == []
    assert result is not None

    confirmed_reqs = [r.requirement.lower() for r in result.confirmed_requirements]
    assert any("registration" in r and "login" in r for r in confirmed_reqs)
    assert any("balance" in r for r in confirmed_reqs)
    assert any("transaction history" in r for r in confirmed_reqs)
    assert any("transfer money" in r for r in confirmed_reqs)

    unclear_reqs = [u.requirement.lower() for u in result.unclear_requirements]
    assert any("offline" in u and "remote" in u for u in unclear_reqs)
    assert any("sqlite" in u and "10,000" in u for u in unclear_reqs)

    # Missing requirements remain separate from confirmed
    missing_fields = [m.field for m in result.missing_requirements]
    assert "Compliance and Security Standards" in missing_fields
    assert not any("compliance" in r for r in confirmed_reqs)

    # All 4 customer-facing deliverables are preserved
    assert len(result.deliverables) == 4


def test_banking_offline_remote_contradiction_rejected_if_confirmed():
    payload = _banking_valid_payload()
    payload["confirmed_requirements"].append(
        {
            "requirement": "Work 100% offline with zero internet connection",
            "evidence": "work 100% offline with zero internet connection",
            "category": "technical",
            "explanation": "Stated in request.",
        }
    )
    result, errors = validate_analysis_payload(payload, BANKING_REQUEST)
    assert result is None
    assert any("contradictory unclear requirement" in e for e in errors)


def test_banking_concurrency_hosting_contradiction_rejected_if_confirmed():
    payload = _banking_valid_payload()
    payload["confirmed_requirements"].append(
        {
            "requirement": "Support 10,000 concurrent users on cloud hosting",
            "evidence": "supporting 10,000 concurrent users on cloud hosting",
            "category": "non_functional",
            "explanation": "Stated in request.",
        }
    )
    result, errors = validate_analysis_payload(payload, BANKING_REQUEST)
    assert result is None
    assert any("contradictory unclear requirement" in e for e in errors)
