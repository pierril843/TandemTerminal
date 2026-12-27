# Preparing TandemTerminal for distribution

**Installing a copy?** Start with the [setup guide](SETUP.md). If your copy has only Matrix, you already have the core edition. It supports the same offline log, filters, time stamps, and copy controls. It has no theme picker.

## Export from the full checkout

Use the full checkout's `scripts/export_core.py` to create a new source folder. The example uses `python` for the Python 3 interpreter. Use `python3` or `py -3` as appropriate for your machine.

```text
python scripts/export_core.py ../TandemTerminal-core
cd ../TandemTerminal-core
python scripts/terminal.py doctor
python -B -m unittest discover -s tests
```

The exporter reads the files currently on disk. Review local edits first. Use a new destination for each run. The tool refuses an existing folder and never creates a Git repository, contacts a host, or publishes anything. Discard an incomplete export if a write fails.

The allowlist includes the terminal runtime, Matrix styling, generic assistant adapter, setup notes and portable tests. It excludes the original Git history, workstation settings, saved sessions, media, fonts, theme picker, other themes and full-checkout development tools. Run the [local setup check](SETUP.md) from the exported folder and open its HTML beside its JavaScript log. Keep that sample session outside the release folder.

## Review before sharing

- **Keep the original history private.** Older commits can contain host configuration, personal details and artwork. A branch in that history still carries earlier commits. For publication, review the new directory by itself and use a fresh history if you want a public repository.
- **Check rights and attribution.** The full checkout includes third-party images, brand marks, screenshots, a vector illustration and fonts. Its source list records provenance. It does not establish redistribution terms for every item. The core export omits those assets. Review each item and its notices before distributing any theme pack.
- **Choose terms for the source.** The exporter assigns no license. Confirm authorship and choose a license before offering the code for reuse. Include the approved license file in the release and update the allowlist for future exports.
- **Inspect the actual files.** The allowlist selects files without scanning their contents for secrets. Check documentation, examples, local edits, identity details and links. Avoid shipping real logs or credentials. A finished log includes the actual commands and output.
- **Try the target platforms.** Check a local session and offline viewer with a clean profile on each intended OS. Test remote execution separately against a trusted host when needed. Share any untested combinations as such.
