# Themis

An organisation-as-code operating system for AI workforces.
SEDP lab project by Rudra Veer Singh Rathore (2400290130146), Satyam Singh (2400290130156)
and Shubham (2400290130166), KIET Deemed to be University, Ghaziabad.

A company of AI agents is written as one YAML file: roles, who may instruct or reject
whom, model costs and which actions need a person. Themis compiles that file, refuses it
if it is unsafe, then runs tasks under it. Work is sent back only with evidence from a
failed check, risky actions wait for a human, and every decision goes into a ledger that
shows if it has been altered.

## Run it

```bash
pip install -r requirements.txt
python -m themis check                         # compile the sample organisation
python -m themis check --org org/broken.yaml   # see what the compiler rejects
python -m themis run                           # run one task from start to finish
python -m themis run --deny                    # the human says no
python -m themis run --budget 30               # stop at 30 paise
python -m unittest                             # run the tests
```

## What is real and what is not yet

Working: the compiler, routing, verification, budget limit, approval gate and ledger.
Not built yet: calls to real language models (a simulated worker stands in, so every run
gives the same result), the web dashboard, sign-in, company memory and skills.
Model prices and pass rates in `org/kapas-and-co.yaml` are illustrative.

## Layout

| Path | Contents |
|---|---|
| `themis/` | The package |
| `org/`, `data/` | Sample organisation files and invoices |
| `tests/` | Unit tests |
| `lab/` | Programs for Experiments 8 and 10 |
| `docs/lab-file/` | The ten experiment PDFs |
