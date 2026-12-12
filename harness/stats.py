"""Wilson interval and paired bootstrap over tasks. Stdlib only."""
import math, random

def wilson95(k, n):
    if n == 0: return (0.0, 1.0)
    z = 1.96; p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))

def paired_bootstrap(per_task_a, per_task_b, resamples=10000, seed=1):
    """per_task_*: {task: pass_rate}. Returns (mean diff b-a, lo, hi) resampling tasks."""
    tasks = sorted(set(per_task_a) & set(per_task_b))
    d = [per_task_b[t] - per_task_a[t] for t in tasks]
    rng = random.Random(seed); n = len(d)
    means = sorted(sum(rng.choice(d) for _ in range(n)) / n for _ in range(resamples))
    return (sum(d) / n, means[int(0.025 * resamples)], means[int(0.975 * resamples) - 1])
