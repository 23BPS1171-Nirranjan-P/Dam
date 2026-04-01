class ReservoirAgent:
    def __init__(self, name, demand, priority, min_requirement):
        self.name = name
        self.initial_demand = demand
        self.demand = demand
        self.priority = priority
        self.initial_priority = priority
        self.min_requirement = min_requirement
        self.allocated = 0
        # Tracks satisfaction ratio over time to prevent demand inflation
        self._satisfaction_history = []
        self._alpha = 0.3  # Learning rate for demand adaptation
    def propose(self):
        return max(self.demand - self.min_requirement, 0)
    def receive(self, amount):
        self.allocated += amount
    def reset(self):
        self.allocated = 0
    def react(self, allocated):
        satisfaction = allocated / self.demand if self.demand > 0 else 1.0
        self._satisfaction_history.append(satisfaction)

        # Use an exponential moving average for smoother convergence
        if len(self._satisfaction_history) == 1:
            avg_satisfaction = satisfaction
        else:
            prev_avg = self._satisfaction_history[-2]
            avg_satisfaction = (1 - self._alpha) * prev_avg + self._alpha * satisfaction
        # --- Demand adjustment ---
        if allocated < self.min_requirement:
            # Critical shortage: push harder, but with diminishing returns
            urgency = (self.min_requirement - allocated) / self.min_requirement
            self.demand = min(
                self.demand * (1 + 0.15 * urgency),
                2.0 * self.initial_demand
            )
        elif avg_satisfaction < 0.7:
            # Persistently under-served: increase demand moderately
            self.demand = min(
                self.demand * (1 + self._alpha * (0.7 - avg_satisfaction)),
                2.0 * self.initial_demand
            )
        elif avg_satisfaction > 0.95:
            # Consistently over-satisfied: relax demand toward initial level
            self.demand = max(
                self.demand * (1 - self._alpha * (avg_satisfaction - 0.95)),
                self.min_requirement
            )
        # else: near-target satisfaction → no adjustment (encourages convergence)
        # --- Priority adjustment ---
        if allocated < self.min_requirement:
            # Escalate priority when critical needs unmet
            self.priority = min(self.priority * 1.1, self.initial_priority * 2.0)
        elif avg_satisfaction > 0.9:
            # Gradually de-escalate when comfortable
            self.priority = max(
                self.priority * 0.97,
                self.initial_priority * 0.5
            )
    def satisfaction_ratio(self):
        return self.allocated / self.demand if self.demand > 0 else 1.0
    def __repr__(self):
        return (
            f"ReservoirAgent({self.name}, demand={self.demand:.1f}, "
            f"priority={self.priority:.2f}, min={self.min_requirement})"
        )