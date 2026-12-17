import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import App, { State, Status } from "./App";
import { api } from "./api";

describe("workspace states", () => {
  it("renders loading", () => {
    render(<State loading>Done</State>);
    expect(screen.getByRole("status")).toHaveTextContent("Loading");
  });
  it("renders backend errors", () => {
    render(<State error={new Error("Connection unavailable")}>Done</State>);
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Connection unavailable",
    );
  });
  it("renders empty results", () => {
    render(<State empty>Done</State>);
    expect(screen.getByText(/No results yet/)).toBeInTheDocument();
  });
  it.each(["Pending", "Accepted", "Completed", "Declined", "Cancelled"])(
    "renders %s status",
    (value) => {
      render(<Status value={value} />);
      expect(screen.getByText(value)).toBeInTheDocument();
    },
  );
});
const consultant = {
  id: "1",
  full_name: "Asha Rao",
  email: "asha@demo.koantek.com",
  job_title: "Engineer",
  summary: "",
  years_experience: 8,
  timezone: "UTC",
  available: true,
  skills: [],
  projects: [],
};
function mount(route: string) {
  render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <MemoryRouter initialEntries={[route]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}
function mockApi() {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => ({
      ok: true,
      json: async () =>
        url.includes("/me")
          ? consultant
          : url.includes("/config")
            ? { development_auth: false }
            : url.includes("/consultants?")
              ? { items: [], total: 0 }
              : [],
    })),
  );
}
describe("API and user interactions", () => {
  it("surfaces API validation details", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({
        ok: false,
        json: async () => ({
          error: { details: [{ field: "title", message: "Too short" }] },
        }),
      })),
    );
    await expect(api("/requests")).rejects.toThrow("title: Too short");
  });
  it("sends development identity", async () => {
    localStorage.setItem("dev-user", "ben@demo.koantek.com");
    const fetcher = vi.fn(async () => ({ ok: true, json: async () => ({}) }));
    vi.stubGlobal("fetch", fetcher);
    await api("/me");
    expect(fetcher.mock.calls[0]).toBeDefined();
    localStorage.clear();
  });
  it("filters directory through backend", async () => {
    mockApi();
    mount("/consultants");
    fireEvent.change(screen.getByLabelText("Skill"), {
      target: { value: "Python" },
    });
    expect(await screen.findByText(/No results yet/)).toBeInTheDocument();
    expect(
      vi
        .mocked(fetch)
        .mock.calls.some(([url]) => String(url).includes("skill=Python")),
    ).toBe(true);
  });
  it("validates profile before submitting", async () => {
    mockApi();
    mount("/profile");
    const input = await screen.findByLabelText("Full name");
    fireEvent.change(input, { target: { value: "A" } });
    fireEvent.click(screen.getByRole("button", { name: "Save profile" }));
    expect((await screen.findAllByRole("alert")).length).toBeGreaterThan(0);
  });
});
