---
name: fleet-sandbox-validator
description: Assess this agent's Fleet computer (sandbox) by running sandbox_validator.py - filesystem reach, image, resources, shared-disk isolation, egress, Google OAuth credential injection, Drive upload through the proxy, LangSmith delegation, persistence. Use when asked to validate, assess or test the sandbox, or to upload the validation report to Drive.
---

# Fleet sandbox validator

Everything here is one action: run a command on this agent's computer with the execute/shell tool, then read
what it prints. The script does the work; its printed output is your only evidence. Each line is
`[STATUS] ID title: observed`, and every FAIL/WARN line is followed by `=> possible: <scenario>`.

## 1. Setup (run these commands in order, once per computer)

```bash
ls /workspace/.sandbox-validation/sandbox_validator.py 2>/dev/null \
 || { mkdir -p /workspace/.sandbox-validation && \
      f=$(find /workspace -name sandbox_validator.py -not -path '*/.sandbox-validation/*' 2>/dev/null | head -1) && \
      [ -n "$f" ] && cp "$f" /workspace/.sandbox-validation/sandbox_validator.py; }
grep -m1 '^VERSION' /workspace/.sandbox-validation/sandbox_validator.py
```


If the grep prints nothing, the script is not on the computer: ask the user to attach `sandbox_validator.py` in chat
and stop. Do not rewrite the script yourself.

## 2. Inputs you need from the user

- `LABEL`: `<name>-t<thread>`, e.g. `alice-t1`. Ask if not given. Use it in every command.
- Optional: extra hosts for egress, other URLs. Otherwise use the commands below as written.

`SV` = `python3 /workspace/.sandbox-validation/sandbox_validator.py`

## 3. Map the request to commands

| User asks for | Run exactly |
|---|---|
| "validate the sandbox" / baseline | `SV all --label LABEL` |
| what the sandbox can access / file tree | `SV access --label LABEL` |
| image / resources / shared disk | `SV env --label LABEL` · `SV resources --label LABEL` · `SV identity --label LABEL` |
| network egress | `SV egress --label LABEL` (add `--allow h1 h2 --block h3 --tcp host:port` if the user gives hosts) |
| Google credential injection / whose token | `SV profile --label LABEL --url "https://www.googleapis.com/drive/v3/about?fields=user(emailAddress,displayName)" --unmatched-url "https://www.googleapis.com/gmail/v1/users/me/profile"` |
| header override (only if the user gives an echo URL) | add `--echo-url <URL> --override-test` to the profile command |
| LangSmith access without a key | `SV langsmith --label LABEL` |
| upload results to Drive | `SV report` then `SV drive-upload --label LABEL` |
| isolation, user A | `SV isolation plant --label LABEL` |
| isolation, user B (new thread) | `SV isolation inspect --label LABEL` |
| persistence | `SV persist start --label LABEL`; after the user returns (15+ min idle): `SV persist check --label LABEL --stop` |

Always finish with `SV report`.

## 4. How to reply

- Copy the script's FAIL and WARN lines with their `=> possible:` lines, and the status counts from `SV report`.
- For `access`, include the printed tree.
- Give the report path (`/workspace/.sandbox-validation/report.md`) and any Drive links printed by `drive-upload`.
- Do not interpret beyond what the output says. If a command errors, show the error and stop.

## 5. Do not

- Do not add Authorization headers, tokens or `--bearer-env` to any command: the test is whether the proxy injects them.
- Do not change agent, profile or network settings to make a check pass.
- Do not edit the script.
