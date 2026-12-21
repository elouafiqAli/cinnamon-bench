# Reproduce the dialogue study

## Work with the saved research record

The [protocol](protocol.md) defines the split, attribution and decision rule. The reference utterances are fictional. The local HTML reader contains the actual replies, quotes and check records. It is a separate, private artifact. The source history includes synthetic demonstrations and generated company instructions. Evaluation replies, API credentials, provider payloads and the SQLite ledger stay outside Git.

From the repository root, install the locked project with the provider extra. These checks do not use an API key.

```bash
uv sync --locked --extra providers
python_command=(uv run --locked --extra providers --with dspy==3.5.1 --with optuna==4.5.0 python)
"${python_command[@]}" -m pytest -q tests/test_luna_dialogue*.py
"${python_command[@]}" -m scripts.luna_dialogue_live pilot --root /tmp/unused
"${python_command[@]}" - <<'PY'
from scripts import luna_dialogue_report as report
from scripts import luna_dialogue_stats as stats
from scripts import luna_dialogue_alignment as alignment
from scripts import luna_dialogue_diagnosis as diagnosis
from scripts import luna_lab as lab
from scripts.luna_dialogue import DATA
def read(name):
    return lab.read(DATA / (name + ".json"))
result = stats.analyze(read("runs"), list(report.NAMES))
assert result == read("metrics")
assert diagnosis.analyze(read("runs")) == read("diagnosis")
assert report.gate(result, read("selected")["winner"]) == read("outcome")
for k in "MENG":
    assert alignment.audit(read("search-"+k)["report"]) == read("alignment")[k]
print("Results agree")
PY
```

This checks the released turn flags, paired statistics, alignment audit and win criteria. Replaying actual checks, optimizer trajectories and billing requires the private ledger. Scenario-level bootstrap draws keep both repeats together. The intervals are descriptive and unadjusted. The primary comparison was fixed in advance. When bootstrap percentiles coincide, the analysis omits that interval.

## Run the experiment on a new panel

With the authorized key in the environment, each live command below spends money. Execute individual stages and review them separately. The runner requires committed gate files, fingerprints the source and data, and refuses changed study inputs. Use a new private directory for a different experiment. For a new panel, replace the cases and gates on a new branch, independently audit the expected answers and references, and create a new preflight receipt under the same model route. The original fresh cases are now public research data and are no longer a valid blind retest of changes inspired by their results.

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
root=$(mktemp -d)
run_stage() {
    "${python_command[@]}" -m scripts.luna_dialogue_live "$1" --root "$root" --jobs "$2" --execute
}
```

Use the following sequence. The original writer smoke test used the same route and meter as the search. Reproduce that single call first for ledger reconciliation.

```bash
"${python_command[@]}" - "$root" <<'PY'
from pathlib import Path
import sys
from scripts import luna_lab as lab
from scripts import luna_lab_train as writer
with lab.opened(Path(sys.argv[1])) as study:
    messages = [{"role": "user", "content": "For this read-only city assistant, state the one most important reason to ask a clarification in ten words."}]
    study.transaction(
        "dialProbe", "writer", lab.digest(messages),
        lambda call: {"text": call(messages, [])["content"]},
        writer.WRITER, writer.generate,
    )
PY
```

1. After a committed data audit, use `run_stage pilot 6`. Review H, D and S and commit the pilot gate.
2. Use `run_stage first 6`. Review the M and E search paths, training feedback and scalar tuning results. Commit the revised behavior and revision gate.
3. Use `run_stage second 6`. Review both new search paths and freeze candidates on a commit.
4. Use `run_stage select 12`. Review the separate selection grid, commit the choice, then use `run_stage test 16` for the two interleaved repeats. Preserve all arms, even identical texts. The runner requires a matching selection record.
5. Prepare the six review packets offline. Send each agent only its assigned packet and the [rubric](review.md). For each `qa-i.json`, store `labels-i.json` with keys `packet` equal to `lab.digest(lab.read(packet_path))` and `labels` listing groups in packet order. Each group has one string per sequence, with ten uppercase codes in turn order. Never alter the original packet. Reconcile offline into a new directory.

```bash
"${python_command[@]}" -m scripts.luna_dialogue_report prepare --root "$root"
# After all six reviews
"${python_command[@]}" -m scripts.luna_dialogue_report report --root "$root" \
    --directory "$root/results" --html "$root/reader.html"
```

No live stage resumes with unresolved active receipts. If a stage stops on an ambiguous provider failure, inspect receipt status without exposing inputs, stop all workers, and run `python -m scripts.luna_dialogue_resume --root "$root"` in the project environment. That command backs up the database, preserves interrupted charges and unresolved reserves, and archives incomplete visits only. Rerun the same stage with the unchanged gate. The live transport supports two bounded retries for exceptions without HTTP status. These attempts stay in the accounting even when the final dispatch succeeds. The historical study used the original transport until the first two interruptions, then the retry wrapper.

Even with fixed search seeds, generated text, the chosen policy, timing, cache usage and scores may vary. An independent replication must record its own selection, labels, costs and hashes.

## Reuse a compiled policy in NOOA

The training and serving paths use the same [native dispatch function](../../scripts/luna_dialogue.py). To inspect any saved system text or use a policy in an offline harness, load it without the private ledger or DSPy.

```python
from scripts import luna_dialogue as dialogue
from scripts import luna_lab

saved = luna_lab.read(dialogue.DATA / "policies.json")["G"]
policy = dialogue.Policy(**{key: saved[key] for key in ("behavior", "full_history", "astra", "checks")})
assert policy.config() == saved
print(policy.system())

# In an existing, metered Luna Low harness, call
# trace = dialogue.play(case, policy, call)
```

Use the `full_history` value in the record. Copying the string alone omits memory handling, tool schemas, current evidence indexing, native checking and final enforcement. The callable takes the native messages and tool descriptions and returns one assistant tool response. The experiment runners supply that callable and meter every actual dispatch.
