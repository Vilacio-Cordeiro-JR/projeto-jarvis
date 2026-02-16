# Command Whitelist (Architecture Draft)

This list defines the initial command architecture. Commands are declared here but are NOT executable yet.

## Command Categories
- system
- apps
- files
- web

## Example Commands

### system
- id: system.status
  intent: Return basic system info (placeholder only)
  params: []
  safety: low

- id: system.time
  intent: Return current time (placeholder only)
  params: []
  safety: low

### apps
- id: apps.open
  intent: Open an installed application
  params: [name]
  safety: medium
  notes: Limited to a whitelist in config/permissions.yaml

### files
- id: files.list
  intent: List files in a folder
  params: [path]
  safety: medium
  notes: Restricted to allowed roots in config/permissions.yaml

### web
- id: web.open_url
  intent: Open a URL in the default browser
  params: [url]
  safety: medium
  notes: Allowed domains in config/permissions.yaml

## Execution Policy (Phase 0-1)
- The agent may suggest these commands, but must NOT execute them.
- A security gate will validate any future execution against config/permissions.yaml.
