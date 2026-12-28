import type { CapturedResponse, Difference } from "./types";

type DiffViewProps = {
  oldResponse: CapturedResponse;
  newResponse: CapturedResponse;
  differences: Difference[];
};

function DiffView({ oldResponse, newResponse, differences }: DiffViewProps) {
  return (
    <div className="diff-view">
      {differences.length > 0 && (
        <table className="diff-table">
          <thead>
            <tr>
              <th>Where</th>
              <th>Change</th>
              <th>Old</th>
              <th>New</th>
            </tr>
          </thead>
          <tbody>
            {differences.map((difference) => (
              <tr key={`${difference.kind}:${difference.location}`}>
                <td>
                  <code>{difference.location}</code>
                </td>
                <td>{difference.kind}</td>
                <td className="diff-old">{difference.old_value ?? "(missing)"}</td>
                <td className="diff-new">{difference.new_value ?? "(missing)"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <div className="diff-columns">
        <AnswerColumn title="Old version" response={oldResponse} />
        <AnswerColumn title="New version" response={newResponse} />
      </div>
    </div>
  );
}

type AnswerColumnProps = {
  title: string;
  response: CapturedResponse;
};

function AnswerColumn({ title, response }: AnswerColumnProps) {
  return (
    <section className="diff-column">
      <h3>{title}</h3>
      {response.error !== null ? (
        <pre className="diff-error">{response.error}</pre>
      ) : (
        <pre>{response.body || "(empty answer)"}</pre>
      )}
    </section>
  );
}

export default DiffView;