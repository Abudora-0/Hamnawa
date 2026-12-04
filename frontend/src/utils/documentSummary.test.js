import { describe, expect, it } from "vitest";
import { describeDocument } from "./documentSummary";

describe("describeDocument", () => {
  it("names the title, length and top level sections", () => {
    expect(
      describeDocument({
        title: "Notes",
        file_type: "pdf",
        page_count: 12,
        sections: [{}, {}],
      }),
    ).toBe("Notes is open. 12 pages, 2 sections.");
  });

  it("counts slides for presentations", () => {
    expect(
      describeDocument({
        title: "Deck",
        file_type: "pptx",
        page_count: 1,
        sections: [{}],
      }),
    ).toBe("Deck is open. 1 slide, 1 section.");
  });
});
