# Finding your way around Genesis

Start with the door experiment. A question costs 0.30 and a switch costs 1. The agent only learns the answer to questions it actually asks. [Read the results](RESULTS.md) or [follow one run in German](EXPERIMENTS.de.md).

## Read one decision in order

1. [The world and the learner](../genesis/question_learning.py) — in `episode` the simulator samples a door. The learner receives a colour and an exploration impulse, not the hidden door rule. Inspect `Learner.ask`, then `act`.
2. [The memory](../genesis/recall.py) — follow `Memory.feedback`. Both predictions are scored **before** the live value changes. The learner then updates its estimate. Only afterwards can the stored values replace the live ones.
3. [The study](../genesis/recall_study.py) — `study` writes and reloads two checkpoints and runs the same saved learners in three worlds. Simulation state is kept separate from the learner's inputs. The process pool maps independent trials, not time steps within one trial.
4. [The checks](../tests/test_recall.py) — see how a test rules out a free signal from a change of world. Other tests compare old weights, verify that a copy cannot change the original, and detect a damaged checkpoint.

## Run locally

Use Python 3.13.1 for the reference run. From the project root:

```bash
python tools/verify_recall.py
python -m unittest discover -s tests -q
python -m genesis.recall_study --workers 4 --report my-run.html
```

The first command verifies the bundled [reference](../runs/g11-rueckkehr-8qn6ppls/) in a single process. The last starts a fresh study. It writes a new subdirectory under `runs/` and refuses to overwrite an existing report. Use a new report filename on each run. To verify a new run instead, pass its printed folder to `python -m genesis.recall_study --workers 1 --verify PATH`.

## Where things live

| Path | Purpose |
| :--- | :--- |
| [genesis/](../genesis/) | Offline simulations, learners and local report templates. [The pixel experiment](../genesis/pixel_life.py) uses neural networks; G11 uses two scalar values. |
| [tests/](../tests/) | Standard-library tests for the learner, environment, checkpoints and parallel runs. |
| [Experiment plans](../VERSUCH-G11.md) | German study plans named `VERSUCH-G*.md` at the repository root. Several plans and source files are checked by byte digest. |
| [runs/](../runs/) | Only the G10 comparison and G11 reference are versioned. New runs, private local trials and the virtual environment are ignored. |
| [German experiment log](EXPERIMENTS.de.md) | Earlier instructions and historical measurements. Paths to old, generated runs refer to local working data, not files promised in a clean clone. |

The HTML reports at the project root work offline without Python. Some older Windows launchers expect previously generated data. For example, to generate G8 and then G9 in an empty experiment directory:

```bash
python -m genesis.probe_lab compare --root runs/rebuild
python -m genesis.goal_lab compare --root runs/rebuild --workers 4
```

Use a new empty directory for another comparison. G9 expects exactly one G8 dataset in that directory. Neither study is a prerequisite for the G11 commands above.
