"""Helper for the hand-written retrieval queries (M06-006). You write the question and choose the cards.

It only looks cards up by a keyword in the database (not with the search being evaluated) and saves your choices.
usage, from the repository root:  python eval/retrieval/label.py [your GitHub name]
"""

import json
import subprocess
import sys
import webbrowser
from pathlib import Path

FILE = Path(__file__).with_name("queries.jsonl")
PAGE = 20
# Every typed word must appear somewhere in the card. All matches come back: cards named after the words first.
SQL = r"""WITH w AS (SELECT lower(word) AS word FROM unnest(string_to_array(:'words', ' ')) AS word WHERE word <> '')
SELECT id, translate(name, E'\t\r\n', '   '), url,
  translate(substr(document, greatest(strpos(lower(document), (SELECT word FROM w LIMIT 1)) - 50, 1), 150),
    E'\t\r\n', '   ')
FROM cards
WHERE NOT EXISTS (SELECT 1 FROM w WHERE strpos(lower(document), word) = 0)
ORDER BY EXISTS (SELECT 1 FROM w WHERE strpos(lower(name), word) = 0), lower(name);
"""


def find(words: str) -> list[list[str]]:
    command = ["kubectl", "--context", "kind-idea-validator", "-n", "idea-validator", "exec", "-i",
               "statefulset/postgres", "--", "psql", "-U", "app", "-d", "idea_validator", "-At", "-F", "\t",
               "-v", f"words={words}", "-f", "-"]
    done = subprocess.run(command, input=SQL, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if done.returncode:
        print("Could not read the cards. Is Docker running?\n" + done.stderr.strip())
        return []
    return [line.split("\t") for line in done.stdout.split("\n") if line.count("\t") == 3]


def show(cards: list[list[str]], start: int) -> int:
    for number, (_, name, url, snippet) in enumerate(cards[start:start + PAGE], start + 1):
        print(f"{number:>3}. {name[:70]}\n     ...{snippet}...\n     {url}")
    end = min(start + PAGE, len(cards))
    if end < len(cards):
        print(f"Shown {end} of {len(cards)} cards. Type 'more' for the next ones.")
    else:
        print(f"{len(cards)} card(s) found" + ("" if cards else "; try one shorter word"))
    return end


def saved() -> list[dict]:
    if not FILE.exists():
        return []
    return [json.loads(line) for line in FILE.read_text("utf-8").splitlines() if line.strip()]


def pick_cards() -> list[str]:
    chosen: list[str] = []
    cards: list[list[str]] = []
    shown = 0
    while True:
        text = input("\nKeyword to search, numbers to keep, 'more', 'open N', or Enter to finish: ").strip()
        if not text:
            return chosen
        parts = text.replace(",", " ").split()
        if parts[0] == "open" and len(parts) == 2 and parts[1].isdigit() and 0 < int(parts[1]) <= len(cards):
            webbrowser.open(cards[int(parts[1]) - 1][2])
        elif all(p.isdigit() for p in parts):
            for number in map(int, parts):
                if 0 < number <= len(cards) and cards[number - 1][0] not in chosen:
                    chosen.append(cards[number - 1][0])
            print(f"Kept so far: {len(chosen)} card(s)")
        elif text.lower() == "more":
            shown = show(cards, shown)
        else:
            cards = find(text)
            shown = show(cards, 0)


def main() -> None:
    author = sys.argv[1] if len(sys.argv) > 1 else "Demidoga"
    while True:
        done = saved()
        mine = sum(1 for q in done if q["author"] == author)
        print(f"\n{author}: {mine} query(ies) saved, {len(done)} in total. Aim: 10 each.")
        question = input("Type your question (Enter to stop): ").strip()
        if not question:
            return
        cards = pick_cards()
        if not cards:
            print("No cards kept, so this question was not saved.")
            continue
        used = {q["query_id"] for q in done}
        number = next(n for n in range(1, 1000) if f"q{n:02d}" not in used)
        record = {"query_id": f"q{number:02d}", "query": question, "relevant_card_ids": cards, "author": author}
        with FILE.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"Saved {record['query_id']}.")


if __name__ == "__main__":
    main()
