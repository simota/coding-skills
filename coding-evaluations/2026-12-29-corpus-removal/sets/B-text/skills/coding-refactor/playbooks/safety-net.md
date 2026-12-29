# Safety net — refactoring code nothing covers

## Characterisation tests

If the function returns `"None"` as a string when given a null, the test
asserts `"None"`. The goal is a tripwire that fires when
your refactor changes anything, not a statement about what it should do. An
`OUT-OF-SCOPE` entry in `open` (the characterisation pins current behaviour,
whose intent is unconfirmed) tells the next reader what these are; the test
file carries no note about it.

## Approval by diff, when tests are impossible

When code cannot be run at all in the available environment, the check is the
diff itself. It is the weakest evidence that can still support `DONE`, and it
counts only if the transformation is uniform:

- State in the handoff that evidence is `inspected` and why nothing could be run
