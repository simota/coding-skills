# Bisect — isolating the cause

## Bisecting history

3. Script the check and use `git bisect run <script>`. Exit non-zero only for
   this failure; a build error at some midpoint scores as bad and points at the
   wrong commit. Exit 125 for "cannot test this commit".
   An exit code of 128 or more (a signal: 139 segfault, 137 killed) aborts the
   whole run, so wrap the check and map a crash to 1, or to 125 if unrelated.
   Rebuild `node_modules`/build artifacts at each step, or you are testing the
   wrong tree

4. Keep the script outside the working tree. Each step checks out an older
   commit, and a script committed into the repo disappears at every commit that
   predates it. Git reports `bogus exit code 127` and stops the run, leaving the
   bisect open and `HEAD` detached at the midpoint, which reads as a broken
   repository and is a path problem. Pass an absolute path from a temporary
   directory instead

## Hypothesis discipline

- Question the premise after two consecutive misses in one area (the
  `_coding/PREDICTION.md` stop rule). A miss is an observation that came out
  other than registered, not a hypothesis your own test was built to disprove.
  Is the reproduction actually testing what you think? Is the code you are
  reading the code that runs? Is it the right process, the right build, the right environment?
