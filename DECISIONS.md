# Decisions

Why I made each choice. Newest at the bottom.

## Python code decides the facts, not AI
The AI suggests requests and guesses causes. Python sends the requests and decides whether two answers differ. An AI can be wrong or tricked, but a comparison in code gives the same answer every time and can be tested.

## Money is BigDecimal in Java and Decimal in Python
Floats can't store most decimal numbers exactly, so `0.1 + 0.2` isn't `0.3`. For money, a tiny rounding error looks like a real change, or hides one.

## Claude Haiku 5.5 is the default model
It's cheap and fast enough for choosing requests, and the agent always runs with limits on requests and cost. All AI calls go through `ai_client.py`, so I can change the provider later.

## The report shows answer bodies exactly as the app sent them
I don't `JSON.parse` the bodies in the browser to pretty-print them, because JavaScript would turn `100.00` into `100` and the money would no longer be exact.

## The report data is escaped before going into the HTML file
Every `<`, `>` and `&` in the JSON becomes `\u003c` and so on. Otherwise an app answer containing `</script>` could close the data tag and run code in the page.

## The built report page is committed inside the Python package
`cli/sidebyside/reporting/report_template.html` ships with the package, so users don't need Node. The cost is that I must run `npm run export-template` after every change to the React page.

## Settings use yaml.safe_load, not yaml.load
The settings file is read from the project being tested. Plain `yaml.load` can build Python objects from it, which could run code. `safe_load` only builds plain data.
