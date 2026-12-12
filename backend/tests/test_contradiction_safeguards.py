from app.validators import validate_analysis_payload


def _base_payload(
    title="Test Project",
    overview="Client project summary.",
    confirmed=None,
    unclear=None,
    contradictions=None,
    deliverables=None,
    questions=None,
):
    return {
        "project_title": title,
        "project_overview": overview,
        "confirmed_requirements": confirmed or [],
        "unclear_requirements": unclear or [],
        "missing_requirements": [],
        "vague_terms": [],
        "deliverables": deliverables or [],
        "clarification_questions": questions or [],
        "contradictions": contradictions or [],
    }


def _contra_unclear(req, ev, amb, side_a, ev_a, side_b, ev_b):
    return {
        "requirement": req,
        "evidence": ev,
        "ambiguity": amb,
        "clarification_needed": "Please clarify which requirement takes priority.",
        "is_contradiction": True,
        "severity": "high",
        "conflicting_requirements": [
            {"requirement": side_a, "evidence": ev_a},
            {"requirement": side_b, "evidence": ev_b},
        ],
    }


# ---------------------------------------------------------------------------
# 1-7: Genuine contradictions (must reject if confirmed/deliverable, pass if unclear)
# ---------------------------------------------------------------------------


def test_01_static_html_vs_backend_database_rejects_confirmed():
    src = (
        "We need a strictly static HTML-only brochure website with no server-side code. "
        "Customers must also submit orders saved into a backend PostgreSQL database."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Store orders in backend PostgreSQL database",
                "evidence": "submit orders saved into a backend PostgreSQL database",
                "category": "technical",
                "explanation": "Requested in second sentence.",
            }
        ],
        unclear=[
            _contra_unclear(
                "Architecture mismatch: static HTML-only vs backend PostgreSQL",
                "strictly static HTML-only brochure website with no server-side code",
                "Static HTML-only with no server-side code cannot run a backend PostgreSQL database.",
                "Static HTML-only website",
                "strictly static HTML-only brochure website with no server-side code",
                "Backend PostgreSQL order storage",
                "submit orders saved into a backend PostgreSQL database",
            )
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert result is None
    assert any("contradictory" in e.lower() for e in errors)


def test_02_no_backend_vs_realtime_server_chat_passes_when_unclear():
    src = (
        "Build a frontend-only marketing site with zero backend servers. "
        "Include a real-time server-based multi-user chat room."
    )
    payload = _base_payload(
        unclear=[
            _contra_unclear(
                "No backend vs real-time server-based chat",
                "frontend-only marketing site with zero backend servers",
                "Real-time server-based chat cannot work with zero backend servers.",
                "Frontend-only with zero backend",
                "frontend-only marketing site with zero backend servers",
                "Real-time server-based chat room",
                "real-time server-based multi-user chat room",
            )
        ],
        contradictions=[
            {
                "conflicting_requirements": [
                    {"requirement": "Zero backend servers", "evidence": "zero backend servers"},
                    {"requirement": "Real-time server-based chat", "evidence": "real-time server-based multi-user chat room"},
                ],
                "evidence": ["zero backend servers", "real-time server-based multi-user chat room"],
                "explanation": "Server-based chat requires backend infrastructure.",
                "severity": "high",
                "clarification_question": "Should we drop chat or permit a backend server?",
            }
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert errors == []
    assert result is not None
    assert len(result.contradictions) == 1


def test_03_offline_only_vs_worldwide_realtime_access_rejects_confirmed():
    src = (
        "The inventory tool must operate 100% offline with zero internet access at any time. "
        "Field reps globally need mandatory worldwide real-time cloud access."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Mandatory worldwide real-time cloud access",
                "evidence": "mandatory worldwide real-time cloud access",
                "category": "non_functional",
                "explanation": "Requested for field reps.",
            }
        ],
        unclear=[
            _contra_unclear(
                "Offline-only vs worldwide real-time cloud access",
                "100% offline with zero internet access at any time",
                "Zero internet access prevents worldwide real-time cloud access.",
                "100% offline operation",
                "100% offline with zero internet access at any time",
                "Worldwide real-time cloud access",
                "mandatory worldwide real-time cloud access",
            )
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert result is None
    assert errors


def test_04_postgres_vs_no_database_prohibition_rejects_confirmed():
    src = (
        "All user profiles must be persisted in PostgreSQL. "
        "Under strict compliance rules, no database of any kind is permitted."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Persist user profiles in PostgreSQL",
                "evidence": "user profiles must be persisted in PostgreSQL",
                "category": "technical",
                "explanation": "Explicitly requested.",
            }
        ],
        unclear=[
            _contra_unclear(
                "PostgreSQL vs no-database policy",
                "no database of any kind is permitted",
                "PostgreSQL is a database, which is prohibited by the compliance rule.",
                "PostgreSQL persistence",
                "user profiles must be persisted in PostgreSQL",
                "No database permitted",
                "no database of any kind is permitted",
            )
        ],
    )
    result, _errors = validate_analysis_payload(payload, src)
    assert result is None


def test_05_thousands_concurrent_vs_single_user_hosting_rejects_confirmed():
    src = (
        "The portal must support 5,000 concurrent users during peak enrollment. "
        "Deploy exclusively on a single-user local desktop instance."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Support 5,000 concurrent users",
                "evidence": "support 5,000 concurrent users",
                "category": "non_functional",
                "explanation": "Peak enrollment load.",
            }
        ],
        unclear=[
            _contra_unclear(
                "High concurrency vs single-user local hosting",
                "support 5,000 concurrent users",
                "A single-user local desktop instance cannot serve 5,000 concurrent users.",
                "5,000 concurrent users",
                "support 5,000 concurrent users",
                "Single-user local desktop hosting",
                "single-user local desktop instance",
            )
        ],
    )
    result, _errors = validate_analysis_payload(payload, src)
    assert result is None


def test_06_incompatible_authentication_requirements_rejects_confirmed():
    src = (
        "All pages must be completely anonymous with no user accounts or login ever. "
        "Require mandatory SSO OAuth2 authentication before viewing any page."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Mandatory SSO OAuth2 authentication",
                "evidence": "mandatory SSO OAuth2 authentication",
                "category": "functional",
                "explanation": "Requested.",
            }
        ],
        unclear=[
            _contra_unclear(
                "Anonymous-only vs mandatory SSO authentication",
                "completely anonymous with no user accounts or login ever",
                "Mandatory SSO authentication cannot coexist with zero login.",
                "No user accounts or login",
                "completely anonymous with no user accounts or login ever",
                "Mandatory SSO OAuth2 login",
                "mandatory SSO OAuth2 authentication",
            )
        ],
    )
    result, _errors = validate_analysis_payload(payload, src)
    assert result is None


def test_07_conflicting_payment_requirements_rejects_confirmed():
    src = (
        "Accept only Stripe credit card payments with no cash allowed. "
        "Require cash-on-delivery as the sole accepted payment method."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Accept only Stripe credit card payments",
                "evidence": "Accept only Stripe credit card payments",
                "category": "functional",
                "explanation": "Requested.",
            }
        ],
        unclear=[
            _contra_unclear(
                "Stripe-only vs cash-on-delivery-only",
                "Accept only Stripe credit card payments with no cash allowed",
                "Cannot require both Stripe-only and cash-on-delivery-only.",
                "Stripe-only no cash",
                "Accept only Stripe credit card payments with no cash allowed",
                "Cash-on-delivery only",
                "cash-on-delivery as the sole accepted payment method",
            )
        ],
    )
    result, _errors = validate_analysis_payload(payload, src)
    assert result is None


# ---------------------------------------------------------------------------
# 8-12: Complex contradictions (FN1, FN2, FN3)
# ---------------------------------------------------------------------------


def test_08_contradiction_across_separate_sentences_with_different_wording():
    src = (
        "First, keep the website purely client-side HTML files hosted on a static CDN. "
        "In addition, customers need server-rendered PHP dashboards querying MySQL."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Server-rendered PHP dashboards querying MySQL",
                "evidence": "server-rendered PHP dashboards querying MySQL",
                "category": "technical",
                "explanation": "Stated in second sentence.",
            }
        ],
        unclear=[
            _contra_unclear(
                "Client-side static CDN vs PHP/MySQL server rendering",
                "purely client-side HTML files hosted on a static CDN",
                "Static CDN HTML cannot execute server-rendered PHP and MySQL.",
                "Purely client-side static HTML",
                "purely client-side HTML files hosted on a static CDN",
                "Server-rendered PHP and MySQL",
                "server-rendered PHP dashboards querying MySQL",
            )
        ],
    )
    result, _errors = validate_analysis_payload(payload, src)
    assert result is None


def test_09_fn1_non_overlapping_evidence_phrases_still_caught():
    """FN1: Unclear item quotes Side A only, while Side B is in conflicting_requirements and confirmed."""
    src = (
        "Deliver an air-gapped local desktop app with zero network connectivity. "
        "Users must sync live inventory across cloud regions."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Sync live inventory across cloud regions",
                "evidence": "sync live inventory across cloud regions",
                "category": "functional",
                "explanation": "Requested.",
            }
        ],
        unclear=[
            _contra_unclear(
                "Air-gapped app vs cloud sync",
                "air-gapped local desktop app with zero network connectivity",
                "Cloud sync requires network connectivity.",
                "Air-gapped zero network",
                "air-gapped local desktop app with zero network connectivity",
                "Live cloud region sync",
                "sync live inventory across cloud regions",
            )
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert result is None
    assert any("contradictory" in e.lower() for e in errors)


def test_10_fn3_neutral_phrasing_without_contradiction_keywords_still_caught():
    """FN3: No 'contradiction'/'conflict'/'mutually exclusive' keywords in requirement/ambiguity."""
    src = (
        "The app must run completely offline on a single tablet. "
        "It must also stream live telemetry to our remote AWS dashboard."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Stream live telemetry to remote AWS dashboard",
                "evidence": "stream live telemetry to our remote AWS dashboard",
                "category": "functional",
                "explanation": "Mentioned in text.",
            }
        ],
        unclear=[
            {
                "requirement": "Offline tablet vs remote AWS telemetry streaming",
                "evidence": "run completely offline on a single tablet",
                "ambiguity": "Streaming to remote AWS requires internet connectivity, whereas offline mode disables networking.",
                "clarification_needed": "Clarify connectivity expectations.",
                "is_contradiction": True,
                "severity": "high",
                "conflicting_requirements": [
                    {"requirement": "Completely offline tablet", "evidence": "run completely offline on a single tablet"},
                    {"requirement": "Remote AWS live telemetry", "evidence": "stream live telemetry to our remote AWS dashboard"},
                ],
            }
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert result is None
    assert any("contradictory" in e.lower() for e in errors)


def test_11_fn2_deliverable_paraphrases_incompatible_requirement_rejected():
    """FN2: Deliverable item paraphrases Side B even though source_requirement points to a generic confirmed item."""
    src = (
        "Build a bakery menu website. "
        "Keep it 100% static HTML with no backend. "
        "Also store customer loyalty points in PostgreSQL."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Build a bakery menu website",
                "evidence": "Build a bakery menu website",
                "category": "goal",
                "explanation": "Core goal.",
            }
        ],
        unclear=[
            _contra_unclear(
                "Static HTML vs PostgreSQL loyalty database",
                "100% static HTML with no backend",
                "PostgreSQL requires a backend.",
                "100% static HTML",
                "100% static HTML with no backend",
                "PostgreSQL loyalty points storage",
                "store customer loyalty points in PostgreSQL",
            )
        ],
        deliverables=[
            {
                "item": "PostgreSQL customer loyalty points database",
                "source_requirement": "Build a bakery menu website",
                "status": "pending",
            }
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert result is None
    assert any("Deliverable #1" in e for e in errors)


def test_12_fn2_deliverable_indirectly_combines_two_incompatible_sides_rejected():
    """FN2: Deliverable item merges Side A ('static HTML') and Side B ('PostgreSQL') into one item."""
    src = (
        "Build a bakery menu website. "
        "Keep it static HTML with no backend. "
        "Also store customer orders in PostgreSQL."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Build a bakery menu website",
                "evidence": "Build a bakery menu website",
                "category": "goal",
                "explanation": "Core goal.",
            }
        ],
        unclear=[
            _contra_unclear(
                "Static HTML vs PostgreSQL",
                "static HTML with no backend",
                "Incompatible architecture.",
                "Static HTML site",
                "static HTML with no backend",
                "PostgreSQL order database",
                "store customer orders in PostgreSQL",
            )
        ],
        deliverables=[
            {
                "item": "Static HTML bakery site connected to PostgreSQL",
                "source_requirement": "Build a bakery menu website",
                "status": "pending",
            }
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert result is None
    assert any("incompatible" in e.lower() or "contradictory" in e.lower() for e in errors)


# ---------------------------------------------------------------------------
# 13-17: False-positive protection (FP1 & independent requirements)
# ---------------------------------------------------------------------------


def test_13_fp1_appointment_scheduling_overlap_passes():
    src = (
        "Build a clinic booking app where patients can book appointments and doctors "
        "receive warnings if an appointment scheduling overlap occurs."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Allow patients to book appointments",
                "evidence": "patients can book appointments",
                "category": "functional",
                "explanation": "Core booking feature.",
            },
            {
                "requirement": "Warn doctors on appointment scheduling overlap",
                "evidence": "doctors receive warnings if an appointment scheduling overlap occurs",
                "category": "functional",
                "explanation": "Domain validation rule.",
            },
        ],
        deliverables=[
            {"item": "Patient appointment booking", "source_requirement": "Allow patients to book appointments"},
            {"item": "Overlap warning notifications", "source_requirement": "Warn doctors on appointment scheduling overlap"},
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert errors == []
    assert result is not None
    assert len(result.confirmed_requirements) == 2


def test_14_fp1_calendar_event_conflicts_passes():
    src = (
        "Create a team calendar that highlights calendar event conflicts when two "
        "meetings are scheduled at the same time."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Highlight calendar event conflicts for simultaneous meetings",
                "evidence": "highlights calendar event conflicts when two meetings are scheduled at the same time",
                "category": "functional",
                "explanation": "Explicitly requested UI feature.",
            }
        ],
        deliverables=[
            {
                "item": "Calendar conflict highlighting",
                "source_requirement": "Highlight calendar event conflicts for simultaneous meetings",
            }
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert errors == []
    assert result is not None


def test_15_normal_feature_dependencies_not_marked_contradictions():
    src = (
        "Users must register and log in before they can view their saved project briefs "
        "and export PDF reports."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "User registration and login",
                "evidence": "Users must register and log in",
                "category": "functional",
                "explanation": "Auth prerequisite.",
            },
            {
                "requirement": "View saved project briefs and export PDF reports",
                "evidence": "view their saved project briefs and export PDF reports",
                "category": "functional",
                "explanation": "Core workspace features.",
            },
        ],
        deliverables=[
            {"item": "Auth flow", "source_requirement": "User registration and login"},
            {"item": "Brief viewer & PDF export", "source_requirement": "View saved project briefs and export PDF reports"},
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert errors == []
    assert result is not None


def test_16_coexisting_requirements_needing_clarification_classified_unclear_not_contradiction():
    src = (
        "We want a fast customer dashboard that also supports detailed analytics exports."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Customer dashboard with analytics exports",
                "evidence": "customer dashboard that also supports detailed analytics exports",
                "category": "functional",
                "explanation": "Requested feature.",
            }
        ],
        unclear=[
            {
                "requirement": "Performance target for 'fast' dashboard",
                "evidence": "fast customer dashboard",
                "ambiguity": "No concrete latency benchmark specified.",
                "clarification_needed": "Specify target page load time.",
                "is_contradiction": False,
                "conflicting_requirements": [],
            }
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert errors == []
    assert result is not None
    assert result.unclear_requirements[0].is_contradiction is False


def test_17_independent_confirmed_requirements_preserved_alongside_contradiction():
    src = (
        "Customers can browse daily menu items and pay via Stripe. "
        "Also keep the entire site 100% static HTML with no backend while storing user accounts in PostgreSQL."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "Browse daily menu items",
                "evidence": "browse daily menu items",
                "category": "functional",
                "explanation": "Unambiguous independent feature.",
            },
            {
                "requirement": "Pay via Stripe",
                "evidence": "pay via Stripe",
                "category": "functional",
                "explanation": "Unambiguous independent payment feature.",
            },
        ],
        unclear=[
            _contra_unclear(
                "Static HTML vs PostgreSQL user accounts",
                "100% static HTML with no backend while storing user accounts in PostgreSQL",
                "PostgreSQL user accounts require a backend.",
                "100% static HTML",
                "100% static HTML with no backend",
                "PostgreSQL user accounts",
                "storing user accounts in PostgreSQL",
            )
        ],
        deliverables=[
            {"item": "Daily menu browser", "source_requirement": "Browse daily menu items"},
            {"item": "Stripe checkout", "source_requirement": "Pay via Stripe"},
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert errors == []
    assert result is not None
    assert len(result.confirmed_requirements) == 2
    assert len(result.deliverables) == 2


# ---------------------------------------------------------------------------
# 18-20: Evidence protection on contradictions & deliverables
# ---------------------------------------------------------------------------


def test_18_fabricated_contradiction_evidence_fails_validation():
    src = "Build an online bookstore with Stripe checkout."
    payload = _base_payload(
        contradictions=[
            {
                "conflicting_requirements": [
                    {"requirement": "Online bookstore", "evidence": "online bookstore"},
                    {"requirement": "Offline only", "evidence": "strictly offline only"},
                ],
                "evidence": ["online bookstore", "strictly offline only"],
                "explanation": "Fabricated conflict.",
                "severity": "high",
                "clarification_question": "Clarify?",
            }
        ]
    )
    result, errors = validate_analysis_payload(payload, src)
    assert result is None
    assert any("not found verbatim" in e for e in errors)


def test_19_unsupported_conflicting_requirement_evidence_fails_validation():
    src = "Build a static HTML website with no backend."
    payload = _base_payload(
        unclear=[
            _contra_unclear(
                "Static HTML vs invented Oracle DB",
                "static HTML website with no backend",
                "Incompatible.",
                "Static HTML",
                "static HTML website with no backend",
                "Oracle DB",
                "store everything in Oracle 19c",
            )
        ]
    )
    result, errors = validate_analysis_payload(payload, src)
    assert result is None
    assert any("conflicting side #2 evidence not found verbatim" in e for e in errors)


def test_20_contradictory_requirement_cannot_leak_into_confirmed_deliverables():
    src = (
        "Build a static HTML site with zero backend, and also provide a PostgreSQL admin portal."
    )
    payload = _base_payload(
        confirmed=[
            {
                "requirement": "PostgreSQL admin portal",
                "evidence": "PostgreSQL admin portal",
                "category": "functional",
                "explanation": "Requested.",
            }
        ],
        unclear=[
            _contra_unclear(
                "Static HTML vs PostgreSQL admin portal",
                "static HTML site with zero backend",
                "Zero backend cannot host a PostgreSQL admin portal.",
                "Static HTML zero backend",
                "static HTML site with zero backend",
                "PostgreSQL admin portal",
                "PostgreSQL admin portal",
            )
        ],
        deliverables=[
            {
                "item": "PostgreSQL admin portal",
                "source_requirement": "PostgreSQL admin portal",
                "status": "pending",
            }
        ],
    )
    result, errors = validate_analysis_payload(payload, src)
    assert result is None
    assert any("Deliverable #1" in e or "contradictory" in e.lower() for e in errors)
