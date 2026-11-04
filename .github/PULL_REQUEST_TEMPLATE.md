## What this adds

<!-- One case per PR. Name it and say what the bug is in a sentence. -->

## Checklist

- [ ] `incident-bench validate cases/<my-case>` passes locally
- [ ] The hidden tests drive the public interface and do not assert on file or
      function names
- [ ] No expected values, golden files or hints inside `repo/`
- [ ] `solution.patch` is the smallest fix that works
- [ ] The symptom in `case.yaml` reads like a user report, not a diagnosis

## Why the obvious fix is wrong

<!-- The most useful part of the review. What would a competent developer try
     first, and why would it not work? If the answer is "nothing, it is
     straightforward", the case is probably too easy. -->
