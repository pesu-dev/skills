"""Count the labelled questions whose answering thread reaches the model.

Runs ask-pesu's own retrieval stages (search, deduplicate, rerank, cut, rank) on
each question and reports the stage at which its thread was lost. It only reads
the collection. The alternative phrasings are written by the primary model once
and cached in a file, so later runs search the same strings and spend no credits.

Run it from services/api. The measure-retrieval skill has the commands.
"""

import argparse
import asyncio
import importlib.util
import json
from pathlib import Path

from app.rag import RetrievalAugmentedGenerator, deduplicate, rank


def load_questions(path: Path) -> list[tuple[str, str, str]]:
    """Read (set name, question, post id) from the evaluation script's QUESTION_SETS."""
    spec = importlib.util.spec_from_file_location("labelled_questions", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return [(name, question, post) for name, pairs in module.QUESTION_SETS.items() for question, post in pairs]


async def phrasings_for(rag: RetrievalAugmentedGenerator, questions: list, cache: Path) -> dict[str, list[str]]:
    """The strings searched for each question, from the cache where it has them."""
    known = json.loads(cache.read_text()) if cache.exists() else {}
    for _, question, _ in questions:
        if question not in known:
            known[question] = [*await rag.multiquery.llm_chain.ainvoke({"question": question}), question]
            cache.write_text(json.dumps(known, indent=1))
    return known


def position(docs: list, post: str) -> int | None:
    """The 1-based place of the first document from a post, or None."""
    return next((i for i, doc in enumerate(docs, start=1) if doc.metadata.get("post_id") == post), None)


async def main() -> None:
    """Measure every question, print a summary, and save the places."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--questions", type=Path, required=True, help="The evaluation script with QUESTION_SETS.")
    parser.add_argument("--phrasings", type=Path, required=True, help="Cache file. Use the same one for every run.")
    parser.add_argument("--out", type=Path, required=True, help="Where to save this run's places.")
    parser.add_argument("--compare", type=Path, help="An earlier --out file, to list what was gained and lost.")
    parser.add_argument("--config", default="conf/config.yaml", help="The config.yaml to measure.")
    args = parser.parse_args()

    questions = load_questions(args.questions)
    rag = RetrievalAugmentedGenerator(args.config)
    phrasings = await phrasings_for(rag, questions, args.phrasings)

    places: dict[str, int | None] = {}
    lost = {"search": 0, "cutoff": 0, "top_n": 0}
    for name, question, post in questions:
        found = [doc for text in phrasings[question] for doc in await rag.retriever.ainvoke(text)]
        pool = deduplicate(found)
        kept = await rag.rerank(question, pool)
        cut = kept[: rag.rerank_cfg["top_n"]]
        places[question] = position(rank(cut), post)
        if places[question] is None:
            stage = "search" if not position(pool, post) else "cutoff" if not position(kept, post) else "top_n"
            lost[stage] += 1
            print(f"lost at {stage:<7} [{name}] {question}")

    reached = [place for place in places.values() if place]
    total = len(places)
    print(f"\nreaches the model: {len(reached)}/{total}   first: {reached.count(1)}/{total}", end="   ")
    print(f"MRR: {sum(1 / place for place in reached) / total:.3f}   lost at: {lost}")
    args.out.write_text(json.dumps(places, indent=1))

    if args.compare:
        before = json.loads(args.compare.read_text())
        for label, old, new in (("gained", before, places), ("lost", places, before)):
            changed = [q for q in places if new.get(q) and not old.get(q)]
            print(f"{label}: {len(changed)}", *changed, sep="\n  ")


if __name__ == "__main__":
    asyncio.run(main())
