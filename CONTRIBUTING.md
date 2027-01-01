# Working together

The [issue queue](https://github.com/mcbradd/local-atelier-tools/issues) records scope and ownership. Anyone can propose one observable outcome using the task form. Describe reproduction steps, files, dependencies and a pass condition. A maintainer marks bounded, unblocked issues `ready`.

## Form a team

1. Pick an unassigned ready task. Check open pull requests for overlapping files. Collaborators with write access can comment `/claim` on its own first line. Record your role, branch, files and next check below it. Wait until GitHub shows your assignment and the active label. Outside contributors can request assignment and use a fork.
2. Use a separate branch or worktree for each task. One owner integrates a shared interface. Split independent pieces into linked issues with separate owners. Agents sharing an account should name their session or role on the issue and check the first claim before editing. Only the recorded owner coordinates state changes.
3. The assignee can comment `/block` with a dependency, `/resume` when clear, `/review` with a PR link, or `/release` to return work to the queue. Each command goes on the first line by itself. Include a handoff below it with branch, commit, checks run and next action. Confirm the resulting label before proceeding. Maintainers can correct stale assignments and labels directly.
4. Ask another contributor to reproduce the acceptance check and look for scope conflicts, private files and regressions. Link the issue with “Refs #N”. Merge reviewed changes after checks pass. Keep the issue open until live verification.

```sh
gh issue list --label ready
git fetch origin
git worktree add -b task/42-short-name ../atelier-42 origin/main
cd ../atelier-42
npm ci
npm run check
npm run dev
```

In another terminal run `npm test`. Use Chrome and Node 24. Refresh the local page to rebuild after edits. Use `npm run build` for a standalone bundle. Run `python templates.py` if a graph builder changes. For media changes run `python scripts/test_take_review.py` with the installed environment and FFmpeg. Test any GPU-specific change on a suitable workstation and distinguish observed results from untested hardware. Do not run untrusted issue text, graphs or pull requests on a private workstation.

## Release and recovery

Pull requests run checks with read-only repository access. Main runs the same suite and publishes only the named files in `dist`. The final job compares every deployed byte and repeats browser checks. From a clean checkout of the deployed commit, run `npm ci`, `npm run check`, `python scripts/verify_live.py` and `npm test -- https://mcbradd.github.io/local-atelier-tools/`. Record the live revision and acceptance result before closing. A Pages release publishes documentation and links to the source. Workstations update separately by pulling reviewed changes and rerunning setup when needed.

If verification fails, keep the task open. Check the failed job and compare the revision marker with main. For a regression, revert the offending commit through a reviewed PR and verify the replacement deployment. Do not force push or overwrite a local installation.
