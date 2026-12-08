"""Build the Host-Parasite database from the original NHM export.

Reads   raw/nhm-2022/project-host-parasites-csv-export.zip   (never modified)
Writes  build/host_parasite.sqlite   all original tables verbatim + derived tables
        build/records.csv            one flat, human-readable row per host-parasite record
        docs/QUALITY.md              data-quality report, regenerated on every build

Standard library only. Cleaning never overwrites an original value: it adds
derived columns and QA flags next to the verbatim data.

Usage:  python scripts/build.py
"""
from __future__ import annotations

import collections
import csv
import hashlib
import io
import sqlite3
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_ZIP = ROOT / "raw" / "nhm-2022" / "project-host-parasites-csv-export.zip"
RAW_SHA256 = "ee08a558e3f124b3796a94ef3c6d70b7bbe619ab707eb9e07bf56522f063b32c"
ZIP_DIR = "project-host-parasites-csv-export/"
BUILD = ROOT / "build"
DB_PATH = BUILD / "host_parasite.sqlite"
WEB_DB_PATH = BUILD / "host_parasite_web.sqlite"
FLAT_CSV = BUILD / "records.csv"
QUALITY_MD = ROOT / "docs" / "QUALITY.md"

# Row counts of the 2022 NHM export, as profiled on 2026-12-08.
EXPECTED_ROWS = {
    "AREA": 505, "REFERENCES": 27543, "REMARKS": 5188, "SERIALS": 1441,
    "SUBJECT-NAMES": 9150, "SUBJECT_RECORDS": 126973, "tblHostGenus": 7387,
    "tblHostGroup": 9, "tblHostSpecies": 20464, "tblHostStatus": 6,
    "tblMain_Link_Data": 237486, "tblNewGroups": 6, "tblOriginalGroups": 12,
    "tblParaFamilies": 418, "tblParaGenus": 5939, "tblParaSpecies": 33750,
    "tblParaStatus": 9,
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_tables() -> dict[str, tuple[list[str], list[list[str]]]]:
    tables = {}
    with zipfile.ZipFile(RAW_ZIP) as z:
        for name in z.namelist():
            if not name.endswith(".csv"):
                continue
            with z.open(name) as fh:
                reader = csv.reader(io.TextIOWrapper(fh, encoding="utf-8-sig", newline=""))
                header = next(reader)
                rows = list(reader)
            table = Path(name).stem
            bad = [i for i, r in enumerate(rows) if len(r) != len(header)]
            if bad:
                raise SystemExit(f"{table}: {len(bad)} ragged rows")
            tables[table] = (header, rows)
    return tables


def as_dicts(tables, name):
    header, rows = tables[name]
    return [dict(zip(header, r)) for r in rows]


def blank(v: str | None) -> bool:
    return v is None or v.strip() in ("", "NULL")


def clean(v: str | None) -> str | None:
    return None if blank(v) else " ".join(v.split())


def is_placeholder(fk: str) -> bool:
    """IDs like 'N0', 'F0': a group prefix with id 0 = 'not identified to this rank'."""
    fk = fk.strip()
    return len(fk) >= 2 and fk[0].isalpha() and fk[1:].lstrip("0") == ""


def norm_area(v: str) -> int | None:
    v = v.strip()
    if v.lstrip("-").isdigit():
        return int(v)
    return None


def write_verbatim(con, tables):
    """Every original table, every original value, as TEXT. Table names are kept
    (SUBJECT-NAMES becomes SUBJECT_NAMES, as in the NHM SQL dump)."""
    for name, (header, rows) in tables.items():
        t = name.replace("-", "_")
        cols = ", ".join(f'"{c}" TEXT' for c in header)
        con.execute(f'CREATE TABLE "{t}" ({cols})')
        ph = ", ".join("?" * len(header))
        con.executemany(f'INSERT INTO "{t}" VALUES ({ph})', rows)


def build_web_db(out, cols, area_rows, refs, citation, digest):
    """A smaller database for in-browser use: records point to `refs` and `areas`
    instead of repeating text, and the verbatim NHM tables are left out."""
    if WEB_DB_PATH.exists():
        WEB_DB_PATH.unlink()
    con = sqlite3.connect(WEB_DB_PATH)
    con.execute("PRAGMA journal_mode=OFF")
    con.execute("CREATE TABLE areas (area_id INTEGER PRIMARY KEY, name TEXT, member_names TEXT)")
    con.executemany("INSERT INTO areas VALUES (?,?,?)", [(r[0], r[1], r[3]) for r in area_rows])
    con.execute("CREATE TABLE refs (reference_id INTEGER PRIMARY KEY, citation TEXT)")
    con.executemany("INSERT INTO refs VALUES (?,?)",
                    [(int(k), citation(k)) for k in sorted(refs, key=int) if k.isdigit()])
    # parasite_species / host_species are already contained in *_name.
    web_cols = [c for c in cols if c not in ("reference", "area", "parasite_species", "host_species")]
    fk = {"area_id": " REFERENCES areas(area_id)", "reference_id": " REFERENCES refs(reference_id)"}
    defs = []
    for c in web_cols:
        t = "INTEGER" if c in ("record_id", "area_id", "reference_id") or c.startswith("qa_") else "TEXT"
        defs.append(f"{c} {t}" + (" PRIMARY KEY" if c == "record_id" else "") + fk.get(c, ""))
    con.execute(f"CREATE TABLE records ({', '.join(defs)})")
    con.executemany(f"INSERT INTO records VALUES ({', '.join('?' * len(web_cols))})",
                    [tuple(r[c] for c in web_cols) for r in out])
    for c in ("parasite_genus", "host_genus", "area_id", "reference_id"):
        con.execute(f"CREATE INDEX idx_records_{c} ON records({c})")
    con.execute("""CREATE VIRTUAL TABLE records_fts USING fts5(parasite_name, host_name,
                   content="records", content_rowid='record_id')""")
    con.execute("INSERT INTO records_fts(records_fts) VALUES('rebuild')")
    # Datasette only detects FTS tables declared with content="<table>" in double quotes.
    con.execute("""CREATE VIRTUAL TABLE refs_fts USING fts5(citation, content="refs", content_rowid='reference_id')""")
    con.execute("INSERT INTO refs_fts(refs_fts) VALUES('rebuild')")
    con.execute("CREATE TABLE build_info (key TEXT PRIMARY KEY, value TEXT)")
    con.executemany("INSERT INTO build_info VALUES (?,?)", [
        ("source", "NHM Data Portal, Host-Parasite database, doi:10.5519/nplk7c5u"),
        ("source_sha256", digest),
        ("licence", "Original data: CC-BY (NHM Data Portal). Additions: CC-BY-4.0"),
        ("note", "Slim browser build. The full build (host_parasite.sqlite) also has the verbatim NHM tables."),
    ])
    con.commit()
    con.execute("VACUUM")
    con.close()


def build():
    if not RAW_ZIP.exists():
        raise SystemExit(f"missing {RAW_ZIP}")
    digest = sha256(RAW_ZIP)
    if digest != RAW_SHA256:
        raise SystemExit(f"checksum mismatch for {RAW_ZIP.name}: {digest}")

    tables = load_tables()
    got = {k: len(v[1]) for k, v in tables.items()}
    if got != EXPECTED_ROWS:
        diff = {k: (got.get(k), EXPECTED_ROWS.get(k)) for k in set(got) | set(EXPECTED_ROWS) if got.get(k) != EXPECTED_ROWS.get(k)}
        raise SystemExit(f"row counts differ from the profiled export: {diff}")

    T = {k: as_dicts(tables, k) for k in tables}

    # ---------- lookups ----------
    groups = {r["PK_OrgID"]: r["Original_Group"] for r in T["tblOriginalGroups"]}
    host_group_by_prefix = {"B": "Bird", "F": "Fish", "V": "Mammal", "R": "Reptile & Amphibian", "I": "Invertebrate"}
    pfam = {r["PK_ParaFamID"]: clean(r["Family"]) for r in T["tblParaFamilies"]}
    pgen = {r["PK_ParaGenID"]: clean(r["Genus"]) for r in T["tblParaGenus"]}
    pspec = {r["PK_ParaSpecID"]: clean(r["Species"]) for r in T["tblParaSpecies"]}
    hgen = {r["PK_H_GenID"]: clean(r["Genus"]) for r in T["tblHostGenus"]}
    hspec = {r["PK_H_SpecID"]: clean(r["Species"]) for r in T["tblHostSpecies"]}
    hspec_gen = {r["PK_H_SpecID"]: r["FK_H_GenID"] for r in T["tblHostSpecies"]}
    pstatus = {r["PK_PStatusID"]: clean(r["p_status_desc"]) for r in T["tblParaStatus"]}
    hstatus = {r["PK_HStatus"]: clean(r["h_status_desc"]) for r in T["tblHostStatus"]}
    # Remark 5188 ("No remarks applied (used for transport of data to SQL) DO NOT DELETE!!!")
    # is a technical placeholder meaning "no remark".
    remarks = {r["PK_REMID"]: clean(r["REMARKS"]) for r in T["REMARKS"]
               if not (clean(r["REMARKS"]) or "").startswith("No remarks applied")}
    serials = {r["PK_SerialsID"]: clean(r["Full_Title"]) for r in T["SERIALS"]}
    refs = {r["PK_BIBID"]: r for r in T["REFERENCES"]}

    # Areas: names are indented to show hierarchy. A few IDs (e.g. 2422 = New England)
    # are grouped regions with several member rows; the row carrying LOOKUP names the group.
    areas: dict[int, dict] = {}
    for r in T["AREA"]:
        aid = norm_area(r["PK_AREAID"])
        raw_name = r["AREA"]
        indent = len(raw_name) - len(raw_name.lstrip(" "))
        name = clean(raw_name)
        lookup = clean(r["LOOKUP"])
        a = areas.setdefault(aid, {"area_id": aid, "names": [], "lookup": None, "indent": indent})
        a["names"].append(name)
        if lookup:
            a["lookup"] = lookup
        a["indent"] = min(a["indent"], indent)
    area_rows = []
    for aid, a in sorted(areas.items()):
        label = a["lookup"] if len(a["names"]) > 1 and a["lookup"] else a["names"][0]
        area_rows.append((aid, label, a["indent"], "; ".join(a["names"]) if len(a["names"]) > 1 else None, a["lookup"]))
    area_name = {r[0]: r[1] for r in area_rows}

    def citation(bib: str) -> str | None:
        r = refs.get(bib)
        if not r:
            return None
        parts = [clean(r["Authors"]) or "", f'({clean(r["Yr"])})' if clean(r["Yr"]) else "", clean(r["Title"]) or ""]
        src = clean(r["Book"]) or serials.get(r["FK_SerialsID"]) or ""
        if src and src != "Not Available":
            parts.append(src)
        vol, pag = clean(r["Volume"]), clean(r["Pagination"])
        if vol or pag:
            parts.append(", ".join(x for x in (vol, pag) if x))
        return " ".join(p.rstrip(",") for p in parts if p).strip() or None

    # ---------- flat records ----------
    main = T["tblMain_Link_Data"]
    dup_key = lambda r: tuple(r[c].strip() for c in ("FK_ParaSpecID", "FK_ParaGenID", "FK_H_SpecID", "FK_H_GenID", "FK_AREAID", "FK_BIBID", "PAGE", "FK_REMID", "FK_PStatusID", "FK_HStatusID"))
    first_seen: dict[tuple, int] = {}
    stats = collections.Counter()
    unresolved_areas = collections.Counter()
    out = []
    for r in sorted(main, key=lambda r: int(r["PK_ID"])):
        rid = int(r["PK_ID"])
        pg, ps, hg, hs = r["FK_ParaGenID"].strip(), r["FK_ParaSpecID"].strip(), r["FK_H_GenID"].strip(), r["FK_H_SpecID"].strip()
        empty = r["FK_BIBID"].strip() in ("", "0") and hg in ("", "0")
        p_sp_unid = is_placeholder(ps)
        h_sp_unid = is_placeholder(hs)
        p_genus = pgen.get(pg)
        p_species = None if p_sp_unid else pspec.get(ps)
        h_genus = hgen.get(hg) or hgen.get(hspec_gen.get(hs, ""))
        h_species = None if h_sp_unid else hspec.get(hs)
        aid = norm_area(r["FK_AREAID"])
        a_ok = aid in area_name
        if not a_ok and not empty:
            unresolved_areas[r["FK_AREAID"]] += 1
        syn_s = r["FK_PSYN_SpecID"].strip()
        syn_g = r["FK_PSYN_GenusID"].strip()
        syn = None
        if not blank(syn_s) and syn_s in pspec:
            syn = " ".join(x for x in (pgen.get(syn_g), pspec.get(syn_s)) if x)
        h_syn_s = r["FK_HSYN_SpecID"].strip()
        h_syn = None
        if h_syn_s not in ("", "0"):
            h_syn = " ".join(x for x in (hgen.get(r["FK_HSYN_GenusID"].strip()) or hgen.get(hspec_gen.get(h_syn_s, "")), hspec.get(h_syn_s)) if x) or None
        date = clean(r["REC_DATE"])
        date_suspect = bool(date) and date[:4] < "1988"
        k = dup_key(r)
        dup_of = first_seen.setdefault(k, rid)
        org = r["FK_OrgID"].strip()
        bib = r["FK_BIBID"].strip()
        rec = {
            "record_id": rid,
            "parasite_group": groups.get(org),
            "parasite_family": pfam.get(r["FK_ParaFamID"].strip()),
            "parasite_genus": p_genus,
            "parasite_species": p_species,
            "parasite_name": " ".join(x for x in (p_genus, p_species if p_species else ("sp." if p_sp_unid and p_genus else None)) if x) or None,
            "parasite_status": pstatus.get(r["FK_PStatusID"].strip()),
            "parasite_published_as": syn,
            "host_group": host_group_by_prefix.get(hg[:1] or hs[:1]),
            "host_genus": h_genus,
            "host_species": h_species,
            "host_name": " ".join(x for x in (h_genus, h_species if h_species else ("sp." if h_sp_unid and h_genus else None)) if x) or None,
            "host_published_as": h_syn,
            "host_status": hstatus.get(r["FK_HStatusID"].strip()),
            "area_id": aid if a_ok else None,
            "area": area_name.get(aid) if a_ok else None,
            "reference_id": int(bib) if bib.isdigit() and bib in refs else None,
            "reference": citation(bib),
            "page": clean(r["PAGE"]),
            "remark": remarks.get(r["FK_REMID"].strip()),
            "entered_on": date[:10] if date else None,
            "entered_by": clean(r["OPERATOR"]) if clean(r["OPERATOR"]) != "0" else None,
            "nhm_flag": clean(r["Flag"]),
            "qa_parasite_species_unidentified": int(p_sp_unid),
            "qa_host_species_unidentified": int(h_sp_unid),
            "qa_area_unresolved": int(not a_ok),
            "qa_reference_missing": int(not (bib in refs)),
            "qa_entry_date_suspect": int(date_suspect),
            "qa_empty_record": int(empty),
            "qa_duplicate_of": dup_of if dup_of != rid else None,
        }
        out.append(rec)
        for q in ("qa_parasite_species_unidentified", "qa_host_species_unidentified", "qa_area_unresolved",
                  "qa_reference_missing", "qa_entry_date_suspect", "qa_empty_record"):
            stats[q] += rec[q]
        stats["qa_duplicate_of"] += rec["qa_duplicate_of"] is not None
        stats["nhm_flag=" + str(rec["nhm_flag"])] += 1

    # ---------- write sqlite ----------
    BUILD.mkdir(exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA journal_mode=OFF")
    write_verbatim(con, tables)

    con.execute("""CREATE TABLE areas (area_id INTEGER PRIMARY KEY, name TEXT, indent_level INTEGER,
                   member_names TEXT, nhm_lookup TEXT)""")
    con.executemany("INSERT INTO areas VALUES (?,?,?,?,?)", area_rows)

    cols = list(out[0].keys())
    types = {c: ("INTEGER" if c in ("record_id", "area_id", "reference_id", "qa_duplicate_of") or c.startswith("qa_") else "TEXT") for c in cols}
    con.execute(f"CREATE TABLE records ({', '.join(f'{c} {types[c]}' + (' PRIMARY KEY' if c == 'record_id' else '') for c in cols)})")
    con.executemany(f"INSERT INTO records VALUES ({', '.join('?' * len(cols))})", [tuple(r[c] for c in cols) for r in out])
    for c in ("parasite_genus", "parasite_family", "host_genus", "host_group", "parasite_group", "area", "reference_id"):
        con.execute(f"CREATE INDEX idx_records_{c} ON records({c})")
    # Full-text search, picked up automatically by Datasette.
    con.execute("""CREATE VIRTUAL TABLE records_fts USING fts5(parasite_name, host_name, area, reference, remark,
                   content="records", content_rowid='record_id')""")
    con.execute("INSERT INTO records_fts(records_fts) VALUES('rebuild')")

    con.execute("""CREATE TABLE build_info (key TEXT PRIMARY KEY, value TEXT)""")
    con.executemany("INSERT INTO build_info VALUES (?,?)", [
        ("source", "NHM Data Portal, Host-Parasite database, doi:10.5519/nplk7c5u"),
        ("source_file", RAW_ZIP.name), ("source_sha256", digest),
        ("licence", "Original data: CC-BY (NHM Data Portal). Additions: CC-BY-4.0"),
    ])
    con.commit()
    con.execute("VACUUM")
    con.close()

    # ---------- slim database for the browser (Datasette Lite) ----------
    build_web_db(out, cols, area_rows, refs, citation, digest)

    # ---------- flat csv ----------
    with open(FLAT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(out)

    # ---------- quality report ----------
    n = len(out)
    pairs = len({(r["parasite_name"], r["host_name"]) for r in out if r["parasite_name"] and r["host_name"]})
    lines = [
        "# Data quality report",
        "",
        "_Generated by `scripts/build.py`. Do not edit by hand._",
        "",
        f"Source: `{RAW_ZIP.name}` (sha256 `{digest[:16]}…`)",
        "",
        "## Size",
        "",
        "| Table | Rows |", "|---|---:|",
        *[f"| `{k}` | {v:,} |" for k, v in sorted(got.items())],
        "",
        f"Distinct parasite–host name pairs: **{pairs:,}**",
        "",
        "## QA flags on `records`",
        "",
        "Nothing is deleted. Each issue is a column in `records`, so it can be filtered.",
        "",
        "| Column | Records | Meaning |", "|---|---:|---|",
        f"| `qa_parasite_species_unidentified` | {stats['qa_parasite_species_unidentified']:,} | Species ID was a placeholder (`N0`, `D0`, …): identified to genus only |",
        f"| `qa_host_species_unidentified` | {stats['qa_host_species_unidentified']:,} | Same, for the host |",
        f"| `qa_area_unresolved` | {stats['qa_area_unresolved']:,} | Area ID is blank or does not exist in `AREA` |",
        f"| `qa_reference_missing` | {stats['qa_reference_missing']:,} | Reference ID not found in `REFERENCES` |",
        f"| `qa_entry_date_suspect` | {stats['qa_entry_date_suspect']:,} | Entry date before 1988, when the database started (855 distinct dates in 1900–1904). Probably a date-conversion artefact; the true value is unknown |",
        f"| `qa_empty_record` | {stats['qa_empty_record']:,} | No reference and no host: probably an empty row in the original |",
        f"| `qa_duplicate_of` | {stats['qa_duplicate_of']:,} | Identical in every linked field to an earlier record (the ID given) |",
        "",
        "Area IDs were normalised before matching: whitespace trimmed and leading zeros removed (`' 1132'` → `1132`, `0000` → `0`). "
        "Area 0 is a real entry in the original ('Freshwater & Terrestrial - no area specified'), so it counts as resolved.",
        "",
        "Duplicates are matched on all linked fields (parasite, host, area, reference, page, remark and both statuses). "
        "A looser match without page and statuses finds more (about 4,400), but those can be different entries on different pages.",
        "",
        "Area IDs that still did not match anything:",
        "",
        "| Raw value | Records |", "|---|---:|",
        *[f"| `{k!s}` | {v} |" for k, v in unresolved_areas.most_common() if norm_area(k) not in (0, None) and norm_area(k) not in area_name],
        "",
        "## Undocumented original fields",
        "",
        "| Field | Values | Status |", "|---|---|---|",
        f"| `Flag` (`nhm_flag`) | " + ", ".join(f"{k.split('=')[1]}: {v:,}" for k, v in sorted(stats.items()) if k.startswith("nhm_flag=")) + " | Meaning unknown. Kept as is; ask the original compilers |",
        "| `DESCR` | mostly 0/1, plus stray characters (`]`, `#`, `o`) | Meaning unknown. Kept in the verbatim table |",
        "| `Number` | integer | Probably the entry sequence within a reference. Kept in the verbatim table |",
        "",
        "## Grouped areas",
        "",
        "Some area IDs are shared by several rows: a grouped region whose `LOOKUP` names the group. "
        "In `areas` they become one row named by the lookup, with the members listed in `member_names`.",
        "",
        *[f"- `{r[0]}`: {r[1]} ({r[3]})" for r in area_rows if r[3]],
        "",
    ]
    QUALITY_MD.parent.mkdir(exist_ok=True)
    QUALITY_MD.write_text("\n".join(lines), encoding="utf-8", newline="\n")

    size = DB_PATH.stat().st_size / 1e6
    print(f"records: {n:,}  pairs: {pairs:,}  sqlite: {size:.1f} MB  web sqlite: {WEB_DB_PATH.stat().st_size/1e6:.1f} MB  csv: {FLAT_CSV.stat().st_size/1e6:.1f} MB")
    for k, v in sorted(stats.items()):
        print(f"  {k}: {v:,}")


if __name__ == "__main__":
    sys.exit(build())
