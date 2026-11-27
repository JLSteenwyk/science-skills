# science-skills

A collection of [Claude Code](https://docs.claude.com/en/docs/claude-code) skills for scientific work.

## Skills

| Skill | Description |
|---|---|
| [scientific-writing](scientific-writing/SKILL.md) | Write, edit, or review scientific prose in a precise, measured academic voice free of AI writing tells. |

## Installation

Clone the repository and copy (or symlink) the skill directories into your Claude Code skills folder.

```bash
git clone https://github.com/JLSteenwyk/science-skills.git
# personal skills, available in every project
cp -r science-skills/scientific-writing ~/.claude/skills/
# or project skills, available only in one repository
cp -r science-skills/scientific-writing /path/to/project/.claude/skills/
```

Claude loads a skill automatically when a task matches its description, or you can invoke it directly with `/scientific-writing`.
