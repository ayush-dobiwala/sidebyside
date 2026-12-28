import type { Outcome } from "./types";

export type OutcomeFilter = Outcome | "all";

const OUTCOME_OPTIONS: OutcomeFilter[] = ["all", "changed", "crashed", "same"];

type FilterBarProps = {
  outcome: OutcomeFilter;
  search: string;
  onOutcomeChange: (outcome: OutcomeFilter) => void;
  onSearchChange: (search: string) => void;
};

function FilterBar({ outcome, search, onOutcomeChange, onSearchChange }: FilterBarProps) {
  return (
    <div className="filter-bar">
      {OUTCOME_OPTIONS.map((option) => (
        <button
          key={option}
          type="button"
          aria-pressed={option === outcome}
          onClick={() => onOutcomeChange(option)}
        >
          {option}
        </button>
      ))}
      <input
        type="search"
        placeholder="Search by name or path"
        value={search}
        onChange={(event) => onSearchChange(event.target.value)}
      />
    </div>
  );
}

export default FilterBar;