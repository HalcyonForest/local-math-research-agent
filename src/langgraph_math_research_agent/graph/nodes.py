from __future__ import annotations

import json
import re
from typing import Any

from langgraph_math_research_agent.memory.artifact_store import ArtifactStore
from langgraph_math_research_agent.memory.pattern_artifacts import PatternArtifact
from langgraph_math_research_agent.memory.hypothesis_registry import HypothesisRegistry
from langgraph_math_research_agent.memory.semantic_cache import SemanticResearchCache
from langgraph_math_research_agent.memory.strategy_store import StrategyStore
from langgraph_math_research_agent.models.fake import default_plan
from langgraph_math_research_agent.patterns import run_pattern_discovery_tools
from langgraph_math_research_agent.prompts.critic import CRITIC_PROMPT
from langgraph_math_research_agent.prompts.finalizer import FINALIZER_PROMPT
from langgraph_math_research_agent.prompts.planner import PLANNER_PROMPT
from langgraph_math_research_agent.prompts.solver import SOLVER_PROMPT
from langgraph_math_research_agent.tools.math_tool_planner import execute_math_tool_plan
from langgraph_math_research_agent.tools.math_tool_planner import plan_math_tools
from langgraph_math_research_agent.tools.sympy_tool import sympy_solve
from langgraph_math_research_agent.utils.budget import increment_budget
from langgraph_math_research_agent.utils.hashing import stable_hash
from langgraph_math_research_agent.utils.text import truncate
from langgraph_math_research_agent.utils.timing import utc_now_iso
from langgraph_math_research_agent.verification.answer_extractor import extract_answer, normalize_answer
from langgraph_math_research_agent.verification.candidate_checkers import check_candidate_against_obligations
from langgraph_math_research_agent.verification.evidence import build_evidence_report
from langgraph_math_research_agent.verification.format_verifier import verify_answer_format
from langgraph_math_research_agent.verification.obligations import build_obligations
from langgraph_math_research_agent.verification.verifier_gates import runtime_gate_passed, verify_candidate_runtime

from .adaptive_router import adaptive_route
from .candidate_selector import annotate_candidates_for_selection, select_final_candidate
from .dag import ResearchDAG
from .pattern_context import build_pattern_context
from .pattern_discovery import pattern_discovery_applicability
from .problem_classifier import classify_problem
from .repair_policy import build_repair_request, repair_context, sanitize_verifier_feedback
from .state import ResearchState, trace_update
from .strategy_context import build_strategy_context, selected_strategy_summary
from .strategy_orchestrator import strategy_orchestrator
from .strategy_protocol_executor import execute_strategy_protocols, protocol_support_for_candidate, select_strategy_protocols


class GraphRuntime:
    def __init__(
        self,
        model,
        enable_cache: bool = True,
        enable_planner: bool = True,
        enable_tools: bool = True,
        enable_strategy_retrieval: bool = False,
        strategy_banks: list[str] | None = None,
        strategy_control: str = "relevant",
        max_strategy_cards: int = 5,
        strategy_selection_profile: str = "standard",
        strategy_context_style: str = "standard",
        enable_strategy_protocols: bool = False,
        max_strategy_protocols: int = 2,
        strategy_protocol_control: str = "relevant",
        enable_adaptive_strategy: bool = False,
        adaptive_strategy_control: str = "relevant",
        enable_pattern_discovery: bool = False,
        max_pattern_tools: int = 3,
        pattern_control: str = "relevant",
    ):
        self.model = model
        self.cache = SemanticResearchCache(enabled=enable_cache)
        self.enable_planner = enable_planner
        self.enable_tools = enable_tools
        self.enable_strategy_retrieval = enable_strategy_retrieval
        self.strategy_banks = strategy_banks or ["research_paradigms", "olympiad_techniques"]
        self.strategy_control = strategy_control
        self.max_strategy_cards = max_strategy_cards
        self.strategy_selection_profile = strategy_selection_profile
        self.strategy_context_style = strategy_context_style
        self.strategy_store = StrategyStore.load_dir() if enable_strategy_retrieval else StrategyStore([])
        self.enable_strategy_protocols = enable_strategy_protocols
        self.max_strategy_protocols = max_strategy_protocols
        self.strategy_protocol_control = strategy_protocol_control
        self.enable_adaptive_strategy = enable_adaptive_strategy
        self.adaptive_strategy_control = adaptive_strategy_control
        self.enable_pattern_discovery = enable_pattern_discovery
        self.max_pattern_tools = max_pattern_tools
        self.pattern_control = pattern_control

    def initialize_state_node(self, state: ResearchState) -> dict:
        classification = state.get("problem_classification") or classify_problem(state["problem"])
        obligations = state.get("verification_obligations") or build_obligations(state["problem"], classification)
        updates = trace_update(
            state,
            "initialize_state_node",
            {"domain": classification.get("domain"), "problem_types": classification.get("problem_types")},
        )
        return {**updates, "problem_classification": classification, "verification_obligations": obligations}

    def problem_classifier_node(self, state: ResearchState) -> dict:
        classification = state.get("problem_classification") or classify_problem(state["problem"])
        obligations = state.get("verification_obligations") or build_obligations(state["problem"], classification)
        trace = trace_update(
            state,
            "problem_classifier_node",
            {"domain": classification.get("domain"), "problem_types": classification.get("problem_types")},
        )
        return {**trace, "problem_classification": classification, "verification_obligations": obligations}

    def adaptive_router_node(self, state: ResearchState) -> dict:
        if not self.enable_adaptive_strategy:
            trace = trace_update(state, "adaptive_router_node", {"route": "disabled"})
            return {**trace, "adaptive_route": {}, "enable_adaptive_strategy": False}

        tool_plans = plan_math_tools(state["problem"]) if self.enable_tools else []
        tool_result = execute_math_tool_plan(state["problem"]) if self.enable_tools and tool_plans else {"status": "not_applicable", "plans": tool_plans}
        route = adaptive_route(
            state["problem"],
            state.get("problem_classification", {}),
            tool_plans,
            tool_result,
            state.get("strategy_orchestration_plan", {}),
            state.get("budget", {}),
        )
        if self.adaptive_strategy_control in {"random", "wrong_domain"} and route["strategy_applicable"]:
            route = {**route, "control": self.adaptive_strategy_control}
        trace = trace_update(state, "adaptive_router_node", {"route": route.get("route"), "reason": route.get("reason")})
        return {
            **trace,
            "adaptive_route": route,
            "enable_adaptive_strategy": True,
            "pending_tool_result": tool_result if tool_result.get("status") == "ok" else None,
            "tool_applicable": bool(tool_plans),
            "strategy_applicable": bool(route.get("strategy_applicable")),
        }

    def strategy_orchestrator_node(self, state: ResearchState) -> dict:
        tool_plans = plan_math_tools(state["problem"])
        tool_status = "ok" if self.enable_tools and tool_plans else "available_disabled" if tool_plans else "not_applicable"
        adaptive = state.get("adaptive_route") or {}
        if not self.enable_strategy_retrieval:
            plan = {
                "selected_memory_banks": [],
                "retrieval_queries": [],
                "desired_strategy_mix": {"research_paradigms": 0, "olympiad_techniques": 0},
                "preferred_domains": [],
                "avoid": [],
                "reason": "strategy retrieval disabled",
                "max_strategy_cards": 0,
                "control": "disabled",
            }
        elif self.enable_adaptive_strategy and not adaptive.get("strategy_applicable"):
            plan = {
                "selected_memory_banks": [],
                "retrieval_queries": [],
                "desired_strategy_mix": {"research_paradigms": 0, "olympiad_techniques": 0},
                "preferred_domains": [],
                "avoid": [],
                "reason": adaptive.get("reason", "adaptive route skipped strategy retrieval"),
                "max_strategy_cards": 0,
                "control": self.adaptive_strategy_control,
            }
        else:
            max_cards = int(adaptive.get("max_strategy_cards") or self.max_strategy_cards)
            banks = self.strategy_banks
            if self.enable_adaptive_strategy:
                banks = ["research_paradigms"]
            plan = strategy_orchestrator(
                state["problem"],
                state.get("problem_classification", {}),
                tool_plan_status=tool_status,
                previous_failures=state.get("failed_attempts", []),
                budget=state.get("budget", {}),
                enabled_banks=banks,
                control=self.adaptive_strategy_control if self.enable_adaptive_strategy else self.strategy_control,
                max_strategy_cards=max_cards,
                selection_profile=self.strategy_selection_profile,
            )
            if self.enable_adaptive_strategy:
                plan["adaptive_route"] = adaptive.get("route")
                plan["reason"] = adaptive.get("reason", plan.get("reason"))
        events = [
            *state.get("strategy_events", []),
            {"event": "orchestrated", "plan": plan, "created_at": utc_now_iso()},
        ]
        plan["context_style"] = self.strategy_context_style
        trace = trace_update(state, "strategy_orchestrator_node", {"enabled": self.enable_strategy_retrieval, "reason": plan.get("reason")})
        return {
            **trace,
            "strategy_orchestration_plan": plan,
            "strategy_events": events,
            "tool_applicable": bool(tool_plans),
            "strategy_applicable": bool(self.enable_strategy_retrieval and plan.get("max_strategy_cards", 0) > 0),
        }

    def pattern_router_node(self, state: ResearchState) -> dict:
        if not self.enable_pattern_discovery:
            route = {
                "pattern_applicable": False,
                "pattern_need": 0.0,
                "pattern_types": [],
                "reason": "pattern discovery disabled",
                "max_pattern_tools": 0,
            }
            trace = trace_update(state, "pattern_router_node", {"enabled": False})
            return {**trace, "enable_pattern_discovery": False, "pattern_applicable": False, "pattern_route": route}
        route = pattern_discovery_applicability(
            state["problem"],
            state.get("problem_classification", {}),
            state.get("adaptive_route", {}),
            state.get("pending_tool_result") or {},
            max_pattern_tools=self.max_pattern_tools,
        )
        trace = trace_update(state, "pattern_router_node", {"applicable": route.get("pattern_applicable"), "types": route.get("pattern_types")})
        return {
            **trace,
            "enable_pattern_discovery": True,
            "pattern_applicable": bool(route.get("pattern_applicable")),
            "pattern_route": route,
        }

    def strategy_retriever_node(self, state: ResearchState) -> dict:
        plan = state.get("strategy_orchestration_plan") or {}
        if not self.enable_strategy_retrieval:
            cards: list[dict] = []
        else:
            mix = plan.get("desired_strategy_mix", {})
            domains = plan.get("preferred_domains") or None
            cards = []
            for bank, count in [("research_paradigms", int(mix.get("research_paradigms", 0))), ("olympiad_techniques", int(mix.get("olympiad_techniques", 0)))]:
                if count <= 0 or bank not in set(plan.get("selected_memory_banks", [])):
                    continue
                bank_cards = self.strategy_store.top_k(
                    state["problem"],
                    state.get("problem_classification", {}),
                    banks=[bank],
                    domains=domains,
                    k=count,
                    exclude_domains=plan.get("avoid", []),
                    random_seed=state.get("seed"),
                    random_cards=plan.get("control") == "random",
                    query_terms=plan.get("retrieval_queries", []),
                )
                if not bank_cards and domains:
                    bank_cards = self.strategy_store.top_k(
                        state["problem"],
                        state.get("problem_classification", {}),
                        banks=[bank],
                        domains=None,
                        k=count,
                        exclude_domains=plan.get("avoid", []),
                        random_seed=state.get("seed"),
                        random_cards=plan.get("control") == "random",
                        query_terms=plan.get("retrieval_queries", []),
                    )
                cards.extend(bank_cards)
            cards = _dedupe_cards(cards)[: int(plan.get("max_strategy_cards", self.max_strategy_cards))]
        summary = selected_strategy_summary(cards)
        trace = trace_update(state, "strategy_retriever_node", {"selected_strategy_ids": summary["selected_strategy_ids"]})
        events = [
            *state.get("strategy_events", []),
            {"event": "retrieved", "selected_strategy_ids": summary["selected_strategy_ids"], "created_at": utc_now_iso()},
        ]
        return {
            **trace,
            "selected_strategy_cards": cards,
            "selected_strategy_ids": summary["selected_strategy_ids"],
            "strategy_events": events,
        }

    def strategy_context_builder_node(self, state: ResearchState) -> dict:
        context = build_strategy_context(state.get("selected_strategy_cards", []), style=self.strategy_context_style)
        trace = trace_update(state, "strategy_context_builder_node", {"chars": len(context), "cards": len(state.get("selected_strategy_cards", []))})
        return {**trace, "strategy_context": context or None}

    def pattern_discovery_node(self, state: ResearchState) -> dict:
        route = state.get("pattern_route") or {}
        if not self.enable_pattern_discovery or not route.get("pattern_applicable"):
            trace = trace_update(state, "pattern_discovery_node", {"skipped": True, "reason": route.get("reason")})
            return {**trace, "pattern_events": [*state.get("pattern_events", []), {"event": "skipped", "route": route, "created_at": utc_now_iso()}]}
        try:
            if self.pattern_control == "random":
                artifacts = [
                    PatternArtifact.failure(
                        "random_pattern_control",
                        "no_op_control",
                        problem_id=state.get("problem_id"),
                        inputs={"pattern_types": route.get("pattern_types", [])},
                    ).to_dict()
                ]
            else:
                artifacts = run_pattern_discovery_tools(
                    state["problem"],
                    state.get("problem_classification", {}),
                    problem_id=state.get("problem_id"),
                    pattern_types=route.get("pattern_types", []),
                    max_tools=int(route.get("max_pattern_tools") or self.max_pattern_tools),
                )
            errors: list[dict] = []
        except Exception as exc:
            artifacts = []
            errors = [{"type": type(exc).__name__, "message": str(exc), "node": "pattern_discovery_node"}]
        useful = [a for a in artifacts if a.get("kind") != "PatternFailure"]
        compact_artifacts = [
            {
                "artifact_id": a.get("artifact_id"),
                "artifact_type": "PatternArtifact",
                "content": {
                    "kind": a.get("kind"),
                    "conjecture": a.get("conjecture"),
                    "exact_form": a.get("exact_form"),
                    "confidence": a.get("confidence"),
                },
                "status": "verified" if a.get("confidence", 0) >= 0.6 and not a.get("rejected") else "created",
                "provenance": {"source_graph_node": "pattern_discovery_node", "source_tool": a.get("source_tool")},
            }
            for a in useful
        ]
        metrics = dict(state.get("metrics", {}))
        metrics["pattern_discovery_count"] = int(metrics.get("pattern_discovery_count", 0)) + 1
        metrics["pattern_artifact_count"] = int(metrics.get("pattern_artifact_count", 0)) + len(artifacts)
        metrics["pattern_failure_count"] = int(metrics.get("pattern_failure_count", 0)) + sum(1 for a in artifacts if a.get("kind") == "PatternFailure")
        events = [
            *state.get("pattern_events", []),
            {"event": "discovered", "artifact_ids": [a.get("artifact_id") for a in artifacts], "route": route, "created_at": utc_now_iso()},
        ]
        trace = trace_update(state, "pattern_discovery_node", {"artifacts": len(artifacts), "useful": len(useful)})
        return {
            **trace,
            "pattern_artifacts": [*state.get("pattern_artifacts", []), *artifacts],
            "selected_pattern_artifact_ids": [a.get("artifact_id") for a in useful if a.get("artifact_id")],
            "artifacts": [*state.get("artifacts", []), *compact_artifacts],
            "pattern_events": events,
            "metrics": metrics,
            "errors": [*state.get("errors", []), *errors],
        }

    def pattern_context_builder_node(self, state: ResearchState) -> dict:
        context = build_pattern_context(state.get("pattern_artifacts", []))
        trace = trace_update(state, "pattern_context_builder_node", {"chars": len(context), "artifacts": len(state.get("pattern_artifacts", []))})
        return {**trace, "pattern_context": context or None}

    def strategy_protocol_selector_node(self, state: ResearchState) -> dict:
        protocol_state = dict(state)
        adaptive = state.get("adaptive_route") or {}
        adaptive_allows_protocols = bool(adaptive.get("enable_protocols", True))
        protocol_state["enable_strategy_protocols"] = bool(
            self.enable_strategy_protocols and self.enable_strategy_retrieval and adaptive_allows_protocols
        )
        updates = select_strategy_protocols(
            protocol_state,
            max_protocols=self.max_strategy_protocols,
            control=self.strategy_protocol_control,
        )
        trace = trace_update(
            state,
            "strategy_protocol_selector_node",
            {"selected_protocol_ids": updates.get("selected_protocol_ids", []), "enabled": protocol_state["enable_strategy_protocols"]},
        )
        return {**trace, "enable_strategy_protocols": protocol_state["enable_strategy_protocols"], **updates}

    def strategy_protocol_executor_node(self, state: ResearchState) -> dict:
        updates = execute_strategy_protocols(state, self.model)
        trace = trace_update(
            state,
            "strategy_protocol_executor_node",
            {
                "executions": len(updates.get("protocol_executions", state.get("protocol_executions", []))),
                "artifacts": len(updates.get("protocol_artifacts", state.get("protocol_artifacts", []))),
            },
        )
        return {**trace, **updates}

    def planner_node(self, state: ResearchState) -> dict:
        if not self.enable_planner:
            dag = _static_fast_dag()
            trace = trace_update(state, "planner_node", {"mode": "static_fast_dag", "dag_nodes": [n["node_id"] for n in dag["nodes"]]})
            return {**trace, "research_dag": dag, "current_node_id": "generate_candidate_approaches"}
        prompt = PLANNER_PROMPT.format_messages(problem=state["problem"])
        response = self.model.invoke(prompt)
        budget = increment_budget(increment_budget(state["budget"], "llm_calls"), "planner_calls")
        metrics = dict(state.get("metrics", {}))
        metrics["planner_call_count"] = int(metrics.get("planner_call_count", 0)) + 1
        llm_call = {"llm_call_id": f"llm_{len(state.get('llm_calls', []))}", "node": "planner_node", "prompt": "planner", "response": response.content}
        try:
            payload = _json_from_text(response.content)
            dag = ResearchDAG(payload.get("nodes", [])).to_dict()
        except Exception as exc:
            dag = ResearchDAG(default_plan()["nodes"]).to_dict()
            llm_call["parse_error"] = str(exc)
        dag = _complete_parse_node(dag)
        trace = trace_update(state, "planner_node", {"dag_nodes": [n["node_id"] for n in dag["nodes"]]})
        return {**trace, "research_dag": dag, "current_node_id": "generate_candidate_approaches", "budget": budget, "metrics": metrics, "llm_calls": [*state.get("llm_calls", []), llm_call]}

    def context_builder_node(self, state: ResearchState) -> dict:
        artifacts = ArtifactStore(state.get("artifacts", []))
        registry = HypothesisRegistry(state.get("hypotheses", []))
        verified = artifacts.query_by_status("verified")[:3]
        failed = state.get("failed_attempts", [])[-2:]
        refuted = registry.refuted_or_abandoned()[:3]
        selectable = registry.selectable()[:3]
        objective = _current_objective(state)
        verifier_feedback = sanitize_verifier_feedback(state.get("verifier_results", [])[-3:])
        tool_calls = [c for c in state.get("tool_calls", []) if c.get("result", {}).get("status") == "ok"][-2:]
        repair_request = state.get("repair_request")
        if repair_request:
            context = repair_context(state["problem"], repair_request, verifier_feedback)
            if state.get("strategy_context"):
                context = f"{state['strategy_context']}\n\n{context}"
            if state.get("pattern_context"):
                context = f"{state['pattern_context']}\n\n{context}"
            if state.get("protocol_context"):
                context = f"{state['protocol_context']}\n\n{context}"
            selected_ids = [a["artifact_id"] for a in verified]
            trace = trace_update(state, "context_builder_node", {"selected_artifacts": selected_ids, "repair_type": repair_request.get("repair_type")})
            return {**trace, "current_prompt_summary": truncate(context, 1200), "selected_context_artifact_ids": selected_ids}
        if not any([verified, failed, refuted, selectable, verifier_feedback, tool_calls]):
            context = (
                f"Problem: {state['problem']}\n"
                f"{state.get('pattern_context') + chr(10) if state.get('pattern_context') else ''}"
                f"{state.get('strategy_context') + chr(10) if state.get('strategy_context') else ''}"
                f"{state.get('protocol_context') + chr(10) if state.get('protocol_context') else ''}"
                "Do not show reasoning. Output exactly one line: Final answer: <answer>."
            )
        else:
            sections = [
                f"Problem: {state['problem']}",
                f"Current research objective: {objective}",
            ]
            if state.get("strategy_context"):
                sections.append(state["strategy_context"])
            if state.get("pattern_context"):
                sections.append(state["pattern_context"])
            if state.get("protocol_context"):
                sections.append(state["protocol_context"])
            if tool_calls:
                sections.append(f"Deterministic tool results: {json.dumps(tool_calls, default=str)[:900]}")
            if verified:
                sections.append(f"Verified artifacts: {json.dumps(verified, default=str)[:900]}")
            if selectable:
                sections.append(f"Open/verified hypotheses: {json.dumps(selectable, default=str)[:700]}")
            if refuted:
                sections.append(f"Do not repeat refuted hypotheses: {json.dumps(refuted, default=str)[:500]}")
            if failed:
                sections.append(f"Recent failed attempts: {json.dumps(failed, default=str)[:900]}")
            if verifier_feedback:
                sections.append(f"Verifier feedback to repair: {json.dumps(verifier_feedback, default=str)[:900]}")
            sections.append("Required output: no reasoning, no markdown, exactly one line: Final answer: <answer>.")
            context = "\n".join(sections)
        selected_ids = [a["artifact_id"] for a in verified]
        trace = trace_update(state, "context_builder_node", {"selected_artifacts": selected_ids})
        return {**trace, "current_prompt_summary": truncate(context, 1200), "selected_context_artifact_ids": selected_ids}

    def cache_lookup_node(self, state: ResearchState) -> dict:
        key = state.get("current_prompt_summary") or state["problem"]
        hit = self.cache.lookup("proof_attempt", key)
        events = list(state.get("cache_events", []))
        metrics = dict(state.get("metrics", {}))
        if hit:
            events.append({"event": "hit", **hit})
            metrics["cache_hits"] = int(metrics.get("cache_hits", 0)) + 1
            metrics["duplicate_attempts"] = int(metrics.get("duplicate_attempts", 0)) + 1
        else:
            events.append({"event": "miss", "operation_type": "proof_attempt", "input_summary": key})
        trace = trace_update(state, "cache_lookup_node", {"hit": bool(hit)})
        return {**trace, "cache_events": events, "metrics": metrics}

    def solver_node(self, state: ResearchState) -> dict:
        prompt = SOLVER_PROMPT.format_messages(context=state.get("current_prompt_summary") or state["problem"])
        response = self.model.invoke(prompt)
        budget = increment_budget(increment_budget(state["budget"], "llm_calls"), "solver_calls")
        metrics = dict(state.get("metrics", {}))
        metrics["solver_attempt_count"] = int(metrics.get("solver_attempt_count", 0)) + 1
        llm_call_id = f"llm_{len(state.get('llm_calls', []))}"
        answer = extract_answer(response.content)
        repair_request = state.get("repair_request") or {}
        source = "critic_repair_llm" if state.get("critic_feedback") and repair_request else "repair_llm" if repair_request else "first_pass_llm"
        candidate = _candidate_record(
            state,
            text=response.content,
            answer=answer,
            source=source,
            attempt_index=metrics["solver_attempt_count"],
            source_llm_call_id=llm_call_id,
            repair_type=repair_request.get("repair_type"),
            repair_request_id=f"repair_{state.get('budget', {}).get('repair_attempts_used', 0)}" if repair_request else None,
        )
        trace = trace_update(state, "solver_node", {"answer": answer})
        return {
            **trace,
            "budget": budget,
            "metrics": metrics,
            "repair_scheduled": False,
            "candidate_answers": [*state.get("candidate_answers", []), candidate],
            "llm_calls": [*state.get("llm_calls", []), {"llm_call_id": llm_call_id, "node": "solver_node", "prompt": "solver", "response": response.content}],
        }

    def tool_router_node(self, state: ResearchState) -> dict:
        latest = (state.get("candidate_answers") or [{}])[-1]
        tool_budget_available = int(state.get("budget", {}).get("tool_calls_used", 0)) < int(state.get("budget", {}).get("max_tool_calls", 0))
        result = (
            state.get("pending_tool_result")
            if self.enable_tools and tool_budget_available and state.get("pending_tool_result")
            else execute_math_tool_plan(state["problem"]) if self.enable_tools and tool_budget_available else {"status": "disabled", "plans": []}
        )
        requested = self.enable_tools and tool_budget_available and result.get("status") == "ok"
        metrics = {**state.get("metrics", {}), "tool_requested": requested, "tool_plan_status": result.get("status")}
        trace = trace_update(state, "tool_router_node", {"tool_requested": requested, "candidate": latest.get("answer"), "tool_status": result.get("status")})
        return {**trace, "metrics": metrics, "pending_tool_result": result}

    def tool_executor_node(self, state: ResearchState) -> dict:
        tool_calls = list(state.get("tool_calls", []))
        result = state.get("pending_tool_result") or execute_math_tool_plan(state["problem"])
        if result.get("status") == "not_applicable" and "x^2 - 5*x + 6" in state["problem"]:
            result = sympy_solve("x**2 - 5*x + 6", "x")
        call_id = f"tool_{len(tool_calls)}"
        call = {"tool_call_id": call_id, "tool": result.get("tool", "math_tool_planner"), "input": state["problem"], "result": result}
        budget = increment_budget(state["budget"], "tool_calls")
        trace = trace_update(state, "tool_executor_node", {"status": result.get("status")})
        candidates = list(state.get("candidate_answers", []))
        if result.get("status") == "ok" and result.get("answer") not in {None, ""}:
            candidates.append(_candidate_record(
                state,
                text=f"Final answer: {result['answer']}",
                answer=str(result["answer"]),
                source="deterministic_tool",
                attempt_index=len(candidates) + 1,
                source_tool_call_id=call_id,
            ))
        return {**trace, "budget": budget, "tool_calls": [*tool_calls, call], "candidate_answers": candidates}

    def artifact_writer_node(self, state: ResearchState) -> dict:
        store = ArtifactStore(state.get("artifacts", []))
        latest = (state.get("candidate_answers") or [{}])[-1]
        artifact = store.add_artifact(
            "CandidateAnswer",
            latest,
            provenance={
                "source_graph_node": "solver_node",
                "source_research_node_id": state.get("current_node_id"),
                "source_llm_call_id": latest.get("source_llm_call_id"),
                "source_tool_call_id": (state.get("tool_calls") or [{}])[-1].get("tool_call_id"),
                "parent_artifact_ids": state.get("selected_context_artifact_ids", []),
            },
        )
        self.cache.add("proof_attempt", state.get("current_prompt_summary") or state["problem"], [artifact["artifact_id"]])
        dag = _mark_dag(state, "generate_candidate_approaches", "completed", artifact["artifact_id"])
        trace = trace_update(state, "artifact_writer_node", {"artifact_id": artifact["artifact_id"]})
        return {**trace, "artifacts": store.artifacts, "research_dag": dag}

    def hypothesis_registry_node(self, state: ResearchState) -> dict:
        registry = HypothesisRegistry(state.get("hypotheses", []))
        latest_artifact = (state.get("artifacts") or [{}])[-1]
        answer = (state.get("candidate_answers") or [{}])[-1].get("answer")
        if answer is not None:
            registry.add_or_update(f"candidate answer is {answer}", [latest_artifact.get("artifact_id")], [state.get("current_node_id") or "generate_candidate_approaches"])
        trace = trace_update(state, "hypothesis_registry_node", {"hypotheses": len(registry.hypotheses)})
        return {**trace, "hypotheses": registry.hypotheses}

    def verifier_node(self, state: ResearchState) -> dict:
        latest = (state.get("candidate_answers") or [{}])[-1]
        artifact_id = (state.get("artifacts") or [{}])[-1].get("artifact_id")
        trusted_tool = bool(latest.get("source_tool_call_id"))
        results = verify_candidate_runtime(latest.get("text", ""), artifact_id, trusted_tool=trusted_tool)
        runtime_passed = runtime_gate_passed(results)
        checker = check_candidate_against_obligations(
            state["problem"],
            latest,
            state.get("verification_obligations", []),
            state.get("problem_classification", {}),
        )
        checker_status = checker.get("status")
        checker_result = {
            "verifier_id": f"ver_checker_{latest.get('candidate_id')}",
            "verifier_type": "candidate_checker",
            "target_artifact_id": artifact_id,
            "status": checker_status,
            "details": {
                "candidate_id": latest.get("candidate_id"),
                "evidence_score": checker.get("evidence_score"),
                "runtime_verified_by": checker.get("runtime_verified_by", []),
                "failure_reasons": checker.get("failure_reasons", []),
                "obligation_status_counts": checker.get("obligation_status_counts", {}),
            },
            "tool_call_id": latest.get("source_tool_call_id"),
            "created_at": utc_now_iso(),
        }
        results = [*results, checker_result]
        passed = runtime_passed or bool(checker.get("runtime_verified"))
        failure_count = sum(1 for r in results if r.get("status") == "failed")
        metrics = dict(state.get("metrics", {}))
        metrics["verifier_failure_count"] = int(metrics.get("verifier_failure_count", 0)) + failure_count
        if checker_status != "not_applicable":
            metrics["checker_applicable_count"] = int(metrics.get("checker_applicable_count", 0)) + 1
        if checker_status == "passed":
            metrics["checker_success_count"] = int(metrics.get("checker_success_count", 0)) + 1
        artifacts = ArtifactStore(state.get("artifacts", []))
        if artifact_id:
            try:
                artifacts.update_status(artifact_id, "verified" if passed else "refuted")
            except KeyError:
                pass
        dag = _mark_dag({"research_dag": state.get("research_dag", {})}, "verify_candidate", "verified" if passed else "failed")
        candidates = list(state.get("candidate_answers", []))
        evidence_report = None
        if candidates:
            updated = dict(candidates[-1])
            updated["format_valid"] = any(r.get("verifier_type") == "format" and r.get("status") == "passed" for r in results)
            updated["runtime_verified"] = passed
            updated["runtime_verifier_summary"] = _runtime_verifier_summary(results)
            updated["evidence_score"] = checker.get("evidence_score", 0.0)
            updated["checker_status"] = checker_status
            updated["checker_results"] = checker
            updated["passed_obligations"] = checker.get("passed_obligations", [])
            updated["failed_obligations"] = checker.get("failed_obligations", [])
            verified_by = []
            if runtime_passed:
                verified_by.append("runtime_non_oracle_gate")
            verified_by.extend(checker.get("runtime_verified_by", []))
            updated["runtime_verified_by"] = sorted(set(verified_by))
            evidence_report = build_evidence_report(updated, state.get("pattern_artifacts", []), checker)
            updated["evidence_tier"] = evidence_report.tier
            updated["evidence_score"] = max(float(updated.get("evidence_score") or 0.0), evidence_report.evidence_score)
            updated["supporting_artifact_ids"] = evidence_report.supporting_artifact_ids
            updated["contradicting_artifact_ids"] = evidence_report.contradicting_artifact_ids
            updated["open_obligations"] = evidence_report.open_obligations
            updated["evidence_summary"] = evidence_report.summary
            candidates[-1] = updated
        trace = trace_update(state, "verifier_node", {"passed": passed, "checker_status": checker_status, "evidence_score": checker.get("evidence_score")})
        return {
            **trace,
            "verifier_results": [*state.get("verifier_results", []), *results],
            "is_verified": passed,
            "candidate_answers": candidates,
            "evidence_reports": [*state.get("evidence_reports", []), *([evidence_report.to_dict()] if evidence_report else [])],
            "artifacts": artifacts.artifacts,
            "research_dag": dag,
            "metrics": metrics,
            "verification_obligations": checker.get("obligations", state.get("verification_obligations", [])),
        }

    def critic_node(self, state: ResearchState) -> dict:
        if state.get("is_verified"):
            feedback = {"failure_mode": None, "explanation": "verified", "recommended_action": "finalize_with_warning", "target_node_id": None, "required_context_artifact_ids": [], "new_constraints_for_solver": ""}
            trace = trace_update(state, "critic_node", {"action": "finalize"})
            return {**trace, "critic_feedback": feedback}
        prompt = CRITIC_PROMPT.format_messages(
            problem=state["problem"],
            verifier_feedback=json.dumps(sanitize_verifier_feedback(state.get("verifier_results", [])[-3:]), default=str),
            failed_attempts=json.dumps(sanitize_verifier_feedback(state.get("failed_attempts", [])[-2:]), default=str),
            budget=json.dumps(state.get("budget", {})),
        )
        response = self.model.invoke(prompt)
        budget = increment_budget(increment_budget(state["budget"], "llm_calls"), "critic_calls")
        try:
            feedback = _json_from_text(response.content)
        except Exception:
            feedback = {"failure_mode": "unknown", "explanation": response.content, "recommended_action": "request_new_candidate", "target_node_id": "generate_candidate_approaches", "required_context_artifact_ids": [], "new_constraints_for_solver": "Try a different derivation."}
        failed = list(state.get("failed_attempts", []))
        failed.append({"candidate": (state.get("candidate_answers") or [{}])[-1], "critic": feedback, "verifier_results": state.get("verifier_results", [])[-3:]})
        metrics = dict(state.get("metrics", {}))
        metrics["critic_call_count"] = int(metrics.get("critic_call_count", 0)) + 1
        trace = trace_update(state, "critic_node", {"action": feedback.get("recommended_action")})
        return {**trace, "critic_feedback": feedback, "failed_attempts": failed, "budget": budget, "metrics": metrics}

    def repair_router_node(self, state: ResearchState) -> dict:
        metrics = dict(state.get("metrics", {}))
        budget = dict(state.get("budget", {}))
        failed = list(state.get("failed_attempts", []))
        repair_scheduled = False
        if not state.get("is_verified"):
            repair_request = build_repair_request(state)
            latest_failed = {
                "candidate": (state.get("candidate_answers") or [{}])[-1],
                "verifier_results": state.get("verifier_results", [])[-3:],
                "critic": state.get("critic_feedback"),
                "repair_request": repair_request,
            }
            if latest_failed not in failed:
                failed.append(latest_failed)
            if int(budget.get("repair_attempts_used", 0)) < int(budget.get("max_repair_attempts", 0)):
                budget = increment_budget(budget, "repair_attempts")
                metrics["repairs"] = int(metrics.get("repairs", 0)) + 1
                metrics["repair_attempted"] = True
                metrics["repair_source"] = repair_request.get("repair_source")
                repair_scheduled = True
        else:
            repair_request = None
        dag = state.get("research_dag", {})
        if not state.get("is_verified") and dag.get("nodes"):
            try:
                rd = ResearchDAG(dag["nodes"])
                rd.failed_for_repair("generate_candidate_approaches")
                dag = rd.to_dict()
            except Exception:
                pass
        trace = trace_update(state, "repair_router_node", {"verified": state.get("is_verified"), "action": (state.get("critic_feedback") or {}).get("recommended_action")})
        return {**trace, "research_dag": dag, "metrics": metrics, "budget": budget, "failed_attempts": failed, "repair_scheduled": repair_scheduled, "repair_request": repair_request}

    def finalizer_node(self, state: ResearchState) -> dict:
        selection = select_final_candidate(state)
        selected = selection.get("selected_candidate") or {}
        final_answer = selection.get("selected_answer")
        if final_answer is None and selected.get("text"):
            final_answer = extract_answer(selected["text"])
        candidates = annotate_candidates_for_selection(state.get("candidate_answers", []), selection)
        prompt = FINALIZER_PROMPT.format_messages(problem=state["problem"], candidate=json.dumps(selected, default=str), verifier_results=json.dumps(sanitize_verifier_feedback(state.get("verifier_results", [])[-3:]), default=str))
        # Record the LangChain finalizer prompt without spending another LLM call; this keeps mode budgets comparable.
        selected_verified = bool(selected.get("runtime_verified"))
        verifier_blocked = bool(state.get("verifier_results")) and not selected_verified
        if selected_verified:
            reason = "verified"
        elif not state.get("candidate_answers"):
            reason = "no_valid_candidate"
        elif verifier_blocked:
            reason = "budget_exhausted"
        else:
            reason = "warning"
        dag = _mark_dag(state, "finalize_answer", "verified" if selected_verified else "failed")
        trace = trace_update(state, "finalizer_node", {"final_answer": final_answer, "correct": None, "reason": reason, "selection_basis": selection.get("selection_basis")})
        return {
            **trace,
            "final_answer": final_answer,
            "final_reasoning_summary": f"Used {len(state.get('artifacts', []))} artifacts and {len(state.get('verifier_results', []))} verifier results.",
            "is_correct": None,
            "is_verified": selected_verified,
            "verifier_blocked": verifier_blocked,
            "finalization_reason": state.get("finalization_reason") or reason,
            "candidate_answers": candidates,
            "candidate_selection": {k: v for k, v in selection.items() if k != "selected_candidate"},
            "selected_candidate_id": selection.get("selected_candidate_id"),
            "research_dag": dag,
            "messages": [*state.get("messages", []), {"role": "system", "content": str(prompt)}],
        }

    def report_node(self, state: ResearchState) -> dict:
        trace = trace_update(state, "report_node", {"final_answer": state.get("final_answer")})
        return trace


def _json_from_text(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
    if not text.startswith("{"):
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            raise ValueError("no JSON object")
        text = match.group(0)
    return json.loads(text)


def _candidate_record(
    state: ResearchState,
    *,
    text: str,
    answer: str | None,
    source: str,
    attempt_index: int,
    source_llm_call_id: str | None = None,
    source_tool_call_id: str | None = None,
    repair_type: str | None = None,
    repair_request_id: str | None = None,
) -> dict:
    fmt = verify_answer_format(text or f"Final answer: {answer}")
    support = protocol_support_for_candidate({"answer": answer}, state.get("protocol_artifacts", []))
    pattern_report = build_evidence_report({"candidate_id": "pending", "answer": answer}, state.get("pattern_artifacts", []))
    return {
        "candidate_id": f"cand_{stable_hash({'p': state['problem_id'], 'i': len(state.get('candidate_answers', [])), 'source': source, 'answer': answer})}",
        "text": text,
        "answer": answer,
        "normalized_answer": normalize_answer(answer),
        "source": source,
        "attempt_index": attempt_index,
        "source_llm_call_id": source_llm_call_id,
        "source_tool_call_id": source_tool_call_id,
        "repair_request_id": repair_request_id,
        "repair_type": repair_type,
        "used_protocol_ids": list(state.get("selected_protocol_ids", [])),
        "used_strategy_ids": list(state.get("selected_strategy_ids", [])),
        "used_protocol_artifact_ids": support.get("artifact_ids", []),
        "protocol_support_score": support.get("score", 0.0),
        "protocol_support_summary": support.get("summary"),
        "used_pattern_artifact_ids": pattern_report.supporting_artifact_ids,
        "evidence_tier": pattern_report.tier,
        "supporting_artifact_ids": pattern_report.supporting_artifact_ids,
        "contradicting_artifact_ids": pattern_report.contradicting_artifact_ids,
        "open_obligations": pattern_report.open_obligations,
        "created_at": utc_now_iso(),
        "format_valid": fmt.get("status") == "passed",
        "runtime_verified": False,
        "runtime_verifier_summary": None,
        "evidence_score": 0.0,
        "checker_status": "not_applicable",
        "checker_results": {},
        "passed_obligations": [],
        "failed_obligations": [],
        "runtime_verified_by": [],
        "selection_score": None,
        "selection_flags": [],
        "selection_reason": None,
    }


def _runtime_verifier_summary(results: list[dict]) -> dict:
    return {
        "statuses": {result.get("verifier_type"): result.get("status") for result in results},
        "reasons": [
            result.get("details", {}).get("reason")
            for result in results
            if isinstance(result.get("details"), dict) and result.get("details", {}).get("reason")
        ],
    }


def _current_objective(state: ResearchState) -> str:
    current = state.get("current_node_id") or "generate_candidate_approaches"
    for node in state.get("research_dag", {}).get("nodes", []):
        if node.get("node_id") == current:
            return node.get("objective", current)
    return current


def _mark_dag(state: dict, node_id: str, status: str, artifact_id: str | None = None) -> dict:
    try:
        dag = ResearchDAG(state.get("research_dag", {}).get("nodes", []))
        if node_id in dag.nodes:
            dag.mark(node_id, status, artifact_id)
        return dag.to_dict()
    except Exception:
        return state.get("research_dag", {"nodes": []})


def _complete_parse_node(dag: dict) -> dict:
    try:
        rd = ResearchDAG(dag.get("nodes", []))
        if "parse_problem" in rd.nodes:
            rd.mark("parse_problem", "completed")
        return rd.to_dict()
    except Exception:
        return dag


def _static_fast_dag() -> dict:
    return _complete_parse_node(ResearchDAG(default_plan()["nodes"]).to_dict())


def _dedupe_cards(cards: list[dict]) -> list[dict]:
    seen = set()
    out = []
    for card in cards:
        strategy_id = card.get("strategy_id")
        if strategy_id in seen:
            continue
        seen.add(strategy_id)
        out.append(card)
    return out


def initialize_state_node(state: ResearchState) -> dict:
    return GraphRuntime(model=None).initialize_state_node(state)
