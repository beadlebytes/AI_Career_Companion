# Obsidian Plugins Reference

## Core Plugins
- **Daily Notes**: `YYYY-MM-DD` format, template-driven.
- **Templates**: Tokens `{{title}}`, `{{date}}`, `{{time}}`.
- **Search**: `path:`, `tag:`, `file:`, `line:`, `block:`, `section:`, `content:`.
- **Workspaces**: Save/load pane layouts.
- **Canvas/Bases**: See dedicated reference files.

## Community Plugins (Third-Party)

### Dataview
```dataview
TABLE status, priority, due
FROM #project
WHERE status != "done"
SORT due ASC
```

### Templater
```javascript
<%* 
  const title = tp.file.title;
  const date = tp.date.now("YYYY-MM-DD");
-%>
# {{title}}
Created: {{date}}
```

### Tasks
```markdown
- [ ] Write weekly review 📅 2025-03-15 🔁 every week ⏫
```
- Symbols: `📅` (Due), `⏳` (Scheduled), `🛫` (Start), `🔁` (Recurrence), `⏫` (Priority).
