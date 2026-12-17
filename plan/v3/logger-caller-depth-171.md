# Task: finish the logger caller-depth override (point 02) for 3.13.171

**Outcome:** Schalk's `levels_back` PRs (py#426, php#488, rb#253, node#296, docs#263) ship in
3.13.171 with the review fixed in all four, his commits untouched, our fixes on top in new PRs.

## Scope
- [x] Own frames by identity, not bare name (Python module, PHP `Log::class`, Ruby `log.rb` path, Node `Error.captureStackTrace` from the event method)
- [x] Node: raise `Error.stackTraceLimit` for the one capture; split frame parsing into helpers (metrics gate)
- [x] Ruby: `**extra` keyword context specified, tested and documented
- [x] Anonymous frames count in the skip, refused only as the landing frame (Ruby, Node)
- [x] Integer only: any non-integer raises the logger argument error naming `levels_back` in all four
- [x] Docs in the code PRs: PHP and Ruby CLAUDE.md signatures, Node logger bullet, CHANGELOG in all four
- [x] Docs PR: LOG-C01/C02 -> LOG-K01/K02, +K03..K09, CONTRACT-MAP count, feature 002 rule, OWNER-DECISIONS point 02, `TINA4_LOG_FUNC` in the four logging chapters, Python's removed `TINA4_LOG_MAX_SIZE`/`KEEP` replaced

## Parity
| Case | Python | PHP | Ruby | Node |
|------|--------|-----|------|------|
| K01 wrapper's caller | ✅ | ✅ | ✅ | ✅ |
| K02 past the top omits | ✅ | ✅ | ✅ | ✅ |
| K03 facade named like a log method | ✅ | ✅ | ✅ | ✅ |
| K04 app method named like a log method stamped | ✅ | ✅ | ✅ | ✅ |
| K05 lambda counts as a frame | ✅ | ✅ | ✅ | ✅ |
| K06 deep stack (20) | ✅ | ✅ | ✅ | ✅ |
| K07 negative clamps to 0 | ✅ | ✅ | ✅ | ✅ |
| K08 context field stays data | ✅ | ✅ | ✅ | ✅ |
| K09 non-integer raises | ✅ | ✅ | ✅ | ✅ |

## Tests (real, no mocks; each new one red under its own mutation)
- [x] K03..K09 in all four fixture runners
- [x] Ruby `**extra`: five specs in `spec/log_spec.rb`
- [x] Node: the built `dist` bundle in a real child process (core's `logListenerError` is stamped)

## Bugs
- [x] Facade named `info`/`error` over-skipped; app function named `info`/`error` never stamped (all four)
- [x] Node depth capped at 10 frames
- [x] Ruby/Node anonymous frames not counted
- [x] Non-integer `levels_back` behaved four ways

## Commits
- py `24c13ffb` logger: find own frames by module and require an integer levels_back
- php `9dad8c5c` logger: find own frames by class and require an integer levelsBack
- php `e79d0d3c` logger: move the levelsBack check out of emit() to hold the metrics baseline
- rb `ae0cb21` logger: find own frames by file, count lambdas, require an integer levels_back
- node `495be259` logger: drop own frames by identity, reach deep stacks, require an integer levelsBack

PRs: tina4-python#432, tina4-php#495, tina4-ruby#261, tina4-nodejs#306, tina4-documentation#269 (merges last).
Owner accepted PHP's `mixed $levelsBack` with an in-code integer check (2026-12-17).

## Status: Complete

Open questions for the owner (outside this task, recorded in feature 002):
- At `levels_back = 0` an anonymous caller is omitted in Python/PHP and skipped to the next named frame in Ruby/Node (pre-existing, unchanged here).
- Native frames (`array_map`, `each`, `Array.forEach`) are counted where the language's backtrace reports them.
