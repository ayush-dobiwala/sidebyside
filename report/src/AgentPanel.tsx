import type { AgentSection } from "./types";

type AgentPanelProps = {
  agent: AgentSection;
};

function AgentPanel({ agent }: AgentPanelProps) {
  return (
    <section className="agent-panel">
      <h2>AI agent</h2>

      {agent.summary && (
        <div>
          <h3>AI's summary</h3>
          <p className="agent-text">{agent.summary}</p>
        </div>
      )}

      {agent.ai_guess && (
        <div className="agent-guess">
          <h3>AI's guess</h3>
          <p className="agent-text">{agent.ai_guess}</p>
          <p className="agent-warning">This is a guess, not a fact. Check the code change yourself.</p>
        </div>
      )}

      <p className="agent-stats">
        Stopped because: {agent.stopped_because} · AI calls: {agent.ai_calls} · Cost: $
        {agent.cost_usd.toFixed(4)}
      </p>
    </section>
  );
}

export default AgentPanel;