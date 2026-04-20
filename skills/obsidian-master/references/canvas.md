# Obsidian Canvas Reference

Canvas files (`.canvas`) use an open JSON format. Always generate valid, complete JSON.

## Node Schema
```json
{
  "id": "unique-id",
  "type": "text|file|link|group",
  "x": 0, "y": 0, "width": 400, "height": 200,
  "color": "1|2|3|4|5|6",
  "text": "Card content (if type text)",
  "file": "path/to/note.md",
  "url": "https://example.com",
  "label": "Group label"
}
```

## Edge Schema
```json
{
  "id": "edge-id",
  "fromNode": "node-id", "toNode": "node-id",
  "fromSide": "right|left|top|bottom",
  "toSide": "right|left|top|bottom",
  "label": "Edge label",
  "color": "1|2|3|4|5|6"
}
```

## Layout Strategies
- **Swim lane**: Columns for stages/topics.
- **Topic cluster**: Hub and spoke.
- **Pipeline**: Left-to-right flow.
- **Hierarchical**: Parent → child trees.
