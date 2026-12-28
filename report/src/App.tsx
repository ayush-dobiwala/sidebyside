import Summary from "./Summary";
import type { ReportTotals } from "./types";

const sampleTotals: ReportTotals = { same: 9, changed: 1, crashed: 0 };

function App() {
  return (
    <main>
      <h1>SideBySide report</h1>
      <Summary totals={sampleTotals} />
    </main>
  );
}

export default App;