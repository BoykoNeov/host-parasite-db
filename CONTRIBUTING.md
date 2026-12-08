# Contributing

## Ground rules

1. **Never edit `raw/`.** These are the original NHM files, verified by checksum.
2. **Add, don't overwrite.** Corrections and taxonomic updates go in new tables or columns that point at the original record IDs, so every change can be traced and undone.
3. **Every new record needs a source:** a publication (with DOI if there is one) and the page.

## Reporting a problem

Open an issue with the `record_id`, what is wrong and the source that shows it.

## Planned work

- [ ] Match parasite and host names to current taxonomy (GBIF Backbone / WoRMS), stored alongside the original names
- [ ] Find out what the original `Flag` and `DESCR` fields mean (ask the compilers)
- [ ] Add DOIs to references where they exist
- [ ] A template for new records published after 2004
- [ ] Export to GloBI / Darwin Core interaction format
