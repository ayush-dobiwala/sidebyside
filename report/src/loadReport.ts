import { sampleReport } from "./sampleReport";
import type { Report } from "./types";

const PLACEHOLDER = "__SIDEBYSIDE_REPORT_DATA__";
const SUPPORTED_FORMAT_VERSION = 1;

export type LoadResult = { ok: true; report: Report } | { ok: false; message: string };

export function loadReport(): LoadResult {
  const text = document.getElementById("report-data")?.textContent?.trim() ?? "";

  if (text === "" || text === PLACEHOLDER) {
    if (import.meta.env.DEV) {
      return { ok: true, report: sampleReport };
    }
    return { ok: false, message: "This file has no report data in it. Create it with the sidebyside command." };
  }

  let report: Report;
  try {
    report = JSON.parse(text) as Report;
  } catch {
    return { ok: false, message: "The report data in this file is broken and could not be read." };
  }

  if (report.format_version !== SUPPORTED_FORMAT_VERSION) {
    return {
      ok: false,
      message: `This report uses format ${report.format_version}, but this page only understands format ${SUPPORTED_FORMAT_VERSION}.`,
    };
  }

  return { ok: true, report };
}