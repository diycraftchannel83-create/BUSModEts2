# Skin Definition Inspector

Run from the repository root:

```powershell
py -3 tools/ets2/inspect_skin_definitions.py "D:\\ETS2\\template-extracted" --json skin-definition-report.json
```

The inspector scans readable `.sii` and `.sui` files, extracts balanced candidate blocks around paint-job, skin/livery, and vehicle-accessory keywords, and records source paths and line ranges. It ignores braces inside quoted strings and common line/block comments. Limits are applied to file size, total bytes, file count, and candidate count.

This is a discovery and review aid only. It does not parse the full SCS definition grammar, validate game-version compatibility, rewrite resources, or generate a working skin definition. Review each complete block and all referenced resources before adapting it.
