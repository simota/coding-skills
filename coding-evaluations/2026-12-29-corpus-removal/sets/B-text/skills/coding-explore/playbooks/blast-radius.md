# Blast radius — what a change would touch

## The layers grep cannot reach

Name each one that applies in the report's coverage boundary, not a footnote.
The run is `PARTIAL` when the question cannot be answered without one of them.

## Producing the estimate

5. Name the one fact the change is safe because of ("this call only drops
   entries already expired"), and run the real code to test it: a throwaway
   script outside the tree that calls the exact function, in the version the
   lockfile pins. Not run, it is reported as unproven, with what would settle it

6. Classify: `contained` (this module only) / `wide` (several modules, one repo)
   / `crosses a boundary` (data, protocol, or another deployable). Anything
   crossing a boundary is not a code change alone. It needs an order: write the
   new path, migrate, then remove the old one. Say so, and let the human decide,
   rather than estimating it as a number of files
