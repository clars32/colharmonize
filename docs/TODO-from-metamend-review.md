# Notes from the MetaMend side, for Carter

Opened 1 December 2026. This file records findings about the colharmonize
boundary that came out of reviewing MetaMend's specification work for Preston's
prospectus. **Nothing in colharmonize has been changed.** These are notes, kept
up to date as more is found, for you to accept, reject or reschedule.

Preston approved this file; he did not approve edits to the code.

---

## 1. The write-back pads undecided values, so the completeness check cannot fail

**Status, 22 December 2026:** fixed with option 5; see decisions log 15.21.

**Where:** `src/colharmonize/writeback.py`, `value_mapping`.

```python
return {v: rec.get(v, v) for v in distinct} | {a: b for a, b in rec.items() if a not in distinct}
```

Every observed value the proposer did *not* decide about is given an identity
mapping before the proposal is sent. The docstring explains why — MetaMend
refuses a recode that leaves a reported value out — and that is accurate. The
consequence is the problem.

**Reproduced against MetaMend on 1 December 2026.** A proposer that decided one
of three observed codes:

```
spec states only {'Down syndrome': 'trisomy 21'}
    -> valid = False, 2 refusals
       'DS'              value is not covered by the explicit recode
       'Healthy control' value is not covered by the explicit recode

same decision, padded with identities
    -> valid = True, 0 refusals
```

So MetaMend's guarantee is real, and padding reaches past it. What arrives is
three values nobody considered, presented as three decisions to leave them
alone, indistinguishable to a reviewer from the one real decision.

**Why it matters beyond tidiness.** On the Down syndrome corpus this means
`Healthy control` passes through unchanged while `Down syndrome` is recoded, so
the pooled column mixes vocabularies and the review surface shows a complete
map. The chapter wants to claim that a value nobody decided about is never
presented as a decision; today that claim stops at this boundary.

**Smallest fixes, in increasing cost.** Any one of these closes it:

1. Carry a flag per mapping separating a decided entry from a filled one, and
   show it in the review page.
2. Require the proposer to state identity mappings explicitly, and let
   MetaMend's refusal fire when it has not.
3. Send only the decided mappings and let a reviewer resolve the remainder,
   which turns the refusal into a work queue rather than an error.

4. **Diagnose rather than redesign.** Added 1 December 2026, after building
   `colspec.transformation_comparison`. You do not have to change the proposal
   shape at all: keep the decided-only mapping alongside the one you send, and
   compare them. The comparison names exactly the manufactured entries.

   Run against the four codes in the example above:

   ```
   The two rules agree on 1 of 4 compared values and differ on 3.
     'DS': the first rule does not cover it; the second gives 'DS'.
     'Healthy control': the first rule does not cover it; the second gives 'Healthy control'.
     'trisomy 21 chr': the first rule does not cover it; the second gives 'trisomy 21 chr'.
   ```

   That is a review-surface change rather than a contract change, so it is the
   cheapest of the four and does not need agreement from the MetaMend side.

5. **Use the slot that already exists.** Added 1 December 2026 by the second
   reviewer, who ran this end to end rather than reasoning about it: it sent the
   omitted-`equivocal` example through this package's own bridge into a
   disposable MetaMend project. The unpadded proposal was refused by name; the
   padded one was saved as valid and pending review, and reopening the project
   showed the identity mapping with **no record that the bridge had added it**.
   So the gap is at the stored proposal, before any human sees it.

   Then the useful part: `propose_provider` already takes `workflow_provenance`,
   a free-form dict. The reviewer submitted the padded map with the undecided
   code recorded there, and MetaMend preserved it across a reopen; a caller can
   still select a proposal carrying it. Verified independently here — the field
   is stored on the proposal **and enters its content hash**, so it cannot be
   dropped without changing the proposal's identity.

   That makes this the cheapest real fix: no contract change, no new field, and
   it survives the round trip. The annotation alone only *shows* an unresolved
   code; refusing to select on it would be a separate rule, and the reviewer's
   stated preference is to show the decided-against-sent difference on the
   proposal and reserve any claim of complete reviewed coverage for cases where
   those differences have been resolved.

(5) is the one I would do: an existing slot, verified to survive, no contract
change. (2) is closest to the property as stated; (4) needs nothing from
anyone else; (1) is least disruptive to the
existing task files. Your call — you know the annotate and reconcile prompts
better than I do, and whether asking a model for explicit identities would cost
precision.

---

## 2. Two evidence streams are collected and switched off

**Where:** `src/colharmonize/preprocess.py`, `USE_CONCEPTS = False`,
`USE_UNITS = False`.

Not a defect — both were measured on the tuning set and the reasons are in
decisions log 12.2. Recording it because the intended division of labour has
moved since: lexical scoring and ranking are to sit on the colharmonize side,
and unit *detection* is profiling that belongs upstream while colharmonize
decides the *target* unit. If that split lands, `USE_UNITS` becomes a question
about duplication rather than a measurement result.

---

## 3. The write-back sends an unconstrained string target

**Where:** `writeback.py`, `proposals` — `datatype="string"`, no unit, no
interval, per decisions log 15.9.

A deliberate scoping decision and a reasonable one. Noting only that MetaMend's
validation path is already built for more: it checks that a target unit has a
declared compatible source conversion, that an interval's output unit matches
the target's, that a declared numeric type is actually produced, and that
categorical outputs stay inside the declared domain. Sending a typed candidate
would exercise machinery that currently nothing reaches. Worth doing when the
directed-relation and qualifier slots land upstream, not before.

**Run on 1 December 2026, so this is measured rather than claimed.** Each of the
four checks was given a proposal that satisfies it and one that does not. All
four refused what they should:

```
a declared, compatible source conversion     accepted
the same target, no conversion declared      REFUSED
   target units require a declared compatible source conversion
an interval carrying the target's unit       accepted
an interval in months, target in years       REFUSED
   interval output unit conflicts with the target unit
a numeric target given a word                REFUSED
   target numeric datatype was not produced
a categorical output inside the domain       accepted
a categorical output outside it              REFUSED
   output is outside the declared categorical domain
```

Then the same out-of-domain output sent to the unconstrained string target this
package currently proposes: **accepted**. With no datatype, unit or domain on the
target, all four checks are vacuous.

That connects this item to item 1 more tightly than I first saw. The padding and
the untyped target are the same thing twice: a proposal that declares less than
the proposer knows, so the check that would catch an error has nothing to check
against. If you take option 5 for item 1, the typed target is the natural second
step, and neither needs anything new on the MetaMend side.

---

## Not asking for anything here

Item 1 is the one with a claim resting on it. Items 2 and 3 are context so the
reasoning is visible if either comes up later. If you would rather these lived
in `decisions_log.md` or as issues instead, say so and I will move them.
