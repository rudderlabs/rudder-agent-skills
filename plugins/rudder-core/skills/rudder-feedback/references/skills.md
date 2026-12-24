# RudderStack skills

The skills of the `rudder-agent-skills` collection, this one included.

## A problem to report

- A skill names a command, a flag, a tool, a field or a link that does not exist.
- A skill states a fact that the tool contradicts.
- A step of a skill cannot pass, with the tool at the version that the skill names.
- Two skills contradict each other.
- A skill loaded for a request that it does not cover, and sent you the wrong way.

## Not a problem to report

- A claim about a skill that the installed copy of the skill does not confirm. Read the skill first. If it says something different, the user's copy can be old: tell them, and report nothing.
- A failure of the tool that the skill drives: use the reference of that tool.
- A step that you skipped or changed.

## Evidence

- Version: the `version` in the plugin's `.claude-plugin/plugin.json`, when you can read it. First line: `Skill <skill name> (<plugin> <version>): ...`.
- `Tried:` the section or step of the skill, and the command or tool that it names.
- `Result:` what the tool did in place of what the skill says.
- `Where:` add how the skill was installed, when you know it: a plugin, the Skills CLI or a copy.
- With `submit_feedback`: `category: documentation_issue`. Leave `tool_name` out.

## Public issues

`https://github.com/rudderlabs/rudder-agent-skills/issues/new?template=bug.md`
