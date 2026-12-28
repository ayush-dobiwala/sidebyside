import type { Report } from "./types";

export const sampleReport: Report = {
  format_version: 1,
  created_at: "2026-12-28T12:00:00Z",
  totals: { same: 1, changed: 1, crashed: 1 },
  entries: [
    {
      request: { name: "order of $50", method: "POST", path: "/checkout", body: { prices: [50] } },
      outcome: "same",
      old: { status_code: 200, body: '{"subtotal":50.00,"discount":0.00,"total":50.00}', error: null },
      new: { status_code: 200, body: '{"subtotal":50.00,"discount":0.00,"total":50.00}', error: null },
      differences: [],
    },
    {
      request: { name: "order of exactly $100", method: "POST", path: "/checkout", body: { prices: [100] } },
      outcome: "changed",
      old: { status_code: 200, body: '{"subtotal":100.00,"discount":10.00,"total":90.00}', error: null },
      new: { status_code: 200, body: '{"subtotal":100.00,"discount":0.00,"total":100.00}', error: null },
      differences: [
        { location: "discount", kind: "changed", old_value: "10.00", new_value: "0.00" },
        { location: "total", kind: "changed", old_value: "90.00", new_value: "100.00" },
      ],
    },
    {
      request: { name: "empty order", method: "POST", path: "/checkout", body: { prices: [] } },
      outcome: "crashed",
      old: { status_code: 400, body: '{"error":"prices must not be empty"}', error: null },
      new: { status_code: null, body: "", error: "Connection refused" },
      differences: [],
    },
  ],
  agent: {
    stopped_because: "The AI finished.",
    summary: "Orders of exactly $100 no longer get the 10% discount. Orders below and above $100 are the same.",
    ai_guess: "The discount check probably changed from >= 100 to > 100 in DiscountService.",
    ai_calls: 6,
    cost_usd: 0.0031,
  },
};