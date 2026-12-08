# Original NHM export (2022)

These files are unmodified copies of the resources published on the NHM Data Portal.
Do not edit them. Corrections and additions go elsewhere in the repository.

- **Dataset:** Host-Parasite database, NHM Data Portal
- **Page:** https://data.nhm.ac.uk/dataset/host-parasite-database
- **DOI:** [10.5519/nplk7c5u](https://doi.org/10.5519/nplk7c5u)
- **Authors:** David I. Gibson, Eileen Harris, Rodney Bray, Charles Hussey
- **Licence:** Creative Commons Attribution (CC-BY; no version stated on the portal)
- **Downloaded:** 2026-12-08 (portal resources last modified 2022-10-28 and 2022-11-02)

| File | Portal resource | Contents |
|---|---|---|
| `project-host-parasites-csv-export.zip` | `363049cb-63aa-4724-a585-16c3096bed18` | 17 tables as CSV (UTF-8 with BOM). **This is what the build reads.** |
| `project-host-parasites-full-db-export.zip` | `8f5715c6-864d-41af-b9e9-9c43e7f6b102` | Same tables as a SQL Server–style dump (HeidiSQL) |
| `project-host-parasites-full-db-export-simplified.zip` | `37ebeb41-cc02-461e-8bc4-53c5166c10da` | Same, without collations/defaults |

Verify the files with `sha256sum -c SHA256SUMS`.
