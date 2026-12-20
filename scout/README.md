# scout/: Model says

Once a week, the owner's six Showdown teams against the top 20 Regulation M-D tournament teams, through the
team-preview advisor (`suite/vgc_suite/cli.py preview`), for the rotom app's Doubles Scout ("Model says").

- `input.json`: written by the rotom app (`scripts/model_preview.py input`) and copied here by its weekly task.
  Pushing it starts `.github/workflows/model-preview.yml`.
- The workflow runs one job per own team (`run.py`, 20 opponents each), then `join.py` commits `results.json`.
- `results.json`: per "<own team id>|<opponent id>", the safest bring and the best against their predicted bring,
  with the model's win chance for each. The app's daily refresh reads it.

Tests (no model needed): `python scout/tests/test_scout.py`.

Each job saves its answers after every matchup and stops starting new ones at its time budget (`--budget-min`, 320 minutes, under the job's 340-minute limit), so a slow week keeps what it answered.
Each team's 20 opponents are split over 3 jobs (`--shard I/3`, 18 jobs in all): on 20 Dec 2026 a matchup took about 28 minutes at 96 games (23 to 66), so one job for 20 couldn't finish.
