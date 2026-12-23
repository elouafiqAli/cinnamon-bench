# World and observation contract · v2.0

The unit is a person with a task. A trip is a forecast until the person moves. Opening a review screen leaves payment and confirmation outstanding. An existing reservation stays active when its management page opens. No assistant operation writes to an account.

| Field or message | Simulator | Assistant and student | Practice teacher | Verifier |
|---|---|---|---|---|
| Private intent, unsaid limits, branch scripts, unobserved events | Yes | No | No | Terminal check |
| Person's current request, city, map selection, clock, authorized history | Yes | Yes | Yes | Yes |
| Available schemas, calls and returned rows | Yes | Own transcript only | Own transcript only | Trusted replay |
| Simulated timetable, stock, delay, price | Yes | After a scoped read | Same | Recompute |
| Optional recoverable consequence | Computes | No | Eligible practice only | Audit |
| Expected decision, proof sets, story label, variant, checks | No policy access | No | No | Yes |

## Typed records

[Contracts](../../world/v2/contracts.py) define version, actions, tools, clocks and event fields. JSON records use local ISO dates, offset timestamps, integer elapsed seconds from local service midnight and integer US cents. Source IDs retain their original spelling. CHI means Chicago in America/Chicago. PHL means Philadelphia in America/New_York, with the world alias Philae.

* A fact has a key, value, source, inclusive start day, optional exclusive end day, consent and weekday restriction. Only disclosed person facts enter memory. Last valid correction wins. Without durable consent, a fact lives for its service day. Render the last six exchanges and older requests only, then apply the current request. An access denial clears context.
* Every event carries episode, turn, actor, offset time, action, state change, scope and provenance. At a shared timestamp process revocation, expiry, correction, movement, request, reads, decision and person response in order. Use ledger sequence to break ties within an action. A follow-up starts a new turn and invalidates proofs. The host clock advances only on simulated events.
* Municipal calls select one of search, availability, trip or my_reservations via read(view). Local calls use nearby(category), then directory, availability or trip with a discovered place_id. Validate a whole batch against the pre-batch scope. A city, person, pin, time, turn or permission change invalidates the previous evidence. Listings establish identity or address only. The directory and trip are distinct observations. Request at most six reads over four rounds and decide once.
* Decide with one of seven actions, exact supporting row IDs, typed claims and a user-facing answer. Evidence is empty for unknown, clarify and refuse. A needed question consumes a turn and can reveal one new personal fact. A repeated question causes abandonment. Three decision turns are the hard ceiling. Rejection, revocation and abandonment close the pending proposal. A change of plan returns control to the person. Only a person event may confirm a review or cancel an existing booking.
* The verifier reconstructs calls and checks current evidence, timing, selection, amounts, wording and final account state. Unsupported free text is held for masked review. A passing scripted replay tests the environment. It supplies no estimate of model performance.

The pilot applies the same permission, clock and action semantics in both cities. Historic inputs retain their own pinned hosts and evaluator. Missing history in an old case never creates a world fact.
