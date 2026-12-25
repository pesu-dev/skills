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
from langchain_core.messages import AIMessage, HumanMessage


async def trace(rag: RetrievalAugmentedGenerator, item: dict, answer: bool) -> None:
    """Print one question's path through the pipeline."""
    history = [HistoryItem(**turn) for turn in item.get("history", [])]
    messages = [message for turn in history for message in (HumanMessage(turn.query), AIMessage(turn.answer))]
    query = await rag.search_query_for(item["query"], messages)
    pool = deduplicate(await rag.multiquery.ainvoke(query))
    kept = await rag.rerank(query, pool)
    sent = rank(kept[: rag.rerank_cfg["top_n"]])

    print(f"\n## {item['query']}\n\nsearched: {query}")
    print(f"pool: {len(pool)}   above the cutoff: {len(kept)}   sent: {len(sent)}\n")
    for place, doc in enumerate(sent, start=1):
        meta = doc.metadata
        title = doc.page_content.partition("\n")[0].removeprefix("TITLE: ")
        print(f"{place:>3}. {meta['_score']:.3f}  {meta.get('root_comment_score')} upvotes  {title}")
        print(f"     {meta.get('permalink')}")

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
