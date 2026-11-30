"""Bounded deterministic injected-generator seed search."""
import time
def search_seeds(generate_fn, seeds, condition, max_evaluations, max_seconds, top_n):
    start=time.monotonic(); results=[]; evaluations=0; reason="exhausted"
    for seed in seeds:
        if evaluations >= int(max_evaluations): reason="max_evaluations"; break
        if time.monotonic()-start >= float(max_seconds): reason="max_seconds"; break
        value=generate_fn(seed); evaluations += 1
        outcome=condition(value) if callable(condition) else True
        if isinstance(outcome, dict): metrics=outcome.get("metrics", outcome); passed=outcome.get("passed", True)
        else: metrics={"value": outcome}; passed=bool(outcome)
        results.append({"seed": seed, "passed": passed, "metrics": metrics})
    else: reason="exhausted"
    ranked=sorted(results, key=lambda x: (not x["passed"], x["seed"]))[:max(0,int(top_n))]
    return {"seeds": ranked, "evaluations": evaluations, "stop_reason": reason, "elapsed_seconds": round(time.monotonic()-start,6)}
