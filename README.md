# Minimal Federated Learning Framework

Several participants train one shared model **without sharing their data**.
Each participant trains on its own numbers and sends back only the result.
A coordinator combines the results into one global value:

| Participant | Local data | Local result |
|-------------|------------|--------------|
| A | 8, 10, 12 | 10 |
| B | 18, 20, 22 | 20 |
| C | 28, 30, 32 | 30 |

**Global result = (10 + 20 + 30) / 3 = 20**

The project is built twice:

| Folder | Version | What it is |
|--------|---------|------------|
| [`phase1/`](phase1) | Monolithic | One Python program |
| [`phase2/`](phase2) | Distributed | Separate programs that talk over gRPC (Python, Node.js, Java) |

## 1. What you need

| Tool | Version | Needed for |
|------|---------|------------|
| [Git](https://git-scm.com/downloads) | any | downloading the code |
| [Python](https://www.python.org/downloads/) | 3.10 or newer | Phase 1 and Phase 2 |
| [Node.js](https://nodejs.org/) | 18.11 or newer | Phase 2, Participant A |
| [Java JDK](https://adoptium.net/) | 17 or newer | Phase 2, Participant C |
| [Maven](https://maven.apache.org/download.cgi) | any recent | building Participant C |

To only try Phase 1, you need Git and Python.

## 2. Get the code

```
git clone https://github.com/waleedm96/SSC-Project-2.git
cd SSC-Project-2
```

## 3. Run Phase 1 (monolithic)

```
cd phase1/fl_monolith
python main.py
```

A menu appears. Type these in order:

| Type | What happens |
|------|--------------|
| `2` | Loads participants A, B and C |
| `3` | Creates a training job (enter the number of rounds, for example `1`) |
| `4` | Starts the job (when asked for the job id, type `job-1`) |
| `5` | Shows the result (type `job-1` again): the global weight is **20.0** |
| `0` | Exits |

## 4. Run Phase 2 (distributed)

### Install (only the first time)

Start in the project folder:

```
cd phase2/python
pip install -r requirements.txt

cd ../nodejs
npm install

cd ../java
mvn -q package

cd ..
```

### Start the system

Open **6 terminals**, each in the `phase2` folder. Run one block in each terminal, **in this order**,
and leave the first five running.

| Terminal | Part | Commands |
|----------|------|----------|
| 1 | Log server | `cd python` then `python log_server.py` |
| 2 | Coordinator | `cd python` then `python coordinator_server.py` |
| 3 | Participant A (Node.js) | `cd nodejs` then `npm start` |
| 4 | Participant B (Python) | `cd python` then `python participant.py` |
| 5 | Participant C (Java) | `cd java` then `java -jar target/participant-c.jar` |
| 6 | Management menu | `cd python` then `python management_client.py` |

The participants ask a few questions. **Press Enter** to accept the default answer.

### Train the model

In terminal 6, choose:

| Type | What happens |
|------|--------------|
| `1` | Lists the participants (you should see all 3) |
| `2` | Creates a job (type `3` for the rounds, press Enter for the initial weight) |
| `3` | Starts the training (press Enter to use the job you just created) |
| `4` | Shows the status: `COMPLETED`, global weight **20.0** |
| `5` | Shows the training report from the log server |
| `0` | Exits |

Press `Ctrl+C` in the other terminals to stop them.

## 5. Several computers or GitHub Codespaces

See [`phase2/README.md`](phase2/README.md).

## 6. Common problems

| Problem | Solution |
|---------|----------|
| `python` is not recognized | On Windows, try `py` instead of `python` |
| `npm`, `node` or `mvn` is not recognized | Install it, then close and reopen the terminal |
| Port is already in use | An old coordinator or log server is still running. Stop it with `Ctrl+C` |
| Participant says `coordinator not reachable` | Start the coordinator first. The participant reconnects by itself |
| `target/participant-c.jar` not found | Run `mvn -q package` in `phase2/java` |
| Menu option `5` shows `UNAVAILABLE` | Start the log server (terminal 1) |
