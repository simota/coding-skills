# Sequencing — what to build first

## What makes a good step

- Under a day. Steps longer than that hide their own sub-steps, and their
  estimates are guesses

## Data and deployed clients

3. Backfill in bounded batches, each its own short transaction, and only once
   step 2 runs on every instance. Otherwise rows an old instance writes
   mid-rollout are missed. Then verify the backfill on real data
