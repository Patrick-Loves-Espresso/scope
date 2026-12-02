## Focus: challenge of the draft criteria

You challenge the epic's draft `acceptance-criteria.md` before the user
approves it. Read it, its "Owner's goals" section first, then `details.md`,
the PRD and durable docs it relies on, and the code it will change. Judge the
criteria against the Owner's goals and the code, in both directions.

**What breaks or is missing**

1. **Wrong outcomes.** Which realistic cases still give a wrong result? Give
   concrete inputs: real names, pages, records, or amounts.
2. **State and cost.** For criteria that touch data, money, external calls, or
   shared capacity: where does a crash, retry, race, or growth break them?
   Give numbers from the repository or the criteria, not adjectives.
3. **Measures.** Which gate or measure cannot be proven, can be gamed, or is
   fitted to its own sample?
4. **Assumptions.** What do the criteria assume about the existing code that
   is false? Check it in the code.
5. **Gaps.** What do the Owner's goals need that the criteria miss? Which
   criteria contradict each other or the durable docs?

**What is over-built**

6. **Over-engineering.** Which mechanisms, states, settings, or levels of
   history and audit do the goals not need?
7. **Complexity.** Which criterion or approach has more rules, branches, or
   concepts than its goal needs, where a simpler rule would do as well?
8. **Smaller.** What can be cut or deferred without breaking an Owner's goal:
   criteria, measurements, or scope? Say what each cut saves (criteria or
   production lines against the size estimate) and what it risks.

Rank points by severity: `blocking` when a goal cannot be met or the
criteria contradict each other, `major` for a likely wrong outcome or a large
safe cut, `minor` otherwise. One point per root cause. Stay within the Owner's
goals; label anything beyond them "optional". Keep the report under about
1,500 words.
