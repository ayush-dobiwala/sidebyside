import { useState } from "react";
import FilterBar, { type OutcomeFilter } from "./FilterBar";
import Summary from "./Summary";
import type { ReportTotals } from "./types";

const sampleTotals: ReportTotals = { same: 9, changed: 1, crashed: 0 };

function App() {
  const [outcome, setOutcome] = useState<OutcomeFilter>("all");
  const [search, setSearch] = useState("");

  return (
    <main>
      <h1>SideBySide report</h1>
      <Summary totals={sampleTotals} />
      <FilterBar
        outcome={outcome}
        search={search}
        onOutcomeChange={setOutcome}
        onSearchChange={setSearch}
      />
      <p>
        Showing: {outcome}, search: "{search}"
      </p>
    </main>
  );
}

export default App;