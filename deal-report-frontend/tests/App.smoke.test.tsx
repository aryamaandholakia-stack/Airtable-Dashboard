import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi, beforeEach } from "vitest";

// Mock the API module before App is imported.
vi.mock("../src/api/client", () => {
  return {
    ApiError: class ApiError extends Error {
      constructor(public status: number, message: string) {
        super(message);
      }
    },
    api: {
      loginUrl: () => "/auth/login",
      logout: vi.fn(),
      me: vi.fn(),
      data: vi.fn(),
      pushDryRun: vi.fn(),
      push: vi.fn(),
      diagnostics: vi.fn(),
      history: vi.fn(),
    },
  };
});

import { api, ApiError } from "../src/api/client";
import App from "../src/App";

beforeEach(() => {
  vi.clearAllMocks();
});

describe("App smoke", () => {
  it("renders sign-in CTA when unauthenticated", async () => {
    (api.me as unknown as ReturnType<typeof vi.fn>).mockRejectedValue(
      new ApiError(401, "not authenticated")
    );
    render(<App />);
    expect(await screen.findByText(/Sign in with Google/i)).toBeInTheDocument();
  });

  it("hides Push to Sheet button for viewer", async () => {
    (api.me as unknown as ReturnType<typeof vi.fn>).mockResolvedValue({
      email: "alice@becocapital.com",
      role: "viewer",
    });
    (api.data as unknown as ReturnType<typeof vi.fn>).mockResolvedValue({
      quarter: "2026-Q1",
      user: { email: "alice@becocapital.com", role: "viewer" },
      summary: {
        total_fetched: 10,
        total_included: 8,
        excluded_growth: 1,
        excluded_blank_vintage: 1,
        excluded_records: [],
        fetched_at: new Date().toISOString(),
        cache_hit: false,
      },
      tables: {
        quarterly_breakdown: { key: "x", title: "Q", headers: ["A"], rows: [], preserved_columns: [] },
        yearly_breakdown: { key: "y", title: "Y", headers: ["A"], rows: [], preserved_columns: [] },
      },
    });
    render(<App />);
    // The viewer should not see Push to Sheet.
    expect(await screen.findByText(/Refresh data/i)).toBeInTheDocument();
    expect(screen.queryByText(/Push to Sheet/i)).not.toBeInTheDocument();
  });

  it("shows Push to Sheet button for writer", async () => {
    (api.me as unknown as ReturnType<typeof vi.fn>).mockResolvedValue({
      email: "aryamaan.dholakia@becocapital.com",
      role: "writer",
    });
    (api.data as unknown as ReturnType<typeof vi.fn>).mockResolvedValue({
      quarter: "2026-Q1",
      user: { email: "aryamaan.dholakia@becocapital.com", role: "writer" },
      summary: {
        total_fetched: 10,
        total_included: 8,
        excluded_growth: 1,
        excluded_blank_vintage: 1,
        excluded_records: [],
        fetched_at: new Date().toISOString(),
        cache_hit: false,
      },
      tables: {
        quarterly_breakdown: { key: "x", title: "Q", headers: ["A"], rows: [], preserved_columns: [] },
        yearly_breakdown: { key: "y", title: "Y", headers: ["A"], rows: [], preserved_columns: [] },
      },
    });
    render(<App />);
    expect(await screen.findByText(/Push to Sheet/i)).toBeInTheDocument();
  });
});
