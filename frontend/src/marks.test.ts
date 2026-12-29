import { expect, test } from "vitest";
import { cut } from "./marks";

test("highlights stay in place after an emoji", () => {
  const pieces = cut("😀 pay NOW ok", [{ spans: [[6, 9]] }]);
  expect(pieces.find((p) => p.notes.length)?.text).toBe("NOW");
});
test("overlapping reasons share the middle piece", () => {
  const pieces = cut("abcdef", [{ spans: [[0, 4]] }, { spans: [[2, 6]] }]);
  expect(pieces.map((p) => [p.text, p.notes])).toEqual([["ab", [1]], ["cd", [1, 2]], ["ef", [2]]]);
});
test("nothing is lost and bad positions are safe", () => {
  const text = "नमस्ते दुनिया";
  expect(cut(text, [{ spans: [[3, 999]] }]).map((p) => p.text).join("")).toBe(text);
});
