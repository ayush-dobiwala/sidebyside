# SideBySide

SideBySide is a command-line tool that runs the old and new versions of a web app side by side, sends both the same requests, and shows what changed in behaviour.

> **Status:** early work in progress. The demo shop and the first parts of the Python tool are done. The tool can't be run end to end yet.

## Why I'm building it

AI tools make it quick to change code, but small behaviour changes are easy to miss in review. Tests only check what somebody thought of.

Example: a shop gives 10% off orders of $100 or more. Someone "cleans up" the code and `>=` becomes `>`. All the tests still pass.

| Order | Old version | New version | Result |
|---|---|---|---|
| $50 | $50 | $50 | Same |
| $100 | $90 | $100 | **Changed: discount lost** |
| $150 | $135 | $135 | Same |

SideBySide is meant to catch changes like this by comparing how the two versions actually answer.

## How it works

```
Start OLD version and NEW version on different ports
        |
        v
Send the same request to both
        |
        v
Python code compares the two answers
        |
        v
AI agent suggests the next request to try   (planned)
        |
        v
Terminal summary + HTML report               (planned)
```

The main design rule: **AI suggests and explains, but normal code decides the facts.** Whether two answers differ is always decided by the comparator, never by AI. The tool will also work without AI, using only the requests in a file.

It works with any app that has an HTTP API, in any language. The demo shop is written in Java to show that.

## What it can't do

- Test buttons, layouts or anything visual
- Find problems in requests that nobody sent
- Find bugs that exist in both versions
- Reliably find bugs that need two users acting at the same moment
- Decide whether a change was intended. The developer decides that.
- Fix the code

## Project layout

```
demo-shop/    small Spring Boot app used as the thing being tested
cli/          the SideBySide tool, in Python
```

The demo shop has a planted bug on the `bug/discount-boundary` branch. That branch is never merged: it is the "new version" SideBySide compares against `main`.

## Running the demo shop

Needs Java 25.

```bash
cd demo-shop
./mvnw spring-boot:run
```

Then, in another terminal:

```bash
curl -X POST localhost:8080/checkout \
  -H "Content-Type: application/json" \
  -d '{"itemPrices":[40,60]}'
```

On `main` this returns a total of `90.00`. On `bug/discount-boundary` it returns `100.00`, and the tests still pass on both.

## Setting up the CLI (for development)

Needs Python 3.11 or newer.

```bash
cd cli
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

The `sidebyside` command itself isn't ready yet.

## Tech stack

| Part | Technology |
|---|---|
| Demo shop | Java, Spring Boot, Maven, JUnit |
| CLI tool | Python, Typer, httpx, Pydantic, pytest |
| Report (planned) | React, TypeScript, Vite |
| Later | Docker, PostgreSQL, GitHub Actions, AWS |

## Roadmap

- [x] Demo shop with a planted boundary bug
- [ ] Compare two running versions and print the differences
- [ ] AI agent that picks new requests to try
- [ ] HTML report
- [ ] `sidebyside run` with a settings file and Git branches
- [ ] Ignore noise like timestamps and random IDs, compare database changes
- [ ] Measure how many planted bugs it finds

## Similar tools

Other tools already compare API responses between versions. I'm building this one to learn how the pieces work, and to try an approach where an AI agent picks the requests while normal code decides what changed.