export function money(amount: string): string {
  const [whole, cents = "00"] = amount.split(".");
  const pesos = whole.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return `$ ${pesos}${cents !== "00" ? `,${cents}` : ""}`;
}

export function parseMoneyInput(raw: string): string | null {
  const input = raw.trim();
  const decimal = /^\d{1,10}(?:\.\d{1,2})?$/.test(input)
    ? input
    : /^(?:\d{1,10}|\d{1,3}(?:\.\d{3})+)(?:,\d{1,2})?$/.test(input)
      ? input.replaceAll(".", "").replace(",", ".")
      : null;
  if (decimal === null) return null;
  const [integer, cents = ""] = decimal.split(".");
  const pesos = integer.replace(/^0+(?=\d)/, "");
  return pesos.length <= 10 ? `${pesos}.${cents.padEnd(2, "0")}` : null;
}

export function moneyInput(amount: string): string {
  return money(amount).slice(2);
}
