# Development plan

_Written 2026-12-08 from a review of the repository, the live site and related projects._

Nothing here is decided. Each item is a proposal to act on, change or drop. When an item is done or
rejected, tick it or mark it **dropped** with a one-line reason, so this file stays a record of decisions.

Items have IDs (A1, B2, …) so issues and commits can refer to them.
Effort: **S** = an hour or two, **M** = a day or a few, **L** = weeks.

## Suggested order

1. **A1**: talk to the other curation project. Its answer decides how much of C5, D4, E3 and F to do here.
2. **B**: quick fixes, above all B1–B3 (downloads, DOI, authorship).
3. **C1–C4**: make the site answer the common questions.
4. **D**: use what is already in the export.
5. **E1–E2**: a way to take corrections, before inviting contributors.
6. **F**: larger additions, coordinated as agreed in A1.

---

## A. Decide first: coordination with the LNHMhelminth project

A group funded by the US National Science Foundation (grant DBI-2329961) runs
[lnhmhelminth.github.io](https://lnhmhelminth.github.io/) and distributes the data through the R package
[helminthR](https://github.com/ropensci/helminthR) (rOpenSci). Their site says they are taking over the
curation, maintenance, augmentation and distribution of this same NHM database. Their stated plans:
finer georeferencing (coordinates with uncertainty), a consistent taxonomic backbone, records published
after 2003, a web portal and an API. What their current release contains is under
[Background facts](#background-facts).

Most of the expensive work in section F overlaps with those plans.

### A1. Contact the LNHMhelminth group
- [ ] Open
- **What:** introduce this repository, ask about their timeline and data format, and propose how the two
  fit together. One option: this repository as a traceable base layer (original NHM record IDs, the untouched
  export, QA flags, access without R) that their curated data can refer to. Another: contributing to their effort directly.
- **Why:** avoid doing the same work twice and splitting users and citations.
- **Questions to ask:** which snapshot their data comes from (their release has 230,876 rows; the 2022
  export has 237,486); whether they will keep the NHM record IDs; their data licence and DOI plans;
  whether QA flags or corrections from here would be useful to them.
- **Effort:** S

### A2. Add a "Related projects" section to the README
- [ ] Open
- **What:** list helminthR / LNHMhelminth and the original NHM dataset page, with one line on how this repository differs.
- **Why:** honest positioning; helps users pick the right source.
- **Effort:** S

### A3. Review the wording "community-maintained continuation"
- [ ] Open
- **What:** the title in `README.md`, `CITATION.cff`, `.zenodo.json` and the site. Consider wording that does
  not claim the same role, for example "an open, reproducible edition of the NHM Host-Parasite database".
- **Why:** the funded group describes itself as taking over curation; two "continuations" would confuse users.
- **Effort:** S · decide after A1

---

## B. Quick fixes

### B1. Publish the built data as downloadable files
- [ ] Open
- **What:** a GitHub Release with `records.csv.gz` and the two SQLite databases (compressed) attached,
  linked from the README and the site's "Source & downloads" button. Later, let the workflow build and
  attach them automatically when a version tag is pushed.
- **Why:** today the only way to get the built data is to clone the repository and run the build, and the
  files from manual CI runs expire after 7 days. Most users will not run Python.
- **Effort:** S by hand, M automated

### B2. Get a DOI through Zenodo
- [ ] Open
- **What:** switch the repository on in Zenodo's GitHub settings, then make a release (B1).
  `.zenodo.json` already holds the metadata. Choose a version scheme first, for example `v1.0.0` for the first
  build of the 2022 export and minor versions for corrections and additions.
- **Why:** a DOI makes this edition citable. Nothing has been released yet, so no DOI exists.
- **Effort:** S · depends on B1 (and B3, if authorship changes)

### B3. Name a maintainer as author
- [ ] Open
- **What:** in `CITATION.cff` and `.zenodo.json`, list the maintainer by name (with ORCID), alongside or
  instead of "Host-Parasite DB contributors".
- **Why:** an anonymous creator gets no citation credit, and a named, accountable maintainer makes the
  dataset more credible to users and journals.
- **Effort:** S · the maintainer's decision

### B4. Correct the download size on the site
- [ ] Open
- **What:** `site/index.html` says the first load downloads "about 80 MB". The file is 77 MB, but GitHub
  Pages compresses it to about 18 MB in transit (measured 2026-12-08). The browser also loads the search engine itself.
- **Why:** an accurate, smaller number makes the site less daunting.
- **Effort:** S

### B5. Let GitHub recognise the MIT licence
- [ ] Open
- **What:** move the paragraph at the top of `LICENSE` ("This licence covers the code…") to the README or
  `LICENSE-DATA.md`, leaving the standard MIT text.
- **Why:** GitHub reports the licence as "Other", which looks unclear to visitors and to tools that read licence metadata.
- **Effort:** S

### B6. Fill in the GitHub repository details
- [ ] Open
- **What:** set the website field to the Pages URL and add topics (for example parasites, helminths,
  host-parasite, biodiversity, species-interactions, sqlite, datasette).
- **Why:** easier to find on GitHub and in search engines.
- **Effort:** S

### B7. Compute the two typed-in numbers in the quality report
- [ ] Open
- **What:** `scripts/build.py` writes "855 distinct dates in 1900–1904" (the `qa_entry_date_suspect` line) and
  "about 4,400" (the looser duplicate match) as fixed text. Compute both during the build.
- **Why:** if the input or the rules change, the report would state wrong numbers while CI still passes.
- **Effort:** S

### B8. Show the real record total in the search
- [ ] Open
- **What:** the records table in the search shows "10,000+ rows" instead of 237,486. State the total in the
  table description (`site/metadata.json`) and on the landing page, or find the setting that limits the count.
- **Why:** "10,000+" makes the database look far smaller than it is.
- **Effort:** S

---

## C. Website

The search runs on [Datasette Lite](https://lite.datasette.io/): a general-purpose database browser that
runs entirely in the visitor's browser, with no server. Tested 2026-12-08: it loads in under 10 seconds on a
fast connection, the filters work, and a search for "Salmo trutta" returns 943 records.

### C1. Example question links on the landing page
- [ ] Open
- **What:** links that open ready-made searches, for example "Parasites of *Salmo trutta*",
  "Hosts of *Anisakis simplex*", "Records from Brazil", "Species described as new (n. sp.)".
- **Why:** shows newcomers what the database can answer and how the search works.
- **Effort:** S

### C2. Summary queries: "parasites of host X", "hosts of parasite Y"
- [ ] Open
- **What:** saved queries (Datasette calls them canned queries) that return one row per species with the
  number of records and references, instead of every record. Check that they work in Datasette Lite: depending
  on the Datasette version they may need a configuration file rather than `metadata.json`.
- **Why:** these are the questions most visitors have. Today they get hundreds of raw rows (943 for brown trout).
- **Effort:** M

### C3. Column descriptions
- [ ] Open
- **What:** describe every column in `site/metadata.json`, especially the `qa_*` flags, `host_status` and the
  `*_published_as` columns.
- **Why:** the search pages then explain themselves, without the README open beside them.
- **Effort:** S

### C4. Make the dataset findable by search engines
- [ ] Open
- **What:** add a page description, social-preview tags and schema.org "Dataset" markup (the structured data
  Google Dataset Search reads) to `site/index.html`.
- **Why:** the site is one bare page that search engines cannot describe.
- **Effort:** S

### C5. Static pages per species
- [ ] Open
- **What:** generate one simple page per parasite species and per host species (about 33,000 + 21,000; or one
  per genus to start) listing its hosts or parasites, places and references, with links into the search.
- **Why:** fast on phones (Datasette Lite loads a Python engine and the whole database into the browser);
  each species gets a stable link people can cite; search engines index the pages, so people searching for a
  parasite name find the project. Datasette Lite stays as the advanced search.
- **Effort:** M–L · depends on A1 (the other group plans a portal)

---

## D. Use what is already in the export

### D1. Subject index for references
- [ ] Open
- **What:** the original tables `SUBJECT-NAMES` and `SUBJECT_RECORDS` tag references with 9,150 subject terms
  (126,973 links), such as taxa, "Host fitness" or "Coproscopic analysis". Build a readable
  reference → subjects table and add it to the web database.
- **Why:** lets people find literature by topic. The index is currently unused.
- **Effort:** S–M

### D2. Place hierarchy, then standard codes
- [ ] Open
- **What:** places in `AREA` are nested (region → country → sub-region) only through the indentation of their
  names. Turn that into a parent link for each place (`parent_area_id`), so a query can take in everything inside
  a region. Later, map places to standard codes (ISO country codes; a standard scheme for marine areas) so
  records can be shown on maps.
- **Why:** "everything from Africa" or "everything from the Palaearctic" cannot be asked today.
- **Effort:** M

### D3. Clean year and language columns for references
- [ ] Open
- **What:** the year field (`Yr`) holds values such as "?", "n.d." and partial years. The language is embedded
  in text like ", (Russian, English summary).". Add clean year, language and summary-language columns next to
  the originals, with a QA flag where the year cannot be read.
- **Why:** makes filters like "Russian-language literature from the 1990s" simple, and prepares F2.
- **Effort:** S–M

### D4. Split author and year out of species names
- [ ] Open
- **What:** parasite species strings carry the authority, for example "chauhani Pandey & Tiwari, 1989"
  (roughly 29,000 of the 33,750 species entries). Add separate epithet and authority columns.
- **Why:** name-matching services need the bare name; the authority helps check that a match is right.
- **Effort:** S–M · first step of F1

### D5. Document the mixed-rank "family" field
- [ ] Open
- **What:** the original parasite family field sometimes holds a superfamily (for example Ascaridoidea).
  Note this in the README; resolve it properly with F1.
- **Effort:** S

### D6. Meaning of the original `Flag`, `DESCR` and `Number` fields
- [ ] Open
- **What:** ask the original compilers (or the NHM) what these fields mean, and document the answer in
  `docs/QUALITY.md`. (Carried over from the earlier list in `CONTRIBUTING.md`.)
- **Effort:** S, plus waiting for replies

---

## E. Contributions and code

### E1. A defined format for corrections
- [ ] Open
- **What:** `CONTRIBUTING.md` promises "add, don't overwrite", but there is no mechanism yet. Define one, for
  example `corrections/*.csv` with record ID, field, corrected value, source (DOI and page), contributor and
  date. The build applies the corrections in separate columns, leaving the originals untouched, and CI checks every
  file: record IDs exist, fields are known, a source is given.
- **Why:** needed before inviting contributions; keeps every change traceable and reversible.
- **Effort:** M

### E2. GitHub issue forms
- [ ] Open
- **What:** forms for "report a problem with a record" and "suggest a missing record" that ask for the same
  fields as E1.
- **Why:** structured reports can be turned into correction rows directly.
- **Effort:** S · depends on E1

### E3. Template for records published after 2004
- [ ] Open
- **What:** a CSV template and validator for new records, each with its source. (Carried over from the earlier
  list in `CONTRIBUTING.md`.)
- **Effort:** M · depends on A1 (the other group plans to add records) and E1

### E4. Split the build into steps and add tests
- [ ] Open
- **What:** `scripts/build.py` is one long function. When corrections arrive, split it into steps: read →
  resolve names → flag problems → apply corrections → export. Add small tests for the tricky parts (placeholder
  IDs such as `N0`, area ID normalisation, citation formatting). Keep the CI check that fails when
  `docs/QUALITY.md` changes; it is a good safety net.
- **Effort:** M · best done together with E1

### E5. Maintainer setup: keep the working copy out of synced folders
- [ ] Open
- **What:** do not keep the git working copy inside a cloud-synced folder (Google Drive, Dropbox, OneDrive).
  GitHub is the backup.
- **Why:** syncing a git repository plus ~390 MB of rebuilt files in `build/` often causes sync conflicts and
  damaged `.git` folders.
- **Effort:** S

---

## F. Larger additions (coordinate as agreed in A1)

### F1. Match names to current taxonomy
- [ ] Open
- **What:** add accepted-name columns from the GBIF Backbone, WoRMS or Catalogue of Life, keeping the names as
  published. (Already announced in the README.)
- **Pitfall:** many genus names exist in more than one kingdom. Restrict matches to animals and the expected
  phylum. Otherwise, for example, the nematode genus *Trichocephalus* matches a plant genus of the same name.
  This has already happened in at least one published derivative of this data, where 300 records ended up classed as plants.
- **Effort:** L · depends on A1 and D4

### F2. DOIs for references
- [ ] Open
- **What:** look up DOIs for the 27,543 references (Crossref, by title, year and first author), store them with a
  match-confidence score, and review the uncertain ones by hand.
- **Why:** links each record to its source and makes records easier to verify.
- **Effort:** M–L · depends on D3

### F3. Map coordinates for places
- [ ] Open
- **What:** georeferencing finer than country or region. The other group lists this as a goal.
- **Effort:** L · depends on A1 and D2

### F4. Darwin Core export
- [ ] Open
- **What:** export the records in Darwin Core, the standard format for sharing biodiversity data (used by GBIF),
  as an interaction dataset.
- **Effort:** M · ideally after F1

### F5. GloBI
- [ ] Open
- **What:** GloBI (Global Biotic Interactions) is the main open collection of species-interaction records.
  First check its list of datasets for whether it already carries the NHM data (not yet verified). If not,
  register this repository as a source.
- **Effort:** S to check, M to integrate

### F6. Data paper
- [ ] Open
- **What:** once B1–B3 and some of D are done, a short data paper (for example in *Biodiversity Data Journal*)
  describing this edition.
- **Why:** a peer-reviewed, citable description of the work, and credit for it.
- **Effort:** M

---

## Background facts

Checked 2026-12-08.

**LNHMhelminth / helminthR**
- The project site says it is funded by NSF grant DBI-2329961. It describes taking over curation, maintenance,
  augmentation and distribution, and plans georeferencing, a taxonomic backbone, new records, a web portal and an API.
- Current data release: helminthR v1.1.0 (24 June 2025), one CSV file (`helminths.csv`) bundled in the R package.
  The package code is licensed GPL-3. No separate data licence or DOI was found on their pages.
- Contents: 230,876 rows (the 2022 NHM export has 237,486). Records are numbered from 1 (their record 1 is
  NHM record 236777). Higher taxonomy has been added for hosts and parasites. There are no QA flags. Reference
  details are repeated on every row.
- Which rows differ was not determined. Place names are formatted differently (for example
  "Arctic Ocean: Bering Sea" against "Bering Sea"), so a simple comparison cannot tell dropped rows from reformatted ones.

**Site**
- `host_parasite_web.sqlite` is 76.7 MB. GitHub Pages serves it gzip-compressed, about 18.5 MB transferred.

**Sources**
- LNHMhelminth: <https://lnhmhelminth.github.io/>, <https://lnhmhelminth.github.io/data/>
- helminthR: <https://github.com/ropensci/helminthR>, <https://packages.ropensci.org/helminthR/doc/helminthR_vignette.html>
- NHM Host-Parasite database: <https://nhm.ac.uk/host-parasite-database>, <https://doi.org/10.5519/nplk7c5u>
