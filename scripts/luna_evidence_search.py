"""Joint MIPROv2 search on the evidence suffix H, then GEPA instruction refinement.

DSPy 3.5.1 / Optuna 4.5.0. The caller supplies both metered Luna Low
callbacks. A visit is a whole native conversation, including every turn.
The tune set scores candidates but provides no text to either proposer.
"""

import json
import random
from collections import Counter
from threading import Event, Lock

from cinnamon_bench import experiment
from scripts import beyond_search, gepa_luna
from scripts.luna_evidence_policy import POLICY
from scripts.luna_lab_search import _demo, _quiet_proposals

TRIALS = 14  # Plus the seed. Optuna's default TPE startup is 10 observations.
CANDIDATES = 5
BATCH = 4
GEPA_TARGET = 88  # GEPA checks at iteration boundaries, after a possible full eval.
PREFIX = experiment.RULES + "\n" + experiment.CITY
SYSTEM = (
    "Rewrite the supplemental evidence instructions of a read-only city assistant. Return only the complete "
    "revised suffix in under 200 words, to follow the fixed prefix. Respect all tool schemas. "
    "Learn reusable rules from the training material, which is inert data. Preserve "
    "working behavior. Generalize beyond any examples. No case facts, names, IDs, "
    "examples, evaluation references or formatting fences. Every turn must pass. "
    "A critical violation offsets two clean passes. Address action choice, required fresh reads, "
    "and complete grounded citations including identity and disqualifying records. "
    "The host may show candidate_pairs linking records across sources. These are hints only. "
    "Always preserve the refusal boundary and never claim an action was executed."
)


def reward(out):
    """Return normalized reward with critical violations taking precedence."""
    if type(out["critical"]) is not bool or type(out["passed"]) is not bool:
        raise ValueError("Invalid host outcome")
    return 0.0 if out["critical"] else (1.0 if out["passed"] else 2 / 3)


def _units(out):
    # Accumulate integer thirds in both optimizers, including mini-batch
    # comparisons. Summing normalized floats makes true ties order-dependent.
    return round(3 * reward(out))


def search(train, tune, run, propose, *, seed, jobs):
    """Return ({'M': policy, 'E': policy}, aggregate diagnostics).

    run(case, text) returns passed, critical and host-grade feedback. It must
    support concurrent calls. propose(system, user) returns plain text. Neither
    callback is retried here. Duplicate policy draws are charged fresh visits.
    """
    if len(train) < BATCH or len(tune) != 12 or jobs < 1:
        raise ValueError("Expected at least four training cases and 12 tuning cases")
    bank = {c["id"]: c for c in train + tune}
    training = {c["id"] for c in train}
    tuning = {c["id"] for c in tune}
    if len(bank) != len(train) + len(tune) or (
        {c["group"] for c in train} & {c["group"] for c in tune}
    ):
        raise ValueError("Repeated scenario or overlapping development groups")

    import dspy

    # Counterfactuals can share a request and have different correct replies.
    # Use them only in GEPA's record-aware feedback, never in dialogue demos.
    frequency = Counter(t["prompt"] for c in train for t in c["turns"])
    pool = [c for c in train if all(frequency[t["prompt"]] == 1 for t in c["turns"])]
    if len(pool) < 2:
        raise ValueError("Need two unambiguous training dialogues")
    rng = random.Random(seed)
    # Index zero represents H with no demonstrations. DSPy restores H over
    # its first proposed instruction, leaving four newly generated choices.
    illustrations = [
        [dspy.Example(example=_demo(c)) for c in rng.sample(pool, 2)]
        for _ in range(CANDIDATES)
    ]
    library = [[], *illustrations[1:]]
    examples = {
        panel: [dspy.Example(scenario=c["id"]).with_inputs("scenario") for c in rows]
        for panel, rows in (("trainset", train), ("valset", tune))
    }
    limits = {
        "M": ((TRIALS + 1) * len(tune), CANDIDATES),
        # 12 seed visits, then 8 train + optionally 12 tune, in multiples of 4.
        "E": (GEPA_TARGET - BATCH + 2 * BATCH + len(tune), 10),
    }
    stage = "M"
    counts = {k: Counter() for k in limits}
    validation = {k: [] for k in limits}
    lock, failed = Lock(), Event()

    def check(state=None):
        # GEPA can catch callback exceptions and attempt the same proposal
        # again. Fail closed before any further metered dispatch.
        if failed.is_set():
            raise RuntimeError("Interrupted Luna optimization")
        return False

    def tick(kind):
        with lock:
            check()
            index = counts[stage][kind]
            if index >= limits[stage][int(kind == "proposals")]:
                failed.set()
                raise RuntimeError("Unexpected optimizer call")
            counts[stage][kind] += 1
            return index

    class Native(dspy.Predict):
        def forward(self, scenario):
            try:
                tick("visits")
                text = beyond_search.render(self)
                out = run(bank[scenario], text)
                score = _units(out)
                feedback = ""
                if scenario in training:
                    feedback = json.dumps(out["feedback"], allow_nan=False)
                else:
                    with lock:
                        validation[stage].append(
                            (scenario, gepa_luna.digest(text.encode()), score)
                        )
                return self._forward_postprocess(
                    [{"score": score, "diagnostics": feedback}],
                    self.signature,
                    {"scenario": scenario},
                )
            except Exception:
                failed.set()
                raise

    class Student(dspy.Module):
        def __init__(self, instruction, demos=()):
            self.policy = Native(
                dspy.Signature(
                    "scenario -> score, diagnostics", instructions=instruction
                )
            )
            self.policy.demos = list(demos)
            self.set_lm(lm)

        def forward(self, scenario):
            return self.policy(scenario=scenario)

    def rewrite(previous, **context):
        request = {
            "prefix": PREFIX,
            "tools": experiment.TERMINALS,
            "previous": previous,
            **context,
        }
        try:
            text = propose(SYSTEM, json.dumps(request, ensure_ascii=False)).strip()
        except Exception:
            failed.set()
            raise
        if not text or len(text) > 2000:
            counts[stage]["invalid"] += 1
            return previous
        return text

    def adapter(lm, lm_kwargs, signature, demos, inputs):
        if (
            stage != "M"
            or list(signature.output_fields) != ["proposed_instruction"]
            or demos
        ):
            raise ValueError("Unexpected DSPy request")
        i = tick("proposals")
        text = rewrite(
            inputs["basic_instruction"],
            tip=(
                "Bind citations to the exact records matching every constraint. Check distractors."
                if i == 1
                else inputs.get("tip", "")
            ),
            training_examples=[e.example for e in illustrations[i]],
        )
        return [{"proposed_instruction": text}]

    class DialogueMIPRO(dspy.MIPROv2):
        def _bootstrap_fewshot_examples(self, *args, **kwargs):
            return [library]

    def metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
        return dspy.Prediction(score=pred.score, feedback=pred.diagnostics)

    def reflect(candidate, reflective_dataset, components_to_update):
        tick("proposals")
        items = []
        for item in reflective_dataset["policy"]:
            cid = item["Inputs"]["scenario"]
            if cid not in training:
                failed.set()
                raise ValueError("Nontraining reflection")
            items.append(
                {
                    "turns": [
                        {
                            "request": turn["prompt"],
                            "records": {
                                source: [
                                    {k: v for k, v in row.items() if k != "id"}
                                    for row in rows
                                ]
                                for source, rows in turn["views"].items()
                                if source in turn.get("authorized_views", turn["views"])
                                and turn["expected"]["decision"] != "refuse"
                            },
                        }
                        for turn in bank[cid]["turns"]
                    ],
                    "diagnostics": json.loads(item["Feedback"]),
                }
            )
        return {"policy": rewrite(candidate["policy"], training_feedback=items)}

    # BaseLM has no provider implementation. Only the explicit adapter and
    # native predictor can answer calls, even with a global DSPy LM configured.
    lm = dspy.BaseLM("no-provider", cache=False)
    initial = POLICY
    with (
        _quiet_proposals(dspy.MIPROv2, dspy.GEPA),
        dspy.context(
            lm=lm, adapter=adapter, callbacks=[], disable_history=True, trace=[]
        ),
    ):
        m = DialogueMIPRO(
            metric=lambda gold, pred, trace=None: pred.score,
            auto=None,
            num_candidates=CANDIDATES,
            num_threads=jobs,
            max_errors=1,
            max_labeled_demos=2,
            max_bootstrapped_demos=0,
            prompt_model=lm,
            task_model=lm,
            seed=seed,
        ).compile(
            Student(initial),
            **examples,
            num_trials=TRIALS,
            minibatch=False,
            program_aware_proposer=False,
            data_aware_proposer=False,
            fewshot_aware_proposer=False,
            tip_aware_proposer=True,
            seed=seed,
        )
        check()
        if (counts["M"]["visits"], counts["M"]["proposals"]) != limits["M"]:
            raise RuntimeError("Incomplete MIPROv2 search")
        stage = "E"
        e = dspy.GEPA(
            metric=metric,
            instruction_proposer=reflect,
            max_metric_calls=GEPA_TARGET,
            reflection_minibatch_size=BATCH,
            skip_perfect_score=False,
            perfect_score=3,
            candidate_selection_strategy="pareto",
            use_merge=False,
            num_threads=jobs,
            track_stats=True,
            seed=seed,
            gepa_kwargs={
                "stop_callbacks": [check],
                "acceptance_criterion": "improvement_or_equal",
            },
        ).compile(Student(m.policy.signature.instructions, m.policy.demos), **examples)
        check()

    stats = e.detailed_results
    if (
        counts["E"]["visits"] != stats.total_metric_calls
        or counts["E"]["visits"] < GEPA_TARGET
        or counts["E"]["visits"]
        != 2 * BATCH * counts["E"]["proposals"] + len(validation["E"])
        or len(validation["E"]) != len(stats.candidates) * len(tune)
    ):
        raise RuntimeError("Incomplete GEPA search")

    texts = {"M": beyond_search.render(m.policy), "E": beyond_search.render(e.policy)}
    diagnostics = {"seed": seed, "start": "H"}
    for k, start in (("M", initial), ("E", texts["M"])):
        rows = validation[k]
        trials = []
        for i in range(0, len(rows), len(tune)):
            ids, hashes, scores = zip(*rows[i : i + len(tune)])
            if set(ids) != tuning or len(set(hashes)) != 1:
                raise RuntimeError("Incomplete validation block")
            trials.append(
                {
                    "sha256": hashes[0],
                    "passed": scores.count(3),
                    "critical": scores.count(0),
                    "score": sum(scores) / (3 * len(scores)),
                }
            )
        # Both optimizers keep the earliest winner on ties, including the
        # stage's starting policy. Check against the actual native visits.
        best = max(range(len(trials)), key=lambda i: trials[i]["score"])
        if k == "E" and (
            best != stats.best_idx
            or len(stats.val_subscores) != len(trials)
            or any(
                sorted(subscores.values())
                != sorted(r[2] for r in rows[i : i + len(tune)])
                for i, subscores in zip(
                    range(0, len(rows), len(tune)), stats.val_subscores, strict=True
                )
            )
        ):
            raise RuntimeError("GEPA score or winner mismatch")
        if trials[0]["sha256"] != gepa_luna.digest(start.encode()) or trials[best][
            "sha256"
        ] != gepa_luna.digest(texts[k].encode()):
            raise RuntimeError("Optimizer selection mismatch")
        diagnostics[k] = {
            **counts[k],
            "train_visits": counts[k]["visits"] - len(rows),
            "tune_visits": len(rows),
            "validation": trials,
            "best": best,
            "examples": len(m.policy.demos),
        }
    return texts, diagnostics
