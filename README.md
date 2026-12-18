# MedTech Intake Container

Evidence-first research pipeline for medical equipment. See `INTAKE_CONSTITUTION.md`,
`INTAKE_TECHNICAL_SPEC.md`, `AI_EXECUTOR_RULES.md`.

## Quick start (Sprint 0)

    docker compose up -d
    pip install -e ".[dev]"
    mt db migrate
    mt db health