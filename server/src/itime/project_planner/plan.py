"""Evidence-linked project plans and task DAGs for the project planner MVP."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

ReviewStatus = Literal["needs_review", "user_confirmed", "rejected"]
BasisType = Literal["source_fact", "user_goal", "model_inference"]


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


class EvidenceSource(BaseModel):
    source_id: str = Field(default_factory=lambda: f"src-{uuid4().hex[:12]}")
    label: str
    source_type: str = (
        "user_input"  # course_requirement, user_input, file_excerpt, pxplore_profile, pxplore_state
    )
    excerpt: str
    locator: str | None = None  # file, page, section, session ID, or API object ID
    reliability: Literal["primary", "user_report", "derived", "unknown"] = "unknown"
    confirmed: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)


class ProfileClaim(BaseModel):
    claim_id: str = Field(default_factory=lambda: f"claim-{uuid4().hex[:10]}")
    dimension: str
    statement: str
    basis_type: BasisType
    basis_refs: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    review_status: ReviewStatus = "needs_review"


class Deliverable(BaseModel):
    deliverable_id: str = Field(default_factory=lambda: f"out-{uuid4().hex[:10]}")
    parent_id: str | None = None
    title: str
    description: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    basis_type: BasisType = "model_inference"
    basis_refs: list[str] = Field(default_factory=list)
    review_status: ReviewStatus = "needs_review"


class WorkflowStep(BaseModel):
    step_id: str = Field(default_factory=lambda: f"step-{uuid4().hex[:8]}")
    action: str
    inputs: list[str] = Field(default_factory=list)
    output: str | None = None
    done_when: str
    basis_refs: list[str] = Field(default_factory=list)


class PlanNode(BaseModel):
    node_id: str
    title: str
    description: str = ""
    task_type: str = "task"
    required: bool = True
    workflow: list[WorkflowStep] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    deliverable_refs: list[str] = Field(default_factory=list)
    basis_type: BasisType = "model_inference"
    basis_refs: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    review_status: ReviewStatus = "needs_review"


class PlanEdge(BaseModel):
    basis_quotes: dict[str, str] = Field(default_factory=dict)
    edge_id: str = Field(default_factory=lambda: f"edge-{uuid4().hex[:8]}")
    source_node_id: str
    target_node_id: str
    relation: Literal["requires"] = "requires"
    reason: str
    basis_type: BasisType = "model_inference"
    basis_refs: list[str] = Field(default_factory=list)
    review_status: ReviewStatus = "needs_review"


class ProjectPlan(BaseModel):
    schema_version: str = "1.0"
    plan_id: str = Field(default_factory=lambda: f"plan-{uuid4().hex[:12]}")
    title: str
    project_goal: str
    learner_id: str | None = None
    profile_id: str | None = None
    subject_id: str | None = None
    course_id: str | None = None
    status: Literal["draft", "confirmed"] = "draft"
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)
    learner_context: dict[str, Any] = Field(default_factory=dict)
    evidence_sources: list[EvidenceSource] = Field(default_factory=list)
    profile_claims: list[ProfileClaim] = Field(default_factory=list)
    deliverables: list[Deliverable] = Field(default_factory=list)
    nodes: list[PlanNode] = Field(default_factory=list)
    edges: list[PlanEdge] = Field(default_factory=list)
    generation: dict[str, Any] = Field(default_factory=dict)

    @field_validator("title", "project_goal")
    @classmethod
    def _require_nonempty(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("must not be empty")
        return value


def validate_plan(plan: ProjectPlan) -> list[dict[str, Any]]:
    """Validate references, deliverable coverage, and acyclic task dependencies."""
    issues: list[dict[str, Any]] = []
    source_ids = [item.source_id for item in plan.evidence_sources]
    deliverable_ids = [item.deliverable_id for item in plan.deliverables]
    node_ids = [item.node_id for item in plan.nodes]

    for label, values in (
        ("source_id", source_ids),
        ("deliverable_id", deliverable_ids),
        ("node_id", node_ids),
    ):
        duplicates = sorted({value for value in values if values.count(value) > 1})
        if duplicates:
            issues.append({"code": "duplicate_ids", "field": label, "ids": duplicates})

    known_sources = set(source_ids)
    external = {
        s.source_id: s.excerpt
        for s in plan.evidence_sources
        if s.source_type == "external_knowledge"
    }
    known_deliverables = set(deliverable_ids)
    known_nodes = set(node_ids)
    if not plan.deliverables:
        issues.append({"code": "empty_deliverable_hierarchy"})
    if not plan.nodes:
        issues.append({"code": "empty_task_graph"})

    def check_refs(owner_type: str, owner_id: str, refs: list[str]) -> None:
        for ref in refs:
            if ref not in known_sources:
                issues.append(
                    {
                        "code": "unknown_evidence_ref",
                        "owner_type": owner_type,
                        "owner_id": owner_id,
                        "source_id": ref,
                    }
                )

    for claim in plan.profile_claims:
        check_refs("profile_claim", claim.claim_id, claim.basis_refs)
        if external.keys() & set(claim.basis_refs):
            issues.append({"code": "knowledge_is_not_learner_evidence", "claim_id": claim.claim_id})
        if not claim.basis_refs:
            issues.append(
                {
                    "code": "unsupported_claim",
                    "owner_type": "profile_claim",
                    "owner_id": claim.claim_id,
                }
            )
    for item in plan.deliverables:
        check_refs("deliverable", item.deliverable_id, item.basis_refs)
        if not item.basis_refs:
            issues.append(
                {"code": "unsupported_deliverable", "deliverable_id": item.deliverable_id}
            )
        if item.parent_id and item.parent_id not in known_deliverables:
            issues.append(
                {
                    "code": "unknown_deliverable_parent",
                    "deliverable_id": item.deliverable_id,
                    "parent_id": item.parent_id,
                }
            )
    parent_by_id = {item.deliverable_id: item.parent_id for item in plan.deliverables}
    for deliverable_id in parent_by_id:
        chain = set()
        current = deliverable_id
        while current and current in parent_by_id:
            if current in chain:
                issues.append(
                    {"code": "deliverable_hierarchy_cycle", "deliverable_id": deliverable_id}
                )
                break
            chain.add(current)
            current = parent_by_id[current]
    for node in plan.nodes:
        check_refs("task_node", node.node_id, node.basis_refs)
        if not node.basis_refs:
            issues.append({"code": "unsupported_task", "node_id": node.node_id})
        unknown_outputs = sorted(set(node.deliverable_refs) - known_deliverables)
        if unknown_outputs:
            issues.append(
                {
                    "code": "unknown_deliverable_ref",
                    "node_id": node.node_id,
                    "deliverable_ids": unknown_outputs,
                }
            )
        if not node.workflow:
            issues.append({"code": "task_missing_workflow", "node_id": node.node_id})
        if not node.acceptance_criteria:
            issues.append({"code": "task_missing_acceptance", "node_id": node.node_id})
        meta_patterns = (
            "生成画像",
            "生成交付物结构",
            "构建交付物层次",
            "设计任务dag",
            "设计任务 DAG",
            "生成任务dag",
            "生成任务 DAG",
            "确定任务依赖边",
            "导出计划json",
            "导出计划 JSON",
            "整合并导出计划",
            "梳理项目目标与约束",
            "定义dag结构",
            "定义 DAG 结构",
        )
        text_to_check = " ".join(
            [node.title, node.description] + [step.action for step in node.workflow]
        ).lower()
        matched = [pattern for pattern in meta_patterns if pattern.lower() in text_to_check]
        if matched:
            issues.append(
                {
                    "code": "planner_meta_task_in_project_plan",
                    "node_id": node.node_id,
                    "matched_patterns": matched,
                }
            )
        for step in node.workflow:
            if not step.action.strip():
                issues.append({"code": "workflow_action_empty", "step_id": step.step_id})
            if not step.done_when.strip():
                issues.append({"code": "workflow_done_when_empty", "step_id": step.step_id})
            check_refs("workflow_step", step.step_id, step.basis_refs)
            if not step.basis_refs:
                issues.append({"code": "unsupported_workflow_step", "step_id": step.step_id})

    covered = {deliverable_id for node in plan.nodes for deliverable_id in node.deliverable_refs}
    for deliverable_id in sorted(known_deliverables - covered):
        issues.append({"code": "deliverable_without_task", "deliverable_id": deliverable_id})

    adjacency: dict[str, list[str]] = {node_id: [] for node_id in node_ids}
    indegree: dict[str, int] = {node_id: 0 for node_id in node_ids}
    seen_edges = set()
    for edge in plan.edges:
        check_refs("dependency_edge", edge.edge_id, edge.basis_refs)
        for ref, quote in edge.basis_quotes.items():
            if (
                ref not in edge.basis_refs
                or not quote.strip()
                or quote not in external.get(ref, "")
            ):
                issues.append(
                    {"code": "invalid_dependency_quote", "edge_id": edge.edge_id, "source_id": ref}
                )
        for ref in external.keys() & set(edge.basis_refs):
            if edge.basis_type == "source_fact" and ref not in edge.basis_quotes:
                issues.append(
                    {"code": "missing_dependency_quote", "edge_id": edge.edge_id, "source_id": ref}
                )
        if not edge.basis_refs:
            issues.append({"code": "unsupported_dependency", "edge_id": edge.edge_id})
        if edge.source_node_id not in known_nodes or edge.target_node_id not in known_nodes:
            issues.append({"code": "unknown_edge_endpoint", "edge_id": edge.edge_id})
            continue
        pair = (edge.source_node_id, edge.target_node_id)
        if pair in seen_edges:
            issues.append({"code": "duplicate_edge", "edge_id": edge.edge_id})
            continue
        seen_edges.add(pair)
        adjacency[edge.source_node_id].append(edge.target_node_id)
        indegree[edge.target_node_id] += 1

    queue = [node_id for node_id, degree in indegree.items() if degree == 0]
    visited = 0
    while queue:
        current = queue.pop()
        visited += 1
        for target in adjacency[current]:
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)
    if visited != len(node_ids):
        issues.append({"code": "dependency_cycle"})

    return issues
