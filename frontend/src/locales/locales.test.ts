import { expect, test } from "vitest";
import { en } from "./en";
import { hi } from "./hi";
import { ta } from "./ta";
import { te } from "./te";

const holes = (s: string) => (s.match(/\{\w+\}/g) ?? []).sort().join();
test.each(Object.entries({ hi, te, ta }))("%s has every sentence, with the same blanks", (_, locale) => {
  expect(Object.keys(locale).sort()).toEqual(Object.keys(en).sort());
  for (const [key, text] of Object.entries(en)) {
    expect(locale[key as keyof typeof en].length, key).toBeGreaterThan(0);
    expect(holes(locale[key as keyof typeof en]), key).toBe(holes(text));
  }
});
