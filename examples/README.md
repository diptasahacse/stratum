# Examples

## Try Stratum in two minutes

```bash
mkdir demo && cd demo && git init
python3 ../install.py . --tools all --hooks
alias stratum="python3 .stratum/bin/stratum.py"

stratum next                                    # what to do now
stratum route "checkout page e 500 error ashche"   # how an agent reads a request
stratum new vision "My product"                 # a document from its template
stratum check VIS-0001                          # what is missing before approval
stratum status && cat STATUS.md                 # project analytics
```

Approvals are interactive by design (`stratum approve <ID>` needs a real terminal), so try them yourself.

## Shortly: a complete small project

`examples/shortly/` builds a link shortener from vision to two merged pull requests with the real engine: constitution,
vision, persona, goal, capability, 2 requirements, 2 NFRs, an ADR, a service, a feature and a Banglish bug report,
with validations and PR bodies. The result is committed in `examples/shortly/project/` (with `.transcript/`, every
command's output in order); the documentation walks through it under "Example: a small project".

```bash
python3 examples/shortly/build_example.py /tmp/shortly
```

## Executable walkthroughs

The test suites are complete, runnable scenarios. Read them as examples:

| Scenario | Test |
|---|---|
| Vision → analysis → architecture spine, approvals, stale approvals, forged approvals | `tests/test_e2e.py::test_full_workflow` |
| Bugfix from a Banglish prompt → packet approval → spec validation → scope/deps checks → code validation → PR body | `tests/test_e2e.py::test_full_workflow` |
| Hotfix with an overdue postmortem | `tests/test_e2e.py::test_hotfix_postmortem_overdue` |
| PR-comment approvals with approver lists | `tests/test_e2e.py::test_pr_channel_and_approvers` |
| Registry with two service repositories: cross-repo traces, graph, impact, initiative, Backstage export | `tests/test_enterprise.py::test_registry_cross_repo_traces_graph_impact_initiative` |
| Quorum, approver groups, separation of duties, RFC period | `tests/test_enterprise.py::test_quorum_groups_separation_of_duties_and_rfc` |
| Breaking OpenAPI change blocked until an approved CR | `tests/test_enterprise.py::test_contract_breaking_change_needs_cr` |
| Tech radar and fitness functions | `tests/test_enterprise.py::test_tech_radar_and_fitness` |
| SLO error-budget freeze, audit export, metrics | `tests/test_enterprise.py::test_slo_budget_freeze_audit_metrics` |
| MCP server | `tests/test_enterprise.py::test_mcp_server` |
