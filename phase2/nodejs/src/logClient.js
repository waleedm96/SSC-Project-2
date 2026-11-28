// Client of the Log Service. Logs are sent in the background: a slow or stopped
// log server never blocks or breaks training - the participant just warns once.

const grpc = require("@grpc/grpc-js");
const { loadProto } = require("./coordinatorClient");

const SEND_TIMEOUT_MS = 2000;

class LogClient {
  constructor(address, { source, language = "Node.js", logger, proto = loadProto() }) {
    this.address = address;
    this._source = source;
    this._language = language;
    this._log = logger;
    this._stub = new proto.LogService(address, grpc.credentials.createInsecure());
    this._reachable = true;
    this._pending = new Set();
  }

  /** Sends one LogEntry, e.g. send("TRAINING_DONE", { job_id: "job-1", round: 1, ... }). Never throws. */
  send(event, fields = {}) {
    const entry = { source: this._source, language: this._language, event, timestamp_ms: Date.now(), ...fields };
    const sending = new Promise((resolve) => {
      this._stub.SendLog(entry, { deadline: new Date(Date.now() + SEND_TIMEOUT_MS) }, (err) => {
        if (err) {
          if (this._reachable) {   // warn once, not for every log line
            this._log.warn(`log server at ${this.address} not reachable - training continues without logs`);
          }
          this._reachable = false;
          return resolve(false);
        }
        if (!this._reachable) this._log.warn(`log server at ${this.address} reachable again`);
        this._reachable = true;
        return resolve(true);
      });
    });
    this._pending.add(sending);
    sending.finally(() => this._pending.delete(sending));
    return sending;
  }

  /** Waits for the logs that are still being sent, then closes the connection. */
  async close() {
    await Promise.allSettled([...this._pending]);
    this._stub.close();
  }
}

module.exports = { LogClient };
