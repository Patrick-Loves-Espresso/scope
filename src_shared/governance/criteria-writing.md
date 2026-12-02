# Writing Acceptance Criteria

Apply these rules to the acceptance criteria you write or change, including
their definitions. The owner approves the criteria, often on a phone; every
implementer and reviewer reads them as the contract. These rules are a subset
of ASD-STE100 plus requirements practice, without STE100's dictionary or its
word caps.

1. **One term per concept.** Use the defined term every time. Do not switch to
   a synonym ("owned" and "first-party", "alert" and "warning") for the same
   thing. Keep code identifiers, paths, codes, and enums exactly.
2. **Condition first, actor named.** Write "When <trigger>, <actor> <does>" or
   Given/When/Then. Name who acts when something is required.
3. **One requirement per bullet or sentence.** Use a list when a sentence would
   join several requirements. No semicolon chains.
4. **A list's lead-in governs every item.** Every item must read correctly
   after its lead-in. If a condition applies to only some items, give those
   items their own lead-in.
5. **Keep a shared condition with each outcome that depends on it.** When you
   split a sentence, repeat the condition or keep the dependent outcomes under
   one lead-in. Do not leave an outcome in a separate sentence that reads as
   unconditional.
6. **No ambiguous "this", "it", "these", or "that".** Use a pronoun only when
   its referent is the nearest noun and no other reading is possible.
   Otherwise repeat the noun ("this cap", "the recheck"). Put a scope phrase
   ("across its sources and restarts", "counting work already admitted")
   directly on the words it limits.
7. **Explicit quantifiers.** Write "each", "every", "both", "exactly one", "at
   most two", "at or above". Say which set a quantifier ranges over.
8. **Trial values apart from fixed rules.** Label only the tunable value
   ("trial: 5 minutes"). State the rule around it (what starts the clock, what
   renews it, what happens when it ends) as a rule.
9. **Short sentences.** Aim for 30 words or fewer; no sentence over 40 words.
   Shorter sentences must not cost rules 4 to 6.
10. **Approved criteria keep their words.** Never reword an approved criterion
    only to follow these rules: rewording changes meaning in ways a writer does
    not notice. When a finding or the user requires a change, keep every actor,
    trigger, timing, threshold, quantifier, exception, and scope you do not mean
    to change, and report the change for renewed approval.
