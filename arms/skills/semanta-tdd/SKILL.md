---
name: semanta-tdd
description: "Knowledge-driven test-first development with the hosted Semanta graph. Use when writing tests or implementing a feature test-first: discover the project's existing test patterns before writing, then validate the implementation against conventions."
---

# Semanta TDD

Tools are written here by their bare name (e.g. `find_similar`); depending on how Semanta is
installed, your MCP client namespaces them `mcp__semanta__find_similar` (direct MCP server) or
`mcp__plugin_semanta_semanta__find_similar` (the Claude plugin) — match by the trailing name, not
the prefix.

## Route before you call

For a bug, `semanta-debug` owns the task and borrows only explore's lookup recipe.
For test-first work or test-pattern discovery, `semanta-tdd` owns the task. Use standalone
`semanta-explore` for exploration without a debugging or test-writing deliverable. Reuse resolved
project IDs and prior search results; do not run a second bootstrap.

Apply the one-second rule from `semanta-explore`: **do I already know the exact string to search
for, and is the code in this checkout?** If yes — you know the test file, or the helper's name —
grep and Read it. The calls below earn their round trip when you do **not** know what the
project's test idiom looks like or where the nearest example lives.

## Loop

1. **Discover the idiom** only when you do not already have it. If the neighbouring test file or
   the helper's name is known, Read it and skip retrieval. Otherwise `find_similar` on the
   behaviour under test to find the nearest existing test, then open it and match its framework,
   naming, and assertion style.
2. **Write a failing test**: express the desired behavior; run it; confirm it fails
   for the right reason.
3. **Implement minimally**: make it pass without over-building. Grep the APIs you call in this
   checkout; use `get_definition` / `get_references` only when a caller or definition may live in
   a repository you have not checked out.
4. **Refactor**: keep the new code consistent with the tests and code next to it.
5. **Persist**: `remember` a non-obvious testing learning (a fixture, a seam, a flakiness fix)
   with the resolved `project_id`.

## CodeAF

CodeAF opens this skill where it lives, and the loop is unchanged (`codeaf manual
skills-from-other-tools`). The hosted Semanta tools are not on its belt, because CodeAF takes no
user-supplied MCP server, so where the loop says `find_similar`, grep the checkout instead.

One delta: a CodeAF task works in its own checkout, so a test run in the conversation does not run
there. Put the test command in the task's done-condition, the command that must pass, and let the
task run it in its own copy (`codeaf manual tasks`, `codeaf manual how-tasks-run`).

## Notes

- Tests should read like the surrounding tests.
- Keep tests deterministic; record any seeding/clock decisions as a memory.
