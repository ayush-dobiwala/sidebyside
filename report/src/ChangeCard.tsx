import DiffView from "./DiffView";
import type { ReportEntry } from "./types";

type ChangeCardProps = {
  entry: ReportEntry;
};

function ChangeCard({ entry }: ChangeCardProps) {
  return (
    <article className={`change-card change-card-${entry.outcome}`}>
      <header>
        <span className="change-card-outcome">{entry.outcome}</span>
        <strong>{entry.request.name}</strong>
        <code>
          {entry.request.method} {entry.request.path}
        </code>
      </header>

      <p>
        Status: {showStatus(entry.old.status_code)} -&gt; {showStatus(entry.new.status_code)}
      </p>

      <DiffView oldResponse={entry.old} newResponse={entry.new} differences={entry.differences} />
    </article>
  );
}

function showStatus(statusCode: number | null): string {
  return statusCode === null ? "no answer" : String(statusCode);
}

export default ChangeCard;