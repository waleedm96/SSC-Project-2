# Federated Learning with gRPC (Phase 2)

A small federated learning system. One **coordinator** and three **participants** talk to each other over **gRPC**.
Each participant is written in a different language:

| Part | Language | Local data |
|------|----------|------------|
| Coordinator | Python | – |
| Participant A | Node.js | 8, 10, 12 |
| Participant B | Python | 18, 20, 22 |
| Participant C | Java | 28, 30, 32 |
| Management CLI | Python | – |
| Log Server | Python | – |

Each participant trains on **its own data** and sends back **only the result**, never the data.
The coordinator combines the results (FedAvg) into one global weight: **(10 + 20 + 30) / 3 = 20**.

The **Log Server** collects logs from the participants and the coordinator. It reports how much training happened
and how much each round improved the model.

## Prerequisites

Install these first:

- Git
- Python 3.10 or newer
- Node.js 18 or newer
- Java 17 or newer, and Maven

## Note

The commands below work in Windows PowerShell and in a Linux/macOS terminal.

## Step by step

### 1. Get the code

```
git clone https://github.com/waleedm96/SSC-Project-2.git
cd SSC-Project-2/phase2
```

### 2. Install everything (only the first time)

```
# Python (coordinator, Participant B, CLI)
cd python
pip install -r requirements.txt
cd ..

# Node.js (Participant A)
cd nodejs
npm install
cd ..

# Java (Participant C). The first build downloads libraries and takes a few minutes
cd java
mvn -q package
cd ..
```

### 3. Open 6 terminals

Open 6 terminals, all in the `phase2` folder. Each terminal plays one part of the system.

### 4. Terminal 1: start the log server

```
cd python
python log_server.py
```

Leave it running. Every log line from the participants and the coordinator appears here.
The logs are saved in `python/logs/training_logs.jsonl`. Use `python log_server.py --reset` to start empty.

### 5. Terminal 2: start the coordinator

```
cd python
python coordinator_server.py
```

Leave it running. It shows everything that happens.

### 6. Terminals 3, 4 and 5: start the participants

Each participant asks a few questions. **Press Enter** to use the default answer, which is shown in `[brackets]`.

```
# Terminal 3: Participant A (Node.js)
cd nodejs
npm start
```

```
# Terminal 4: Participant B (Python)
cd python
python participant.py
```

```
# Terminal 5: Participant C (Java)
cd java
java -jar target/participant-c.jar
```

Each one prints `registered with the coordinator ... waiting for training tasks`.

### 7. Terminal 6: run a training job

```
cd python
python management_client.py
```

Then choose:

1. `1`: list the participants. You should see all 3.
2. `2`: create a job. Type `3` rounds, and press Enter for the initial weight.
3. `3`: start the job. Press Enter to use the job you just created.
4. `4`: show the result. Press Enter again.
5. `5`: show the training report from the log server. Press Enter again.

### 8. Result

Option `4` shows the job:

```
Status        : COMPLETED
Global weight : 20.0
```

Option `5` shows how much training happened and how much it improved the model:

```
Trainings done     : 9
Samples processed  : 27

--- job-1 (COMPLETED) - final global weight 20.0000
  Round   Before     After      Change     Participants
  1       0.0000     20.0000    +20.0000   3
  2       20.0000    20.0000    +0.0000    3
  3       20.0000    20.0000    +0.0000    3
  Improvement: 0.0000 -> 20.0000 (+20.0000) in 3 round(s)
  The last round did not change the global weight -> the model has converged.
```

- **Change** is how much a round moved the global weight. Round 1 does all the work here, and then the model stays the same, which means it has converged.
- The report also lists each participant: language, rounds trained, samples, training time, and **Avg update**, which is how far its local weight was from the global weight.

### 9. Stop everything

Press **Ctrl+C** in each terminal, or choose `0` in the CLI.

## Run on several computers

The steps above run everything on one computer. To run the server on one computer and the participants on others:

### 1. Server computer: start the log server and the coordinator

Use two terminals, both in the `python` folder:

```
python log_server.py --address 0.0.0.0:50052            # terminal 1
python coordinator_server.py --address 0.0.0.0:50051    # terminal 2
```

`0.0.0.0` means "accept connections from other computers". The coordinator prints the address to give to the others:

```
Other computers connect to 192.168.1.10:50051
```

### 2. Each participant computer

The participant does not ask for the server: like in a real deployment, the coordinator address is
configuration. Set it once in the terminal (use the server's IP), then start the participant as usual:

```
export COORDINATOR_ADDRESS=192.168.1.10:50051          # Linux / macOS
$env:COORDINATOR_ADDRESS = "192.168.1.10:50051"        # Windows PowerShell

npm start                              # Participant A
python participant.py                  # Participant B
java -jar target/participant-c.jar     # Participant C
```

(Or pass it as an option: `--coordinator 192.168.1.10:50051`, `--address ...` for Node.js.)

The participant finds its own network IP and registers it, so the coordinator can send it the training tasks.
Its logs go to the log server on the same computer as the coordinator (port 50052).

### 3. Management CLI (any computer)

```
cd python
python management_client.py 192.168.1.10:50051 192.168.1.10:50052
```

The first address is the coordinator, the second is the log server.

### Things to check

- All computers must be on the **same network** (for example the same Wi-Fi).
- **Windows Firewall:** the first time a program starts, Windows asks to allow network access. Click **Allow**
  on every computer (server and participants).
- To use a fixed port for a participant, add `--port 6001`.

## Run with GitHub Codespaces (each person in their own Codespace)

Every Codespace is a separate computer in the cloud, so they cannot reach each other directly.
**Tailscale** connects them into one private network: each Codespace gets an address like `100.x.x.x`.
Everything else (Python, Node.js, Java, Maven, Tailscale and the project's libraries) is installed
automatically when the Codespace is created (see `.devcontainer/`).

### 1. Once: create a Tailscale key (one person)

1. Create a free account at **tailscale.com**.
2. Go to **Settings → Keys → Generate auth key**. Turn on **Reusable** and **Ephemeral**, then copy the key.
3. In GitHub, open the repository: **Settings → Secrets and variables → Codespaces → New repository secret**.
   Name: `TS_AUTH_KEY`, value: the key. Now every Codespace of this repository can use it.

### 2. Everyone: open a Codespace

On the repository page: **Code → Codespaces → Create codespace on main**.
The first start takes a few minutes, because everything is installed automatically.

### 3. Everyone: join the Tailscale network

The **server** Codespace must use the name `server` (the participants find it by this name):

```
sudo tailscale up --auth-key=$TS_AUTH_KEY --hostname=server          # server Codespace
sudo tailscale up --auth-key=$TS_AUTH_KEY --hostname=participant1    # each participant (participant2, ...)
```

`tailscale status` lists everyone who has joined.

### 4. Server Codespace: start the log server and the coordinator

Two terminals, both in `phase2/python`:

```
python log_server.py --address 0.0.0.0:50052            # terminal 1
python coordinator_server.py --address 0.0.0.0:50051    # terminal 2
```

### 5. Teammates' Codespaces: start the participants

**Open a new terminal** (after joining Tailscale). It finds the server by itself and prints:

```
Federated learning: coordinator = 100.64.0.5:50051 (Tailscale machine "server")
```

Then start your participant. It does **not** ask for the server, like in a real deployment:

```
cd phase2/nodejs && npm start                                  # Participant A
cd phase2/python && python participant.py                      # Participant B
cd phase2/java && java -jar target/participant-c.jar           # Participant C
```

The participant registers its own Tailscale address, so the coordinator can send it the training tasks.
Its logs go to the log server on the server's Codespace.

If the line `Federated learning: coordinator = ...` does not appear, the server has not joined Tailscale
yet: start the server Codespace first, then open a new terminal.

### 6. Run a job (server Codespace)

```
cd phase2/python
python management_client.py
```

Then `1` (all participants should be listed with `100.x` addresses), `2`, `3`, `4`, `5`.

**Test this once before the presentation.** If a participant cannot register or is skipped, check
`tailscale status` in both Codespaces and `tailscale ping <hostname>` between them.

## Problems?

| Problem | Fix |
|---------|-----|
| `npm` or `node` is not recognized | Close and reopen the terminal (or VS Code) after installing Node.js |
| `python` is not recognized | On Windows try `py` instead of `python` |
| Coordinator says the port is already in use | Another coordinator is still running. Stop it with Ctrl+C, or close that terminal |
| A participant says `coordinator not reachable - retrying` | Start the coordinator (step 4). The participant connects by itself |
| `target/participant-c.jar` not found | Run `mvn -q package` in the `java` folder first (step 2) |
| `log server ... not reachable - training continues without logs` | Start the log server (step 4). Training still works without it, it just isn't logged |
| CLI option 5 shows `UNAVAILABLE` | The log server is not running (step 4) |
| On several computers: a participant is `skipped` or cannot register | Check that the server uses `0.0.0.0`, that all computers are on the same network, and that the firewall allows the programs |

## Folder structure

```
phase2/
├── proto/federated_learning.proto   the gRPC contract shared by all languages
├── python/                          coordinator, Participant B, the management CLI and the log server
├── nodejs/                          Participant A
└── java/                            Participant C
```
