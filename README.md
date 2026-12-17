# Requirements review

[![ci](https://github.com/NDapsIQ-Systems/requirements-review/actions/workflows/ci.yml/badge.svg)](https://github.com/NDapsIQ-Systems/requirements-review/actions/workflows/ci.yml) [![licence: MIT](https://img.shields.io/badge/licence-MIT-blue.svg)](LICENSE)

> *"It should be fast, easy to use and secure."*
> Everyone nods. Six weeks later, nobody agrees on what "fast" meant.

## The scenario
A client sends rough notes. A traditional review means a senior person reads them, marks the weak spots, and writes questions. This does the first pass in seconds, the same way every time, and hands the human a better starting point.

It **asks instead of guessing**. A vague word becomes a question ("what number would make 'fast' true?"). A requirement with a real number becomes a story with a test attached.

## What you get
```
$ req-review data/client_notes.txt
6 requirements found. Testable as written: 1 of 6. 9 questions must be answered before build.
- R1: what number or limit would make 'fast' true? ...
**R4** As a user, I need this: Search results should appear within 2 seconds for up to 10,000 orders ...
  - A test confirms: Search results should appear within 2 seconds for up to 10,000 orders
```

```mermaid
flowchart LR
  A[split into requirements] --> B[find vague words and gaps] --> C[draft stories]
  C --> D{every requirement covered?}
  D -- yes --> E[report]
  D -- "no, first time" --> C
  D -- "no, still" --> F[fill gaps with rules] --> E
```

## Run it
```
pip install -e ".[dev]"
req-review data/client_notes.txt                 # markdown
req-review data/client_notes.txt --format json   # for other tools
req-review notes.txt --fail-on-open              # exit 1 while questions remain (a CI gate for a spec repo)
cat notes.txt | req-review -                     # from standard input
pytest
```

## Engineering notes
- **Bounded retry, safe floor.** If a model forgets a requirement, the draft step retries once, then rules fill the gap. A test proves it. No endless loops.
- **No invented numbers.** Missing targets are written as "Open: agree a target first", never made up.
- **Clean failure.** Empty, huge or missing input gives a clear message and exit code 2.

## Limits
Vague-word detection is a word list, not understanding. It is a checklist for a human reviewer, not a replacement.

## Stands alone, part of a set
This repository is complete on its own: its own tests, container, CI and licence. It is one of five NDapsIQ AI examples, all built on the same principle: *certainty where it counts, AI where it helps*.

- [Guarded actions](https://github.com/NDapsIQ-Systems/guarded-actions)
- [Legacy modernization planner](https://github.com/NDapsIQ-Systems/legacy-modernization-planner)
- [API design reviewer](https://github.com/NDapsIQ-Systems/api-design-reviewer)
- [Fault triage](https://github.com/NDapsIQ-Systems/fault-triage)

Services and contact: [ndapsiq.com](https://www.ndapsiq.com)
