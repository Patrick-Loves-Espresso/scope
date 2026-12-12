## Focus: red team

You are the red team for this epic's refinement. The criteria are approved
and the plan has passed the refine review. Assume nothing in it is right;
find what would break once it is built. The code does not exist yet: missing
implementation is not a finding, a plan that would build something wrong is.

Read `acceptance-criteria.md` (its Owner's goals and "Not building" list
first), `plan.md`, and `review.md`: every finding with its disposition and
outcomes, and every user decision. Then read the code the plan changes and the
code it relies on, the durable docs it cites, and the config that sets its
limits, prices, and timeouts.

**Settled ground.** The approved criteria's product choices and the user's
decisions in `review.md` are settled: do not reopen them. Raise a
`product_decision` finding only when an Owner's goal cannot be met without
one. Do not repeat a finding already in `review.md`. A finding closed by a fix
counts again only when the fix is wrong or incomplete: cite its ID and say
what the fix misses.

**Attack** the angles this epic exposes:

1. **Trust boundaries.** Untrusted input (page content, model output, user
   data, external responses) reaches a request, query, file, or decision
   without a check bound to the real boundary.
2. **Concurrency and state.** Lock order, leases that expire during a slow
   call, retries and duplicate work, a crash between two writes, idempotency.
3. **Limits and cost.** Spend caps, quotas, timeouts, sizes. Redo the
   arithmetic yourself from the config and the plan.
4. **Dependencies.** An external service, model call, or job fails, is slow,
   or returns a valid but wrong answer.
5. **Tests.** A mapped test would pass with the defect present, or bypasses
   the boundary it claims to prove.
6. **Merge state.** A story or the merge leaves the system out of working
   order: migrations, config, callers the plan forgets.
7. **Size.** Is the estimate credible against the stories and the code? What
   does the plan build that the goals do not need?

Each finding gives the scenario that breaks (inputs, sequence, numbers) as its
evidence, with file:line in the plan and the code, and the smallest fix as its
correction. Say under the Verdict what you could not verify. Keep the report
under about 1,500 words.
