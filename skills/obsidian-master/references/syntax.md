# Obsidian Syntax & Linking Reference

## Basic & Advanced Syntax
- **Headings**: `H1`–`H6`
- **Emphasis**: `**bold**`, `*italic*`, `~~strikethrough~~`, `==highlight==`
- **Code**: `` `inline code` ``, ```fenced code blocks```
- **Lists**: Ordered, unordered, and tasks (`- [ ]`, `- [x]`)
- **Other**: Tables, horizontal rules, blockquotes, `%%inline comments%%`, `$$` LaTeX math blocks, Mermaid diagrams.

## Obsidian Flavored Markdown (OFM)

### Callouts
Standard types: `[!NOTE]`, `[!TIP]`, `[!WARNING]`, `[!INFO]`, `[!SUCCESS]`, `[!QUESTION]`, `[!FAILURE]`, `[!DANGER]`, `[!BUG]`, `[!EXAMPLE]`, `[!ABSTRACT]`, `[!QUOTE]`.

Syntax:
```markdown
> [!NOTE]+ Title (Open by default)
> Content here.

> [!WARNING]- Title (Collapsed by default)
> Warning content.
```

### Properties (YAML Frontmatter)
```yaml
---
title: "Document Title"
aliases: [alias1, alias2]
tags: [project, ai]
status: "active"
priority: 3
date: 2025-03-11
created: 2025-03-11T09:00
published: true
---
```

## Linking & Embedding

### Internal Links
- `[[Note Name]]` (Basic)
- `[[Note Name#Heading]]` (To heading)
- `[[Note Name^block-id]]` (To block)
- `[[Note Name|Display Text]]` (With alias)

### Embeds
- `![[Note Name]]` (Embed note)
- `![[Note Name#Heading]]` (Embed section)
- `![[image.png|300]]` (Embed image with width)
