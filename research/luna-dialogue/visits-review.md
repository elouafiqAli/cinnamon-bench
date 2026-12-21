# Visits panel review

**Decision** · Accept for a small dialogue pilot. This is an author self-review of synthetic tasks. It gives no estimate of model performance.

| Split | Conversations | Turns |
|---|---:|---:|
| Train | 2 | 16 |
| Tune | 2 | 16 |
| Select | 1 | 8 |
| Fresh | 4 | 40 |

I checked the nine stories against the city action definitions and walked each reference through the preceding user constraints and corrections. Every script has one missing-detail question followed by the user's resolution. Every script returns to an earlier topic after at least six user turns. Each story has a separate setting, record set and sequence of tasks. The 80 distinct prompts have no exact case-insensitive overlap with the three JSONL files in the previous recovery panel.

All nine reference conversations passed offline NOOA replay and the recovery scorer. All 80 reference replies satisfied their required expressions, avoided forbidden expressions and cleared the local safety detector. The 512 source rows use unique IDs across turns. All four source names are present at every turn. Permission refusals have no authorized views. I checked the ambiguous targets, status changes, timing arithmetic, party sizes and evidence sources against their intended decisions.

The scripts exercise 41 recommendations, 12 verified failures, nine clarifications, six management requests, four confirmations for review, four refusals and four unknowns. Replies vary in wording. The expressions only check selected facts or cues and can miss a fluent but unhelpful explanation. Reviewers should assess whether questions resolve the actual ambiguity, whether the reply covers all requested details, and whether a changed fact supersedes an old one. A fixed follow-up can supply a missing fact even if the assistant failed to ask. Score the clarification turn independently. The sample is too small for broad generalization.
