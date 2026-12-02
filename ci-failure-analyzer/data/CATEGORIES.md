# Failure categories

Every failed build gets exactly one category: the **root cause**, not the last symptom.

| Category | Meaning | Typical signals |
|---|---|---|
| compile_error | Code does not compile or type-check | `cannot find symbol`, `error TS2322`, `COMPILATION ERROR` |
| test_failure | Code builds, but a test fails | `Tests run: ... Failures:`, `FAILED tests/...`, `expected ... but was` |
| dependency_error | A dependency doesn't exist or versions conflict | `Could not find artifact`, `ERESOLVE` |
| out_of_memory | A process ran out of memory | `OutOfMemoryError`, `Killed`, exit code 137 |
| timeout | A step or the whole build exceeded its time limit | `Build timed out`, `Cancelling nested steps due to timeout` |
| credentials_error | Authentication or authorization failed | `Authentication failed`, `unauthorized`, `Access denied` |
| network_error | A host couldn't be reached at all | `Could not resolve host`, `connection refused` |
| infrastructure_error | The build environment itself failed (the agent, its disk, its Docker daemon), not the code, its dependencies, or a remote service | `Runner lost communication`, `agent went offline`, `No space left on device`, `Cannot connect to the Docker daemon` |

## Tie-break rules

1. If a host can't be reached while downloading a dependency, it's **network_error**, not dependency_error. The dependency may exist; we just couldn't get to it.
2. Exit code 137 counts as **out_of_memory** unless the log shows the build was aborted for a timeout.
3. `[ERROR]` lines that say "ignoring" are not causes.
4. If the unreachable thing runs on the agent itself (Docker daemon, local socket), it's infrastructure_error. If it's a remote host, it's network_error.
5. "No space left on device" is always infrastructure_error, whatever step it happens in.
