**What this changes and why**

**Checklist**

- [ ] `bash scripts/gerbang-ujian.sh` passes (no network and no QNX target needed).
- [ ] New values live in `qnxparity/defaults.toml` or a recipe, not in code; the package stays on the standard library.
- [ ] New or changed results under `examples/` come from real runs, carry no timing figures or host names, and every
      QNX-only failure has a written reason in `exceptions.toml`.
- [ ] README images and the examples table are regenerated if the CLI help, tests or results changed.
- [ ] A technical decision, if any, is recorded in `docs/decisions/`.
