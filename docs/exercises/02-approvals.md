# Exercise 2: Approval gate

**File:** `lab/controls/approvals.py`  
**Run:** `make ex2`

## Why it matters

Some actions are allowed but still deserve a person's judgment. An approval gate holds those actions until a reviewer signs off. The important details are:

- **The server decides what needs approval.** The model can't opt out.
- **The reviewer sees the real action**, taken from the stored request. A summary written by the model could be misleading.
- **An approval covers one exact action, once, for a limited time.**
- **The requester can't approve their own request.**

The gap between checking something and using it is called a time-of-check to time-of-use (TOCTOU) bug. Binding the approval to the exact arguments closes it.

## Statuses

`pending` becomes `approved` or `denied`. `approved` becomes `used` when consumed. A pending or approved request that runs out of time is `expired`.

## Steps

1. Store requests in a dict keyed by id. Use a dataclass for each record.
2. Implement `request` and `describe`.
3. Implement `decide`.
4. Implement `consume`.

Use `self.clock()` for the current time, because the tests replace it with a fake clock.

## Hints

<details><summary>Ids, copies, and comparisons</summary>

`secrets.token_urlsafe(16)` makes an id that is hard to guess.  
`copy.deepcopy` isolates stored data.  
`sha256_of` in `lab/models.py` gives one fingerprint for `(requester, tool, arguments)`.
</details>

## Check your understanding

- Why does the expiry start when the request is created rather than when it's approved? What would change if you chose the other way?
- If a transfer fails after its approval is used, should the approval come back? Look at how `lab/gateway.py` handles it.
- What happens to reviewers who see dozens of approval prompts a day, and how would you reduce that fatigue?
