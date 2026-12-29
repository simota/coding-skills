# Search — finding code when you do not know its name

The failure mode is guessing names until something hits. It feels like
progress, costs a lot, and terminates only by luck. The team's vocabulary is not
yours: what a user calls "archiving" may be `soft_delete`, `retire`, or
`status = 3` in the code. Work from something you can actually observe instead.
Three failed name guesses mean switching to an observable anchor, not a fourth
guess.

## What hides from grep

Any of these means a name search will under-report, and the report must say so:

For each of these that applies, either find the registry and enumerate it, or
name the hole in the report's coverage boundary. The run is `PARTIAL` if the
answer depends on what is behind it.
