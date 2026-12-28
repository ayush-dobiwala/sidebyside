import type { Difference, ReportEntry } from "./types";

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

      {entry.old.error && <p>Old version failed: {entry.old.error}</p>}
      {entry.new.error && <p>New version failed: {entry.new.error}</p>}

      {entry.differences.length > 0 && (
        <ul>
          {entry.differences.map((difference) => (
            <li key={`${difference.kind}:${difference.location}`}>
              {describeDifference(difference)}
            </li>
          ))}
        </ul>
      )}
    </article>
  );
}

function showStatus(statusCode: number | null): string {
  return statusCode === null ? "no answer" : String(statusCode);
}

function describeDifference(difference: Difference): string {
  const oldValue = difference.old_value ?? "(missing)";
  const newValue = difference.new_value ?? "(missing)";
  return `${difference.location}: ${oldValue} -> ${newValue} (${difference.kind})`;
}

export default ChangeCard;