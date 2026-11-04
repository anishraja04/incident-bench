# Roadmap

The project is useful at 10 cases and valuable at 100. Everything below is
ordered by what unblocks contributors, not by what is interesting to build.

## Now

- [x] Case format and spec
- [x] Validator: schema, pinning, leak scan, both-ways container run
- [x] CI that rejects a case failing any of the six checks
- [ ] Ten cases across at least four categories
- [ ] A dozen `good first case` issues describing bug patterns we want covered

## Next

- [ ] `incident-bench run --agent <cmd>` so people can score their own agent
- [ ] A results table in the README, regenerated from real runs
- [ ] Case difficulty calibrated against actual pass rates rather than a guess
- [ ] Languages beyond Python. JavaScript and Go are the obvious next two
- [ ] A `cases/` index page generated from every `case.yaml`

## Later

- [ ] Partial credit, so a fix that handles three of four inputs is not scored
      the same as no fix at all
- [ ] Trajectory capture, to see where an agent went wrong rather than only that
      it did
- [ ] Mutation testing on the hidden tests, to find cases where a wrong fix
      still passes

## Things deliberately not planned

**A leaderboard.** Scores become the goal the moment they are ranked, and the
cases get tuned to the leaderboard rather than to reality.

**Auto-generated cases.** A bug that a model invented is a bug that a model
finds easy. Every case here comes from something that actually broke.
