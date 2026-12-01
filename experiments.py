"""Run the animal guessing experiments from the project proposal."""

import csv
import random
from collections import defaultdict
from pathlib import Path
from xml.sax.saxutils import escape

from game import (
    FIELD_NAMES,
    MAX_QUESTIONS,
    STOP_PROBABILITY,
    load_animals,
    name_probabilities,
    next_question,
    update_probabilities,
)


METHODS = ("fixed", "random", "information-gain", "class-weighted")
CONDITIONS = ("correct", "not sure first", "incorrect first")
RANDOM_SEEDS = tuple(range(10))
RESULTS_DIR = Path(__file__).parent / "results"
COLORS = ("#4776b4", "#d58b37", "#58936d", "#956bb1")


def simulate_game(animals, hidden_animal, method, condition, seed=0):
    """Play one game using the same question and stopping rules as game.py."""
    probabilities = [1 / len(animals)] * len(animals)
    asked = set()
    random_generator = random.Random(seed)

    while len(asked) < MAX_QUESTIONS:
        scores = name_probabilities(animals, probabilities)
        if max(scores.values()) >= STOP_PROBABILITY:
            break

        question = next_question(animals, asked, method, random_generator, probabilities)
        if question is None:
            break

        index, feature, expected, _ = question
        first_question = not asked
        correct_answer = hidden_animal[feature] == expected

        if condition == "not sure first" and first_question:
            pass
        else:
            answer = correct_answer
            if condition == "incorrect first" and first_question:
                answer = not correct_answer
            probabilities = update_probabilities(
                animals, probabilities, feature, expected, answer
            )
        asked.add(index)

    scores = name_probabilities(animals, probabilities)
    ranked_names = sorted(scores, key=scores.get, reverse=True)
    true_name = hidden_animal["animal_name"]
    return {
        "questions": len(asked),
        "first_guess_correct": int(ranked_names[0] == true_name),
        "in_top_three": int(true_name in ranked_names[:3]),
        "type": hidden_animal["type"],
    }


def mean(values):
    return sum(values) / len(values)


def summarize(games):
    return {
        "games": len(games),
        "average_questions": mean([game["questions"] for game in games]),
        "first_guess_accuracy": mean([game["first_guess_correct"] for game in games]),
        "top_three_accuracy": mean([game["in_top_three"] for game in games]),
    }


def write_csv(path, rows, fieldnames):
    with open(path, "w", newline="", encoding="utf-8") as destination:
        writer = csv.DictWriter(destination, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            formatted = {
                name: f"{row[name]:.4f}" if isinstance(row[name], float) else row[name]
                for name in fieldnames
            }
            writer.writerow(formatted)


def svg_chart(path, title, groups, series, values, maximum):
    """Draw a grouped bar chart without extra Python packages."""
    width = 1000
    height = 520
    left = 85
    right = 40
    top = 95
    bottom = 125
    plot_width = width - left - right
    plot_height = height - top - bottom
    group_width = plot_width / len(groups)
    bar_width = min(38, group_width / (len(series) + 1))

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="white"/>',
        f'<text x="{width / 2}" y="38" text-anchor="middle" '
        f'font-family="Arial" font-size="20">{escape(title)}</text>',
    ]

    for tick in range(0, int(maximum) + 1, 2):
        y = top + plot_height * (1 - tick / maximum)
        lines.append(
            f'<line x1="{left}" y1="{y:.1f}" x2="{width - right}" y2="{y:.1f}" '
            'stroke="#dddddd"/>'
        )
        lines.append(
            f'<text x="{left - 12}" y="{y + 5:.1f}" text-anchor="end" '
            f'font-family="Arial" font-size="13">{tick}</text>'
        )

    for group_number, group in enumerate(groups):
        center = left + group_width * (group_number + 0.5)
        start = center - (len(series) * bar_width) / 2
        for series_number, method in enumerate(series):
            value = values[(group, method)]
            bar_height = plot_height * value / maximum
            x = start + series_number * bar_width
            y = top + plot_height - bar_height
            lines.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width - 3:.1f}" '
                f'height="{bar_height:.1f}" fill="{COLORS[series_number]}"/>'
            )
            lines.append(
                f'<text x="{x + (bar_width - 3) / 2:.1f}" y="{y - 5:.1f}" '
                f'text-anchor="middle" font-family="Arial" font-size="11">{value:.1f}</text>'
            )
        lines.append(
            f'<text x="{center:.1f}" y="{top + plot_height + 26}" '
            f'text-anchor="middle" font-family="Arial" font-size="13">{escape(str(group))}</text>'
        )

    lines.append(
        '<text x="20" y="245" transform="rotate(-90 20 245)" '
        'font-family="Arial" font-size="14">Average questions</text>'
    )
    legend_width = 225
    legend_start = (width - len(series) * legend_width) / 2
    for index, method in enumerate(series):
        x = legend_start + index * legend_width
        lines.append(f'<rect x="{x:.1f}" y="465" width="14" height="14" fill="{COLORS[index]}"/>')
        lines.append(
            f'<text x="{x + 20:.1f}" y="477" font-family="Arial" font-size="13">'
            f'{escape(method)}</text>'
        )
    lines.append("</svg>")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def ambiguous_animals(animals):
    by_traits = defaultdict(list)
    for animal in animals:
        traits = tuple(animal[feature] for feature in FIELD_NAMES[1:-1])
        by_traits[traits].append(animal["animal_name"])

    rows = []
    for names in by_traits.values():
        unique_names = sorted(set(names))
        if len(unique_names) > 1:
            rows.append({"animals": ", ".join(unique_names), "distinct_names": len(unique_names)})
    return sorted(rows, key=lambda row: row["animals"])


def main():
    animals = load_animals()
    RESULTS_DIR.mkdir(exist_ok=True)
    overall_rows = []
    type_rows = []

    for condition in CONDITIONS:
        for method in METHODS:
            games = []
            seeds = RANDOM_SEEDS if method == "random" else (0,)
            for seed in seeds:
                for animal in animals:
                    games.append(simulate_game(animals, animal, method, condition, seed))

            by_type = {animal_type: [] for animal_type in range(1, 8)}
            for game in games:
                by_type[game["type"]].append(game)

            type_means = []
            for animal_type, type_games in by_type.items():
                result = summarize(type_games)
                result.update({
                    "condition": condition,
                    "method": method,
                    "type": animal_type,
                    "animals": len(type_games) // len(seeds),
                })
                type_rows.append(result)
                type_means.append(result["average_questions"])

            result = summarize(games)
            result.update({
                "condition": condition,
                "method": method,
                "type_question_gap": max(type_means) - min(type_means),
            })
            overall_rows.append(result)
            print(
                f"{condition:16} {method:17} "
                f"questions={result['average_questions']:.2f} "
                f"first={result['first_guess_accuracy']:.1%} "
                f"top3={result['top_three_accuracy']:.1%} "
                f"gap={result['type_question_gap']:.2f}"
            )

    overall_fields = (
        "condition", "method", "games", "average_questions",
        "first_guess_accuracy", "top_three_accuracy", "type_question_gap",
    )
    type_fields = (
        "condition", "method", "type", "animals", "games",
        "average_questions", "first_guess_accuracy", "top_three_accuracy",
    )
    write_csv(RESULTS_DIR / "overall.csv", overall_rows, overall_fields)
    write_csv(RESULTS_DIR / "by_type.csv", type_rows, type_fields)
    write_csv(
        RESULTS_DIR / "ambiguous_animals.csv",
        ambiguous_animals(animals),
        ("animals", "distinct_names"),
    )
    (RESULTS_DIR / "methodology.txt").write_text(
        "Each of the 101 Zoo records is tested as the hidden animal.\n"
        "Random selection uses seeds 0 through 9, so it has ten games per record.\n"
        "The other methods have one game per record and condition.\n"
        "Correct: every answer matches the recorded trait.\n"
        "Not sure first: the first question is used, but probabilities do not change.\n"
        "Incorrect first: only the first answer is reversed.\n"
        "First guess accuracy: the highest-ranked animal name is correct.\n"
        "Top three accuracy: the correct animal name is among the first three.\n"
        "Type question gap: highest minus lowest average question count among seven types.\n"
        "Names with identical recorded traits cannot always be distinguished.\n",
        encoding="utf-8",
    )

    overall_values = {
        (row["condition"], row["method"]): row["average_questions"]
        for row in overall_rows
    }
    type_values = {
        (f"Type {row['type']}", row["method"]): row["average_questions"]
        for row in type_rows if row["condition"] == "correct"
    }
    svg_chart(
        RESULTS_DIR / "overall_questions.svg", "Average questions by answer condition",
        CONDITIONS, METHODS, overall_values, 12,
    )
    svg_chart(
        RESULTS_DIR / "type_questions.svg", "Average questions by Zoo type (correct answers)",
        [f"Type {number}" for number in range(1, 8)], METHODS, type_values, 12,
    )


if __name__ == "__main__":
    main()
