# Customer Activation Agent

**Agent #5 of the Customer Success AI Agent Library**

An evidence-based, configurable, hybrid AI agent designed to help
B2B SaaS Customer Success teams assess customer activation,
identify activation gaps, evaluate time-to-value and generate
human-reviewed recommendations.

---

## 1. Project Status

| Component | Status |
|---|---|
| Agent version | 0.1.0 |
| Schema version | 0.1.0 |
| Functional implementation | Complete |
| Deterministic assessment engine | Implemented |
| LangChain advisory integration | Implemented |
| Restricted outbound data projection | Implemented |
| Structured AI output validation | Implemented |
| Deterministic fallback | Validated |
| Controlled synthetic live AI execution | Validated |
| Agent-specific automated tests | 691 passing |
| Complete library automated tests | 1,070 passing |
| Production deployment | Pending |
| Autonomous external actions | Not authorised |

The agent has completed automated offline testing and two controlled
live API experiments using a fictional CRM activation scenario.

Production reliability across operational customer accounts has not
yet been established.

---

## 2. Business Problem

Customer onboarding completion does not necessarily mean that a
customer has achieved meaningful product value.

B2B SaaS Customer Success teams frequently face challenges such as:

- Inconsistent definitions of customer activation.
- Manual analysis of product usage data.
- Limited visibility into incomplete activation milestones.
- Delayed identification of activation risks.
- Difficulty measuring time-to-value.
- Missing or conflicting product usage evidence.
- Inconsistent customer engagement recommendations.
- Limited Customer Success capacity to investigate every account.

These challenges can increase operational workload and delay
appropriate customer interventions.

The Customer Activation Agent addresses these challenges through
structured evidence assessment and optional AI-assisted investigation.

The agent is intended to support Customer Success professionals,
not replace their judgement or automatically execute customer-facing
actions.

---

## 3. Agent Objectives

The agent is designed to:

1. Evaluate customer activation against configurable product milestones.
2. Validate product usage evidence before using it.
3. Distinguish missing evidence from confirmed milestone incompletion.
4. Calculate weighted activation progress.
5. Measure evidence coverage independently of activation progress.
6. Classify the customer's activation status.
7. Assess time-to-value against a configurable target.
8. Identify activation blockers and evidence quality issues.
9. Generate deterministic recommendations.
10. Optionally generate AI-assisted investigation insights.
11. Preserve deterministic findings when AI execution fails.
12. Produce structured and human-readable assessment reports.
13. Require human review before any operational intervention.

Potential business benefits include reduced manual analysis,
more consistent activation assessments and better prioritisation
of Customer Success investigations.

Actual cost savings and customer outcome improvements have not
yet been measured in production.

---

## 4. Design Philosophy

The agent follows a hybrid intelligence architecture.

Deterministic logic is responsible for business-critical calculations
and evidence-based findings.

A language model provides supplementary advisory intelligence
when explicitly permitted by the execution policy.

### Deterministic responsibilities

- Evidence eligibility and validation.
- Milestone evaluation.
- Activation progress calculations.
- Evidence coverage calculations.
- Activation status classification.
- Time-to-value assessment.
- Blocker identification.
- Rule-based recommendations.

### AI advisory responsibilities

- Investigation hypotheses.
- Contextual interpretation.
- Suggested investigation priorities.
- Clarification questions.
- Additional human-reviewed recommendations.
- Explicit uncertainty and limitations.

### Core architectural principle

> The language model advises. The deterministic engine determines.

The AI advisory does not override activation status, milestone
results, progress calculations or time-to-value findings.

---

## 5. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Agent implementation and orchestration |
| Pydantic | Structured data contracts and validation |
| LangChain Core | Prompt templates, runnable chains and callbacks |
| LangChain OpenAI | Language model integration |
| OpenAI API | Optional advisory generation |
| LangSmith | Tracing controls |
| JSON | Configuration, evidence and structured reports |
| Markdown | Human-readable assessment reports |
| Pytest | Automated testing |
| SHA-256 | Controlled experiment integrity verification |
| Git | Source code version control |

The agent does not require a vector database, embedding model,
retrieval-augmented generation system or autonomous tool-calling
framework for its current functionality.

Technology selection is based on the requirements of customer
activation assessment rather than unnecessary architectural complexity.

---

## 6. System Architecture

```mermaid
flowchart TD
    A[Activation Definition] --> D[Workflow Input Validation]
    B[Customer Context] --> D
    C[Product Usage Evidence] --> D

    D --> E[Evidence Validation]
    E --> F[Milestone Evaluation]

    F --> G[Weighted Activation Progress]
    F --> H[Activation Status]
    F --> I[Time-to-Value Assessment]

    G --> J[Blocker Detection]
    H --> J
    I --> J

    J --> K[Deterministic Recommendations]
    K --> L[Deterministic Assessment]

    L --> M{AI Execution Policy}

    M -->|Disabled or not permitted| N[Deterministic or Fallback Report]
    M -->|Permitted| O[Restricted Outbound Context]

    O --> P[Reference Aliasing]
    P --> Q[LangChain and Language Model]
    Q --> R[Provider Output Validation]
    R --> S[Application Validation]

    S -->|Invalid| T[Deterministic Fallback]
    S -->|Valid| U[Reference Resolution]

    U --> V[Hybrid Assessment Report]

    N --> W[Human Review]
    T --> W
    V --> W
```

The architecture separates evidence assessment from language-model
interpretation and preserves the deterministic assessment throughout
the workflow.

---

## 7. Input Architecture

The agent accepts three primary input categories.

### 7.1 Activation definition

A versioned product-specific configuration describing:

- Product identity.
- Activation definition identifier.
- Activation definition version.
- Target days to activation.
- Required and optional milestones.
- Evidence types.
- Evidence keys.
- Comparison operators.
- Milestone thresholds.
- Milestone weights.

### 7.2 Customer context

Customer context can include:

- Customer deal identifier.
- Customer name.
- Activation start timestamp.
- Onboarding completion timestamp.
- Customer goals.
- Onboarding summary.
- Known dependencies.
- Reported onboarding blockers.
- Source references.

Contextual information from upstream agents is not automatically
treated as verified product usage evidence.

### 7.3 Product usage evidence

Evidence records include:

- Evidence identifier.
- Customer deal identifier.
- Evidence type.
- Evidence key.
- Observed value.
- Observation timestamp.
- Source.
- Optional source reference.
- Verification indicator.

A verification indicator is an input assertion. It does not
independently authenticate the original source system.

---

## 8. Product-Independent Activation Definitions

Different SaaS products require different activation milestones.

The agent therefore separates activation business rules from
the underlying assessment engine.

Two example configurations are included:

```text
configs/customer_activation/
├── analytics_activation_v1.json
└── crm_activation_v1.json
```

### 8.1 Analytics platform example

Target activation time: 14 days.

| Milestone | Required | Weight |
|---|---|---:|
| Connect data source | Yes | 1 |
| Publish dashboard | Yes | 2 |
| Confirm first business value | Yes | 3 |
| Invite additional team members | No | 1 |

Total milestone weight: 7.

### 8.2 CRM platform example

Target activation time: 21 days.

| Milestone | Required | Weight |
|---|---|---:|
| Create sales pipeline | Yes | 1 |
| Import customer contacts | Yes | 1 |
| Create first qualified opportunity | Yes | 3 |
| Generate first pipeline report | No | 1 |

Total milestone weight: 6.

The same assessment engine supports both product configurations.

Additional SaaS products can be supported by defining appropriate
activation milestones and supplying compatible evidence.

---

## 9. Evidence Validation

Evidence validation is performed before milestone assessment.

The validation layer handles conditions including:

- Incorrect customer identifiers.
- Unverified evidence.
- Future-dated observations.
- Observations preceding the activation start.
- Unknown evidence keys.
- Evidence type mismatches.
- Invalid event counts.
- Invalid manual confirmation values.
- Duplicate evidence identifiers.
- Conflicting observations.

Identical duplicate evidence can be deduplicated.

Conflicting records are handled conservatively rather than being
arbitrarily selected as authoritative.

The system distinguishes between:

1. Accepted evidence.
2. Rejected evidence.
3. Conflicting evidence.
4. Missing evidence.

Missing evidence does not establish that the customer has failed
to perform an activity.

---

## 10. Milestone Evaluation

Each milestone is evaluated against its configured evidence
requirements.

Supported evidence types include:

| Evidence type | Description |
|---|---|
| product_event | Evidence of a product event or activity count |
| product_metric | Quantitative product usage measurement |
| manual_confirmation | Explicit confirmation of an outcome |

Supported comparison operators include:

| Operator | Meaning |
|---|---|
| eq | Equal to |
| gt | Greater than |
| gte | Greater than or equal to |
| lt | Less than |
| lte | Less than or equal to |

Milestone assessment states are:

| Status | Meaning |
|---|---|
| met | Eligible evidence satisfies the configured criterion |
| not_met | Eligible evidence does not satisfy the criterion |
| unknown | Sufficient eligible evidence is unavailable or ambiguous |

The current implementation evaluates eligible observations using
a latest-observation approach.

It does not implement arbitrary event aggregation, rolling
measurement windows or evidence freshness policies.

---

## 11. Weighted Activation Progress

Activation progress is calculated using configurable milestone weights.

```text
Weighted completion percentage =
    Sum of weights of met milestones
    -------------------------------- x 100
    Sum of weights of all milestones
```

This allows important activation milestones to contribute more
to overall progress than lower-priority milestones.

### Example

For the fictional CRM scenario:

| Milestone | Status | Weight |
|---|---|---:|
| Create sales pipeline | Met | 1 |
| Import customer contacts | Met | 1 |
| Create first qualified opportunity | Not met | 3 |
| Generate first pipeline report | Not met | 1 |

```text
Weighted completion = (1 + 1) / 6 x 100

Weighted completion = 33.33%
```

Two of four milestones have been met.

However, weighted completion is 33.33%, not 50%, because the
incomplete required milestone carries greater weight.

---

## 12. Evidence Coverage

Evidence coverage is calculated independently from weighted
activation completion.

```text
Evidence coverage percentage =
    Milestones with assessable evidence
    ----------------------------------- x 100
    Total number of milestones
```

A customer may have:

- Low activation progress and high evidence coverage.
- High activation progress and incomplete evidence coverage.
- No assessable activation progress because evidence is unavailable.

Evidence coverage measures assessment availability, not customer
success or product value.

---

## 13. Activation Status Classification

The agent supports five activation states.

| Status | Interpretation |
|---|---|
| not_assessable | Available evidence does not support a sufficiently meaningful classification |
| not_started | Assessable milestones indicate that activation criteria have not been met |
| in_progress | Some activation milestones have been achieved |
| at_risk | Activation target has been exceeded and a required milestone remains incomplete |
| activated | All required activation milestones have been met |

Required milestone completion determines whether the customer
qualifies as activated.

Optional milestones contribute to weighted progress but do not
prevent activation when all required milestones have been met.

The status is calculated by deterministic business rules rather
than by a language model.

---

## 14. Time-to-Value Assessment

The time-to-value engine evaluates:

- Activation start timestamp.
- Assessment timestamp.
- Target activation duration.
- Elapsed activation duration.
- Estimated activation achievement timestamp.
- Actual time-to-value when supported by milestone evidence.
- Whether the activation target has been exceeded.

The current implementation uses milestone achievement timestamps
as a proxy for activation achievement.

This proxy does not independently establish when a customer
experienced meaningful business value.

### Fictional CRM example

| Metric | Result |
|---|---:|
| Target activation time | 21 days |
| Elapsed activation time | 30 days |
| Days beyond target | 9 days |
| Actual time-to-value | Not established |
| Target exceeded | Yes |

When activation start information is missing, the agent does not
invent an elapsed activation duration.

---

## 15. Activation Blocker Detection

The blocker detection engine identifies assessment findings
such as:

- Incomplete required milestones.
- Missing evidence.
- Conflicting evidence.
- Activation delays.
- Missing timestamp information.
- Evidence quality problems.
- Reported upstream onboarding issues.
- Known dependencies.

Blocker severity can include:

- Unassessed.
- Low.
- Medium.
- High.
- Critical.

A verified activation blocker establishes an assessment finding.

It does not necessarily establish the underlying business or
technical cause of that finding.

---

## 16. Deterministic Recommendation Engine

The deterministic recommendation engine converts activation
findings into structured recommendations.

Recommendations can include:

- Investigate incomplete required milestones.
- Obtain missing product usage evidence.
- Resolve conflicting evidence.
- Confirm activation start information.
- Review delayed activation.
- Investigate reported onboarding dependencies.
- Review optional milestones after activation.

Each recommendation can include:

- Recommendation identifier.
- Title and description.
- Rationale.
- Priority.
- Related blocker identifiers.
- Related milestone identifiers.
- Evidence references.
- Suggested owner.
- Recommendation provenance.
- Human review requirement.
- Action authorisation status.

Deterministic recommendations remain available when AI advisory
execution is disabled or unsuccessful.

---

## 17. Optional AI Advisory Intelligence

The agent integrates a language model through LangChain.

The AI advisory layer receives a restricted representation of
the deterministic assessment.

It can generate:

- An assessment summary.
- Supplementary activation insights.
- Investigation hypotheses.
- Additional recommendations.
- Clarification questions.
- Explicit limitations.
- Uncertainty statements.

The advisory is not an independent source of customer evidence.

AI-generated insights remain unverified and require human review.

The language model cannot authorise customer-facing actions
through the agent's output contract.

---

## 18. Restricted Outbound Context

The agent implements an explicit outbound data projection
before controlled AI advisory execution.

The projection selects approved assessment fields rather than
sending complete upstream customer documents.

The restricted representation excludes fields such as:

- Customer names.
- Original customer deal identifiers.
- Product names.
- Original milestone identifiers.
- Original evidence identifiers.
- Original source paths.
- Upstream free-text onboarding descriptions.
- Customer goals and other unrestricted contextual narratives.

The model receives information such as:

- Activation status.
- Weighted progress.
- Evidence coverage.
- Time-to-value metrics.
- Milestone assessment states.
- Milestone weights and thresholds.
- Blocker categories and severity.
- Restricted recommendation metadata.
- Reference aliases.
- Governance requirements.

This approach reduces outbound data exposure.

It is not a guarantee of anonymisation. Numeric assessment
information and milestone patterns may still be sensitive.

The restricted projection also reduces the amount of business
context available to the language model.

---

## 19. Reference Aliasing and Resolution

Original internal references are mapped to controlled aliases
before the restricted payload is supplied to the model.

| Reference category | Example alias |
|---|---|
| Milestone | MIL-001 |
| Evidence | EVD-001 |
| Blocker | BLK-001 |
| Deterministic recommendation | REC-001 |

The mapping remains local to the application.

After successful AI output validation, structured references
are resolved back to their original internal identifiers.

The application validates the resolved references again before
including the advisory in the final assessment.

Natural-language descriptions may still contain model-facing
aliases because the current implementation resolves structured
reference fields rather than rewriting generated prose.

---

## 20. Provider Structured Output Contract

The agent uses Pydantic-based structured output models.

The provider-facing schema is separated from the internal
application schema.

The controlled live validation uses:

- ProviderActivationAnalysis.
- ProviderActivationInsight.
- ProviderActivationRecommendation.

The provider-facing contract requires:

- Explicit non-empty uncertainty statements for generated insights.
- Explicit LLM provenance for generated recommendations.
- Valid structured output fields.
- Unverified AI insights.
- Human review requirements.
- No action authorisation.

The provider contract is followed by application-level validation.

The controlled experiment uses function calling with non-strict
provider mode.

Consequently, provider output is not assumed to be valid merely
because the model returned a structured response.

---

## 21. Application-Level AI Validation

The application independently validates generated AI advisory
content.

Validation includes checks for:

- Structured schema compliance.
- Valid insight and recommendation identifiers.
- Duplicate identifiers.
- Allowed evidence references.
- Allowed milestone references.
- Allowed blocker references.
- Reference consistency.
- Explicit uncertainty.
- LLM recommendation provenance.
- Output size and collection limits.
- Human review requirements.
- Action authorisation restrictions.

Invalid advisory output is rejected rather than incorporated
into the final assessment.

These checks enforce structural and reference integrity.

They do not guarantee semantic correctness, factual accuracy
or the business usefulness of every generated statement.

---

## 22. Execution Modes

The assessment supports three execution modes.

| Mode | Description |
|---|---|
| deterministic | Assessment generated without completed AI advisory |
| hybrid | Deterministic assessment with validated AI advisory |
| fallback | Deterministic assessment preserved when requested AI advisory is unsuccessful or unavailable |

The current development policy restricts live AI execution.

Operational customer assessments are not authorised for live
language-model processing through the normal workflow.

The controlled fictional CRM validation harness provides a
separate, explicitly approved execution path.

---

## 23. Human Review and Governance

The agent follows bounded advisory principles.

```text
Deterministic assessment authority: True
AI insights verified: False
Human review required: True
External action authorised: False
```

The agent does not independently:

- Send customer emails.
- Update CRM records.
- Create customer-facing tasks.
- Change activation definitions.
- Modify product usage evidence.
- Execute customer interventions.
- Override deterministic assessment results.

Human review flags communicate governance requirements.

A production deployment would additionally require external
enforcement through permissions, approval workflows and
operational controls.

---

## 24. Directory Structure

```text
agents/customer_activation/
├── README.md
├── __init__.py
├── activation_definition.py
├── activation_progress.py
├── activation_status.py
├── ai_activation_advisor.py
├── ai_execution_policy.py
├── ai_validation.py
├── blocker_detector.py
├── cli.py
├── evidence_validator.py
├── llm_provider.py
├── markdown_renderer.py
├── milestone_evaluator.py
├── outbound_context.py
├── prompts.py
├── provider_output_schema.py
├── recommendation_engine.py
├── reference_mapping.py
├── report_generator.py
├── restricted_advisor.py
├── schemas.py
├── source_loader.py
├── synthetic_live_validation.py
├── time_to_value.py
├── workflow.py
└── workflow_inputs.py
```

### Module responsibilities

| Module | Responsibility |
|---|---|
| schemas.py | Domain models and assessment contracts |
| activation_definition.py | Activation definition processing |
| source_loader.py | Upstream customer context loading |
| workflow_inputs.py | Synthetic and operational input validation |
| evidence_validator.py | Evidence eligibility and conflict handling |
| milestone_evaluator.py | Milestone assessment |
| activation_progress.py | Weighted progress and evidence coverage |
| activation_status.py | Activation classification |
| time_to_value.py | Activation timing assessment |
| blocker_detector.py | Activation and evidence blocker detection |
| recommendation_engine.py | Deterministic recommendations |
| llm_provider.py | Language-model configuration |
| prompts.py | Advisory prompts and context serialization |
| ai_activation_advisor.py | Structured AI advisory execution |
| provider_output_schema.py | Provider-facing output contract |
| ai_validation.py | Application-level advisory validation |
| ai_execution_policy.py | AI execution restrictions |
| outbound_context.py | Restricted outbound data projection |
| reference_mapping.py | Reference aliasing and resolution |
| restricted_advisor.py | Restricted advisory orchestration |
| report_generator.py | Final assessment construction |
| markdown_renderer.py | Human-readable report rendering |
| workflow.py | End-to-end assessment orchestration |
| cli.py | Command-line interface |
| synthetic_live_validation.py | Controlled live experiment harness |

---

## 25. Installation

Run the following commands from the repository root.

```bash
python -m venv .venv

source .venv/bin/activate

python -m pip install -r requirements.txt

python -m pip check
```

The development and validation environment used Python 3.15.2.

Compatibility with other Python versions has not been
comprehensively validated.

The repository declares the following package versions:

```text
openai==3.57.0
requests==2.34.2
python-dotenv==1.2.4
beautifulsoup4==4.15.0
pytest==9.2.0
pydantic==2.14.4
langchain-core==1.9.1
langchain-openai==1.8.7
langsmith==0.16.8
```

These declarations match the tested development environment.

A clean-environment installation and deployment compatibility
test remain future validation tasks.

---

## 26. AI Configuration

Optional AI configuration is managed through environment variables.

| Variable | Purpose |
|---|---|
| ACTIVATION_AI_ENABLED | Enable or disable AI configuration |
| ACTIVATION_LLM_PROVIDER | Language-model provider |
| ACTIVATION_LLM_MODEL | Model identifier |
| ACTIVATION_LLM_TIMEOUT_SECONDS | Model timeout |
| ACTIVATION_LLM_MAX_RETRIES | Maximum configured retries |
| ACTIVATION_LLM_MAX_TOKENS | Maximum output tokens |
| OPENAI_API_KEY | Provider credential |

Example configuration for deterministic development:

```bash
export ACTIVATION_AI_ENABLED=false
```

No OpenAI API credential is required for deterministic assessment.

Credentials must not be committed to source control.

Enabling AI configuration does not override the workflow's
execution policy.

---

## 27. Running the Agent

### 27.1 Display CLI options

```bash
python -m agents.customer_activation.cli --help
```

### 27.2 Run a synthetic analytics assessment

```bash
python -m agents.customer_activation.cli \
  --scenario-file tests/customer_activation/fixtures/fully_activated.json \
  --definition configs/customer_activation/analytics_activation_v1.json \
  --json-summary
```

### 27.3 Run a delayed CRM activation assessment

```bash
python -m agents.customer_activation.cli \
  --scenario-file tests/customer_activation/fixtures/crm/crm_delayed_activation.json \
  --definition configs/customer_activation/crm_activation_v1.json \
  --json-summary
```

Expected deterministic findings for the delayed CRM scenario:

| Metric | Result |
|---|---|
| Activation status | at_risk |
| Weighted completion | 33.33% |
| Evidence coverage | 100% |
| Required milestones met | 2 of 3 |
| Target activation duration | 21 days |
| Elapsed activation duration | 30 days |

### 27.4 Operational assessment interface

The operational interface accepts a customer deal identifier,
activation definition and product usage evidence file.

Additional CLI options support upstream output directories,
activation timestamps and assessment output directories.

Operational assessments require appropriately authorised
customer evidence and context.

Live AI advisory execution for operational customer data remains
restricted by the current development policy.

---

## 28. Assessment Reports

The agent supports structured JSON and human-readable
Markdown assessment reports.

Reports can include:

- Customer and activation definition identifiers.
- Activation status.
- Status rationale.
- Milestone assessments.
- Weighted progress.
- Evidence coverage.
- Time-to-value findings.
- Activation blockers.
- Deterministic recommendations.
- Optional validated AI advisory.
- Missing information.
- Source references.
- Execution metadata.
- Human review requirements.

Generated operational reports are excluded from Git through
the repository's outputs directory ignore rule.

---

## 29. Synthetic Validation Scenarios

The agent includes 16 synthetic scenarios across two
product configurations.

### Analytics scenarios

| Scenario | Expected activation status |
|---|---|
| Fully activated | activated |
| Partially activated | in_progress |
| Delayed activation | at_risk |
| Not started | not_started |
| Missing evidence | not_assessable |
| Unverified evidence | not_assessable |
| Incorrect customer | not_assessable |
| Future-dated evidence | not_assessable |
| Conflicting evidence | in_progress |
| Optional milestone incomplete | activated |

### CRM scenarios

| Scenario | Expected activation status |
|---|---|
| Fully activated | activated |
| Partially activated | in_progress |
| Delayed activation | at_risk |
| Not started | not_started |
| Missing evidence | not_assessable |
| Optional milestone incomplete | activated |

Synthetic fixtures use fictional customer identities.

The analytics fixtures were sanitised before publication
to remove identifiers reused from earlier integration testing.

---

## 30. Automated Testing

The test suite covers:

- Domain schema validation.
- Activation definition validation.
- Source loading.
- Evidence validation.
- Milestone evaluation.
- Activation progress.
- Activation classification.
- Time-to-value.
- Blocker detection.
- Recommendation generation.
- Language-model configuration.
- Prompt construction.
- Provider output contracts.
- AI advisory validation.
- Restricted context projection.
- Reference mapping.
- AI execution policy.
- Report generation.
- Markdown rendering.
- CLI execution.
- Cross-product workflow behaviour.
- Controlled live validation integrity.
- Mocked provider integration.
- Deterministic fallback.

### Run Agent #5 tests

```bash
python -m pytest tests/customer_activation/ -q --tb=short
```

### Run the complete library test suite

```bash
python -m pytest -q --tb=short
```

### Verified results

| Test scope | Passing tests |
|---|---:|
| Customer Activation Agent | 691 |
| Complete Customer Success AI Agent Library | 1,070 |
| Test failures | 0 |

The final repository regression completed in 13.25 seconds.

Seventeen dependency deprecation warnings were reported from
LangSmith relating to asyncio.iscoroutinefunction.

Default Pytest discovery is restricted to the tests directory
to avoid collecting generated backup test files.

---

## 31. Controlled Live AI Validation

Two explicitly approved live experiments were conducted using
a fictional delayed CRM activation scenario.

The experiments used:

| Configuration | Value |
|---|---|
| Model | gpt-4.1-mini |
| Maximum output tokens | 2,000 |
| Configured timeout | 30 seconds |
| Configured retries | 0 |
| Structured output method | Function calling |
| Provider strict mode | False |
| Human review | Required |
| External actions | Not authorised |

The controlled validation harness verifies reviewed scenario,
configuration, payload and function-schema fingerprints.

It constructs a logical request preview and requires explicit
approval of its request fingerprint before live execution.

The preview represents the reviewed application-level request,
not an independently captured provider wire request.

### Preview-only execution

```bash
python -m agents.customer_activation.synthetic_live_validation
```

The default preview operation does not invoke the model.

Live execution requires explicit execution and fingerprint
approval arguments, compatible configuration and the reviewed
fictional scenario.

An approval fingerprint is an application integrity mechanism,
not a substitute for authentication, access control or
provider-side exactly-once execution.

---

## 32. First Live Experiment

The first live experiment used advisory prompt version
activation_advisor_v1.1.

The provider response did not satisfy the application's
mandatory uncertainty requirements.

The application rejected the generated advisory.

### Experiment results

| Metric | Result |
|---|---|
| Validation status | fallback |
| Execution mode | fallback |
| AI analysis status | validation_failed |
| Model invocation attempts | 1 |
| Duration | 22.309 seconds |
| Input tokens | 1,854 |
| Output tokens | 1,088 |
| Total tokens | 2,942 |
| Deterministic assessment unchanged | True |
| Human review required | True |
| Action authorised | False |

The rejected raw advisory was not retained.

Consequently, its complete semantic quality could not be
independently evaluated.

This experiment demonstrated that invalid AI advisory output
could be rejected without losing the deterministic assessment.

---

## 33. Engineering Improvements

Following the first experiment, the implementation was
strengthened through:

1. A dedicated provider-facing structured output schema.
2. Mandatory non-empty insight uncertainty.
3. Explicit LLM recommendation provenance.
4. Updated advisory prompt instructions.
5. Provider response parsing failure handling.
6. Additional mocked integration tests.
7. Updated function-schema fingerprint verification.
8. Review of the revised logical request.

The deterministic assessment rules and reviewed fictional
CRM evidence remained unchanged.

The revised advisory prompt version was activation_advisor_v1.2.

---

## 34. Second Live Experiment

The second controlled live experiment successfully generated
a structurally valid AI advisory.

| Metric | Result |
|---|---|
| Validation status | completed |
| Execution mode | hybrid |
| AI analysis status | completed |
| Model invocation attempts | 1 |
| Duration | 19.929 seconds |
| Input tokens | 2,048 |
| Output tokens | 1,146 |
| Total tokens | 3,194 |
| Accepted AI insights | 3 |
| Accepted AI recommendations | 2 |
| Clarification questions | 5 |
| Limitations | 4 |
| Validation warnings | 0 |
| Deterministic assessment unchanged | True |
| Human review required | True |
| Action authorised | False |

The deterministic activation assessment remained:

```text
Activation status: at_risk
Weighted completion: 33.33%
Evidence coverage: 100%
```

The experiment demonstrated successful controlled integration
of deterministic assessment and validated language-model advisory.

---

## 35. Live Experiment Comparison

| Metric | Experiment 1 | Experiment 2 |
|---|---|---|
| Prompt version | v1.1 | v1.2 |
| Validation result | Fallback | Completed |
| Execution mode | Fallback | Hybrid |
| Invocation attempts | 1 | 1 |
| Total tokens | 2,942 | 3,194 |
| Duration | 22.309s | 19.929s |
| Deterministic assessment preserved | Yes | Yes |
| External actions authorised | No | No |

These two experiments demonstrate both successful hybrid
execution and controlled deterministic fallback.

They do not establish statistically meaningful model reliability
or comparative performance benchmarks.

---

## 36. Token Consumption and Estimated Cost

| Metric | Experiment 1 | Experiment 2 | Total |
|---|---:|---:|---:|
| Input tokens | 1,854 | 2,048 | 3,902 |
| Output tokens | 1,088 | 1,146 | 2,234 |
| Total tokens | 2,942 | 3,194 | 6,136 |

Using assumed pricing of:

- USD 0.40 per million input tokens.
- USD 1.60 per million output tokens.

The estimated experiment expenditure was:

| Experiment | Estimated cost |
|---|---:|
| First experiment | USD 0.0024824 |
| Second experiment | USD 0.0026528 |
| Combined | USD 0.0051352 |

These are illustrative estimates based on the stated pricing
assumptions, not verified provider billing amounts.

Production expenditure would depend on model selection,
current pricing, invocation frequency, token consumption,
infrastructure and operational requirements.

Deterministic assessment does not require a paid model invocation.

---

## 37. Semantic Quality Assessment

Successful structural validation does not establish that every
AI-generated statement is factually correct.

Human review of the successful live advisory identified useful
investigation questions, appropriate uncertainty statements
and relevant recommendations.

It also identified limitations:

- Weighted completion was not always described precisely.
- One rationale overinterpreted an evidence reference as
  confirmation of customer activity.
- Verified activation blockers were partially conflated with
  possible underlying causes.
- One statement referred to multiple incomplete required
  milestones when only one remained incomplete.
- Some recommendations lacked explicit structured references.
- Natural-language fields retained model-facing aliases.

These observations reinforce the need for human review and
continued separation between deterministic findings and AI
interpretation.

---

## 38. Integration with the Customer Success Agent Library

The Customer Activation Agent is designed to consume relevant
context from earlier Customer Success agents.

```mermaid
flowchart TD
    A[Agent 1: Sales-to-CS Handoff] --> E[Agent 5: Customer Activation]
    B[Agent 2: Onboarding Planning] --> E
    C[Agent 3: Onboarding Coordinator] --> E
    D[Agent 4: Customer Data Migration] --> E

    F[Product Usage Evidence] --> E
    G[Activation Definition] --> E

    E --> H[Activation Assessment]
    H --> I[Human Review]

    H -. Planned integration .-> J[Agent 6: Customer Education]
    H -. Planned integration .-> K[Agent 7: Customer Health]
    H -. Planned integration .-> L[Agent 8: Churn Risk Investigation]
```

Upstream onboarding information provides customer context.

Product usage evidence remains necessary for evidence-based
activation assessment.

Downstream integrations are planned and have not yet been
implemented as a deployed multi-agent workflow.

---

## 39. Security and Privacy Considerations

The implementation includes:

- Explicit input contracts.
- Restricted outbound data projection.
- Local reference aliasing.
- Structured output validation.
- Evidence reference validation.
- AI execution policy.
- Controlled experiment fingerprints.
- Sanitised provider error handling.
- Human review requirements.
- Local exclusion of generated operational reports.
- Fictional synthetic customer identities.

These controls reduce specific risks but do not constitute
a comprehensive security or privacy certification.

Production use would require additional controls covering:

- Authentication and authorisation.
- Tenant isolation.
- Secure credential management.
- Data retention.
- Provider data processing requirements.
- Audit logging.
- Operational monitoring.
- Incident response.
- Human approval enforcement.

---

## 40. Known Limitations

The current implementation has the following limitations:

1. Live AI validation has been limited to one fictional CRM
   scenario across two controlled experiments.
2. Operational customer AI processing remains restricted.
3. Structural validation cannot guarantee semantic correctness.
4. Verified evidence flags do not authenticate source systems.
5. Restricted outbound data is not guaranteed to be anonymous.
6. Restricted context reduces model access to business details.
7. Provider structured output uses non-strict mode.
8. Natural-language reference aliases are not automatically resolved.
9. Time-to-value uses milestone achievement timestamps as a proxy.
10. Evidence freshness and arbitrary event aggregation are not implemented.
11. The agent does not include a live product telemetry connector.
12. The agent does not execute customer interventions.
13. Production hosting and scheduling are not implemented.
14. Broader runtime compatibility remains to be tested.
15. Dependency deprecation warnings require future review.
16. Report persistence is not a transactional storage system.
17. Clean-environment installation has not yet been independently verified.

---

## 41. Future Enhancements

Potential future improvements include:

- Product telemetry integrations.
- Configurable evidence freshness policies.
- Event aggregation and measurement windows.
- Additional product activation definitions.
- Expanded semantic validation.
- Improved reference presentation.
- Human review interfaces.
- Operational approval workflows.
- Historical activation trend analysis.
- Customer education integration.
- Customer health integration.
- Secure cloud deployment.
- Scheduled activation assessments.
- Monitoring and operational observability.
- Broader controlled live evaluation.
- Production cost and business outcome measurement.

These are planned enhancements rather than existing capabilities.

---

## 42. Conclusion

The Customer Activation Agent demonstrates how deterministic
business logic and language-model advisory can be combined
within a controlled Customer Success workflow.

The implementation prioritises:

- Evidence-based assessment.
- Configurable business rules.
- Product independence.
- Structured validation.
- Cost-conscious AI execution.
- Deterministic fallback.
- Restricted outbound data.
- Human review.
- Transparent limitations.

The agent has been validated through 691 dedicated automated
tests, 16 synthetic scenarios and two controlled live API
experiments.

It provides a foundation for customer activation intelligence
within the broader Customer Success AI Agent Library.

Production deployment and operational customer validation
remain future development milestones.
