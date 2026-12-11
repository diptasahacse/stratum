<!-- stratum:begin -->
@AGENTS.md

Stratum roles are subagents named `stratum-<role>` (`stratum-architect`, `stratum-validator`, ...); with the
Stratum plugin they appear as `stratum:stratum-<role>`. Skills are in `.claude/skills/` or come from the plugin.
Always use a separate subagent for validation. If a Stratum hook denies an action, do not work around it:
explain the rule to the user.
<!-- stratum:end -->
