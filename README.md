# Genesis

**Can an agent keep the right memory and still make the wrong decision?**

A local research project by [Edwin Baumtrog](https://github.com/edwinbaumtrog) · [Deutsch](README.de.md) · [Experiment notes](docs/EXPERIMENTS.de.md)

Imagine a door with a blue light. You can spend one point to flip a switch that you know will open it. Or you can pay 0.30 to check whether it is already open. If it is, you can walk straight through.

At first, checking pays off for blue doors. Then it pays off for orange doors. Later, the original rule might come back. **Nobody tells the agent when the rules change.** How much evidence should it need before trusting an old memory again?

## What happened when the old rule returned

The agent kept one copy of two learned values. We tested the copy separately from the mechanism that decides when to use it.

| Question | Result across 32 runs |
| :--- | ---: |
| Would the archived values alone have made the right decision for both colours? | **32/32** |
| Would the current values of the original learner have done so without another observation? | **0/32** |
| How often did the one available recall fire too early? | **23/32** |
| How often did it fire after the old rule returned? | **9/32** |

The archive reduced average costs by **8.3%** during the first 100 encounters after the return. When the rule stayed the same, the archive made things slightly worse. Saving a useful memory was easier than recognising when to use it.

[Experiment plan](VERSUCH-G11.md) · [Learning rule](genesis/recall.py) · [Results and controls](docs/RESULTS.md)

## Try it locally

Download the repository or clone it. No model download, API key, GPU or third-party Python package is required. The experiment and the report work offline.

```bash
git clone https://github.com/edwinbaumtrog/Genesis.git
cd Genesis
python -m genesis.recall_study --workers auto --report my-run.html
```

Open `my-run.html` in your browser. Select **Lauf 2**, compare **Start** with **+10**, then choose **Nichts ändert sich**. Same starting weights, different evidence. The included [Genesis-Rueckkehr.html](Genesis-Rueckkehr.html) is a replay of the recorded run. Download it and open it locally; GitHub displays the source.

To run the tests and independently replay the published result:

```bash
python -m unittest discover -s tests -q
python tools/verify_recall.py
```

The reference run uses CPython 3.13.1. Use `--workers 1` for a single process or `--workers 4` to cap the pool. Independent lives run in parallel. Each life still learns one observation at a time.

## Why I am building Genesis

I want to understand what an artificial learner can carry from one day to the next. If two copies start with the same weights and live through different experiences, which differences survive a restart? Can they predict their own mistakes? Can they recover an old skill without erasing a newer one?

My long-term question is whether continuous learning, memory, a model of the world and a model of the agent itself could contribute to subjective experience. **These experiments measure behaviour, not consciousness.** A self-report would not answer that question.

I start with small simulated worlds because I can change one rule, give two learners the same experiences and inspect every update. The latest experiment uses two learned values and a hand-written recall mechanism. Earlier experiments include small neural networks that adjust their weights online. Neither is a general intelligence.

## Explore the experiments

| Question | Start here |
| :--- | :--- |
| Can a neural network predict the next frame and retain an earlier skill? | [Online learning in a pixel world](genesis/pixel_life.py) |
| What observation could disprove the current explanation? | [Rule testing](VERSUCH-G8.md) |
| When does a question change the next action? | [Planning under uncertainty](genesis/goal_core.py) |
| Can the learner discover when a question is worth paying for? | [Learning from feedback](genesis/question_learning.py) |
| Can it retrieve the old rule after a reversal? | [Paired memory experiment](genesis/recall_study.py) |

**Next experiment:** Can an agent keep several candidate rules available, use them more than once, and reject a misleading memory when nothing has changed?

[Project guide](docs/PROJECT.md) · [Research question and roadmap in German](README.de.md) · [Tests](tests/)
