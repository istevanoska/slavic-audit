# Native and Translated Data for the South Slavic Languages

Code, notes, and small data files for the study. Large files and the Python environment live on the CPU VM `vezilka-explore` in `/data/slavic-audit`.

## Team

- Ilina Stevanoska
- Petar Iliev
- Luka Funa
- Filip Hadjievski

## Layout

| Path | Contents |
|---|---|
| `code/` | scripts |
| `data/harvest/harvest.csv` | the Hub harvest of 7 December 2026: the pinned full list (do not overwrite) |
| `data/harvest/raw/*.jsonl.gz` | raw Hub API records of that harvest, one file per language tag |
| `results/` | tables and figures for the paper |
| `notes/` | task notes (T-08, T-09/T-10, T-48, ...) |
| `requirements.txt` | direct dependencies |
| `requirements.lock.txt` | exact versions installed on the VM |

## Working on the VM

Each person keeps their own clone in their home folder; do not run git inside `/data/slavic-audit`.

```bash
git clone git@github.com:istevanoska/slavic-audit.git ~/slavic-audit
source /data/slavic-audit/env/venv/bin/activate
cd ~/slavic-audit
```

To push from the VM, make an SSH key there (`ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_github`) and add the `.pub` file to GitHub under Settings → SSH and GPG keys.

## Environment (T-02)

Python 3.12.3 (Ubuntu 24.04), shared venv at `/data/slavic-audit/env/venv`.

The VM has no `python3-venv` package and we have no sudo, so the venv was made with `python3 -m venv --without-pip` and pip was added with the official `get-pip.py`. To rebuild it:

```bash
cd /data/slavic-audit
rm -rf env/venv
python3 -m venv --without-pip env/venv
curl -sS -o /tmp/get-pip.py https://bootstrap.pypa.io/get-pip.py
env/venv/bin/python /tmp/get-pip.py
env/venv/bin/pip install -r ~/slavic-audit/requirements.lock.txt
```

`/data/slavic-audit` is writable by everyone on the VM, because the team has no shared Unix group. To let the team edit something you made there, run `chmod -R a+rwX <path>`.

## Rules

- Do not re-run `code/harvest_hub.py` into `data/harvest/`: that table is the fixed version of the full list. To test the script, copy it and point it at another folder.
- Every random draw records its seed in the repository.
