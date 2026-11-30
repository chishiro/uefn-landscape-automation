from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parents[1]/'src'))
import agent_ops
def test_phase35_e2e_h():
    cli=Path(__file__).parents[1]/'src'/'landscape_tool.py'; text=cli.read_text(encoding='utf-8')
    names={'audit':'phase35_audit','suitability':'phase35_suitability','seam':'phase35_seam','seed-search':'phase35_seed_search','health':'phase35_health','replace-asset':'phase35_replace_asset','incremental-pcg':'phase35_incremental_pcg'}
    assert all(k in text for k in names) and all(v in agent_ops.AGENT_OPERATIONS for v in names.values())
    docs='\n'.join((Path(__file__).parents[1]/p).read_text(encoding='utf-8') for p in ['skills/landscape-automation/SKILL.md','docs/AGENT_SKILLS.md'])
    assert all(k in docs for k in names)
