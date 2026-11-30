---
status: new
---

# Hysteresis

!!! abstract "Summary"

    Wraps another condition and delays its result. Matches only after the nested condition has matched for `match_after` seconds and stops matching after it has not matched for `unmatch_after` seconds.

## Example

``` yaml
rules:
  # Match when Firefox has been running for 10 minutes
  - name: "Firefox is running for 10 minutes"
    conditions:
      hysteresis:
        match_after: 600
        nested_condition:
          process:
            name: "firefox" #(1)!
            exists: true
    actions:
      - run: "echo Firefox is running for 10 minutes"
```

1. Consider using `contains` or `regex` matching for different platforms.

More examples:

``` yaml
# Keep matching for 30 seconds after Firefox has been closed
- hysteresis:
    unmatch_after: 30
    nested_condition:
      process:
        name: "firefox"
        exists: true

# Match once Firefox has been running for 10 minutes and keep matching until it has been gone for 30 seconds
- hysteresis:
    match_after: 600
    unmatch_after: 30
    nested_condition:
      process:
        name: "firefox"
        exists: true
```

## How it works

Without a hysteresis condition, the rule from the first example would match the moment Firefox starts. The hysteresis condition delays this: It only passes on the result of the nested condition once it has been stable for a while.

=== "Only match_after"

    ``` yaml
    match_after: 600
    ```

    The rule matches once Firefox has been running for 10 minutes. If Firefox is closed before that, the wait starts over. As soon as Firefox is closed after the rule matched, it stops matching.

    ``` mermaid
    flowchart LR
        A[Firefox starts] --> B[Firefox runs for 10 minutes] --> C[Rule matches]
    ```

=== "Only unmatch_after"

    ``` yaml
    unmatch_after: 30
    ```

    The rule matches the moment Firefox starts. If Firefox is closed, the rule keeps matching until Firefox has been gone for 30 seconds. If it is started again within that time, the rule keeps matching without interruption.

    ``` mermaid
    flowchart LR
        A[Firefox starts] --> B[Rule matches] --> C[Firefox is closed] --> D[Firefox is gone for 30 seconds] --> E[Rule stops matching]
    ```

=== "Both"

    ``` yaml
    match_after: 600
    unmatch_after: 30
    ```

    The rule matches once Firefox has been running for 10 minutes and stops matching after Firefox has been gone for 30 seconds. Short interruptions in between neither start the rule too early nor end it too soon.

    ``` mermaid
    flowchart LR
        A[Firefox starts] --> B[Firefox runs for 10 minutes] --> C[Rule matches] --> D[Firefox is closed] --> E[Firefox is gone for 30 seconds] --> F[Rule stops matching]
    ```

## Options

At least one of `match_after` and `unmatch_after` is required.

| Option             | Default  | Description                                                                                                                                  |
| ------------------ | -------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| `nested_condition` | required | The condition whose result is delayed, e.g. a [process](process.md) or a [logical condition](logical.md).                                    |
| `match_after`      | none     | Seconds the nested condition has to match without interruption before this condition matches. Without it, the condition matches immediately. |
| `unmatch_after`    | none     | Seconds the nested condition has to not match without interruption before this condition stops matching. Without it, it stops immediately.   |

Both values are seconds and have to be non-negative and finite. `0` behaves like an omitted option.

## Details

- The nested condition is evaluated on every evaluation.
- The state only exists in memory. After a restart, all waiting times start from zero.
- With `--once`, there is only one evaluation, so a `match_after` greater than zero can never match.
- Use `--log-level DEBUG` to see how long the nested condition has matched or not matched.

### Position in the condition tree

A hysteresis condition remembers the time between evaluations. It has to be evaluated every time for correct results. [`and` and `or`](logical.md) stop at the first decisive result and skip the remaining conditions.

Therefore, a hysteresis condition is only allowed:

-   at the `conditions` root

    ``` yaml
    conditions:
      hysteresis: ...
    ```

-   below `not` or another `hysteresis`

    ``` yaml
    conditions:
      not:
        hysteresis: ...
    ```

-   as the first entry of `and` or `or`

    ``` yaml
    conditions:
      and:
        - hysteresis: ...
    ```

Invalid example:

``` yaml
# Invalid: the datetime condition might end the evaluation before the hysteresis condition is reached
conditions:
  and:
    - datetime:
        weekday: ["Saturday"]
    - hysteresis:
        match_after: 600
        nested_condition:
          process:
            name: "firefox"
            exists: true
```

An invalid position is reported when the policy is validated.

!!! warning

    Validation does not cover rules matching before other rules, so a hysteresis condition might still be skipped in practice.

    ``` yaml
    # Valid, but the hysteresis condition is skipped while the first rule matches
    rules:
      - name: "VLC is running"
        conditions:
          process:
            name: "vlc"
            exists: true
        actions:
          - run: "echo VLC is running"
      - name: "Firefox is running for 10 minutes"
        conditions:
          hysteresis:
            match_after: 600
            nested_condition:
              process:
                name: "firefox"
                exists: true
        actions:
          - run: "echo Firefox is running for 10 minutes"
    ```

## Related

<div class="grid cards" markdown>

--8<-- "related_grid.md:sub1_policy_evaluation"

--8<-- "related_grid.md:sub1_actions"

--8<-- "related_grid.md:sub1_trust"

</div>
