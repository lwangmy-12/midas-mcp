# Analysis Runner Skill

Use this skill when the user wants to run analysis on an existing MIDAS model and get results.

## Trigger phrases
- "run analysis"
- "analyze the model"
- "get results"
- "check reactions / displacements"
- "运行分析" / "查看结果"

## Workflow

```
1. analysis_run           — run linear static
2. result_reactions       — get support reactions (if model has supports)
3. result_displacements   — get node displacements
```

## Interpreting results

**Reactions:** Sum of vertical reactions should equal total applied load (equilibrium check).  
**Displacements:** Mid-span deflection for a simply-supported beam under self-weight:
  δ = 5wL⁴ / (384EI)  
  If computed value is much larger, check boundary conditions or section properties.

## Error guidance

| Error | Likely cause |
|-------|-------------|
| "model must have nodes and elements" | No geometry defined yet — model first |
| "analysis must be run first" | Call analysis_run before result_* tools |
| Large displacements (>L/100) | Wrong units, missing supports, or zero section |
