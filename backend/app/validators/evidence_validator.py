import json
import re
from typing import Any

from pydantic import ValidationError

from app.schemas import AnalysisResult, ProjectBriefSections

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "and",
        "or",
        "to",
        "for",
        "of",
        "in",
        "on",
        "with",
        "by",
        "is",
        "are",
        "be",
        "can",
        "will",
        "must",
        "should",
        "that",
        "this",
        "from",
        "as",
        "at",
        "via",
        "allow",
        "ability",
    }
)


_QUOTE_AND_DASH_TRANSLATION = str.maketrans(
    {
        "\u201c": '"',
        "\u201d": '"',
        "\u201e": '"',
        "\u201f": '"',
        "\u00ab": '"',
        "\u00bb": '"',
        "\u2018": "'",
        "\u2019": "'",
        "\u201a": "'",
        "\u201b": "'",
        "\u2014": "-",
        "\u2013": "-",
        "\u2212": "-",
        "\u00a0": " ",
        "\u200b": "",
    }
)


def _normalize_text(text: str) -> str:
    """Normalize harmless whitespace, line breaks, dashes, and quote formatting for verbatim checks."""
    translated = text.translate(_QUOTE_AND_DASH_TRANSLATION)
    return re.sub(r"\s+", " ", translated).strip().lower()


def _get_evidence_entries(item: Any) -> list[str]:
    """Return individual evidence phrases for an item, preserving separate entries."""
    items = getattr(item, "evidence_items", None)
    if items:
        cleaned = [ev.strip() for ev in items if isinstance(ev, str) and ev.strip()]
        if cleaned:
            return cleaned
    ev = getattr(item, "evidence", "")
    if isinstance(ev, str) and ev.strip():
        return [ev.strip()]
    return []


def _content_tokens(text: str) -> set[str]:
    """Extract lightly stemmed alphanumeric content tokens, stripping stopwords."""
    raw_tokens = re.findall(r"[a-z0-9]+", text.lower())
    tokens: set[str] = set()
    for tok in raw_tokens:
        if tok in _STOPWORDS:
            continue
        if len(tok) > 5 and tok.endswith("ing"):
            tok = tok[:-3]
        elif len(tok) > 4 and tok.endswith("es"):
            tok = tok[:-2]
        elif len(tok) > 3 and tok.endswith("s"):
            tok = tok[:-1]
        if len(tok) > 4 and tok.endswith("e"):
            tok = tok[:-1]
        tokens.add(tok)
    return tokens


def evidence_exists_in_source(evidence: str, source_text: str) -> bool:
    """Return True if the evidence phrase appears in the original client request."""
    cleaned_evidence = evidence.strip()
    if len(cleaned_evidence) < 2:
        return False

    if cleaned_evidence in source_text:
        return True

    return _normalize_text(cleaned_evidence) in _normalize_text(source_text)


def detect_incomplete_json(raw_text: str) -> str | None:
    """Detect truncated or structurally incomplete JSON before calling json.loads."""
    if not raw_text or not raw_text.strip():
        return "AI returned an empty response."

    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        fence_match = re.match(
            r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL | re.IGNORECASE
        )
        if not fence_match:
            lines = cleaned.count("\n") + 1
            return (
                "Invalid JSON (incomplete or truncated): unclosed markdown code fence "
                f"(length={len(cleaned)} chars, lines={lines})."
            )
        cleaned = fence_match.group(1).strip()

    if not cleaned:
        return "AI returned an empty JSON payload."

    in_string = False
    escaped = False
    stack: list[str] = []
    for ch in cleaned:
        if in_string:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_string = False
        else:
            if ch == '"':
                in_string = True
            elif ch in "{[":
                stack.append(ch)
            elif ch == "}":
                if not stack or stack[-1] != "{":
                    return None
                stack.pop()
            elif ch == "]":
                if not stack or stack[-1] != "[":
                    return None
                stack.pop()

    lines = cleaned.count("\n") + 1
    if in_string:
        return (
            "Invalid JSON (incomplete or truncated): unterminated string literal "
            f"(length={len(cleaned)} chars, lines={lines})."
        )
    if stack:
        return (
            f"Invalid JSON (incomplete or truncated): unclosed '{stack[-1]}' "
            f"(open_depth={len(stack)}, length={len(cleaned)} chars, lines={lines})."
        )
    return None


def parse_json_response(raw_text: str) -> tuple[dict[str, Any] | None, str | None]:
    """Parse AI response text into a JSON dict, stripping optional markdown fences."""
    incomplete_error = detect_incomplete_json(raw_text)
    if incomplete_error:
        return None, incomplete_error

    cleaned = raw_text.strip()
    # Strip markdown code fences if the model included them despite instructions
    fence_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        return None, f"Invalid JSON returned by AI: {exc.msg} (line {exc.lineno}, col {exc.colno})."

    if not isinstance(parsed, dict):
        return None, "AI response JSON root must be an object."

    return parsed, None


def _deliverable_matches_confirmed(source_req: str, confirmed_refs: list[str]) -> bool:
    """Verify a deliverable's source_requirement maps to confirmed requirements (exact or safe paraphrase)."""
    if not confirmed_refs:
        return False

    norm_source = _normalize_text(source_req).strip(".,;:!?")
    if not norm_source:
        return False

    # 1. Direct or substring match against any confirmed requirement or its verified evidence
    for req in confirmed_refs:
        norm_req = _normalize_text(req).strip(".,;:!?")
        if not norm_req:
            continue
        if norm_source == norm_req:
            return True
        if (
            len(norm_source) >= 8
            and len(norm_req) >= 8
            and (norm_source in norm_req or norm_req in norm_source)
        ):
            return True

    # 2. Safe paraphrase match via content-token coverage against confirmed requirements
    source_tokens = _content_tokens(norm_source)
    if len(source_tokens) < 2:
        return False

    all_confirmed_tokens: set[str] = set()
    for req in confirmed_refs:
        req_tokens = _content_tokens(req)
        if not req_tokens:
            continue
        all_confirmed_tokens.update(req_tokens)
        overlap = len(source_tokens & req_tokens)
        if overlap >= 2 and (overlap / len(source_tokens)) >= 0.6:
            return True

    # Allow a deliverable that combines multiple confirmed requirements
    union_overlap = len(source_tokens & all_confirmed_tokens)
    return union_overlap >= 2 and (union_overlap / len(source_tokens)) >= 0.7


def build_project_brief(result: AnalysisResult) -> ProjectBriefSections:
    """Deterministically construct the editable project brief from validated analysis."""
    goals = [
        r.requirement for r in result.confirmed_requirements if r.category == "goal"
    ]
    target_users_list = [
        r.requirement
        for r in result.confirmed_requirements
        if r.category == "target_user"
    ]
    functional = [
        r.requirement
        for r in result.confirmed_requirements
        if r.category in ("functional", "technical", "constraint")
    ]
    non_functional = [
        r.requirement
        for r in result.confirmed_requirements
        if r.category == "non_functional"
    ]

    confirmed_objectives = goals if goals else (
        [r.requirement for r in result.confirmed_requirements[:3]]
        if result.confirmed_requirements
        else ["To be confirmed"]
    )

    target_users = (
        "; ".join(target_users_list) if target_users_list else "To be confirmed"
    )

    scope_and_deliverables = (
        [d.item for d in result.deliverables]
        if result.deliverables
        else ["To be confirmed"]
    )

    unclear_details = [
        f"{u.requirement} (Ambiguity: {u.ambiguity})"
        for u in result.unclear_requirements
    ]

    missing_information = [
        f"{m.field} [{m.importance.upper()}]: {m.reason}"
        for m in result.missing_requirements
    ]

    assumptions_requiring_confirmation = [
        q.question for q in result.clarification_questions
    ]

    return ProjectBriefSections(
        project_overview=result.project_overview,
        confirmed_objectives=confirmed_objectives,
        target_users=target_users,
        confirmed_functional_requirements=(
            functional if functional else ["To be confirmed"]
        ),
        confirmed_non_functional_requirements=(
            non_functional if non_functional else ["To be confirmed"]
        ),
        scope_and_deliverables=scope_and_deliverables,
        unclear_details=unclear_details,
        missing_information=missing_information,
        assumptions_requiring_confirmation=assumptions_requiring_confirmation,
    )


_CONTRADICTION_MARKERS = (
    "contradiction:",
    "contradiction between",
    "contradictory requirements",
    "contradictory architecture",
    "conflicting requirements",
    "mutually exclusive",
    "technically incompatible",
    "incompatible requirements",
)


def _text_overlaps_contradiction(candidate_text: str, contra_ref: str) -> bool:
    """Detect direct substring or strong content-token overlap between a candidate and a contradiction side."""
    norm_cand = _normalize_text(candidate_text)
    norm_ref = _normalize_text(contra_ref)
    if len(norm_cand) < 8 or len(norm_ref) < 8:
        return False

    if norm_cand in norm_ref or norm_ref in norm_cand:
        return True

    cand_tokens = _content_tokens(norm_cand)
    ref_tokens = _content_tokens(norm_ref)
    if len(cand_tokens) < 2 or len(ref_tokens) < 2:
        return False

    overlap = len(cand_tokens & ref_tokens)
    return overlap >= 2 and (
        (overlap / len(cand_tokens)) >= 0.6 or (overlap / len(ref_tokens)) >= 0.6
    )


def _deliverable_combines_contradiction_sides(
    deliverable_text: str, contradiction_pairs: list[tuple[str, str]]
) -> bool:
    """Detect when a deliverable item or source_requirement merges two incompatible sides."""
    deliv_tokens = _content_tokens(deliverable_text)
    if len(deliv_tokens) < 2:
        return False

    for side_a, side_b in contradiction_pairs:
        tokens_a = _content_tokens(side_a)
        tokens_b = _content_tokens(side_b)
        unique_a = tokens_a - tokens_b
        unique_b = tokens_b - tokens_a
        if not unique_a or not unique_b:
            continue
        if (deliv_tokens & unique_a) and (deliv_tokens & unique_b):
            return True
    return False


def _collect_contradiction_refs(
    result: AnalysisResult,
) -> tuple[list[str], list[tuple[str, str]]]:
    """Collect verified contradiction phrases and (side_a, side_b) pairs from structured and legacy fields."""
    refs: list[str] = []
    pairs: list[tuple[str, str]] = []

    for item in result.unclear_requirements:
        combined = f"{item.requirement} {item.ambiguity}".lower()
        is_contra = (
            item.is_contradiction
            or len(item.conflicting_requirements) >= 2
            or any(marker in combined for marker in _CONTRADICTION_MARKERS)
        )
        if not is_contra:
            continue

        if item.evidence:
            refs.append(item.evidence)
        for ref in item.conflicting_requirements:
            refs.append(ref.evidence)
            refs.append(ref.requirement)

        if len(item.conflicting_requirements) >= 2:
            for i in range(len(item.conflicting_requirements)):
                for j in range(i + 1, len(item.conflicting_requirements)):
                    pairs.append(
                        (
                            f"{item.conflicting_requirements[i].requirement} {item.conflicting_requirements[i].evidence}",
                            f"{item.conflicting_requirements[j].requirement} {item.conflicting_requirements[j].evidence}",
                        )
                    )

    for contra in result.contradictions:
        refs.extend(contra.evidence)
        for ref in contra.conflicting_requirements:
            refs.append(ref.evidence)
            refs.append(ref.requirement)
        for i in range(len(contra.conflicting_requirements)):
            for j in range(i + 1, len(contra.conflicting_requirements)):
                pairs.append(
                    (
                        f"{contra.conflicting_requirements[i].requirement} {contra.conflicting_requirements[i].evidence}",
                        f"{contra.conflicting_requirements[j].requirement} {contra.conflicting_requirements[j].evidence}",
                    )
                )

    return refs, pairs


def _find_contradiction_conflicts(result: AnalysisResult) -> list[str]:
    """Ensure requirements flagged as contradictory are not also confirmed or turned into deliverables."""
    contradiction_refs, contradiction_pairs = _collect_contradiction_refs(result)
    if not contradiction_refs and not contradiction_pairs:
        return []

    errors: list[str] = []
    for idx, conf in enumerate(result.confirmed_requirements, start=1):
        for contra_ref in contradiction_refs:
            if _text_overlaps_contradiction(conf.evidence, contra_ref) or _text_overlaps_contradiction(
                conf.requirement, contra_ref
            ):
                errors.append(
                    f"Confirmed requirement #{idx} ('{conf.requirement}') overlaps with a contradictory unclear requirement and must not be confirmed until resolved."
                )
                break

    for idx, deliverable in enumerate(result.deliverables, start=1):
        matched_contra = False
        for contra_ref in contradiction_refs:
            if _text_overlaps_contradiction(
                deliverable.source_requirement, contra_ref
            ) or _text_overlaps_contradiction(deliverable.item, contra_ref):
                errors.append(
                    f"Deliverable #{idx} ('{deliverable.item}') is derived from a contradictory requirement and must be excluded until resolved."
                )
                matched_contra = True
                break

        if not matched_contra and (
            _deliverable_combines_contradiction_sides(deliverable.item, contradiction_pairs)
            or _deliverable_combines_contradiction_sides(
                deliverable.source_requirement, contradiction_pairs
            )
        ):
            errors.append(
                f"Deliverable #{idx} ('{deliverable.item}') combines mutually incompatible requirements and must be excluded until resolved."
            )

    return errors


def validate_analysis_payload(
    raw_data: dict[str, Any], source_text: str
) -> tuple[AnalysisResult | None, list[str]]:
    """Validate AI output against Pydantic schema and deterministic evidence rules."""
    try:
        result = AnalysisResult.model_validate(raw_data)
    except ValidationError as exc:
        errors = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err["loc"])
            errors.append(f"Schema error at '{loc}': {err['msg']}")
        return None, errors

    errors: list[str] = []

    for idx, item in enumerate(result.confirmed_requirements, start=1):
        entries = _get_evidence_entries(item)
        if not entries:
            errors.append(
                f"Confirmed requirement #{idx} ('{item.requirement}') is missing supporting evidence."
            )
            continue
        for ev_idx, ev in enumerate(entries, start=1):
            if not evidence_exists_in_source(ev, source_text):
                label = (
                    f"evidence #{ev_idx}"
                    if len(entries) > 1
                    else "evidence"
                )
                errors.append(
                    f"Confirmed requirement #{idx} {label} not found verbatim in original request for '{item.requirement}': '{ev}'"
                )

    for idx, item in enumerate(result.unclear_requirements, start=1):
        entries = _get_evidence_entries(item)
        if not entries:
            errors.append(
                f"Unclear requirement #{idx} ('{item.requirement}') is missing supporting evidence."
            )
        else:
            for ev_idx, ev in enumerate(entries, start=1):
                if not evidence_exists_in_source(ev, source_text):
                    label = (
                        f"evidence #{ev_idx}"
                        if len(entries) > 1
                        else "evidence"
                    )
                    errors.append(
                        f"Unclear requirement #{idx} {label} not found verbatim in original request for '{item.requirement}': '{ev}'"
                    )
        for ref_idx, ref in enumerate(item.conflicting_requirements, start=1):
            if not evidence_exists_in_source(ref.evidence, source_text):
                errors.append(
                    f"Unclear requirement #{idx} conflicting side #{ref_idx} evidence not found verbatim in original request: '{ref.evidence}'"
                )

    for idx, contra in enumerate(result.contradictions, start=1):
        for ev_idx, ev in enumerate(contra.evidence, start=1):
            if not evidence_exists_in_source(ev, source_text):
                errors.append(
                    f"Contradiction #{idx} evidence #{ev_idx} not found verbatim in original request: '{ev}'"
                )
        for ref_idx, ref in enumerate(contra.conflicting_requirements, start=1):
            if not evidence_exists_in_source(ref.evidence, source_text):
                errors.append(
                    f"Contradiction #{idx} conflicting side #{ref_idx} evidence not found verbatim in original request: '{ref.evidence}'"
                )

    for idx, item in enumerate(result.vague_terms, start=1):
        entries = _get_evidence_entries(item)
        if not entries:
            errors.append(
                f"Vague term #{idx} ('{item.term}') is missing supporting evidence."
            )
            continue
        for ev_idx, ev in enumerate(entries, start=1):
            if not evidence_exists_in_source(ev, source_text):
                label = (
                    f"evidence #{ev_idx}"
                    if len(entries) > 1
                    else "evidence"
                )
                errors.append(
                    f"Vague term #{idx} ('{item.term}') {label} not found verbatim in original request: '{ev}'"
                )

    confirmed_refs = [
        ref
        for r in result.confirmed_requirements
        for ref in (r.requirement, *_get_evidence_entries(r))
    ]
    for idx, deliverable in enumerate(result.deliverables, start=1):
        if not _deliverable_matches_confirmed(
            deliverable.source_requirement, confirmed_refs
        ):
            errors.append(
                f"Deliverable #{idx} ('{deliverable.item}') is not backed by a confirmed requirement: '{deliverable.source_requirement}'"
            )

    if errors:
        return None, errors

    contradiction_errors = _find_contradiction_conflicts(result)
    if contradiction_errors:
        return None, contradiction_errors

    _deduplicate_and_normalize_classifications(result)
    consistency_errors = validate_consistency_invariants(result)
    if consistency_errors:
        return None, consistency_errors

    result.project_brief = build_project_brief(result)
    return result, []


def _merge_evidence_items(existing: Any, duplicate: Any) -> None:
    """Merge distinct verbatim evidence entries from a duplicate requirement into existing."""
    existing_items = list(
        existing.evidence_items
        or ([existing.evidence] if existing.evidence else [])
    )
    for ev in (
        duplicate.evidence_items
        or ([duplicate.evidence] if duplicate.evidence else [])
    ):
        if ev not in existing_items:
            existing_items.append(ev)
    existing.evidence_items = existing_items
    if len(existing_items) > 1:
        existing.evidence = " | ".join(existing_items)


def _deduplicate_and_normalize_classifications(result: AnalysisResult) -> None:
    """Merge genuine duplicates and enforce disjoint Confirmed/Unclear/Missing sets."""
    # 1. Deduplicate unclear requirements by normalized requirement text, merging evidence
    unclear_by_key: dict[str, Any] = {}
    for u in result.unclear_requirements:
        key = _normalize_text(u.requirement).strip(".,;:!?")
        if key not in unclear_by_key:
            unclear_by_key[key] = u
        else:
            _merge_evidence_items(unclear_by_key[key], u)
    result.unclear_requirements = list(unclear_by_key.values())

    # 2. Deduplicate confirmed requirements and exclude any overlapping unclear item
    confirmed_by_key: dict[str, Any] = {}
    for c in result.confirmed_requirements:
        key = _normalize_text(c.requirement).strip(".,;:!?")
        if key in unclear_by_key:
            # Never promote an unclear requirement into confirmed
            continue
        if key not in confirmed_by_key:
            confirmed_by_key[key] = c
        else:
            _merge_evidence_items(confirmed_by_key[key], c)
    result.confirmed_requirements = list(confirmed_by_key.values())

    # 3. Deduplicate missing requirements and remove only exact/colon-field confirmed matches
    confirmed_texts = list(confirmed_by_key.keys())
    missing_by_key: dict[str, Any] = {}
    for m in result.missing_requirements:
        m_key = _normalize_text(m.field).strip(".,;:!?")
        if not m_key:
            continue
        already_confirmed = any(
            ck == m_key or ck.startswith(f"{m_key}:")
            for ck in confirmed_texts
        )
        if already_confirmed:
            continue
        if m_key not in missing_by_key:
            missing_by_key[m_key] = m
    result.missing_requirements = list(missing_by_key.values())

    # 4. Deduplicate vague terms and deliverables
    seen_vague: set[tuple[str, str]] = set()
    deduped_vague = []
    for vt in result.vague_terms:
        vk = (_normalize_text(vt.term), _normalize_text(vt.evidence))
        if vk not in seen_vague:
            seen_vague.add(vk)
            deduped_vague.append(vt)
    result.vague_terms = deduped_vague

    seen_deliv: set[str] = set()
    deduped_deliv = []
    for d in result.deliverables:
        dk = _normalize_text(d.item).strip(".,;:!?")
        if dk not in seen_deliv:
            seen_deliv.add(dk)
            deduped_deliv.append(d)
    result.deliverables = deduped_deliv


def validate_consistency_invariants(result: AnalysisResult) -> list[str]:
    """Verify classification disjointness, uniqueness, and total count invariants."""
    errors: list[str] = []
    conf_keys = [
        _normalize_text(c.requirement).strip(".,;:!?")
        for c in result.confirmed_requirements
    ]
    unclear_keys = [
        _normalize_text(u.requirement).strip(".,;:!?")
        for u in result.unclear_requirements
    ]
    missing_keys = [
        _normalize_text(m.field).strip(".,;:!?")
        for m in result.missing_requirements
    ]

    if len(conf_keys) != len(set(conf_keys)):
        errors.append("Confirmed requirements contain unresolved duplicates.")
    if len(unclear_keys) != len(set(unclear_keys)):
        errors.append("Unclear requirements contain unresolved duplicates.")
    if len(missing_keys) != len(set(missing_keys)):
        errors.append("Missing requirements contain unresolved duplicates.")

    overlap = set(conf_keys) & set(unclear_keys)
    if overlap:
        errors.append(
            "Requirements cannot appear in both Confirmed and Unclear classifications."
        )

    total = (
        len(result.confirmed_requirements)
        + len(result.unclear_requirements)
        + len(result.missing_requirements)
    )
    if total != len(conf_keys) + len(unclear_keys) + len(missing_keys):
        errors.append("Classification total invariant failed.")

    return errors
