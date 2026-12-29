# Interfaces — designing what others will call

## Compatibility, if anything already calls it

- Removing and renaming break callers; adding usually does not, but not
  always. A new response field breaks a strict deserialiser (Jackson's default,
  `additionalProperties: false`); a new enum value breaks an exhaustive match; a
  new interface method breaks implementers; a new struct field breaks positional
  literals; a parameter inserted mid-list breaks positional calls

- Widening a parameter type accepts everything it did before. Widening a
  return type does not: a caller written against `Dog` breaks when you start
  returning `Animal`. Narrowing the return is the safe direction for callers.
  For implementers and overriders, both directions reverse. Both are source
  compatibility only: on the JVM and .NET any signature change breaks compiled
  callers (`NoSuchMethodError` on the JVM, `MissingMethodException` on .NET) until they rebuild, so a published library
  adds an overload instead
