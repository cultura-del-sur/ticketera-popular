import { strict as assert } from "node:assert";
import test from "node:test";
import { money, moneyInput, parseMoneyInput } from "../lib/money.ts";

test("ARS uses Argentine separators and preserves cents through edits", () => {
  assert.equal(money("10000.00"), "$ 10.000");
  assert.equal(money("100"), "$ 100");
  assert.equal(money("10000.05"), "$ 10.000,05");
  assert.equal(parseMoneyInput(moneyInput("10000.05")), "10000.05");
  assert.equal(parseMoneyInput("10.000"), "10000.00");
  assert.equal(parseMoneyInput("10000.05"), "10000.05");
  assert.equal(parseMoneyInput("1,001"), null);
  assert.equal(parseMoneyInput("10.000.000.000,00"), null);
});
