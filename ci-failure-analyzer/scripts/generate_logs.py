"""Generate synthetic failed Jenkins build logs plus ground-truth labels.

Each log = realistic header + lots of noise + one real failure + footer.
The labels file is the "answer key" we will evaluate the analyzer against.
"""
import json
import random
from pathlib import Path

random.seed(42)  # same "random" output every run -> reproducible dataset

ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = ROOT / "data" / "logs"
LABELS_FILE = ROOT / "data" / "labels.jsonl"

# Lines that appear in every build but say nothing about the failure.
NOISE = [
    "[INFO] Downloading from nexus: https://nexus.acme.internal/repository/maven-public/org/apache/commons/commons-lang3/3.12.0/commons-lang3-3.12.0.pom",
    "[INFO] Downloaded from nexus: https://nexus.acme.internal/repository/maven-public/com/google/guava/guava/32.1.2-jre/guava-32.1.2-jre.jar (3.0 MB at 12 MB/s)",
    "[INFO] --- maven-resources-plugin:3.3.1:resources (default-resources) ---",
    "[INFO] Copying 4 resources",
    "[INFO] Nothing to compile - all classes are up to date",
    "[WARNING] The requested profile \"ci\" could not be activated because it does not exist.",
    "[WARNING] Parameter 'localRepository' is deprecated",
    "[Pipeline] sh",
    "[Pipeline] }",
    "[Pipeline] // stage",
    "[Pipeline] { (Build)",
    "+ echo 'Running stage'",
    "npm WARN deprecated inflight@1.0.6: This module is not supported",
    "added 1243 packages, and audited 1244 packages in 38s",
]

HEADER = [
    "Started by an SCM change",
    "Running on agent-{agent} in /var/jenkins/workspace/{job}",
    "[Pipeline] Start of Pipeline",
    "[Pipeline] node",
    " > git fetch --tags --force --progress -- https://git.acme.internal/platform/{job}.git",
    "Checking out Revision 9f3c2a1e7b {branch}",
    "Commit message: \"{commit}\"",
]

FOOTER = [
    "[Pipeline] // stage",
    "[Pipeline] stage",
    "[Pipeline] { (Declarative: Post Actions)",
    "[Pipeline] cleanWs",
    "[WS-CLEANUP] Deleting project workspace...",
    "[Pipeline] End of Pipeline",
    "Finished: FAILURE",
]

# The actual failures. key_line = the single most important line a human
# would point at. category = what we expect the analyzer to answer.
SCENARIOS = [
    {"category": "compile_error", "job": "payments-service", "post_noise": True, "lines": [
        "[ERROR] COMPILATION ERROR :",
        "[ERROR] /src/main/java/com/acme/payments/PaymentService.java:[42,17] cannot find symbol",
        "[ERROR]   symbol:   method validateAmount(java.math.BigDecimal)",
        "[ERROR]   location: class com.acme.payments.PaymentService",
        "[INFO] BUILD FAILURE",
    ], "key_line": "[ERROR] /src/main/java/com/acme/payments/PaymentService.java:[42,17] cannot find symbol"},
    {"category": "compile_error", "job": "web-portal", "lines": [
        "> tsc --noEmit",
        "src/api/client.ts(18,5): error TS2322: Type 'string' is not assignable to type 'number'.",
        "Found 1 error in src/api/client.ts:18",
        "script returned exit code 2",
    ], "key_line": "src/api/client.ts(18,5): error TS2322: Type 'string' is not assignable to type 'number'."},
    {"category": "test_failure", "job": "payments-service", "lines": [
        "[ERROR] Tests run: 48, Failures: 1, Errors: 0, Skipped: 2",
        "[ERROR] Failures:",
        "[ERROR]   PaymentServiceTest.shouldRejectNegativeAmount:57 expected:<400> but was:<200>",
        "[ERROR] There are test failures.",
        "[INFO] BUILD FAILURE",
    ], "key_line": "[ERROR]   PaymentServiceTest.shouldRejectNegativeAmount:57 expected:<400> but was:<200>"},
    {"category": "test_failure", "job": "orders-api", "lines": [
        "============================= FAILURES =============================",
        "_________________________ test_create_order ________________________",
        ">       assert response.status_code == 201",
        "E       assert 500 == 201",
        "FAILED tests/test_orders.py::test_create_order - assert 500 == 201",
        "=================== 1 failed, 63 passed in 12.41s ===================",
        "script returned exit code 1",
    ], "key_line": "FAILED tests/test_orders.py::test_create_order - assert 500 == 201"},
    {"category": "dependency_error", "job": "payments-service", "lines": [
        "[ERROR] Failed to execute goal on project payments-service: Could not resolve dependencies for project com.acme:payments-service:jar:1.4.2",
        "[ERROR] Could not find artifact com.acme:shared-utils:jar:2.1.0 in nexus (https://nexus.acme.internal/repository/maven-public/)",
        "[INFO] BUILD FAILURE",
    ], "key_line": "[ERROR] Could not find artifact com.acme:shared-utils:jar:2.1.0 in nexus (https://nexus.acme.internal/repository/maven-public/)"},
    {"category": "dependency_error", "job": "web-portal", "lines": [
        "npm ERR! code ERESOLVE",
        "npm ERR! ERESOLVE unable to resolve dependency tree",
        "npm ERR! Found: react@18.2.0",
        "npm ERR! Could not resolve dependency: peer react@\"^17.0.0\" from react-datepicker@4.8.0",
        "script returned exit code 1",
    ], "key_line": "npm ERR! Could not resolve dependency: peer react@\"^17.0.0\" from react-datepicker@4.8.0"},
    {"category": "out_of_memory", "job": "reporting-engine", "lines": [
        "[INFO] Running com.acme.reports.LargeExportTest",
        "Exception in thread \"main\" java.lang.OutOfMemoryError: Java heap space",
        "\tat java.base/java.util.Arrays.copyOf(Arrays.java:3512)",
        "\tat com.acme.reports.ExportBuffer.grow(ExportBuffer.java:88)",
        "[ERROR] The forked VM terminated without properly saying goodbye. VM crash or System.exit called?",
    ], "key_line": "Exception in thread \"main\" java.lang.OutOfMemoryError: Java heap space"},
    {"category": "out_of_memory", "job": "web-portal", "post_noise": True, "lines": [
        "> webpack --mode production",
        "/bin/sh: line 1:  4312 Killed                  npm run build",
        "script returned exit code 137",
    ], "key_line": "script returned exit code 137"},
    {"category": "timeout", "job": "orders-api", "lines": [
        "+ ./run-integration-tests.sh",
        "Waiting for test environment to become ready...",
        "Timeout has been exceeded",
        "Cancelling nested steps due to timeout",
        "Sending interrupt signal to process",
    ], "key_line": "Cancelling nested steps due to timeout"},
    {"category": "timeout", "job": "reporting-engine", "lines": [
        "[INFO] Running com.acme.reports.ArchiveIT",
        "Build timed out (after 60 minutes). Marking the build as aborted.",
        "Build was aborted",
    ], "key_line": "Build timed out (after 60 minutes). Marking the build as aborted."},
    {"category": "credentials_error", "job": "orders-api", "lines": [
        " > git fetch --tags --force --progress -- https://git.acme.internal/platform/shared-config.git",
        "remote: HTTP Basic: Access denied",
        "fatal: Authentication failed for 'https://git.acme.internal/platform/shared-config.git/'",
        "ERROR: Error fetching remote repo 'origin'",
    ], "key_line": "fatal: Authentication failed for 'https://git.acme.internal/platform/shared-config.git/'"},
    {"category": "credentials_error", "job": "payments-service", "lines": [
        "+ docker push registry.acme.internal/payments-service:1.4.2",
        "The push refers to repository [registry.acme.internal/payments-service]",
        "unauthorized: authentication required",
        "script returned exit code 1",
    ], "key_line": "unauthorized: authentication required"},
    {"category": "network_error", "job": "reporting-engine", "lines": [
        "+ curl -fsSL https://artifacts.acme.internal/tools/report-cli-2.3.tar.gz -o report-cli.tar.gz",
        "curl: (6) Could not resolve host: artifacts.acme.internal",
        "script returned exit code 6",
    ], "key_line": "curl: (6) Could not resolve host: artifacts.acme.internal"},
    {"category": "network_error", "job": "web-portal", "lines": [
        "+ docker pull registry.acme.internal/base/node:20",
        "Error response from daemon: Get \"https://registry.acme.internal/v2/\": dial tcp 10.0.4.12:443: connect: connection refused",
        "script returned exit code 1",
    ], "key_line": "Error response from daemon: Get \"https://registry.acme.internal/v2/\": dial tcp 10.0.4.12:443: connect: connection refused"},
    # A tricky one: a harmless [ERROR] appears early, the real cause comes later.
    {"category": "test_failure", "job": "orders-api", "post_noise": True, "red_herring": [
        "[ERROR] Failed to send build metrics to statsd.acme.internal:8125, ignoring",
    ], "lines": [
        "FAILED tests/test_refunds.py::test_partial_refund - KeyError: 'refund_id'",
        "=================== 1 failed, 71 passed in 15.02s ===================",
        "script returned exit code 1",
    ], "key_line": "FAILED tests/test_refunds.py::test_partial_refund - KeyError: 'refund_id'"},
    {"category": "infrastructure_error", "job": "reporting-engine", "lines": [
        "+ tar -czf build-artifacts.tar.gz target/",
        "tar: build-artifacts.tar.gz: Cannot write: No space left on device",
        "tar: Error is not recoverable: exiting now",
        "script returned exit code 2",
    ], "key_line": "tar: build-artifacts.tar.gz: Cannot write: No space left on device"},
    {"category": "infrastructure_error", "job": "payments-service", "lines": [
        "[INFO] Building payments-service",
        "Agent went offline during the build",
        "java.nio.channels.ClosedChannelException",
        "ERROR: Unable to continue execution on the disconnected agent",
    ], "key_line": "Agent went offline during the build"},
]


def noise(n_min, n_max):
    return [random.choice(NOISE) for _ in range(random.randint(n_min, n_max))]


def build_log(scenario):
    fields = {
        "agent": random.randint(1, 12),
        "job": scenario["job"],
        "branch": random.choice(["(refs/remotes/origin/main)", "(refs/remotes/origin/feature/refunds)"]),
        "commit": random.choice(["Fix rounding in totals", "Bump dependencies", "Add export endpoint"]),
    }
    lines = [line.format(**fields) for line in HEADER]
    lines += noise(40, 120)
    lines += scenario.get("red_herring", [])
    lines += noise(20, 60)
    lines += scenario["lines"]
    if scenario.get("post_noise", False):
        lines += noise(80, 150)
    lines += FOOTER
    return "\n".join(lines) + "\n"


def main():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with LABELS_FILE.open("w") as labels:
        for i, scenario in enumerate(SCENARIOS, start=1):
            name = f"log_{i:02d}.txt"
            (LOG_DIR / name).write_text(build_log(scenario))
            label = {"file": name, "category": scenario["category"], "key_line": scenario["key_line"]}
            labels.write(json.dumps(label) + "\n")
    print(f"Wrote {len(SCENARIOS)} logs to {LOG_DIR} and labels to {LABELS_FILE}")


if __name__ == "__main__":
    main()
