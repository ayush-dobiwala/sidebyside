export type HttpMethod = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
export type DifferenceKind = "added" | "removed" | "changed" | "type_changed";
export type Outcome = "same" | "changed" | "crashed";

export type TestRequest = {
  name: string;
  method: HttpMethod;
  path: string;
  body: unknown;
};

export type CapturedResponse = {
  status_code: number | null;
  body: string;
  error: string | null;
};

export type Difference = {
  location: string;
  kind: DifferenceKind;
  old_value: string | null;
  new_value: string | null;
};

export type ReportEntry = {
  request: TestRequest;
  outcome: Outcome;
  old: CapturedResponse;
  new: CapturedResponse;
  differences: Difference[];
};

export type ReportTotals = {
  same: number;
  changed: number;
  crashed: number;
};

export type AgentSection = {
  stopped_because: string;
  summary: string | null;
  ai_guess: string | null;
  ai_calls: number;
  cost_usd: number;
};

export type Report = {
  format_version: number;
  created_at: string;
  totals: ReportTotals;
  entries: ReportEntry[];
  agent: AgentSection | null;
};