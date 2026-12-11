# LOCK_REFRESH_NOTES

Standing: UNVERIFIED

Procedure to apply `ecosystem.lock.toml.proposed` (WI-022). The lock tests compare the lock to the
`vendor/ggen` and `vendor/ggen-marketplace` gitlinks, so lock and gitlinks move in one commit.

## Gitlink bumps

- `vendor/ggen` to `a55342cc4359545f1e965b3a66435a6de8875274` (tag v26.11.5 is
  `193cc9eb38f38538fc3b0cd37aa5eb3192e4ac51`; the target is 89 commits beyond it).
- `vendor/ggen-marketplace` to `28a5eda8765d7aef0c99485a939a1f4c739af7f1` (old pin
  `bf9eccb3420134d4850dd49a5cbbef7dc35f20e2` is an ancestor).
- `vendor/ggen_igniter` to `bf06b03e67253cedba200d99544f2ac7adffe24f` (lock
  `[ggen_igniter].sha` and `[submodules].ggen_igniter_commit` both change).

## Other edits in the same commit

1. Copy `ecosystem.lock.toml.proposed` over `ecosystem.lock.toml`, filling every `BLOCKED:` field
   (updated_at, asset sha256s, latest_published_release and its sha).
2. Update the marketplace sha comment in `ggen.toml` (checked by
   `test_ggen_toml_packs_comment_marketplace_sha_matches_lock`) to `28a5eda8...`.
3. `[pragprog_tps].marketplace_sha` follows the marketplace sha; confirm the pack
   `packs/pragmatic-programmer-sparql-pack` still exists at that sha.

4. `AGENTS.md` must contain the new `[ggen].release` (`v26.11.5`), `[ggen].commit_sha`
   (`a55342cc...`) and `[ggen_marketplace].sha` (`28a5eda8...`) verbatim; required by
   `tests/release_lock_contracts/50_agents_producer_tuple_matches_lock.py`. Update the old tuple
   in `AGENTS.md` in the same commit.
5. `README.md` still carries `v26.10.1`, `ff96f04e` and `bf9eccb3` prose (about lines 120-125 and
   205); update it to the new tuple. The container tag and digest assertion in the README stays
   valid only while the container tag and digest are unchanged.
6. Before commit, no unfilled field may remain: `grep -c 'BLOCKED:' ecosystem.lock.toml` must print
   0 (`updated_at` must match `YYYY-MM-DDTHH:MM:SSZ`, see `UPDATED_AT_SHAPE`).

## Blocking step: lock crown court RELEASE_IDENTITY

`scripts/lock_crown_court.py` (lines 183-207) refuses this lock as proposed:

- `RELEASE_IDENTITY`: requires `[container].tag == [ggen].release`. The proposal has release
  `v26.11.5` and container tag `v26.10.1`. This step BLOCKS until the container is republished
  from the bumped gitlinks, then `[container].tag` and `digest` are set to the new image
  (`v26.11.5`) and `observed_success_*` are replaced with the republish run. There is no lawful
  way to satisfy it by editing the tag alone; do not write a tag that no image carries.
- `RELEASE_UNRECORDED`: `CHANGELOG.md` needs a `## [v26.11.5]` section.
- `WORKFLOW_CONTAINER_TAG` and `PROJECTION_PARITY`: the `ggen_container_tag` default must equal the
  new tag in both `.github/workflows/ggen-ecosystem-sync.yml` and `ontology.ttl` (workflow is a
  projection of the ontology; edit `ontology.ttl` lines near 25/30/52/57, then regenerate).
- `MARKETPLACE_DEFAULT_UNRECORDED`: the `marketplace_sha` default (`28a5eda8...`) must be cited
  inside the CHANGELOG `## [v26.11.5]` section.

Unblock order: (1) apply gitlink bumps and the lock minus the container fields, (2) update
`ontology.ttl`, regenerate the workflow with `ggen sync run`, add the CHANGELOG section,
(3) run the container workflow `.github/workflows/ggen-ecosystem-container.yml` (workflow_dispatch)
to publish `v26.11.5`, (4) set `[container]` tag, digest, standing and `observed_success_*` from
that run, (5) run `python3 -m unittest tests.lock_contracts.test_lock_crown_court`. Until step 3
completes, the proposed lock cannot pass the crown court; applying it earlier leaves the court red.

## Tag identity note

`release_tag_sha = 193cc9eb...` was recorded without a peel. `/Users/sac/ggen/.git/refs/tags/v26.11.5`
holds `ce46f551afd00dbdbe55b0a81a4574b013d82116`; if the tag is annotated that is the tag object and
`193cc9eb` must be confirmed as the peeled commit (`git rev-parse v26.11.5^{commit}`). The
"89 commits beyond" figure must be re-derived with `git rev-list --count 193cc9eb..a55342cc`
before apply; treat both as UNVERIFIED until then.

## Tests to run

- `tests/lock_contracts/test_ecosystem_lock_consistency.py`
- `tests/lock_contracts/test_crown_submodules.py`
- `tests/lock_contracts/test_lock_content_root.py`
- `tests/lock_contracts/test_lock_crown_court.py`
- `tests/test_release_lock_contracts.py` (includes test 50, AGENTS.md tuple)
- `contracts/doctor/42..47-lock-*.json` via `just doctor`

## Known stale

The container `tag`, `digest` and `observed_success_*` describe the v26.10.1 image. They stay stale,
and `[container].standing` is `UNKNOWN`, until the image is republished from the bumped gitlinks.
`observed_executable_sha256` is the darwin binary installed at `/Users/sac/.local/bin/ggen`
(26.11.5, `2a8ed6c2...`), not a release asset hash.

## See Also

`docs/sjira/v26.10.8/R59-lock-standing-stale-note.md`
