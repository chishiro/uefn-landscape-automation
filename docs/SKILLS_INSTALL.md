# Skill installation

Run these commands from the repository root to copy the local skill into the
standard Claude Code and Codex skill locations:

```powershell
$skillSource = (Resolve-Path 'skills/landscape-automation').Path
$claudeSkillDir = Join-Path $env:USERPROFILE '.claude\skills\landscape-automation'
New-Item -ItemType Directory -Force -Path $claudeSkillDir | Out-Null
Copy-Item -Path (Join-Path $skillSource '*') -Destination $claudeSkillDir -Recurse -Force

$codexSkillDir = Join-Path $env:USERPROFILE '.codex\skills\landscape-automation'
New-Item -ItemType Directory -Force -Path $codexSkillDir | Out-Null
Copy-Item -Path (Join-Path $skillSource '*') -Destination $codexSkillDir -Recurse -Force
```

The assistant did not install anything. These commands copy local skill files
only; they do not connect to UEFN or publish content.

Verify each named CLI command from the repository root:

```powershell
python src/landscape_tool.py generate --help
python src/landscape_tool.py validate --help
python src/landscape_tool.py batch-edit --help
python src/landscape_tool.py pipeline --help
python src/landscape_tool.py query --help
python src/landscape_tool.py export-uefn --help
python src/landscape_tool.py agent-op --help
python src/landscape_tool.py preview-3d --help
```
