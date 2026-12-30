# Contributing

Contributions are welcome. The most valuable ones are **field reports**: you flew it, and something in the
cookbook was wrong, unclear or missing.

## Field report (no coding needed)

Write down, per problem:

1. The page and the step.
2. What the page says, what you saw (a photo of the screen helps).
3. Versions: DJI Fly, RC 2 firmware, Dronelink plan, ODM or WebODM, QGIS, `dronemap`.
4. Date and place type (not the exact location, if it is sensitive; protected species!).

If a step worked as described, say so as well. That is how items move from "unverified" to "verified" on the
[Validation status](validation-status.md) page.

## Documentation changes

* Pages are Markdown in `docs/`. Add new pages to `nav` in `mkdocs.yml`.
* Keep the cookbook pages in the same shape: *goal, steps, check, common problems*.
* Every statement about a vendor tool or a law needs a source and a date in the [research log](research-log.md).
* Mark anything you did not test yourself with the `unverified` admonition (title in quotes after the type; indented body).
* Use task lists (`- [ ]`) for checklists, so that they can be ticked on screen.
* Decisions that are hard to reverse get an [ADR](adr/index.md).
* Build with `mkdocs build --strict`; the build must have no warnings.

## Code changes

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev,docs]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m dronemap demo --out demo_out
.\.venv\Scripts\python.exe -m mkdocs build --strict
```

* A change that fixes a bug needs a test that fails without the fix.
* Documentation and code move together: if a command, option or output changes, change [CLI reference](../reference/cli.md), the cookbook pages that use it and the [changelog](changelog.md).
* Messages are for people: say what is wrong, where, and what to do.
* No raw photos, no large rasters, no personal data and no exact locations of protected species in the repository.

## Pull requests

Small and focused. Describe what changed, why, and how you checked it. Say what you could **not** check.
