export type ArtistRow = {
  key: string;
  isNew: boolean;
  name: string;
  email: string;
};

export function artistRows(artists: { name: string; email: string }[], isNew: boolean): ArtistRow[] {
  return artists.map((artist, index) => ({
    key: `${isNew ? "new" : "saved"}-${index}`,
    isNew,
    name: artist.name,
    email: artist.email,
  }));
}

export function addArtistRow(rows: ArtistRow[], key: string): ArtistRow[] {
  return [...rows, { key, isNew: true, name: "", email: "" }];
}

export function updateArtistRow(rows: ArtistRow[], key: string, change: Partial<Pick<ArtistRow, "name" | "email">>): ArtistRow[] {
  return rows.map((row) => row.key === key ? { ...row, ...change } : row);
}

export function removeNewArtistRow(rows: ArtistRow[], key: string): ArtistRow[] {
  if (!rows.some((row) => row.key === key && row.isNew)) return rows;
  return rows.filter((row) => row.key !== key);
}
