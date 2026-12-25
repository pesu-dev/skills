---
name: run-backfill
description: Rebuild ask-pesu's stored threads from a Reddit dump - process it, dry-run, embed on a GPU, write to the right collection, verify and resume - without touching production by mistake. Use only when a human asks for a backfill, or to help one run it.
---

# Running a backfill

**Only when a human asks for it in this session**, naming the collection. A backfill replaces every
thread that is in the dump, there is no undo, and it runs for a long time. A code change that would
benefit from one is not a request for one: say so in the PR.

`docs/ingestion.md`, "The backfill", describes the scripts and their options.

## Before

1. **Where:** a machine with a GPU, or `notebooks/backfill.ipynb` on a hosted one. On a CPU it takes
   many hours. On a Hugging Face Space it would take more than a day, and a restart loses the run
   (pesu-dev/ask-pesu#89).
1. **The collection:** `grep '^QDRANT_COLLECTION=' .env`. Contributors use `ask-pesu-dev`.
   `ask-pesu-prod` is a maintainer's to run, with their key. It must exist already: "A new
   collection" below.
1. **The dump:** a posts file and a comments file, as JSONL. How old is it? Threads in it go back to
   their state on that day, with that day's upvotes. Newer replies to them are lost until someone
   comments there again.
1. **The listener:** if it writes to the same collection, a maintainer pauses it, or accepts that
   threads are written twice.

## Run

```bash
cd services/db
uv run python scripts/generate_processed_data.py --posts <posts.jsonl> --comments <comments.jsonl> \
  --output-dir <data>/processed

uv sync --extra api --extra db --no-group cpu --group gpu
gpu="uv run --no-group cpu --group gpu"
$=gpu python scripts/populate_db.py --data-dir <data>/processed --completed-dir <data>/completed --dry-run
$=gpu python scripts/populate_db.py --data-dir <data>/processed --completed-dir <data>/completed
```

(`$=gpu` splits the variable in zsh. In bash, write `$gpu`.)

- **Every `uv run` needs the two group flags.** A plain one puts the CPU build of torch back, and
  the next step runs many times slower with no error. The real run prints its device before it
  writes: it must say `cuda`.
- Read the dry run's count and collection name before the real run.
- Out of memory? Lower `--encode-batch-size`. It does not change what is written.
- Keep the data outside the repository and outside temporary folders.
- Run it so that it survives your terminal, with its output in a file.

## A new collection

`populate_db.py` refuses a collection that does not exist. Create it with the listener's own
function, from `services/db`, with a key that may create collections:

```bash
QDRANT_COLLECTION=<name> uv run python - <<'PY'
import os
from app import contract
from dotenv import load_dotenv
from qdrant_client import QdrantClient

load_dotenv(dotenv_path="../../.env")
wanted = contract.load()
client = QdrantClient(url=os.environ["QDRANT_URL"], api_key=os.environ["QDRANT_API_KEY"])
print(wanted.name, "created" if contract.ensure_collection(wanted, client) else "exists and matches")
PY
```

Put the same `QDRANT_COLLECTION=<name>` in front of the `populate_db.py` commands.

## If it stops

Run the same command again. A file moves to the completed folder only once all of its threads are
stored, so the run continues with what is left. Do not move files back.

## After

1. The last line must be `All inserted points verified present.` Otherwise `missing_points.json`
   lists what is missing.
1. Ask a local api a few questions against that collection (`compare-answers`).
1. Hybrid results settle some time after the upload.
1. `uv sync --extra api --extra db` puts the CPU build back.

## Report

The collection, the dump's date, files and documents written, the device and time taken, the
verification line, and what was not checked.
