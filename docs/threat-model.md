# Threat model

A threat model is a short description of what you're protecting, who might abuse it, and what stops them. Security engineers usually write one before building anything.

## The system

A budgeting assistant acts for a user. It can read balances, sort transactions into categories, send money, and delete records. Assume it reads untrusted text, such as a transaction memo or an email, and that this text can change what it decides to do.

## Assets

- The money in the ledger
- Account numbers and transaction history
- The record of what the agent did

## Key assumption

**The model's output is untrusted.** Whether a harmful call comes from an injected instruction or an honest mistake, the system should stop it. So the controls sit outside the model, in code the model can't edit or skip.

## Trust boundaries

1. **Agent to gateway.** Tool names and arguments come from the model. The caller's identity (`Actor`) is fixed by the session and is never taken from the model's output.
2. **Reviewer to approval gate.** Only a listed reviewer can approve. The agent has no tool that does this.
3. **Gateway to tools.** The tools themselves don't check permissions, so every path to them must go through the gateway.

## Threats and controls

| Threat | Example | Control |
|---|---|---|
| The agent uses a tool it shouldn't have | Calls `export_all_accounts` | 1. Permission proxy denies unlisted tools |
| The agent uses an allowed tool with harmful inputs | Transfers $4,000, or pays a stranger | 1. Argument limits |
| A tool definition changes after review | A new parameter appears | 1. Pinned schema hashes |
| A risky but permitted action happens unreviewed | A $120 transfer | 2. Approval gate |
| The agent approves itself or alters an approved action | Changes the amount after approval | 2. Separate reviewer and bound, single-use approvals |
| Nobody can tell what happened, or the record is altered | An entry is edited after an incident | 3. Hash-chained, HMAC-protected audit log |
| Logs leak sensitive data | Account numbers stored in plain text | 3. Redaction |

## Out of scope for this lab

- Authenticating real users. `Actor` is created by the test code.
- Concurrency, networking, and storage that survives restarts (apart from the audit log).
- Protecting the audit key in a key-management service.
- Many small transfers that add up under a per-call limit. You'll find this as an extension in `next-steps.md`.

## Your turn

Before you start coding, write down two more ways the assistant could cause harm. For each one, decide which control would stop it, or what new control you'd need.
