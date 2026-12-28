import type { ReportTotals } from "./types";

type SummaryProps = {
  totals: ReportTotals;
};

function Summary({ totals }: SummaryProps) {
  return (
    <section className="summary">
      <div className="summary-box">
        <span className="summary-label">Same</span>
        <span className="summary-number">{totals.same}</span>
      </div>
      <div className="summary-box">
        <span className="summary-label">Changed</span>
        <span className="summary-number">{totals.changed}</span>
      </div>
      <div className="summary-box">
        <span className="summary-label">Crashed</span>
        <span className="summary-number">{totals.crashed}</span>
      </div>
    </section>
  );
}

export default Summary;