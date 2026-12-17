# Installation on Ubuntu / Linux

Tested on macOS 26 (arm64) with Python 3.12 and PostgreSQL 18. The commands below are the Ubuntu 22.04/24.04
equivalents.

## 1. Prerequisites
```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip postgresql
python3 --version   # must be 3.11 or newer (Ubuntu 22.04: sudo apt install python3.11 python3.11-venv)
```

## 2. Database
```bash
sudo -u postgres psql -c "CREATE USER bankinsight WITH PASSWORD 'choose-a-password';"
sudo -u postgres createdb -O bankinsight bankinsight
sudo -u postgres createdb -O bankinsight bankinsight_test   # optional, for tests
```

## 3. Install
```bash
unzip BankInsight_360_Zambia_Complete.zip && cd BankInsight_360_Zambia_Complete
./setup_linux.sh            # PYTHON=python3.11 ./setup_linux.sh to choose an interpreter
nano .env                    # set PGHOST=localhost, PGUSER, PGPASSWORD, PGDATABASE
```

## 4. Load data and run
```bash
.venv/bin/python scripts/initialize_database.py   # schema + bundled processed data (offline)
.venv/bin/python scripts/update_data.py           # refresh from the sources (internet)
./run_linux.sh                                    # http://localhost:8501
```

## 5. Docker (alternative)
```bash
cp .env.example .env   # set PGPASSWORD
docker compose up --build -d
docker compose run --rm app python scripts/initialize_database.py
```
The Docker files are provided but were **not** run during development (Docker was not available on the build
machine).

## 6. Scheduled updates (optional)
```bash
crontab -e
# every day at 06:30
30 6 * * * cd /path/to/BankInsight_360_Zambia_Complete && .venv/bin/python scripts/update_data.py >> outputs/logs/cron.log 2>&1
```
