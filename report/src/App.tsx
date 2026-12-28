import { useState } from "react";
import ChangeCard from "./ChangeCard";
import FilterBar, { type OutcomeFilter } from "./FilterBar";
import Summary from "./Summary";
import { sampleReport } from "./sampleReport";
import type { ReportEntry } from "./types";
import AgentPanel from "./AgentPanel";

function App() {
  const report = sampleReport;
  const [outcome, setOutcome] = useState<OutcomeFilter>("all");
  const [search, setSearch] = useState("");

  const visibleEntries = filterEntries(report.entries, outcome, search);

  return (
    <main>
      <h1>SideBySide report</h1>
      <Summary totals={report.totals} />
      {report.agent && <AgentPanel agent={report.agent} />}
      <FilterBar
        outcome={outcome}
        search={search}
        onOutcomeChange={setOutcome}
        onSearchChange={setSearch}
      />
      {visibleEntries.length === 0 && <p>No requests match.</p>}
      {visibleEntries.map((entry, index) => (
        <ChangeCard key={index} entry={entry} />
      ))}
    </main>
  );
}

function filterEntries(entries: ReportEntry[], outcome: OutcomeFilter, search: string): ReportEntry[] {
  const text = search.trim().toLowerCase();
  return entries.filter((entry) => {
    const outcomeMatches = outcome === "all" || entry.outcome === outcome;
    const textMatches =
      entry.request.name.toLowerCase().includes(text) ||
      entry.request.path.toLowerCase().includes(text);
    return outcomeMatches && textMatches;
  });
}

export default App;