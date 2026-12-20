# Setup questionnaire — configure the factory once

Use this questionnaire only when the workspace has persistent settings that need to be collected. Skip it when there is nothing meaningful to configure or when a few settings can be established conversationally.

Answers become canonical references in `_shared/`. Future runs read these references rather than asking for the same persistent information again.

## 1. Persistent configuration

Identify settings that apply across runs.

1. Who is this workspace for, and what should a finished deliverable look like?
   (Usually becomes `_shared/definition-of-done.md`.)

2. Voice and tone: provide examples of past work that sound right and, if useful, one that sounds wrong.
   (Usually becomes `_shared/voice.md`.)

3. What hard constraints apply across runs? Consider length, format, brand rules, compliance, and other non-negotiable requirements.
   (Usually becomes `_shared/rules.md`.)

4. What must always be checked before anything ships? Which checks require human judgment, and which can be performed by a script or small model?
   (Informs each relevant stage's Check contract.)

5. What reusable resources already exist? Consider templates, examples, tools, and data sources.
   (Link to their canonical locations from `_shared/`; do not duplicate them.)

Do not ask questions that do not apply. Record defaults where the owner has no strong preference.

## 2. Variable and prerequisite inventory

Before scaffolding, identify the information and external capabilities the workspace requires.

Classify each item:

- **Persistent:** applies across runs; store in `_shared/` or another appropriate factory location.
- **Run-specific:** supplied for an individual execution; collect when that run begins or at the stage that needs it.
- **Derived:** calculated from other inputs; document the derivation instead of asking for it.
- **Prerequisite:** an external tool, installed dependency, account permission, or other capability that must be available.
- **Secret:** credentials or tokens; never collect or store their values in workspace Markdown. Identify the approved secure configuration mechanism instead.

For every required item, record its source and where it is needed. Do not leave required inputs without a defined source.

## 3. Question behavior

- Ask persistent questions once; preserve their answers in canonical factory references.
- Ask run-specific questions at the point of use, not during factory setup.
- Ask conditional questions only when their triggering condition applies.
- Prefer an existing value or sensible default over asking the owner to repeat information.
- Allow derived values to be calculated from their source inputs.
- Do not turn external prerequisites into questionnaire answers when they need to be installed, configured, or granted separately.

## 4. Coverage check

Before scaffolding is considered ready, verify:

- Every persistent setting has a canonical home.
- Every required run-specific input has a defined collection point.
- Every derived value has a documented derivation.
- Every required prerequisite has an availability check and, where necessary, an explicit setup instruction.
- Every secret has an approved secure configuration path, with no secret value stored in the workspace.
- Optional settings and integrations are distinguished from requirements that block a stage.

Missing required information leaves the affected stage incomplete.
Unavailable external prerequisites or failed required checks leave it blocked.
Independent work may continue; optional omissions must not block unrelated stages.