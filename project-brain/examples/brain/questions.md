# Open questions

Each question names who can answer it. Answered questions stay in place; nothing is renumbered. No question goes to anyone without the Lead's go-ahead.

## For the Sponsor

### Q1 · Which CI plan does the organisation pay for?
- for: Sponsor
- status: ready
- priority: high
- affects: 6, REPO-01
- raised: 2027-03-01
- asked: —
- answer: —

The CI history shows every run since January stopped before the first job (REPO-01). The run logs point at exhausted minutes. Which plan is the organisation on, and is paying for more minutes acceptable, or should CI run on a runner we host?

### Q3 · Who reviews and merges once the previous developer leaves?
- for: Sponsor
- status: answered
- priority: normal
- affects: 8
- raised: 2027-03-01
- asked: 2027-03-01
- answer: 2027-03-02. The Lead from month 2; the Sponsor until then.

Recorded in decisions.md.

## For the Domain owner

### Q4 · Which model version is served in production?
- for: Domain owner
- status: open
- priority: normal
- affects: 10, TEST-02
- raised: 2027-03-02
- asked: —
- answer: —

The API loads the newest file in the models folder at start-up. Is that the intended version, and is there a record of which one is live?

## For Acme

### Q2 · Is the staging environment still running, and who can grant database read access?
- for: Acme
- status: asked
- priority: high
- affects: 9, D2
- raised: 2027-03-01
- asked: 2027-03-02
- answer: —

Sent to Acme Platform operations by the Lead on 2027-03-02.

### Q6 · How long must raw telemetry be retained?
- for: Acme
- status: dropped
- priority: low
- affects: —
- raised: 2027-03-01
- asked: —
- answer: 2027-03-02. Dropped: out of scope for this window (decisions.md).

Kept for the record.

## For Claude to settle

### Q5 · Does the test suite pass on a clean machine?
- for: Claude
- status: open
- priority: high
- affects: 5, TEST-01
- raised: 2027-03-01
- asked: —
- answer: —

Settled only by running it, which waits for permission to work in the clone (calendar activity 5).
