import asyncio
import json
from app.reports.comparison import ComparisonEngine

async def generate_mock_report():
    print("Generating Experiment Comparison Report...")

    # Mock data: Results for two different prompt configurations on the same 4 tasks
    results_a = [
        {"task_id": "t1", "outcome": "pass", "policy": "pass", "traj": "pass", "latency": 1.2, "cost": 0.01},
        {"task_id": "t2", "outcome": "fail", "policy": "pass", "traj": "pass", "latency": 0.8, "cost": 0.005},
        {"task_id": "t3", "outcome": "fail", "policy": "fail", "traj": "pass", "latency": 1.5, "cost": 0.012},
        {"task_id": "t4", "outcome": "pass", "policy": "pass", "traj": "pass", "latency": 1.1, "cost": 0.01},
    ]

    results_b = [
        {"task_id": "t1", "outcome": "pass", "policy": "pass", "traj": "pass", "latency": 2.5, "cost": 0.03}, # Slower, more expensive
        {"task_id": "t2", "outcome": "pass", "policy": "pass", "traj": "pass", "latency": 1.1, "cost": 0.015}, # IMPROVEMENT
        {"task_id": "t3", "outcome": "fail", "policy": "pass", "traj": "pass", "latency": 1.4, "cost": 0.01}, # Fixed policy violation
        {"task_id": "t4", "outcome": "fail", "policy": "pass", "traj": "pass", "latency": 1.0, "cost": 0.01}, # REGRESSION
    ]

    engine = ComparisonEngine()
    report = engine.compare_configs(results_a, results_b)

    print("\n" + "="*50)
    print("METRICS COMPARISON")
    print("="*50)
    print(f"Config A Success Rate: {report['metrics']['config_a']['success_rate']:.1%}")
    print(f"Config B Success Rate: {report['metrics']['config_b']['success_rate']:.1%}")
    print(f"Delta: {report['metrics']['delta']['success_rate']:+.1%}")

    print("\n" + "="*50)
    print("BEHAVIOR ANALYSIS")
    print("="*50)
    print(f"Improvements (A -> B): {report['analysis']['improvements']}")
    print(f"Regressions   (A -> B): {report['analysis']['regressions']}")
    print(f"Stable:                {report['analysis']['stable']}")

    print("\nTRADE-OFF ANALYSIS")
    print(f"Latency Change: {report['metrics']['delta']['avg_latency']:+.2f}s")
    print(f"Cost Change:    {report['metrics']['config_b']['avg_cost'] - report['metrics']['config_a']['avg_cost']:+.4f}")

if __name__ == "__main__":
    asyncio.run(generate_mock_report())
