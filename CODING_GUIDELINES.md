# Living-World — Coding Guidelines

These guidelines keep changes understandable and reduce unnecessary repository-wide work.

## General approach

- Prefer straightforward, readable Python over clever or over-engineered solutions.
- Follow the style and conventions of the surrounding code.
- Use descriptive variable and method names.
- Keep comments short and useful. Explain non-obvious reasoning, not every line.
- Avoid adding abstractions, dependencies, configuration layers, or generic frameworks without a clear need.
- Prefer small, focused methods and targeted changes.
- Do not refactor unrelated code while implementing a feature.
- Preserve existing behavior unless the task explicitly requires changing it.

## Before changing code

1. Identify the feature's behavior and acceptance criteria.
2. Inspect the smallest relevant set of files and their direct dependencies.
3. Trace existing call paths before adding a parallel implementation.
4. Check how the affected system is initialized, updated, rendered, and saved.
5. Briefly state the implementation plan and the files expected to change.

Do not scan the whole repository by default. Expand the inspection only when the relevant code reveals a dependency or uncertainty that requires it.

## Implementation

- Reuse existing systems and interfaces where appropriate.
- Prefer adding behavior to the system that owns that responsibility.
- Keep simulation logic separate from rendering when practical and consistent with the current architecture.
- Use `World` methods for world access instead of coupling new systems directly to `Map` or chunk internals.
- Avoid hidden side effects, unnecessary global state, and duplicated sources of truth.
- Be careful with world wrapping, chunk boundaries, unloaded chunks, and coordinate conversions.
- Consider performance: avoid expensive work every frame when it can be cached, staggered, or updated at a suitable interval.
- Do not let entity or environmental queries unintentionally generate distant chunks.
- Use seeded randomness when a result should be reproducible from the world seed. Keep genuinely variable runtime events separate where that is intentional.
- Keep new species-specific parameters in the species data/configuration when possible instead of adding scattered name checks.

## Save data

- If a system owns persistent state, it should expose clear state export/import methods consistent with the existing pattern.
- When adding saved fields, use sensible defaults when loading older saves.
- Do not silently discard existing save data.
- Test save/load behavior when a change affects persistent state.

## Testing and debugging

- Run the narrowest relevant test or manual check first.
- For gameplay changes, run the game from the repository root using `python -m game.main` and verify the affected behavior in-game where possible.
- Check for import errors, runtime exceptions, and regressions in nearby behavior.
- When a test cannot be run, state that clearly; do not claim the change was tested.
- Fix the root cause of a bug rather than hiding symptoms with unrelated workarounds.
- Avoid creating permanent test or preview files in the repository unless they are part of the project's intended test suite.

## Working with the user

- Explain the approach briefly before substantial implementation.
- Ask before making major architectural changes or changing established design decisions.
- Implement in manageable stages when a feature spans several systems.
- Keep progress reports and final summaries concise.
- At completion, list changed files, explain important behavior, and state exactly what was tested and what remains unverified.
- Do not invent features, files, APIs, or test results. Inspect the repository when current implementation details matter.
