import assert from "node:assert/strict";
import test from "node:test";
import { addArtistRow, artistRows, removeNewArtistRow, updateArtistRow } from "../app/workspace/venues/[id]/events/artist-rows.ts";

test("cancelling a new artist leaves persisted artists unchanged after reload", () => {
  const persisted = [{ name: "Lula", email: "lula@example.com" }];
  const initial = artistRows(persisted, false);
  const added = addArtistRow(initial, "new-0");
  const edited = updateArtistRow(added, "new-0", { name: "Invitada", email: "invitada@example.com" });
  const cancelled = removeNewArtistRow(edited, "new-0");

  assert.deepEqual(cancelled.map(({ name, email }) => ({ name, email })), persisted);
  assert.deepEqual(artistRows(persisted, false), initial);
  assert.equal(removeNewArtistRow(initial, "saved-0"), initial);
});

test("cancelling the middle of several new rows preserves the other values", () => {
  const persisted = [{ name: "Lula", email: "lula@example.com" }];
  let rows = artistRows(persisted, false);
  rows = addArtistRow(rows, "new-0");
  rows = addArtistRow(rows, "new-1");
  rows = addArtistRow(rows, "new-2");
  rows = updateArtistRow(rows, "new-0", { name: "Primera", email: "primera@example.com" });
  rows = updateArtistRow(rows, "new-1", { name: "Intermedia", email: "intermedia@example.com" });
  rows = updateArtistRow(rows, "new-2", { name: "Última", email: "ultima@example.com" });

  assert.deepEqual(removeNewArtistRow(rows, "new-1"), [
    { key: "saved-0", isNew: false, ...persisted[0] },
    { key: "new-0", isNew: true, name: "Primera", email: "primera@example.com" },
    { key: "new-2", isNew: true, name: "Última", email: "ultima@example.com" },
  ]);
});
