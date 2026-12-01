# Animal Guessing Game

A Python game that guesses animals from the [UCI Zoo dataset](https://archive.ics.uci.edu/dataset/111/zoo). It asks yes/no questions and also accepts `not sure`.

## Run the game

```bash
python game.py --method information-gain
```

Use `fixed`, `random`, or `class-weighted` instead of `information-gain` to try the other question methods. For a repeatable random game, add `--seed 42`.

The game starts with equal probability for each of the 101 records. After a yes/no answer, it gives matching records a likelihood of 0.9 and other records 0.1, then normalizes the probabilities. `not sure` skips the update. The game stops at 80% probability for a name, after 12 questions, or when no unused question can split the dataset. It shows several candidates when the traits do not point to one clear name.

The class-weighted method gives smaller Zoo types more weight **when choosing a question**. The probability update stays the same for all four methods.

## Run the experiments

```bash
python experiments.py
```

The script tests all 101 records with correct answers, an initial `not sure`, and an incorrect first answer. Random selection uses seeds 0 through 9. Tables and charts are saved in `results/`.

With correct answers, information gain and class weighting both placed the right animal first in 58.4% of games. Class weighting did not reduce the difference in average question counts between the seven animal types. Some animals have identical recorded traits, so the game cannot always identify one name.

## Data

`data/zoo.data` contains the 101 Zoo records, 16 traits, and seven types. The game only guesses names in this dataset.

Forsyth, R. (1990). *Zoo*. UCI Machine Learning Repository. [DOI: 10.24432/C5R59V](https://doi.org/10.24432/C5R59V). [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
