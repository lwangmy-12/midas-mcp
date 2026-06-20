# Steel Composite Bridge Superstructure Skill

Use this skill when the user wants to model the superstructure of a straight or curved steel composite girder bridge (钢板组合梁桥上部结构).

## Trigger phrases
- "model a steel composite bridge"
- "create a composite girder bridge"
- "steel plate girder bridge"
- "钢板组合梁" / "组合梁桥" / "建桥上部结构"

## Bridge type scope

This skill covers **single-span or multi-span** straight or horizontally curved bridges with:
- **Steel plate girder** (welded I-girder) composite with a **concrete deck slab**
- One girder line modeled as a spine/line element (simplified analysis)
- MIDAS `SECTTYPE=COMPOSITE, SHAPE=I` section

---

## Information to collect from user

| Parameter | Default / example |
|-----------|-------------------|
| Span length(s) | e.g. 40 m single span, or [35, 50, 35] m three-span |
| Number of girders | 1 (spine model) |
| Web height Hw | 1.5 m |
| Web thickness Tw | 0.016 m |
| Top flange B1 × TF1 | 0.4 × 0.02 m |
| Bottom flange B2 × TF2 | 0.5 × 0.025 m |
| Effective slab width Bc | 2.5 m |
| Slab thickness tc | 0.25 m |
| Haunch height Hh | 0 m |
| Steel grade | Q345 / A709-50W (for material) |
| Modular ratio Es/Ec | 7.0 (short-term) |
| Boundary conditions | pin at start, roller at end (simply supported) |
| Load cases | Dead (self-weight) + optional live load |

---

## Tool call sequence (single span, spine model)

```
Step 1 — Materials
  material_create  id=1  name="Q345"   type="STEEL"
  material_create  id=2  name="C30"    type="CONC"

Step 2 — Composite section
  section_create_composite  id=1  name="G1"
      Hw=1.5  Tw=0.016  B1=0.4  TF1=0.02  B2=0.5  TF2=0.025
      Bc=2.5  tc=0.25   Hh=0    EsEc=7.0

Step 3 — Nodes  (straight span along X-axis, n+1 nodes for n elements)
  Divide span into segments (minimum 10, recommend 20 for smooth moment diagram)
  node_create  nodes=[{id:1,x:0,y:0,z:0}, {id:2,x:2,y:0,z:0}, ... {id:21,x:40,y:0,z:0}]

Step 4 — Elements  (BEAM elements)
  element_create  elements=[
      {id:1, type:"BEAM", node_i:1, node_j:2, material:1, section:1},
      ...
      {id:20, type:"BEAM", node_i:20, node_j:21, material:1, section:1}
  ]

Step 5 — Boundary conditions
  boundary_support  supports=[
      {node_id:1,  constraint:"pin"},
      {node_id:21, constraint:"roller"}
  ]

Step 6 — Load cases
  loadcase_create  cases=[{id:1, name:"Dead", type:"D"}]

Step 7 — Self-weight
  load_selfweight  loadcase_name="Dead"  factor=-1.0

Step 8 — Analysis
  analysis_run

Step 9 — Results
  result_reactions
  result_displacements
```

---

## Multi-span extension

For a three-span bridge [L1, L2, L3]:
- Nodes: cumulative X positions at [0, L1, L1+L2, L1+L2+L3]
- Interior piers: `constraint="pin"` (or custom if bearing type differs)
- Exterior abutments: pin + roller as usual
- Create separate elements per span; reuse same section if constant depth

---

## Curved bridge (horizontal curve)

For a horizontally curved spine model:
- Compute node (X, Y) coordinates along the arc: `X = R·sin(θ)`, `Y = R·(1-cos(θ))`
- Z = 0 for constant grade; add elevation profile if needed
- Element type: BEAM (6 DOF; warping/torsion becomes important)
- Consider setting `USE_WARPING_EFFECT=true` in section for tight curves (R < 200 m)
- Boundary: pin + roller on curved chord; match actual bearing orientation

---

## Typical dimensions (reference, not prescriptive)

| Span (m) | Hw (m) | B-flange (m) | Slab t (m) |
|----------|--------|--------------|------------|
| 30–40    | 1.2–1.6 | 0.35–0.45   | 0.22–0.25 |
| 40–60    | 1.6–2.2 | 0.45–0.55   | 0.25–0.30 |
| 60–80    | 2.0–2.8 | 0.55–0.65   | 0.25–0.30 |

---

## Post-analysis checks

1. **Equilibrium**: sum of vertical reactions = self-weight of girder + slab  
   `W ≈ (Hw·Tw + B1·TF1 + B2·TF2)·L·ρ_steel + Bc·tc·L·ρ_conc`  
   (ρ_steel ≈ 78.5 kN/m³, ρ_conc ≈ 25 kN/m³)

2. **Mid-span deflection** (simply supported, UDL):  
   `δ = 5wL⁴/(384EI)` — if MIDAS result >> this, check unit system or section properties

3. **Depth-to-span ratio**: Hw/L ≈ 1/20–1/25 is typical for composite girders

---

## Notes

- Material ID assigned to elements should be the **steel** material (the composite section carries its own concrete slab properties via MATL_ELAST=EsEc ratio)
- For preliminary design, spine model is sufficient; for deck design use grillage or 3D shell model
- This skill does NOT model stud connectors, staged construction, or shrinkage — those are Phase 5+ features
