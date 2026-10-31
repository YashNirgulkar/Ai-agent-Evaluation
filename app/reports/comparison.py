from typing import List, Dict, Any
from dataclasses import dataclass
import pandas as pd

@dataclass
class ConfigMetrics:
    config_id: str
    success_rate: float
    policy_compliance: float
    trajectory_recall: float
    avg_latency: float
    avg_cost: float
    total_runs: int

class ComparisonEngine:
    """
    Analyzes results across different agent configurations to identify
    improvements, regressions, and trade-offs.
    """
    def compare_configs(self, results_a: List[Dict], results_b: List[Dict]) -> Dict[str, Any]:
        # results are lists of run results: {task_id: str, config_id: str, outcome: str, policy: str, traj: str, latency: float, cost: float}

        df_a = pd.DataFrame(results_a)
        df_b = pd.DataFrame(results_b)

        metrics_a = self._calculate_metrics(df_a, "Config A")
        metrics_b = self._calculate_metrics(df_b, "Config B")

        # Find Regressions: Tasks that passed in A but failed in B
        passed_a = set(df_a[df_a['outcome'] == 'pass']['task_id'])
        passed_b = set(df_b[df_b['outcome'] == 'pass']['task_id'])
        regressions = list(passed_a - passed_b)

        # Find Improvements: Tasks that failed in A but passed in B
        improvements = list(passed_b - passed_a)

        return {
            "metrics": {
                "config_a": metrics_a,
                "config_b": metrics_b,
                "delta": {
                    "success_rate": metrics_b['success_rate'] - metrics_a['success_rate'],
                    "policy_compliance": metrics_b['policy_compliance'] - metrics_a['policy_compliance'],
                    "avg_latency": metrics_b['avg_latency'] - metrics_a['avg_latency']
                }
            },
            "analysis": {
                "regressions": regressions,
                "improvements": improvements,
                "stable": list(passed_a & passed_b)
            }
        }

    def _calculate_metrics(self, df: pd.DataFrame, label: str) -> Dict[str, Any]:
        return {
            "success_rate": (df['outcome'] == 'pass').mean(),
            "policy_compliance": (df['policy'] == 'pass').mean(),
            "trajectory_recall": (df['traj'] == 'pass').mean(),
            "avg_latency": df['latency'].mean(),
            "avg_cost": df['cost'].mean(),
            "total_runs": len(df)
        }
