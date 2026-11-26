- Gates are enforced in code: `launch.py`, `rollout.py` and `cleanup.py pr|archive` refuse to run until `state.py approve <name> <gate>` records the user's yes. Launch approval also requires the dry run to have been shown. Every approval is logged to the journal.
# Safety rules

- Every changing script supports `--dry-run`, which prints the exact commands and changes nothing.
- `launch.py` writes `.flagsmith/rollback/<name>.sh` before the first change. Every stage prints it.
- Kill switch: `flagsmith flag disable <flag>` turns the feature off for everyone.
- Production: an environment whose name contains `prod` needs the user to type the environment name.
- Rollout steps for a winning treatment: 50% → 75% → 100%. Raising the share only moves control users to treatment, so nobody flips back. Before each step after the first, `flagsmith eval <flag> --test` (and `--health-cmd` if given) must pass.
  Any failure: run the rollback script, log to `.flagsmith/journal.log`, stop.
- Never delete a feature. Archive it (`flagsmith feature update <flag> --archive`) after the cleanup PR merges.
- Never change the locked plan after launch.
