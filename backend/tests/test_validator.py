from app.validators import parse_json_response, validate_analysis_payload

CLEAR_CLIENT_REQUEST = (
    "We need a web application for our local bakery where customers can browse our daily menu, "
    "place pickup orders online, and pay via Stripe. We need this launched by November 15 "
    "with a budget of $4,000. It should look modern and be fast."
)


def _valid_payload() -> dict:
    return {
        "project_title": "Bakery Online Pickup Ordering Web App",
        "project_overview": "A web application for a local bakery to display its daily menu and accept Stripe-paid pickup orders.",
        "confirmed_requirements": [
            {
                "requirement": "Web application for a local bakery",
                "evidence": "We need a web application for our local bakery",
                "category": "goal",
                "explanation": "Explicitly requested as the core product.",
            },
            {
                "requirement": "Customers can browse the daily menu",
                "evidence": "customers can browse our daily menu",
                "category": "functional",
                "explanation": "Explicitly stated customer capability.",
            },
            {
                "requirement": "Online pickup ordering with Stripe payment",
                "evidence": "place pickup orders online, and pay via Stripe",
                "category": "functional",
                "explanation": "Explicitly specifies pickup ordering and Stripe integration.",
            },
            {
                "requirement": "Launch deadline of November 15 and $4,000 budget",
                "evidence": "launched by November 15 with a budget of $4,000",
                "category": "constraint",
                "explanation": "Explicit timeline and budget constraints.",
            },
        ],
        "unclear_requirements": [
            {
                "requirement": "Modern appearance and fast performance",
                "evidence": "It should look modern and be fast.",
                "ambiguity": "No measurable design system or latency targets specified.",
                "clarification_needed": "Define target load times and provide brand/style references.",
            }
        ],
        "missing_requirements": [
            {
                "field": "Admin / Staff Order Management",
                "reason": "The request does not state how bakery staff will view, update, or fulfill incoming pickup orders.",
                "importance": "high",
            }
        ],
        "vague_terms": [
            {
                "term": "modern",
                "evidence": "look modern",
                "why_vague": "Subjective aesthetic term without design references.",
            },
            {
                "term": "fast",
                "evidence": "be fast",
                "why_vague": "Lacks measurable response time or page-load metrics.",
            },
        ],
        "deliverables": [
            {
                "item": "Customer daily menu browsing interface",
                "source_requirement": "Customers can browse the daily menu",
                "status": "pending",
            },
            {
                "item": "Online pickup order flow with Stripe checkout",
                "source_requirement": "Online pickup ordering with Stripe payment",
                "status": "pending",
            },
        ],
        "clarification_questions": [
            {
                "question": "How will bakery staff receive and manage incoming pickup orders?",
                "priority": "high",
                "reason": "Needed to determine whether a staff dashboard or email notifications are required.",
                "related_requirement": "Admin / Staff Order Management",
            }
        ],
    }


def test_valid_payload_passes_and_builds_brief():
    result, errors = validate_analysis_payload(_valid_payload(), CLEAR_CLIENT_REQUEST)
    assert errors == []
    assert result is not None
    assert result.project_title == "Bakery Online Pickup Ordering Web App"
    assert result.project_brief is not None
    assert "To be confirmed" in result.project_brief.target_users


def test_missing_requirement_without_evidence_is_valid():
    payload = _valid_payload()
    payload["missing_requirements"] = [
        {
            "field": "Hosting Environment",
            "reason": "No hosting provider or deployment target was mentioned.",
            "importance": "medium",
        }
    ]
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert errors == []
    assert result is not None
    assert len(result.missing_requirements) == 1


def test_fabricated_confirmed_evidence_is_rejected():
    payload = _valid_payload()
    payload["confirmed_requirements"][0]["evidence"] = "mobile iOS and Android app"
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert result is None
    assert any("Confirmed requirement #1 evidence not found" in e for e in errors)


def test_fabricated_unclear_evidence_is_rejected():
    payload = _valid_payload()
    payload["unclear_requirements"][0]["evidence"] = "needs blockchain integration"
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert result is None
    assert any("Unclear requirement #1 evidence not found" in e for e in errors)


def test_invalid_classification_is_rejected():
    payload = _valid_payload()
    payload["confirmed_requirements"][0]["category"] = "invented_category"
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert result is None
    assert any("category" in e for e in errors)


def test_invalid_priority_is_rejected():
    payload = _valid_payload()
    payload["clarification_questions"][0]["priority"] = "urgent"
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert result is None
    assert any("priority" in e for e in errors)


def test_unsupported_deliverable_is_rejected():
    payload = _valid_payload()
    payload["deliverables"].append(
        {
            "item": "iOS Mobile App",
            "source_requirement": "Build native mobile app",
            "status": "pending",
        }
    )
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert result is None
    assert any("not backed by a confirmed requirement" in e for e in errors)


def test_deliverable_referencing_confirmed_evidence_is_valid():
    payload = _valid_payload()
    payload["deliverables"][0]["source_requirement"] = "customers can browse our daily menu"
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert errors == []
    assert result is not None


def test_restaurant_menu_browsing_search_images_prices_deliverable_passes():
    source = (
        "We need a restaurant food ordering web app. Customers can browse the menu, "
        "search for dishes, view food images and prices, and place pickup orders."
    )
    payload = {
        "project_title": "Restaurant Food Ordering Web App",
        "project_overview": "Web app for browsing dishes and placing pickup orders.",
        "confirmed_requirements": [
            {
                "requirement": "Menu browsing and dish search",
                "evidence": "browse the menu, search for dishes",
                "category": "functional",
                "explanation": "Explicitly requested.",
            },
            {
                "requirement": "Display food images and prices for dishes",
                "evidence": "view food images and prices",
                "category": "functional",
                "explanation": "Explicitly requested.",
            },
        ],
        "unclear_requirements": [],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": [
            {
                "item": "Menu browsing, search, image display, and pricing interface",
                "source_requirement": "Customers can browse the menu, search for dishes, view food images and prices,",
                "status": "pending",
            }
        ],
        "clarification_questions": [],
    }
    result, errors = validate_analysis_payload(payload, source)
    assert errors == []
    assert result is not None
    assert len(result.deliverables) == 1


def test_deliverable_with_legitimate_paraphrase_passes():
    payload = _valid_payload()
    payload["deliverables"][0]["source_requirement"] = "Daily menu browsing capability for bakery customers"
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert errors == []
    assert result is not None


def test_deliverable_introducing_unsupported_feature_fails():
    payload = _valid_payload()
    payload["deliverables"].append(
        {
            "item": "Loyalty points gamification engine",
            "source_requirement": "Customers earn loyalty points and badges",
            "status": "pending",
        }
    )
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert result is None
    assert any("not backed by a confirmed requirement" in e for e in errors)


def test_deliverable_supported_only_by_unclear_requirement_fails():
    payload = _valid_payload()
    payload["deliverables"].append(
        {
            "item": "Sub-100ms edge caching layer",
            "source_requirement": "Modern appearance and fast performance",
            "status": "pending",
        }
    )
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert result is None
    assert any("not backed by a confirmed requirement" in e for e in errors)


def test_deliverable_supported_only_by_missing_requirement_fails():
    payload = _valid_payload()
    payload["deliverables"].append(
        {
            "item": "Staff Order Management Portal",
            "source_requirement": "Admin / Staff Order Management",
            "status": "pending",
        }
    )
    result, errors = validate_analysis_payload(payload, CLEAR_CLIENT_REQUEST)
    assert result is None
    assert any("not backed by a confirmed requirement" in e for e in errors)


def test_parse_json_response_handles_invalid_json():
    parsed, err = parse_json_response("{not valid json")
    assert parsed is None
    assert err is not None
    assert "Invalid JSON" in err
