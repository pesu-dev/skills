---
name: change-data-model
description: Change what PESU OAuth2 stores in MongoDB - a collection, field, index, TTL or transaction - so that old documents keep working, races are safe and nothing needs an unplanned migration. Use for any change to src/lib/db/models or to a query that claims, counts or updates state.
---

# Changing the data model

Read `.agents/pesudev-skills/oauth2/docs/data-model.md`. A new collection needs `write-spec`.

Both clusters are used while you work, and hold documents from every earlier version. Your code
meets them the moment it is deployed, and if the deploy fails, the old code meets what yours wrote.

## A new field

1. Add it to the interface and the schema of the model, optional or with a default.
1. Decide what an old document means, and handle `undefined` where the field is read. **Defaults do
   not apply to `.lean()`**, to `aggregate`, or to a filter: `{ flag: false }` does not match a
   document without the flag. Use `{ flag: { $ne: true } }`.
1. Follow it to the answers. A document returned as it is now returns the new field too.
1. If it is about a student: does it have to go when the account is deleted, and does `/privacy`
   mention it?

## An index

- Unique for whatever the code assumes there is one of. A check before the insert is not enough: two
  requests can both pass it.
- `expires: 0` on a date field makes MongoDB remove the document at that time, up to a minute late.
  So the query still checks `expires_at`.
- The app creates a **new** index by itself. It never changes or removes one. Changing an existing
  index, or adding a unique one where duplicates may exist, is work for a maintainer on both
  clusters: write the commands in the PR, with the query that finds duplicates.

## Writing safely

- **One document**: a single `findOneAndUpdate` with the expected state in its filter. No result
  means that somebody was faster: answer 409, or treat it as a replay.
- **Several**: `withTransaction`, with `{ session }` on every call, reads included. `Model.create`
  needs the array form.
- Everything in a transaction may run twice. Make ids and hashes outside it or accept new ones, and
  send mail after it.
- Do not run calls of one transaction side by side with `Promise.all`: MongoDB does not support it.
- Count and check inside the transaction if the result decides a write, as the settings route does
  before it deletes the vault.

## Renaming, removing, changing meaning

Ask first. Then in two releases: write both and read either. When every document has the new form,
stop reading the old one. A script that rewrites documents is run by a maintainer, against staging
first. It can be run twice without harm, and prints what it would do before it does it.

## Prove it

An integration test (`write-tests`), because mocks accept any query:

- an old document without the field, inserted with
  `mongoose.connection.collection('clients').insertOne(...)`, which skips the schema;
- the index: the second insert fails (`tests/integration/mongo-indexes.test.ts`);
- two requests at once with `Promise.all`, and exactly one wins
  (`tests/integration/concurrency-races.test.ts`);
- a failure in the middle, and nothing is left behind.
