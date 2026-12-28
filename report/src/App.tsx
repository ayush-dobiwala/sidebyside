import { useState } from "react";
import AgentPanel from "./AgentPanel";
import ChangeCard from "./ChangeCard";
import FilterBar, { type OutcomeFilter } from "./FilterBar";
import { loadReport } from "./loadReport";
import Summary from "./Summary";
import type { ReportEntry } from "./types";

const loaded = loadReport();

function App() {
  const [outcome, setOutcome] = useState<OutcomeFilter>("all");
  const [search, setSearch] = useState("");

  if (!loaded.ok) {
    return (
      <main>
        <h1>SideBySide report</h1>
        <p>{loaded.message}</p>
      </main>
    );
  }

  const report = loaded.report;
  const visibleEntries = filterEntries(report.entries, outcome, search);

  return (
    <main>
      <h1>SideBySide report</h1>
      <p className="report-date">Created {new Date(report.created_at).toLocaleString()}</p>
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