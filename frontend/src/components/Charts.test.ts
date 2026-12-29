import { expect, test } from "vitest";
import { niceTop } from "./Charts";

test("the axis covers the data and its middle is a whole number", () => {
  for (let n = 0; n < 3000; n += 7) { const top = niceTop(n); expect(top).toBeGreaterThanOrEqual(n); expect(Number.isInteger(top / 2)).toBe(true); }
});
