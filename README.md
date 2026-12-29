# SideBySide

**See what your code change actually changed.** SideBySide runs the old and new versions of your web app side by side, sends both the same HTTP requests, and shows you every difference in their answers, down to the exact field.

```
CHANGED  exactly 100, one item  (POST /checkout)
         discount: 10.00 -> 0.00
         total: 90.00 -> 100.00

10 requests: 8 same, 2 changed, 0 crashed
```

It works with any app that has an HTTP API, in any language. An optional AI agent reads your code change and tries extra requests aimed at what might have broken.

---

## The problem

AI tools and quick refactors make it easy to change code. They also make it easy to change *behaviour* without noticing. Tests only check what somebody thought to test, and a reviewer reading a diff can easily miss a one-character change.

A real example from this repo. A shop gives 10% off orders of **$100 or more**. Someone tidies up the code and `>=` becomes `>`:

```diff
- if (subtotal.compareTo(THRESHOLD) >= 0) {
+ if (subtotal.compareTo(THRESHOLD) > 0) {
```

All the tests still pass, because nobody wrote one for exactly $100.

| Order | Old version | New version | |
|---|---|---|---|
| $50 | $50.00 | $50.00 | same |
| **$100** | **$90.00** | **$100.00** | **changed: discount lost** |
| $150 | $135.00 | $135.00 | same |

SideBySide catches this by asking both versions and comparing what they actually answer, instead of trusting the tests.

## How it helps

- **Review with evidence.** Before you merge, see which requests now get a different answer, not just which lines changed.
- **Catch changes nobody tested for**, such as boundaries, edge cases and error responses.
- **Exact comparison.** Status codes, added, removed and changed JSON fields, and changed types. Decimal numbers are compared exactly, so `90.00 -> 100.00` is never hidden by float rounding.
- **CI-friendly exit codes:** `0` = no changes, `1` = changes found, `2` = the tool itself failed.
- **A shareable report.** One self-contained HTML file with totals, filters, search and old and new answers side by side. It opens in any browser with no server.

## How it works

```
Your code change
      |
      v
Old version  (port 8081)        New version  (port 8082)
      \                              /
       \---- same request to both --/
                     |
                     v
       Python compares the two answers   <---------+
                     |                             |
                     v                             |
     (optional) AI agent picks the next request ---+
                     |
                     v
       Terminal summary + HTML report
```

**The design rule: AI suggests, code decides.** The AI agent can choose which requests to try and guess at a cause. Whether two answers differ is always decided by plain, tested Python code, never by the AI. The AI's explanation is clearly labelled **"AI's guess"** in the report. Without AI, SideBySide uses only the requests you give it.

---

## Try it in 5 minutes with the demo shop

The repo includes a small Spring Boot shop with the planted `>=` → `>` bug on the `bug/discount-boundary` branch.

**You need:** Python 3.11+, Java 25 and Git.

```bash
git clone https://github.com/ayush-dobiwala/sidebyside.git
cd sidebyside

python3 -m venv cli/.venv
source cli/.venv/bin/activate
pip install -e ./cli
```

Build both versions of the shop. A Git worktree gives you the buggy branch in a second folder, so you don't have to switch branches:

```bash
git worktree add ../sidebyside-bug bug/discount-boundary
(cd demo-shop && ./mvnw -q package -DskipTests)
(cd ../sidebyside-bug/demo-shop && ./mvnw -q package -DskipTests)
```

Start each version in its own terminal:

```bash
java -jar demo-shop/target/demo-shop-0.0.1-SNAPSHOT.jar --server.port=8081
```
```bash
java -jar ../sidebyside-bug/demo-shop/target/demo-shop-0.0.1-SNAPSHOT.jar --server.port=8082
```

Compare them:

```bash
sidebyside compare \
  --requests demo-shop/sidebyside-requests.json \
  --ignore timestamp \
  --report report.html

open report.html
```

You should see **8 same, 2 changed**. The two "exactly $100" orders lost their discount. `--ignore timestamp` skips the time field that Spring adds to error answers, which differs on every request.

When you're done, stop both shops and run `git worktree remove ../sidebyside-bug`.

---

## Use it on your own project

### 1. Run both versions of your app
Start the old version on port `8081` and the new version on `8082`, or pass `--old-url` and `--new-url`. Use a local or test setup with test data. **Never point SideBySide at production**, because it sends real requests that may create or delete data. For safety it only accepts `localhost` addresses.

### 2. Write the requests to send
A JSON list. `path` must start with `/`, because requests can only go to the two local versions:

```json
[
  { "name": "list products", "method": "GET", "path": "/products" },
  { "name": "order at the discount boundary", "method": "POST", "path": "/checkout",
    "body": { "itemPrices": [100] } }
]
```

The methods are `GET`, `POST`, `PUT`, `PATCH` and `DELETE`. Requests at boundaries (exactly at a limit, one above, one below) and invalid input are the most useful.

### 3. Compare

```bash
sidebyside compare --requests my-requests.json --report report.html
```

| Option | What it does |
|---|---|
| `--requests FILE` | The requests to send (required) |
| `--old-url`, `--new-url` | Where each version runs (default `http://localhost:8081` and `:8082`) |
| `--ignore FIELD` | Ignore a field at any depth, such as `--ignore createdAt`. Repeat it for more fields |
| `--timeout SECONDS` | How long to wait for each answer (default 10) |
| `--report FILE` | Also write the HTML report |

### 4. (Optional) Let the AI agent look for more
The agent reads your code change, guesses what might break and sends its own requests through SideBySide. It uses Anthropic's Claude, with your own API key.

```bash
git diff main > change.diff
export ANTHROPIC_API_KEY=your-key-here

sidebyside agent --diff change.diff --requests my-requests.json --report report.html
```

- **It asks before sending anything.** Your code change and the apps' answers go to Anthropic. Passwords, keys and tokens are hidden first. `--yes` skips the question.
- **It always has limits:** `--max-requests` (default 20) and `--max-cost` in US dollars (default 0.10).
- The AI can only read the diff, see earlier results, send a request to the two local versions, and finish. It can't run commands or reach other websites.

---

## What it can't do

SideBySide is a safety net, not a guarantee.

- It only finds differences in **requests that were actually sent**.
- It can't find bugs that are **in both versions**.
- It doesn't test anything visual, such as layouts, buttons or mobile screens.
- It can't reliably catch bugs that need **two users acting at the same moment**.
- It doesn't decide whether a change was **intended**. You do.
- It doesn't fix code.

## Status

SideBySide is a personal project I'm building and actively working on.

- [x] Compare two running versions and print exact differences
- [x] AI agent that picks its own requests, with request and cost limits
- [x] Self-contained HTML report
- [x] `sidebyside init` to create a `sidebyside.yml` settings file
- [ ] `sidebyside run`: build and start both versions from Git branches automatically (in progress)
- [ ] Automatic noise filtering (timestamps, random IDs) and database comparison
- [ ] Install with one command through `pipx`
- [ ] Measured accuracy on a set of planted bugs
- [ ] GitHub Actions integration that comments on pull requests

Until `run` is ready, you start both versions yourself as shown above.

## Similar tools

Comparing API responses between versions isn't a new idea. There are established tools for recording and replaying traffic, and for diffing responses. SideBySide is my own take, built to learn how the pieces fit together. It tries one particular approach: an AI agent chooses the requests, while ordinary tested code decides what actually changed.

## Project layout

```
cli/          the SideBySide tool (Python, Typer, httpx, Pydantic)
report/       the HTML report page (React, TypeScript, Vite, built into one file)
demo-shop/    a small Spring Boot app with a planted bug, used for testing
DECISIONS.md  why each design choice was made
```

## Development

```bash
cd cli
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

The report page is built with Node and copied into the Python package, so users never need Node:

```bash
cd report
npm install
npm run export-template
```

Tests never call a real AI model.