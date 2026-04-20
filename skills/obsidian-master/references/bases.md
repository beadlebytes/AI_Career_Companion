# Obsidian Bases Reference

Bases (`.base`) is the native database system using YAML syntax.

## File Structure
```yaml
filters:
  and:
    - file.inFolder("Projects")
    - 'status != "done"'
formulas:
  days_old: "now() - file.ctime"
display:
  status: Status
  formula.days_old: Days Old
views:
  - type: table
    name: Active Projects
    filters:
      and:
        - 'status == "active"'
    order:
      - file.name
      - status
```

## Filters & Logic
- **Operators**: `and:`, `or:`, `not:`
- **File Functions**: `file.inFolder("path")`, `file.ext == "md"`, `file.ctime`, `file.mtime`, `file.size`
- **Tag/Link Functions**: `taggedWith(file.file, "tag")`, `linksTo(file.file, "Note Name")`
- **Comparisons**: `==`, `!=`, `>`, `<`, `>=`, `<=`

## Formulas
- **Arithmetic**: `+`, `-`, `*`, `/`
- **String**: `concat()`, `upper()`, `lower()`, `contains()`, `startsWith()`, `endsWith()`
- **Date**: `date()`, `now()`, `datetime.format("YYYY-MM-DD")`
- **Conditional**: `if(condition, trueValue, falseValue)`
