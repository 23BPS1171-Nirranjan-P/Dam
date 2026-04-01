from __future__ import annotations
from typing import Dict, List, Tuple
# Fairness helpers
def _gini(values: List[float]) -> float:
    """Gini coefficient in [0, 1]; 0 = perfect equality."""
    if not values or sum(values) == 0:
        return 0.0
    n = len(values)
    sorted_v = sorted(values)
    cumulative = sum((i + 1) * v for i, v in enumerate(sorted_v))
    return (2 * cumulative) / (n * sum(sorted_v)) - (n + 1) / n
def _apply_equity_cap(
    allocation: Dict[str, float],
    agents_by_name,
    total_water: float,
    cap_factor: float = 1.5,
) -> Dict[str, float]:
    """
    Two-pass equity cap + redistribution.

    Pass 1 — Cap each agent at:
        min(their actual demand,  priority_share × total_water × cap_factor)
    Pass 2 — Redistribute freed water proportionally among under-served agents.
    """
    total_priority = sum(a.priority for a in agents_by_name.values())
    capped = {}
    freed = 0.0
    for a in agents_by_name.values():
        priority_share = (a.priority / total_priority) if total_priority > 0 else 0
        upper_bound = min(a.demand, priority_share * total_water * cap_factor)
        if allocation[a.name] > upper_bound:
            freed += allocation[a.name] - upper_bound
            capped[a.name] = round(upper_bound, 4)
        else:
            capped[a.name] = allocation[a.name]
    # Redistribute freed water among agents still below their demand
    if freed > 1e-6:
        deficit = {
            a.name: a.demand - capped[a.name]
            for a in agents_by_name.values()
            if a.demand - capped[a.name] > 1e-6
        }
        total_deficit = sum(deficit.values())
        if total_deficit > 1e-6:
            for name, d in deficit.items():
                capped[name] += round((d / total_deficit) * freed, 4)

    return capped
def single_round_allocation(
    agents, total_water: float
) -> Tuple[Dict[str, float], str]:
    allocation: Dict[str, float] = {}
    for a in agents:
        a.reset()
    agents_by_name = {a.name: a for a in agents}
    # Step 1: Minimum guarantee
    total_min = sum(a.min_requirement for a in agents)
    if total_water <= total_min:
        # Scarcity: scale minimums proportionally
        for a in agents:
            share = (a.min_requirement / total_min) * total_water if total_min > 0 else 0
            allocation[a.name] = round(share, 4)
        return allocation, "Scaled minimum (scarcity — water below total minimums)"
    for a in agents:
        allocation[a.name] = float(a.min_requirement)
        a.receive(a.min_requirement)
    remaining = total_water - total_min
    weighted_proposals = {
        a.name: a.priority * a.propose()   # propose() = demand - min_req (unmet)
        for a in agents
    }
    total_weight = sum(weighted_proposals.values())
    if total_weight > 1e-9:
        for a in agents:
            share = (weighted_proposals[a.name] / total_weight) * remaining
            # Never allocate more than the agent actually needs
            share = min(share, a.propose())
            allocation[a.name] += share
            a.receive(share)
    # Step 3: Equity cap + redistribution
    allocation = _apply_equity_cap(allocation, agents_by_name, total_water)
    # Final rounding
    allocation = {k: round(v, 2) for k, v in allocation.items()}
    return allocation, "Min guarantee + Priority-weighted surplus + Equity cap"
# Multi-round negotiation
def negotiate(
    agents,
    total_water: float,
    rounds: int = 15,
    convergence_tol: float = 0.5,
) -> Tuple[Dict[str, float], List[str]]:
    explanation: List[str] = []
    prev_allocation: Dict[str, float] = {}
    allocation: Dict[str, float] = {}

    for r in range(rounds):
        explanation.append(f"\n── Round {r + 1} ──")
        allocation, step_info = single_round_allocation(agents, total_water)
        explanation.append(f"Method : {step_info}")
        explanation.append(f"Allocation : {allocation}")

        # Fairness metric
        gini = _gini(list(allocation.values()))
        explanation.append(f"Gini coefficient : {gini:.4f}  (0=equal, 1=unequal)")

        # Convergence check
        if prev_allocation:
            max_delta = max(
                abs(allocation.get(a.name, 0) - prev_allocation.get(a.name, 0))
                for a in agents
            )
            explanation.append(f"Max Δ from last round : {max_delta:.4f}")
            if max_delta < convergence_tol:
                explanation.append("✓ Converged — negotiation stabilised")
                break
        # Agents react to this round's result
        for a in agents:
            old_demand = a.demand
            old_priority = a.priority
            a.react(allocation[a.name])
            explanation.append(
                f"  {a.name}: demand {old_demand:.1f} → {a.demand:.1f} | "
                f"priority {old_priority:.3f} → {a.priority:.3f} | "
                f"satisfaction {allocation[a.name] / old_demand * 100:.1f}%"
            )

        prev_allocation = allocation.copy()

    explanation.append("\n═══ Final Agreement ═══")
    explanation.append(f"Allocation : {allocation}")
    total_allocated = sum(allocation.values())
    explanation.append(f"Total allocated : {total_allocated:.2f} / {total_water:.2f}")
    explanation.append(f"Final Gini : {_gini(list(allocation.values())):.4f}")
    return allocation, explanation