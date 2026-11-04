# Contributing a case

A case is one bug. Adding one is a complete contribution and takes an evening.

You do not need to know anything about AI agents to contribute. If you have ever spent an hour on
a bug that turned out to be something stupid, that bug is probably a good case.

## What makes a good case

The test is simple: **would the obvious fix be wrong?**

Good cases:

- A fix that looks correct and silently does nothing on one platform.
- A bug that only appears with real-world input, not with the sample in the README.
- A failure that the error message actively points away from.
- Two plausible causes where only one is real.

Not good cases:

- A typo, a missing import, an off-by-one in a loop anyone would spot.
- Anything where the stack trace names the broken line.
- A bug that needs a specific library version nobody has.

## Steps

1. **Fork and branch.**

   ```bash
   git checkout -b case/short-name
   ```

2. **Copy the template.**

   ```bash
   cp -r cases/_template cases/your-case-name
   ```

3. **Put the broken project in `repo/`.** It should be small, a few files, and look like
   something someone would actually have written. It must be your own code or code you can
   licence under MIT.

4. **Write the failing test in `tests/`.** Drive the code through its public interface. Do not
   assert on which file changed, which function was called, or what the diff looks like. Assert
   on what a user would observe.

5. **Write `solution.patch`.** The smallest fix that makes the test pass.

   ```bash
   cd cases/your-case-name
   git diff > solution.patch
   ```

6. **Fill in `case.yaml`.** The `symptom` field is what the agent sees, so write it as a user
   would report it, not as a developer who already knows the answer. "The March totals do not
   match my records", not "the date parser uses the system locale".

7. **Validate locally.**

   ```bash
   incident-bench validate cases/your-case-name
   ```

   This checks the broken state fails, the reference passes, and nothing in `repo/` leaks the
   answer.

8. **Open a pull request.** One case per PR.

## What the review checks

Reviewers are looking for four things, in this order:

| Check | Why it fails |
| --- | --- |
| **No answer leak** | Expected outputs, the solution, or a hint file sitting inside `repo/`. |
| **Test grades behaviour** | Asserting on function names or diff contents rather than results. |
| **Both ends pinned** | Broken state must fail, reference must pass. CI runs this automatically. |
| **The bug is interesting** | The obvious fix should be wrong, or at least not obvious. |

If a case is rejected it is almost always the last one, and that is not a judgement on your
code. Most real bugs are boring. The interesting ones are rarer than you would think.

## Good first issues

Issues tagged [`good first case`](../../issues?q=label%3A%22good+first+case%22) are bug patterns
we would like covered but nobody has written yet. Pick one and claim it in a comment.

## Questions

Open an issue. A question about whether your bug is worth submitting is always welcome, and the
answer is usually yes.
