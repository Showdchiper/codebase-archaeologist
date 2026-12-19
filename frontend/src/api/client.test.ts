import { describe, it, expect, vi } from "vitest";
import { api } from "./client";
describe("API wrapper", () => {
  it("URL encodes impact target", async () => {
    const fetch = vi
      .fn()
      .mockResolvedValue({ ok: true, json: async () => ({ hits: [] }) });
    vi.stubGlobal("fetch", fetch);
    await api.impact("abc", "a/b::hello:1", 5);
    expect(fetch.mock.calls[0][0]).toContain("target=a%2Fb%3A%3Ahello%3A1");
    vi.unstubAllGlobals();
  });
});
