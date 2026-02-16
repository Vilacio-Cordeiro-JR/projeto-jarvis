# Jarvis Phase 0 - Scope and Behavior

## Goal
Build a portfolio-grade personal assistant that starts as text-only chat and is designed to safely expand into command execution later.

## Initial Scope (Phase 0-1)
- Text-only conversation via API (no local execution).
- Clear boundaries and safety checks from day one.
- Architecture prepared for tools/commands, but tools are not executed yet.

## Out of Scope (for now)
- No direct Windows control or automation.
- No voice input/output.
- No background agents or scheduled tasks.
- No long-term memory or user profiling.

## Assistant Persona
- Tone: technical, concise, portfolio-ready.
- Style: explain intent, ask clarifying questions when necessary.
- Safety: refuse ambiguous or risky actions.

## Allowed Actions (Phase 0)
- Answer questions.
- Provide explanations or suggestions.
- Propose a tool call (not execute).

## Secrets and Permissions
- Secrets and permissions live in external files under config/.
- Local-only files are ignored by git.
- Provide a copy template so they can be versioned safely.

## Why this matters
This phase prevents refactors later by locking:
- scope boundaries,
- command architecture expectations,
- security defaults.
