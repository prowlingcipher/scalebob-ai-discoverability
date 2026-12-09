"""Versioned file headers shared by the offline Module 01 workflow."""

SCHEMA_VERSION = "1.0"
PROMPT_COLUMNS = (
    "prompt_id", "exact_prompt", "product", "persona", "target_market", "language",
    "stage", "prompt_class", "buyer_constraint", "priority", "priority_rationale",
    "evidence_kind", "context_claim_ids", "evidence_refs", "review_status",
)
FINDING_COLUMNS = (
    "finding_id", "observation_ids", "prompt_ids", "brand", "entity_type",
    "mention_scope", "mention", "recommendation", "explicit_rank", "evidence_field",
    "evidence_excerpt", "citation_refs", "context_claim_ids", "claim_assessment",
    "interpretation", "uncertainty",
)
CITATION_COLUMNS = (
    "source_id", "url", "source_type", "access_status", "accessed_on",
    "observation_ids", "mentioned_brands", "target_presence", "evidence",
    "evidence_ref", "limitations", "opportunity_hypothesis", "priority",
    "priority_rationale", "next_action", "finding_ids", "context_claim_ids",
)
PROMPT_CLASSES = {"unbranded", "branded", "competitor-comparison"}
STAGES = {"problem", "category", "constraint", "brand-factual", "brand-criterion", "comparison"}
STATUSES = {"success", "partial", "failed", "no-answer"}
