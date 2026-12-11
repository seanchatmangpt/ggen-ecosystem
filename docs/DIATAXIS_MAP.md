# DIATAXIS_MAP

Standing: UNVERIFIED

Classification of the flat `docs/*.md` files into Diataxis quadrants. Nothing is moved; the four
quadrant `README.md` indices link to files where they currently live. `docs/castle/` already has
its own quadrant layout and is left alone.

## Map

| File | Quadrant | Note |
|---|---|---|
| ARCHITECTURE.md | explanation | |
| STANDING.md | explanation | |
| DFCM.md | explanation | |
| ADMISSION.md | explanation | |
| BEAM-CONSUMER-COMPOSITION.md | explanation | |
| operator-redundancy.md | explanation | |
| gym-factory.md | explanation | |
| autonomic-freshness.md | explanation | |
| RECEIPT-SCHEMA.md | reference | |
| TRANSPORT.md | reference | |
| PROFILES.md | reference | |
| GITHUB-CATALOG.md | reference | |
| REPOSITORY-CENSUS.md | reference | |
| MFACT-CERTIFICATION.md | reference | |
| GGEN-BUILD-CONTRACT.md | reference | |
| DEFINITION-OF-DONE.md | reference | |
| PUBLICATION-EVIDENCE.md | reference | |
| qme-1-reference.md | reference | |
| EXTENSION.md | reference | |
| autonomic-freshness-acceptance.md | reference | |
| RELEASE.md | how-to | |
| BRANCH-PROTECTION.md | how-to | |
| MACRO-GOVERNOR-DEMAND.md | how-to | |
| REPLAY.md | tutorial | borderline reference; procedural walk-through |
| standing-imports-v26.9.30.md | reference | versioned snapshot |
| PRD-ARD-v26.8.28.md | explanation | versioned design record |
| RFC-GPACK-001-v26.9.17.md | explanation | versioned design record |
| CURRENT-RELEASE-STANDING.md | (in place) | live status, not a quadrant doc; do not move |
| jira/, sjira/, releases/ | (out of scope) | work records and receipts |
| castle/ | (own quadrants) | already tutorials/how-to/reference/explanation |

## Rules

- Moves are deferred; links in `AGENTS.md`, `CLAUDE.md`, scripts and tests reference the flat
  paths, so a move needs a grep of those first.
- `CURRENT-RELEASE-STANDING.md` stays at `docs/` (scripts read it).
