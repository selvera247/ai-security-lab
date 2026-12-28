# Next steps

## Extensions

Pick one once the three exercises pass. Write a test that shows the problem first, then fix it.

- **Spending caps over time.** The policy limits each transfer. Several $500 transfers can still empty the account. Add a per-session total.
- **Loop protection.** Stop an agent that makes too many calls in a short window. This is the runaway-agent circuit breaker idea.
- **Log approvals.** Record which reviewer approved or denied each request in the audit log.
- **Real MCP.** Port the adapter to the official MCP Python SDK and connect it to a client.
- **Real model.** Swap the scripted agent for a model that chooses tools. Put an instruction in a transaction memo and show that the gateway still holds.
- **CI gate.** Once you've implemented the exercises, make their tests required in `.github/workflows/ci.yml`.

## Write it up

Add a section to the README in your own words:

1. The problem, in two or three sentences.
2. The output of `make demo`.
3. One design decision you made and the tradeoff behind it.
4. The limitations that remain.

## How this maps to AI security roles

| Exercise | Skill you'd use on the job |
|---|---|
| Permission proxy | Least-privilege design for agent tools |
| Approval gate | Human oversight of high-impact actions |
| Audit log | Monitoring, incident response, and evidence |
| Threat model | Reviewing a new AI feature before it launches |
