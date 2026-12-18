
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from openai import OpenAI
from optibot_ai.config import get_settings
from ask import resolve_vector_store_id


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Search OptiBot Vector Store without generating an AI answer."
    )

    parser.add_argument(
        "--question",
        "-q",
        required=True,
        help="Question to search in the Vector Store."
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=5,
        help="Number of relevant chunks to retrieve (1-50)."
    )

    parser.add_argument(
        "--vector-store-id",
        default=None,
        help="Optional Vector Store ID."
    )

    args = parser.parse_args()

    if not 1 <= args.top_k <= 50:
        parser.error("--top-k must be between 1 and 50.")

    try:
        settings = get_settings()

        # Reuse the existing Vector Store ID.
        vector_store_id = resolve_vector_store_id(
            settings,
            args.vector_store_id
        )

        client = OpenAI(
            api_key=settings.api_key,
            timeout=settings.api_timeout_seconds
        )

        # Direct retrieval: no Responses API and no model generation.
        results = client.vector_stores.search(
            vector_store_id=vector_store_id,
            query=args.question,
            max_num_results=args.top_k
        )

        if not results.data:
            print("\nNo relevant documents found.")
            return 0

        print(f"\nQuestion: {args.question}")
        print(f"Retrieved: {len(results.data)} results")
        print("=" * 70)

        for index, result in enumerate(results.data, start=1):
            print(f"\n[{index}] {result.filename}")
            print(f"Similarity score: {result.score:.4f}")
            print("-" * 70)

            for content in result.content:
                if content.type == "text":
                    print(content.text.strip())

            print("=" * 70)

        return 0

    except Exception as exc:
        logging.exception("Vector Store search failed.")
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
