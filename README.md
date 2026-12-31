# Scoreline: Premier League Predictor

A data analysis project with Python, a Poisson model, machine learning and D3. It updates itself every day.

**Pick any two Premier League clubs. Who is likely to win, by what score, and who might score?**

1. **It gets 52% of results right.** Always picking the home side gets 43%. Tested on 2,833 matches it had never seen.
2. **Its chances can be trusted.** When it said about 65%, it happened 66% of the time.
3. **Exact scores are mostly luck.** Its predicted score was exactly right 11% of the time, about the same as always saying 1-1.
4. **The simple model won.** Logistic regression and gradient boosting didn't beat it, so they aren't used.

![A pitch marked out as a grid of scores, with 1,000 simulated matches dropped onto it](docs/site.jpg)

## The website
**[Open it](https://nasrawi04.github.io/scoreline-data-analysis/)**

![The picture you can share for a match: Arsenal v Ipswich, predicted 3-1, with the chances underneath](docs/site-match.jpg)

- **Matches:** every fixture of the season. Each has the chance of a win or draw, each half, every score, who scores first, form and past meetings. Play one made-up match, or save the prediction as a picture.
- **Table, teams, players and stats:** worked out from every result and goal of the season.
- **Line-ups:** set who starts when they come out, and the scorer chances change.
- **My team:** pick a club and the home page always shows its next match, place and form.
- **Accuracy:** every prediction is saved before kick-off. A live score since 30 December 2026 counts how many results, exact scores and first goals it got right.

The page does the prediction maths itself. `src/check_engine.js` checks that it agrees with Python on all 380 possible matches.
- **NBA:** switch sport at the top for every game's chances, predicted score, table and its own live accuracy.

## How good is it?
Each week from 2019/20 on was predicted from earlier matches only. The settings were chosen on seasons before that.

| Model | Log loss (lower is better) | Right result |
|---|---|---|
| Same chances for every match | 1.074 | 43% |
| Gradient boosting, with form, Elo, rest days and the Poisson model's chances | 0.993 | 52% |
| Logistic regression, with the same | 0.991 | 52% |
| **Poisson model (used)** | **0.987** | **52%** |

**First goal:** on 553 matches from 2025/26 on, it named the first team to score (or no goals) 60% of the time. Always saying the home side gets 52%.

**Scorers:** using only what was known on 7 November 2026, it estimated goals for the 419 players who played after that, given how much each one played. It beat using position alone (loss 1.046 against 1.105).

**NBA:** on 1,813 games from 2025/26 on, it picked the right winner 67% of the time. Always saying the home side gets 54%. When it said about 65%, it happened 68% of the time. The settings were chosen on the two seasons before that.

## How it works
- **Ratings:** each club has an attack and a defence rating, from five years of results in the top two divisions. A match from 300 days ago counts half.
- **Goals:** the ratings and home advantage give expected goals, and a Poisson model with a small low-score correction (Dixon-Coles) gives the chance of every score.
- **Predicted score:** starts from each side's expected goals, rounded. Until 30 December 2026 it was the single likeliest score, but that said 1-1 in 62% of test matches and showed 1.9 goals a match when there were really 2.9. Rounding shows 2.8, points to the right result 49% of the time instead of 41%, and gets about as many exact scores (11.2% against 11.6%). From 2 January 2027, if rounding gives a draw but one side has more than a 40% chance of winning, it shows that side's likeliest win. That has the right winner or draw 51% of the time, but fewer exact scores (10.1%) and goals (2.6 a match).
- **Promoted clubs** are rated on their second-division results, adjusted for the gap between the divisions.
- **Scorers:** a player's rate mixes this season, last season and what is usual for his position.
- **NBA:** each team has a points-scored and a points-allowed rating that move after every game, plus home advantage and playing two nights in a row. The usual size of the miss turns the expected points into chances. It's all in [`src/nba.py`](src/nba.py).
- **Daily update:** [GitHub Actions](.github/workflows/update.yml) gets new results, saves predictions for the coming matches, and publishes the site. A match waits until its sources agree and every goal has a scorer.

## Run it
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
```
```bash
.venv/bin/python src/update.py
```
```bash
python -m http.server 8102 -d site
```
The NBA part needs a free [balldontlie](https://www.balldontlie.io) key in `NBA_KEY`, and its test is `src/nba.py --test`. The football tests are `src/evaluate.py`, `src/classify.py`, `src/first_goal.py` and `src/scorers.py`. The last one first needs `src/fetch.py --test`.

## Limits
- It only knows results and goals. Injuries, line-ups, transfers and new managers aren't in it.
- It has no shots, expected goals, corners or full assist numbers, because I found no complete source I was clearly free to use.
- The scorer test was given how much each player played, which nobody knows before a match.
- The NBA model doesn't know about injuries or rested players, and one missing star changes a lot.
- It isn't a betting tool, and nothing in it is certain.

## The data
Results since 2005/06 from [openfootball](https://github.com/openfootball/england) (public domain). This season's results, goals and squads from [Wikipedia](https://en.wikipedia.org/wiki/2026%E2%80%9327_Premier_League) (CC BY-SA 4.0). NBA results from [balldontlie](https://www.balldontlie.io). Details: [DATA_SOURCES.md](DATA_SOURCES.md). Licences for each file: [LICENSES.md](LICENSES.md).
