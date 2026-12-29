# Boundaries — code meeting what it does not control

## Concurrency and time

- Nothing is atomic across a boundary. Read-modify-write against a database
  or an API is a race unless something makes it atomic: `SELECT ... FOR UPDATE`
  inside the same transaction as the write, a conditional update (compare-and-set
  on a version column), `SERIALIZABLE` isolation with the serialization failure
  caught and retried, or a lock with an owner and a timeout. A plain transaction is not
  one of them: at `READ COMMITTED` (the default in PostgreSQL, Oracle, and
  SQL Server) two transactions read the same row and overwrite each
  other's update, and MySQL's default `REPEATABLE READ` loses it just as quietly.
  An in-SQL `SET n = n + 1` is atomic without any of this. `FOR UPDATE` locks
  only rows that exist: for "create if absent", rely on a unique constraint
  (`INSERT ... ON CONFLICT` / `ON DUPLICATE KEY`). Retry on a serialization
  failure or deadlock (SQLSTATE `40001`/`40P01`, MySQL 1213/1205) around the
  whole transaction, never a single statement
