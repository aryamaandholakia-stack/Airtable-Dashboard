import { describe, expect, it } from "vitest";
import { fmtCell, rowsToCsv } from "../src/lib/format";

describe("fmtCell", () => {
  it("handles null", () => {
    expect(fmtCell(null)).toBe("—");
    expect(fmtCell("")).toBe("—");
  });
  it("formats percentages from header", () => {
    expect(fmtCell(0.123, "QoQ Change")).toBe("12.3%");
    expect(fmtCell(0.5, "Conversion Rate")).toBe("50.0%");
  });
  it("formats integers without decimals", () => {
    expect(fmtCell(42)).toBe("42");
  });
});

describe("rowsToCsv", () => {
  it("escapes commas and quotes", () => {
    const csv = rowsToCsv(["A", "B"], [["hello, world", 'he said "hi"']]);
    expect(csv).toContain('"hello, world"');
    expect(csv).toContain('"he said ""hi"""');
  });
});
