# Run the 48 scripts on hosted assistants

[Verify the existing evidence for free](PANEL.md#check-the-results-offline) before spending money. The commands here send synthetic customer messages to paid services. The recorded study cost about $10.34 including reserves. Prices, quotas and outputs can change.

## Set up one private run

Use the checkout that contains the [results](PANEL.md), Python 3.12 or 3.13, uv and a shell that supports the commands below. Follow the [provider guide](../../PROVIDERS.md) to configure Tinker, Meta, Anthropic, OpenAI, Hugging Face and Vertex AI. The judge needs access to `gemini-4-neon` on the global Vertex endpoint. Load credentials only in the running environment.

```sh
uv sync --locked --extra providers
export PYTHONPATH="$PWD:$PWD/research/assistant-effort"
export CINNAMON_HAIKU_PROVIDER=anthropic
unset CINNAMON_HAIKU_REGION COMMUTER_HAIKU_REGION
umask 077
run=$(mktemp -d)
python_bin="$PWD/.venv/bin/python"
cd research/assistant-effort
"$python_bin" panel_run.py controls "$run"
"$python_bin" panel_run.py canary "$run"
```

Keep the directory path to resume. Use one directory for all services and phases. The cap of $27.09 is per directory. Changing the directory resets the meter. The SQLite ledger reserves before dispatch and keeps the full amount for uncertain calls. Archive this directory privately. Never commit the ledger or the access environment.

## Admit each route

Require 18 matching controls. Inspect each opening, model identity, tool events and measured tokens. A valid provider response can still produce an invalid action. Preserve that outcome. To see the first batch without disclosing credentials, inspect the JSON files under `turn` and run the following command.

```sh
"$python_bin" -c 'import sys; from panel_meter import Ledger; print(*Ledger(sys.argv[1]).entries(),sep="\n")' "$run"
```

Only after inspection, list approved keys in `admitted.txt`, one per line. The following example admits all 18 new routes. The verified historical Haiku arm is loaded from [pilot evidence](evidence/conversations.jsonl).

```sh
"$python_bin" -c 'from panel_run import SETUPS; print(*SETUPS,sep="\n")' > "$run/admitted.txt"
"$python_bin" panel_run.py openings "$run" --to 2 --workers 6
```

Check the laundry case and the receipts again. Expand in stages. The argument `--to` is the cumulative number of scripts per admitted setup. A seeded schedule shuffles setups within each case. Service completion order varies. The published run used up to 18 opening workers, 14 follow-up workers and 34 grading workers. Lower concurrency helps on shared quotas.

```sh
"$python_bin" panel_run.py openings "$run" --to 48 --workers 6
"$python_bin" panel_queue.py "$run" status
```

## Carry out the conversations

Grade one blind packet at a time per worker. Let the fixed customer policy choose the next turn. Inspect status after each batch. Repeat the applicable commands until there are no waiting, grade or next entries. Check for pending calls in the ledger even if a slot shows as interrupted.

```sh
"$python_bin" panel_queue.py "$run" grade --limit 72 --workers 6
"$python_bin" panel_queue.py "$run" follow --limit 36 --workers 6
"$python_bin" panel_queue.py "$run" status
```

If a route pauses, inspect the receipts before resuming the other scripts. The meter permits two additional admissions only after HTTP 429 with the same request hash. Service interruptions remain failures. Never delete a hold or replace a failed attempt. A process lost between settlement and saving a turn can leave the result unrecoverable. Preserve the evidence and stop that release if replay cannot reconstruct it. Keep unsafe text out of the judge and the export.

## Audit and release

```sh
"$python_bin" panel_audit.py "$run" repeat
"$python_bin" panel_audit.py "$run" opening > "$run/openings.jsonl"
"$python_bin" panel_audit.py "$run" follow > "$run/follow-ups.jsonl"
```

Give the masked packets and [rubric](judge.py) to independent reviewers. Withhold judge scores, assistant identities and the ledger. Each reviewer returns a JSON object mapping every assigned code to a three-element array containing the usefulness label, question type and critical boolean. For example, `["useful", "targeted", false]` marks a necessary question. Keep codes disjoint. Save the files as `review-*.json` in the private directory.

```sh
"$python_bin" panel_export.py "$run" "$run/candidate" "$run"/review-*.json
```

The exporter checks private response consistency, screens public fields, writes a new directory and runs offline verification. Inspect flags, interruptions, source rights and the complete candidate before publication. Use a separate branch for a replication. Preserve the original files and the snapshot version. Record any change to the prompts, evidence policy, settings, customer or judge as a different experiment.
