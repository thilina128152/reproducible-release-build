# kathavan-api

Catalogue API and web player shell for the Kathavan audio app.
Kathavan Audio Pvt Ltd is a fictional company created for a Torodo internship task.

Standard library only. Python 3.9 or newer.

## Run locally

```
cd src
python -m kathavan_api
```

Then open http://127.0.0.1:8000/ and http://127.0.0.1:8000/healthz

## Run the tests

```
python -m unittest discover -s tests -v
```

## Build the release artefact

```
python build.py
```

The artefact is written to `dist/kathavan-api-<version>.tar.gz`.

## Tools

- `tools/inspect_artifact.py` lists what is inside an artefact, compares two artefacts,
  or compares an artefact with a list of file hashes from a server.
- `tools/verify_repro.py` builds the artefact twice in two different folders and
  reports every difference between the two results.
- `tools/hash_dist.py` prints the SHA-256 of the artefact in `dist/` (used by CI).
