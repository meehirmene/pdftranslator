import json
import os
from typing import Literal

# Pricing Constants# Pricing per 1M tokens (Approximate as of Oct 2023 / Early 2024 for Gemini 1.5)
RATES = {
    "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    "gemini-flash-latest": {"input": 0.075, "output": 0.30}, 
    "gemini-pro-latest": {"input": 1.25, "output": 5.00},
}

BUDGET_LIMIT_USD = 20.00
TRACKER_FILE = "cost_tracker.json"

class BudgetExceededException(Exception):
    pass

class BudgetManager:
    def __init__(self):
        self.total_cost = 0.0
        self._load_tracker()

    def _load_tracker(self):
        if os.path.exists(TRACKER_FILE):
            try:
                with open(TRACKER_FILE, 'r') as f:
                    data = json.load(f)
                    self.total_cost = data.get("total_cost", 0.0)
            except Exception:
                self.total_cost = 0.0

    def _save_tracker(self):
        with open(TRACKER_FILE, 'w') as f:
            json.dump({"total_cost": self.total_cost}, f)

    def check_budget(self):
        """Raises BudgetExceededException if limit reached."""
        if self.total_cost >= BUDGET_LIMIT_USD:
            raise BudgetExceededException(f"Budget limit of ${BUDGET_LIMIT_USD} exceeded. Current spend: ${self.total_cost:.4f}")

    def track_usage(self, model: Literal["gemini-1.5-flash", "gemini-1.5-pro"], input_tokens: int, output_tokens: int):
        """
        Calculates cost and updates tracker. 
        Note: Simple calculation, does not account for <1M scaling nuance if any, uses direct proportion.
        """
        self.check_budget() # Check before logging just in case
        
        rate = RATES.get(model)
        if not rate:
            # Fallback or warning
            print(f"Warning: Unknown model {model}, tracking as 0 cost.")
            return

        input_cost = (input_tokens / 1_000_000) * rate["input"]
        output_cost = (output_tokens / 1_000_000) * rate["output"]
        
        tx_cost = input_cost + output_cost
        self.total_cost += tx_cost
        self._save_tracker()
        
        print(f"Usage Tracked: {model} | +${tx_cost:.6f} | Total: ${self.total_cost:.4f}")

# Example usage
if __name__ == "__main__":
    bm = BudgetManager()
    try:
        bm.check_budget()
        print("Budget OK. Tracking dummy usage...")
        bm.track_usage("gemini-1.5-flash", 1000, 500)
    except BudgetExceededException as e:
        print(f"BLOCKED: {e}")
