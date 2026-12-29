# Moves — the catalogue, and when each one earns its place

## Reading the difficulty

| The difficulty | The move |
|---|---|
| A comment restates the code, or excuses it ("workaround", "temporary", "just in case") | Delete it, as a move of its own. Fixing what it excused changes behaviour: an `OUT-OF-SCOPE` entry in `open` for `coding-implement` |
| A page describes the structure being moved | Delete the description and leave a pointer to the new path. Updating a copy keeps a copy |

## Renaming

- A name that is also data is not renamed by a refactor: a class or field
  name written into pickles, JSON, an ORM column, a stored enum name, a message
  schema, or a reflection or config string. Check whether it is persisted or
  serialised first; if it is, the rename is a migration, sequenced per
  `coding-plan` (data and deployed clients) and built by `coding-implement`
