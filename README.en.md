# Project Architecture

[中文](README.md) · [Skill](SKILL.md) · [Example](examples/stand/项目架构/team.json) · [Sidebar preview](examples/stand/preview.py) · [Tests](tests/test_skill.py) · [MIT license](LICENSE)

A Codex skill and a local Python CLI for projects that span multiple conversations. Record who looks up the data, who makes the call, and what needs another review when responsibilities change.

Imagine a folding stand that jams halfway through its travel. A drawing assistant checks the revision. A design specialist checks clearance over the full range of motion. A test specialist tries to reproduce the jam under the same load. The project lead reconciles the two findings and asks which test could distinguish a geometry issue from a fixture issue. Two reports citing the same measurement still count as one observation.

## Try it offline

Use Python 3.11 or later. The CLI uses only the standard library. The sample project and all records are fictional. The sample uses Chinese role names and terms. For an English project, change the names, decisions, deliverables and terms in the JSON file.

```sh
git clone https://github.com/ELE930/project-architecture.git
cd project-architecture
python -B scripts/team.py route "examples/stand/项目架构/team.json" "查一下转轴的图纸版次"
```

The question asks for a drawing revision. The suggested entry is the drawing assistant (`01.01`). Its parent, the design specialist (`01`), owns the answer. The result includes `sent: false`. To try the same example without typing a Chinese question, select the assistant by its index.

```sh
python -B scripts/team.py route "examples/stand/项目架构/team.json" --index 01.01
```

| Command | What it does |
| --- | --- |
| `plan` | Preview missing files, matches and conflicts. |
| `apply` | Create missing role cards and a Markdown directory. Preserve manual edits. |
| `verify` | Compare generated files and check reference paths. Optionally compare a separate thread inventory. |
| `route` | Suggest an entry and owner by role name, terms or index. Flag ambiguous assignments. |
| `compare` | Compare two manifests for the same project, tracing changes by stable role key. |
| `layout` | Preview titles and ordering from a separate inventory supplied with `--live`. |

## Build the example

```sh
python -B scripts/team.py plan "examples/stand/项目架构/team.json"
python -B scripts/team.py apply "examples/stand/项目架构/team.json"
python -B scripts/team.py verify "examples/stand/项目架构/team.json"
```

A fresh plan reports missing files. The example creates four role cards under `examples/stand/.codex/agents/` and a directory under `examples/stand/项目架构/`. Repeating the same apply skips matching files. Always run verify after applying. A referenced document can be missing even when the role files were created successfully. Checking that a path exists does not validate the evidence it contains.

## See a handoff change

```sh
python -B scripts/team.py compare "examples/stand/项目架构/team.json" --baseline examples/stand/baseline.json
python -B scripts/team.py route "examples/stand/项目架构/team.json" "找原始记录" --baseline examples/stand/baseline.json
python -B -m unittest discover -s tests -v
```

The records assistant moves from design to testing while keeping the key `records`. Passing the baseline lets the CLI flag a lookup that now has a different owner.

## Preview the conversation order

The [preview script](examples/stand/preview.py) pairs the five roles with fictional conversations in a temporary directory, runs `layout --live`, and removes the temporary files. It never connects to the desktop app.

```sh
python -B examples/stand/preview.py
python -B examples/stand/preview.py --extra
```

The first run marks the project lead’s manual title as `preserve` and suggests four adjacent moves. The second adds an unmatched conversation. Its ID, `demo-stand-extra`, appears in `unassigned`, and `adjacent_moves` is empty. Both runs report `executed: false`.

For a real project, obtain a separate, complete inventory from the host. Match conversations by project ID and thread ID. Keep real identifiers out of the example files.

## Use the skill in Codex

Copy `SKILL.md`, `agents/`, `references/` and `scripts/` together to `.agents/skills/project-architecture/` inside your target project. See the [Codex skills guide](https://developers.openai.com/codex/skills/).

> Use $project-architecture to map this project. Identify one owner for each recurring decision, name the evidence they need and give one example of a task that could be misrouted. Show the proposed changes before writing files.

Use a trusted manifest at `项目架构/team.json` in the target project. Review role definitions before applying them because they become project instructions. Keep real conversation IDs and business records private. This repository provides local checks and proposals. Your host handles messaging, thread creation, scheduling and approvals.

The [configuration contract](references/contract.md) and [handoff guide](references/operations.md) are in Chinese.

## License

This project uses the [MIT License](LICENSE). Keep the copyright and permission notices with copies or substantial portions of the software.
