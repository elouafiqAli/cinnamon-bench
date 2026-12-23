# Can I pick this up and still make my train?

**Start inside one coffee operator’s checkout.** A commuter needs to be home by 18:15. The app says “You’d arrive at 18:10. Review pickup?” One extra minute in line changes that to “You’d miss the 17:45. Skip this stop and go straight home.” The customer decides.

The [simulation](../transit.md) establishes that the decision can change. Customer demand, live queue accuracy and orders saved remain unmeasured.

## Who would pay?

A chain’s head of digital ordering can put an opt-in check between branch selection and payment. The bet is that commuters switching between maps and checkout either abandon feasible orders or risk a missed connection. The operator earns incremental pickup margin and may avoid refunds.

One integration could reach repeat customers across branches. Replicate at a second location before expanding to bakery pickup. Defer marketplace search, autonomous orders and a standalone app.

## Make training earn its place

In the [historical assistant-effort study](../../assistant-effort/PANEL.md), Mini passed 15/32 requests with the detail given and **0/16** with it missing. Among those 16, [12 were invalid and five had a targeted question](../../../docs/data/effort/summary.json). One invalid result followed a targeted question. Diagnose native call format, truncation and follow-up handling before attributing failures to reasoning. Keep these scripts outside training.

| Compare on identical inputs | Why choose it | Main risk |
|---|---|---|
| Deadline field plus deterministic trip calculation | Smallest build, easy to verify | Repeated entry |
| Existing assistant plus the same rules | Can recover an earlier correction | Guessing an unstated limit |
| Student trained with Pedagogical RL plus the same rules | Could resolve more unfamiliar requests safely | Training costs more than the gain |

**Start with the field.** Keep arithmetic, permissions and confirmation in the host. Train for deciding what to remember, ask and verify. Keep the simpler option if it resolves as many requests with equal or less friction.

The [historical fee totals](../../../docs/data/effort/summary.json) weaken a pure cost pitch. Over 48 attempts each, Mini cost $0.01234524 for 15 full passes and revised Ember $0.016299032 for 47. That is **0.0823¢ versus 0.0347¢ per full pass**. At those rates Mini would save just $8.24 per 100,000 attempts before accounting for failures.

## Proposed commercial gates

1. **Demand within 14 calendar days of starting gate D.** Interview ten operators and observe ten commuters using today's workflow without coaching. Require two operators to document recurring losses and one to sign a priced pilot with a data owner. Otherwise pause integration and reconsider the buyer.
2. **Read-only trial.** With separate permission, take 100 consecutive opted-in pickup sessions at one branch with a selected shop and planned transit trip. Replay timestamped records and corrections against each approach. Hide system identity from reviewers. Keep failed reads and incomplete cases in the denominator. Send no customer suggestions or account writes. For unasked questions, use an independently recorded answer or mark the case unresolved.
3. **First product target.** Seek ten more independently verified resolutions per 100 than the strongest simpler option, zero unsupported assurances or forbidden actions, and no increase in avoidable questions. Report abstentions, missing labels and latency separately. Missing labels block promotion. This screen cannot establish a sale or replace the [paired training endpoint](protocol.md).
4. **Customer trial after safety review.** Randomize by customer against the strongest simpler option. Measure the share of eligible customers who use the check and act on it on their first visit. Track voluntary repeat use within 14 days, on-time pickups per eligible customer, missed connections and cancellations. Size the test from baseline rates and the smallest profitable gain.

Per 1,000 sessions, subtract inference, data and operating costs plus amortized integration and training from extra pickup margin and avoided support and refund costs. Count each benefit once. At an illustrative $30 extra cost and $3 margin per order, ten extra orders break even without other savings. Require positive measured contribution and a paid renewal before expanding.

If the queue expires, a feed fails or the arrival range crosses the cutoff, show uncertainty and keep ordinary checkout available. Recheck branch and evidence before review. Any false assurance or unauthorized action disables assistance pending investigation. Keep operational traces out of training and Git.
