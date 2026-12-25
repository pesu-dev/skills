"""Show what ask-pesu's pipeline does with each question: what it searches, finds, sends and answers.

Runs the real pipeline in this process, so it reads the collection and calls the
configured models. It writes nothing to Qdrant.

Run it from services/api. The compare-answers skill has the commands.
"""

import argparse
import asyncio
import json
from pathlib import Path

from app.models.request.ask import HistoryItem
from app.rag import RetrievalAugmentedGenerator, deduplicate, rank
from langchain_core.documents.base import Document
from langchain_core.messages import AIMessage, HumanMessage


def show(label: str, docs: list[Document], scored: bool = True) -> None:
    """Print one line for each document: its relevance if it was scored, its upvotes, title and thread."""
    if not docs:
        return
    print(f"\n{label}:")
    for place, doc in enumerate(docs, start=1):
        meta = doc.metadata
        title = doc.page_content.partition("\n")[0].removeprefix("TITLE: ")
        score = f"{meta['_score']:.3f}" if scored else "  -  "
        print(f"{place:>3}. {score}  {meta.get('root_comment_score')} upvotes  {title}  {meta.get('permalink')}")


async def trace(rag: RetrievalAugmentedGenerator, item: dict, answer: bool) -> None:
    """Print one question's path through the pipeline."""
    history = [HistoryItem(**turn) for turn in item.get("history", [])]
    messages = [message for turn in history for message in (HumanMessage(turn.query), AIMessage(turn.answer))]
    query = await rag.search_query_for(item["query"], messages)
    pool = deduplicate(await rag.multiquery.ainvoke(query))
    kept = await rag.rerank(query, pool)
    top_n = rag.rerank_cfg["top_n"]
    kept_ids = {id(doc) for doc in kept}

    print(f"\n## {item['query']}\n\nsearched: {query}")
    print(f"pool: {len(pool)}   above the cutoff: {len(kept)}   sent: {len(kept[:top_n])}")
    show("sent, in the order the model reads them", rank(kept[:top_n]))
    show("above the cutoff, not sent", kept[top_n:])
    show("below the cutoff", [doc for doc in pool if id(doc) not in kept_ids], scored=False)

    if answer:
        print("\nanswer:\n")
        async for line in rag.generate(item["query"], item.get("thinking", False), history):
            event = json.loads(line)
            if event["type"] in ("token", "error"):
                print(event["content"], end="", flush=True)
        print()


async def main() -> None:
    """Trace every question in the file, in order."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("questions", type=Path, help='JSON list of {"query", "history"?, "thinking"?}.')
    parser.add_argument(
        "--answer", action="store_true", help="Also generate the answer. Searches again, and costs more."
    )
    parser.add_argument("--config", default="conf/config.yaml", help="The config.yaml to use.")
    args = parser.parse_args()

    rag = RetrievalAugmentedGenerator(args.config)
    for item in json.loads(args.questions.read_text()):
        await trace(rag, item, args.answer)


if __name__ == "__main__":
    asyncio.run(main())
