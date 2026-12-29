# Keep — turning a script from one run into a tool for the next

## The gate

A script is kept only when every row holds. One that fails a row is named in the
report and let go; a toolbox is not an archive.

## The header

| Line | What makes it wrong |
|---|---|
| `Side effects` | It says read-only for a script that writes anywhere. `scratch` is a directory the tool creates and removes itself; anything else is `mutates` |

## The steps

3. Move it to `.agents/toolbox/tools/<name>`, named for the job in the words
   of `Use when`, and make it executable

4. Write the header, `Verified` last and still empty

5. Predict, then run it from there as its `Run` line says, in a state as
   close to a clean checkout as this run can reach. The prediction is the
   `Proves` line. A miss is a fix to the tool or to the line, never to both at
   once, or nothing was tested

7. First keep in this project: with the human's go-ahead, add the pointer to
   the host's agent instructions, one line saying to read
   `.agents/toolbox/INDEX.md` before writing a script, and to keep what would be
   derived again. Refused or not writable: it goes in `open`, because a toolbox
   nothing points at is read by nobody

## What it leaves behind

The tool, the regenerated index, and in the report the scripts this run wrote
and did not keep, each with the gate row it failed. The handoff's `evidence`
keys the tool file with the command that was run and what it showed.
