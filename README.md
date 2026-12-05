# Customer Success AI Agent Library

### Building intelligent, reliable and cost-conscious Customer Success automation for B2B SaaS.

![Development](https://img.shields.io/badge/Development-In%20Progress-blue)
![Agents](https://img.shields.io/badge/Agents%20Developed-5%20of%2013-green)
![Tests](https://img.shields.io/badge/Tests-1070%20Passing-brightgreen)
![Architecture](https://img.shields.io/badge/Architecture-Hybrid-purple)
![Deployment](https://img.shields.io/badge/Production%20Deployment-Pending-orange)

---

## 1. Project Overview

The Customer Success AI Agent Library is an ongoing engineering
initiative focused on developing modular AI agents for B2B SaaS
Customer Success operations.

The library is designed to support the customer lifecycle,
from sales handoff and onboarding through activation, education,
customer health, retention, renewal and expansion.

Its objective is to combine deterministic software engineering,
artificial intelligence and structured workflow automation to
reduce repetitive operational work and improve the consistency
of Customer Success decisions.

Rather than relying exclusively on large language models,
the library selects technologies according to the functional
requirements of each agent.

The project prioritises:

- Business relevance.
- Engineering reliability.
- Modular architecture.
- Evidence-based decisions.
- Cost-conscious AI execution.
- Structured data contracts.
- Human oversight.
- Transparent limitations.
- Production-oriented development.

The library is currently under active development.

Five of thirteen planned agents have been implemented.
Production deployment remains a future milestone.

---

## 2. Business Vision

B2B SaaS companies invest significant resources in helping
customers adopt products, achieve value and remain successful
throughout their customer lifecycle.

However, many Customer Success activities remain highly manual.

Customer Success teams frequently spend time on:

- Reviewing sales conversations and customer requirements.
- Preparing customer handoff documentation.
- Creating onboarding plans.
- Coordinating onboarding activities.
- Assessing customer data migration requirements.
- Reviewing product usage evidence.
- Investigating delayed customer activation.
- Preparing customer education resources.
- Monitoring customer health.
- Investigating churn risks.
- Preparing Customer Success reports.
- Analysing customer feedback.
- Preparing renewal and expansion strategies.

These activities are necessary but can consume substantial
operational capacity.

The Customer Success AI Agent Library aims to automate
appropriate analytical and administrative activities while
preserving human judgement for important customer decisions.

The long-term objective is to help B2B SaaS companies scale
Customer Success operations without requiring a proportional
increase in repetitive manual work.

Actual operational savings and business outcome improvements
will require production measurement.

---

## 3. Target Users

The library is designed with the following stakeholders in mind:

| Stakeholder | Potential value |
|---|---|
| B2B SaaS founders | More scalable Customer Success operations |
| Customer Success leaders | Consistent processes and improved operational visibility |
| Customer Success managers | Reduced repetitive analysis and documentation |
| Onboarding managers | Structured onboarding planning and coordination |
| Customer Success operations teams | Standardised workflows and data contracts |
| AI engineers | Modular examples of applied AI agent engineering |
| Technical leaders | Transparent architecture, validation and governance |

The library is intended to augment Customer Success teams,
not automatically replace their professional judgement.

---

## 4. Customer Lifecycle Coverage

The planned agents collectively address major stages of the
B2B SaaS customer lifecycle.

```mermaid
flowchart TD
    A[Sales Closed Won] --> B[Sales-to-CS Handoff]
    B --> C[Onboarding Planning]
    C --> D[Onboarding Coordination]
    D --> E[Customer Data Migration]
    D --> F[Customer Activation]
    E --> F
    F --> G[Customer Education]
    G --> H[Customer Health]
    H --> I[Churn Risk Investigation]
    H --> J[Customer Success Reporting]
    J --> K[Customer Feedback Intelligence]
    H --> L[Renewal Readiness]
    L --> M[Expansion Opportunity]

    N[Deployment and Operations Layer] -. Supports .-> B
    N -. Supports .-> F
    N -. Supports .-> H
    N -. Supports .-> M
```

This diagram represents the intended functional coverage
of the library.

It does not represent an already deployed end-to-end workflow.

Some agents may operate independently, conditionally or
concurrently rather than in a strictly sequential pipeline.

---

## 5. Complete Agent Development Roadmap

The library consists of twelve planned Customer Success
business agents and one deployment and operations agent.

| No. | Agent | Architecture | Status |
|---:|---|---|---|
| 1 | Sales-to-CS Handoff Agent | Structured Python workflow | Developed |
| 2 | Onboarding Planning Agent | Structured workflow with optional retrieval | Developed |
| 3 | Onboarding Coordinator Agent | Deterministic workflow | Developed |
| 4 | Customer Data Migration Agent | Rule-based assessment | Developed |
| 5 | Customer Activation Agent | Deterministic rules and LangChain advisory | Developed |
| 6 | Customer Education Agent | LangChain and RAG | Planned |
| 7 | Customer Health Agent | Deterministic scoring and LLM advisory | Planned |
| 8 | Churn Risk Investigation Agent | ReAct, LangGraph, tools and RAG | Planned |
| 9 | Customer Success Reporting Agent | Structured aggregation and LLM advisory | Planned |
| 10 | Customer Feedback Intelligence Agent | LLM classification, embeddings and semantic analysis | Planned |
| 11 | Renewal Readiness Agent | LangGraph, RAG and conditional workflows | Planned |
| 12 | Expansion Opportunity Agent | ReAct, LangGraph, RAG and tools | Planned |
| 13 | AI Agent Deployment & Operations Agent | Infrastructure tooling, validation and bounded AI assistance | Planned |

### Development progress

```text
Developed agents:  5 / 13
Planned agents:    8 / 13

[████████░░░░░░░░░░░░] 38.46%
```

The percentage represents the number of implemented agents
relative to the current roadmap.

It does not represent overall production readiness, total
engineering effort or deployment completion.

---

## 6. Implemented Agents

### Agent #1 — Sales-to-CS Handoff Agent

The Sales-to-CS Handoff Agent is designed to transform relevant
sales information into structured Customer Success handoff
documentation.

Its responsibilities include:

- Collecting relevant sales and customer information.
- Organising customer requirements.
- Identifying relevant goals and commitments.
- Preparing structured handoff information.
- Supporting continuity between Sales and Customer Success.

The agent has been exercised with a HubSpot integration
during development.

**Technical documentation:**

[Sales-to-CS Handoff Agent README](agents/sales_handoff/README.md)

---

### Agent #2 — Onboarding Planning Agent

The Onboarding Planning Agent converts relevant customer
handoff information into a structured onboarding plan.

Its responsibilities include:

- Interpreting customer requirements.
- Organising onboarding objectives.
- Identifying relevant activities.
- Defining dependencies.
- Supporting consistent onboarding planning.
- Producing structured planning outputs.

The agent provides a foundation for downstream onboarding
coordination.

**Technical documentation:**

[Onboarding Planning Agent README](agents/onboarding_planning/README.md)

---

### Agent #3 — Onboarding Coordinator Agent

The Onboarding Coordinator Agent is designed to assess
onboarding execution and coordination requirements.

Its responsibilities include:

- Processing structured onboarding plans.
- Assessing onboarding activities.
- Identifying dependencies and blockers.
- Supporting onboarding progress visibility.
- Producing structured coordination reports.

The implementation prioritises deterministic business logic
where language-model interpretation is unnecessary.

**Technical documentation:**

[Onboarding Coordinator Agent README](agents/onboarding_coordinator/README.md)

---

### Agent #4 — Customer Data Migration Agent

The Customer Data Migration Agent assesses customer data
migration requirements during SaaS onboarding.

Its responsibilities include:

- Reviewing available migration information.
- Assessing migration scope.
- Identifying missing requirements.
- Evaluating migration dependencies.
- Identifying migration risks.
- Producing structured migration assessments.

The agent is an assessment and planning component.

It does not independently execute production data migrations.

**Technical documentation:**

[Customer Data Migration Agent README](agents/customer_data_migration/README.md)

---

### Agent #5 — Customer Activation Agent

The Customer Activation Agent evaluates customer activation
using configurable product milestones and validated product
usage evidence.

Its responsibilities include:

- Product-specific activation definitions.
- Evidence validation.
- Milestone evaluation.
- Weighted activation progress.
- Evidence coverage assessment.
- Activation status classification.
- Time-to-value assessment.
- Blocker detection.
- Deterministic recommendations.
- Optional language-model advisory.
- Restricted outbound data projection.
- Structured AI output validation.
- Deterministic fallback.

The agent has been validated using two product configurations,
sixteen synthetic scenarios, 691 dedicated automated tests
and two controlled live API experiments.

Operational live AI processing remains restricted.

**Technical documentation:**

[Customer Activation Agent README](agents/customer_activation/README.md)

---

## 7. Planned Agents

### Agent #6 — Customer Education Agent

Planned architecture: LangChain and Retrieval-Augmented
Generation.

Intended responsibilities:

- Retrieve relevant product documentation.
- Identify appropriate learning resources.
- Support customer education requirements.
- Generate context-aware educational recommendations.
- Help Customer Success teams address knowledge gaps.

---

### Agent #7 — Customer Health Agent

Planned architecture: deterministic health scoring and
language-model advisory.

Intended responsibilities:

- Evaluate customer health indicators.
- Combine configurable health signals.
- Identify deteriorating customer health.
- Explain relevant assessment findings.
- Recommend human-reviewed investigation priorities.

---

### Agent #8 — Churn Risk Investigation Agent

Planned architecture: ReAct, LangGraph, tools and RAG.

Intended responsibilities:

- Investigate identified churn risk signals.
- Retrieve relevant customer information.
- Explore potential contributing factors.
- Identify missing information.
- Produce evidence-linked investigation findings.

The planned investigation workflow will require bounded
tool access and human oversight.

---

### Agent #9 — Customer Success Reporting Agent

Planned architecture: structured data aggregation and
language-model advisory.

Intended responsibilities:

- Aggregate Customer Success metrics.
- Prepare structured operational reports.
- Identify relevant trends.
- Generate management-level summaries.
- Support consistent reporting workflows.

---

### Agent #10 — Customer Feedback Intelligence Agent

Planned architecture: LLM classification, embeddings and
semantic analysis.

Intended responsibilities:

- Classify customer feedback.
- Identify recurring customer concerns.
- Group semantically related feedback.
- Surface potential product improvement themes.
- Support Customer Success and product team collaboration.

---

### Agent #11 — Renewal Readiness Agent

Planned architecture: LangGraph, RAG and conditional workflows.

Intended responsibilities:

- Assess renewal readiness.
- Review relevant customer success indicators.
- Identify unresolved customer risks.
- Retrieve supporting account information.
- Prepare human-reviewed renewal recommendations.

---

### Agent #12 — Expansion Opportunity Agent

Planned architecture: ReAct, LangGraph, RAG and tools.

Intended responsibilities:

- Investigate potential expansion opportunities.
- Review customer adoption and value signals.
- Identify relevant product opportunities.
- Evaluate available account context.
- Prepare evidence-based expansion recommendations.

---

### Agent #13 — AI Agent Deployment & Operations Agent

Planned architecture: infrastructure tooling, deterministic
validation and bounded AI assistance.

Intended responsibilities:

- Support deployment preparation.
- Validate agent configuration.
- Review deployment prerequisites.
- Assist with operational diagnostics.
- Support monitoring and maintenance.
- Identify configuration and execution issues.
- Assist with controlled deployment workflows.

This agent is intended to support the operational layer
of the library rather than act as another customer lifecycle
business agent.

It is not intended to replace deterministic CI/CD systems
or independently execute unrestricted infrastructure commands.

Its implementation will be informed by practical deployment
experience with the earlier agents.

---

## 8. Engineering Philosophy

The library follows a requirement-driven engineering approach.

Not every Customer Success problem requires a large language
model, vector database or autonomous agent framework.

Different problems require different computational approaches.

| Problem category | Preferred approach |
|---|---|
| Structured data validation | Deterministic schemas |
| Business rule evaluation | Python functions and rules |
| Numerical scoring | Deterministic calculations |
| Workflow coordination | Structured orchestration |
| Natural-language interpretation | Language models |
| Knowledge retrieval | Retrieval-Augmented Generation |
| Semantic similarity | Embeddings |
| Conditional multi-step investigation | LangGraph |
| Bounded tool-assisted reasoning | ReAct-style workflows |
| Infrastructure execution | Controlled deployment tooling |

The architecture should be as simple as the requirements
allow and as sophisticated as the requirements demand.

---

## 9. Hybrid AI Architecture

The library separates deterministic business logic from
language-model interpretation wherever appropriate.

```mermaid
flowchart TD
    A[Business Inputs] --> B[Structured Input Validation]
    B --> C[Deterministic Business Logic]
    C --> D[Authoritative Assessment]

    D --> E{AI Advisory Required and Permitted?}

    E -->|No| F[Deterministic Output]
    E -->|Yes| G[Restricted Advisory Context]

    G --> H[Language Model]
    H --> I[Structured Output Validation]

    I -->|Valid| J[Hybrid Output]
    I -->|Invalid or Unavailable| K[Deterministic Fallback]

    F --> L[Human Review]
    J --> L
    K --> L
```

This architecture is implemented in Agent #5.

Other agents use architectural approaches appropriate to
their individual requirements.

### Deterministic intelligence

Deterministic components are responsible for calculations,
validation and business rules that should remain reproducible.

### AI advisory intelligence

Language models provide supplementary interpretation,
summarisation, hypotheses and recommendations where appropriate.

### Governance

AI-generated content must not automatically become verified
customer evidence or authorised operational action.

---

## 10. Modular Agent Architecture

The library is designed around independently testable agents.

Each agent can contain its own:

- Input contracts.
- Domain schemas.
- Business logic.
- Validation rules.
- Workflow orchestration.
- AI advisory components, where required.
- Output contracts.
- Reporting components.
- Automated tests.
- Technical documentation.

The intended architecture allows agents to evolve without
requiring unnecessary changes to unrelated components.

Shared integration standards and cross-agent contracts will
continue to evolve as the library develops.

---

## 11. Technology Stack

### Implemented technologies

| Technology | Purpose |
|---|---|
| Python | Core agent development |
| Pydantic | Structured data contracts |
| OpenAI API | Language-model integration |
| LangChain Core | Prompt and runnable abstractions |
| LangChain OpenAI | Model integration |
| LangSmith | Tracing controls |
| Requests | HTTP integration support |
| Python Dotenv | Environment configuration |
| Beautiful Soup | HTML processing support |
| JSON | Structured configuration and outputs |
| Markdown | Human-readable reports |
| Pytest | Automated validation |
| Git | Version control |
| SHA-256 | Controlled experiment integrity verification |

### Planned technologies and capabilities

| Technology or capability | Intended application |
|---|---|
| Retrieval-Augmented Generation | Customer education and knowledge retrieval |
| Embeddings | Semantic feedback analysis and retrieval |
| Vector storage | Knowledge retrieval where required |
| LangGraph | Conditional investigation workflows |
| ReAct-style reasoning | Bounded tool-assisted investigations |
| Google Cloud Run | Agent execution infrastructure |
| Google Cloud Workflows | Inter-agent orchestration |
| Google Cloud Scheduler | Scheduled execution |
| Durable event delivery | Event-driven workflow initiation |
| Cloud monitoring | Operational observability |

Planned technologies are not presented as implemented
production capabilities.

---

## 12. Data and Integration Architecture

The library is designed to exchange structured information
between agents.

```mermaid
flowchart LR
    A[CRM and Customer Context] --> B[Sales Handoff]
    B --> C[Onboarding Plan]
    C --> D[Coordination Report]
    D --> E[Migration Assessment]

    B --> F[Activation Assessment]
    C --> F
    D --> F
    E --> F

    G[Product Usage Evidence] --> F
    H[Activation Definition] --> F

    F --> I[Human Review]
    F -. Planned .-> J[Customer Education]
    F -. Planned .-> K[Customer Health]
```

Agent #5 supports loading relevant context from the outputs
of Agents #1 through #4.

Product usage evidence remains a separate requirement for
evidence-based activation assessment.

The current implementation does not constitute a fully
deployed real-time multi-agent system.

---

## 13. Configurable Business Intelligence

Customer Success requirements differ between SaaS products.

The library aims to avoid unnecessarily hardcoding
product-specific business assumptions into reusable
assessment engines.

Agent #5 demonstrates this approach through versioned
activation definitions.

```text
configs/customer_activation/
├── analytics_activation_v1.json
└── crm_activation_v1.json
```

These configurations define product-specific:

- Activation milestones.
- Required and optional criteria.
- Evidence types.
- Thresholds.
- Milestone weights.
- Target activation durations.

The same assessment engine can evaluate both product
configurations.

This provides a foundation for supporting additional
SaaS products without redesigning the entire agent.

---

## 14. Repository Structure

The following is a simplified view of the current repository.

```text
customer-success-agent-library/
├── README.md
├── agents/
│   ├── sales_handoff/
│   │   └── README.md
│   ├── onboarding_planning/
│   │   └── README.md
│   ├── onboarding_coordinator/
│   │   └── README.md
│   ├── customer_data_migration/
│   │   └── README.md
│   └── customer_activation/
│       └── README.md
├── configs/
│   └── customer_activation/
│       ├── analytics_activation_v1.json
│       └── crm_activation_v1.json
├── tests/
├── requirements.txt
├── pytest.ini
├── pyproject.toml
└── .gitignore
```

Individual agent directories contain their implementation
modules and technical documentation.

Generated operational outputs, local credentials and
virtual environments are excluded from source control
through repository ignore rules.

---

## 15. Installation

### Development environment

The current development and validation environment uses
Python 3.15.2.

Compatibility with other Python versions has not yet been
comprehensively validated.

### Create a virtual environment

From the repository root:

```bash
python -m venv .venv
```

### Activate the environment

macOS or Linux:

```bash
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Check dependency compatibility

```bash
python -m pip check
```

The declared package versions match the tested development
environment.

A separate clean-environment installation test and broader
runtime compatibility assessment remain future tasks.

The repository is currently operated directly from its
source tree rather than distributed as a packaged Python
application.

---

## 16. Declared Dependencies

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

Dependencies are selected according to the requirements of
the implemented agents.

The project does not currently require every planned AI
framework or infrastructure technology to be installed.

Additional dependencies will be introduced when their
corresponding capabilities are implemented.

---

## 17. Quick Start: Customer Activation Agent

Agent #5 can be exercised using fictional product usage
evidence without making a paid language-model invocation.

### Run the fictional analytics scenario

```bash
python -m agents.customer_activation.cli \
  --scenario-file tests/customer_activation/fixtures/fully_activated.json \
  --definition configs/customer_activation/analytics_activation_v1.json \
  --json-summary
```

### Run the fictional delayed CRM scenario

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
| Target activation time | 21 days |
| Elapsed activation time | 30 days |

### Display available CLI options

```bash
python -m agents.customer_activation.cli --help
```

See the individual agent documentation for detailed
configuration, execution and reporting instructions.

---

## 18. Automated Testing Strategy

Automated testing is a central part of the library's
engineering process.

The testing strategy includes:

- Unit tests.
- Domain schema validation.
- Business rule validation.
- Evidence validation.
- Workflow tests.
- Integration tests.
- Synthetic scenario tests.
- Error handling tests.
- Structured AI output validation.
- Mocked language-model execution.
- Governance checks.
- Controlled execution integrity checks.
- Repository-wide regression testing.

The objective is to identify implementation errors before
introducing operational customer data or production
deployment.

Automated tests do not replace production monitoring,
security assessment or human evaluation.

---

## 19. Verified Testing Results

The latest verified repository regression reported:

| Metric | Result |
|---|---:|
| Complete repository passing tests | 1,070 |
| Customer Activation Agent passing tests | 691 |
| Earlier agent and shared tests | 379 |
| Test failures | 0 |
| Repository regression duration | 13.25 seconds |
| Dependency deprecation warnings | 17 |

The warnings relate to a deprecated asyncio function used
by the installed LangSmith dependency.

The current default Pytest configuration restricts test
discovery to the intended tests directory.

### Run all tests

```bash
python -m pytest -q --tb=short
```

### Run Customer Activation Agent tests

```bash
python -m pytest tests/customer_activation/ -q --tb=short
```

Test counts and execution times are development results,
not production performance guarantees.

---

## 20. Controlled Live AI Validation

The Customer Activation Agent has completed two controlled
live API experiments using a fictional CRM scenario.

The experiments evaluated:

- Restricted outbound data projection.
- Structured language-model output.
- Mandatory uncertainty requirements.
- Reference integrity.
- Application-level validation.
- Deterministic fallback.
- Preservation of business-critical assessment findings.

### Experiment results

| Metric | First experiment | Second experiment |
|---|---|---|
| Model | gpt-4.1-mini | gpt-4.1-mini |
| Validation outcome | Fallback | Completed |
| Execution mode | Fallback | Hybrid |
| Invocation attempts | 1 | 1 |
| Total tokens | 2,942 | 3,194 |
| Duration | 22.309s | 19.929s |
| Deterministic assessment unchanged | Yes | Yes |
| Human review required | Yes | Yes |
| External actions authorised | No | No |

The first experiment rejected AI output that did not satisfy
mandatory uncertainty requirements.

The implementation was subsequently strengthened through
provider schema improvements, revised prompt instructions
and additional validation tests.

The second experiment produced a structurally valid
hybrid assessment.

Human review identified semantic limitations despite the
successful structural validation.

The two experiments demonstrate both controlled fallback
and successful hybrid execution.

They do not establish general model reliability or
production readiness.

---

## 21. Cost-Conscious AI Engineering

The library prioritises appropriate AI usage rather than
invoking language models for every business operation.

Cost-conscious design principles include:

- Use deterministic logic for calculations.
- Avoid unnecessary model invocations.
- Restrict outbound advisory context.
- Configure model output limits.
- Control retries.
- Validate generated content.
- Preserve deterministic outputs when AI fails.
- Use synthetic evidence during development.
- Measure token consumption during controlled experiments.

### Agent #5 live experiment expenditure

| Metric | Total |
|---|---:|
| Input tokens | 3,902 |
| Output tokens | 2,234 |
| Total tokens | 6,136 |
| Model invocation attempts | 2 |
| Estimated API expenditure | USD 0.0051352 |

The cost estimate assumes USD 0.40 per million input tokens
and USD 1.60 per million output tokens.

It is not a verified billing amount.

This estimate covers only the two controlled Agent #5
experiments, not the entire library's development costs.

Production expenditure will depend on usage frequency,
model pricing, infrastructure, monitoring and other
operational requirements.

---

## 22. Reliability and Failure Handling

The library aims to preserve useful business outputs when
optional AI capabilities are unavailable or unsuccessful.

Agent #5 demonstrates this through three execution modes.

| Mode | Behaviour |
|---|---|
| Deterministic | Generate assessment using business rules |
| Hybrid | Combine deterministic findings with validated AI advisory |
| Fallback | Preserve deterministic assessment when requested AI advisory fails |

This approach reduces dependency on successful
language-model execution for business-critical assessments.

Fallback behaviour does not eliminate every possible
software or infrastructure failure.

Additional operational reliability mechanisms will be
required during production deployment.

---

## 23. Security and Privacy Principles

The library aims to minimise unnecessary exposure of
customer information.

Implemented controls vary by agent.

Agent #5 demonstrates:

- Structured input validation.
- Restricted outbound data projection.
- Local reference aliasing.
- Evidence reference validation.
- Provider output validation.
- Application-level AI validation.
- Controlled live execution.
- Sanitised provider error handling.
- Human review requirements.

The repository also excludes local credentials, generated
customer reports and virtual environments from normal
Git tracking.

Synthetic activation fixtures use fictional customer
identities.

These measures reduce specific risks but do not constitute
a comprehensive security audit, privacy certification or
guarantee of anonymisation.

Production deployments will require additional security
and data governance controls.

---

## 24. Human Review and Bounded Autonomy

The library is intended to support responsible automation.

Customer-facing decisions can have significant business
consequences.

The current Customer Activation Agent explicitly requires
human review and does not authorise external actions.

The broader library aims to distinguish between:

- Information collection.
- Evidence assessment.
- Analytical interpretation.
- Recommendation generation.
- Human approval.
- Operational execution.

A generated recommendation should not automatically become
an authorised action.

Future autonomous workflows will require explicit
permissions, approval boundaries, monitoring and
appropriate failure handling.

---

## 25. Planned Deployment Architecture

The intended deployment architecture separates individual
agent execution from cross-agent orchestration.

```mermaid
flowchart TD
    A[CRM Event or Scheduled Trigger] --> B[Authenticated Event Receiver]
    B --> C[Event Validation and Deduplication]
    C --> D[Durable Event Handoff]
    D --> E[Cloud Workflows]

    E --> F[Cloud Run Job: Agent 1]
    F --> G[Output Validation and Review]

    G --> H[Cloud Run Job: Agent 2]
    H --> I[Cloud Run Job: Agent 3]
    I --> J{Migration Assessment Required?}

    J -->|Yes| K[Cloud Run Job: Agent 4]
    J -->|No| L[Workflow Review]

    K --> L

    M[Product Usage Evidence] --> N[Activation Assessment Trigger]
    N --> O[Cloud Run Job: Agent 5]

    O --> P[Assessment Review]

    Q[Monitoring and Audit Controls] -. Supports .-> E
    Q -. Supports .-> O
```

This is a proposed deployment architecture.

The illustrated cloud services and orchestration have not
yet been deployed as an operational system.

The final architecture will be validated against actual
deployment requirements, security boundaries and costs.

---

## 26. Agent-Level and System-Level Orchestration

The planned architecture distinguishes two orchestration
responsibilities.

### Agent-level orchestration

Agent-level orchestration manages the internal execution
of a particular agent.

Examples include:

- Conditional reasoning.
- Retrieval.
- Tool selection.
- Investigation steps.
- Structured output validation.

LangGraph is planned for agents that require complex
conditional or stateful investigation workflows.

### System-level orchestration

System-level orchestration manages execution across
independently deployed agents.

Examples include:

- Triggering agent execution.
- Passing structured outputs.
- Managing workflow dependencies.
- Handling failures.
- Coordinating review requirements.
- Managing execution state.

Google Cloud Workflows is a planned option for this layer.

The two orchestration layers address different engineering
requirements and should not be unnecessarily conflated.

---

## 27. Operational Readiness Requirements

Before production deployment, the library will require
additional engineering and validation covering:

- Supported runtime selection.
- Reproducible installation.
- Containerisation.
- Secure credential management.
- Authentication and authorisation.
- Tenant isolation.
- Event validation.
- Idempotency.
- Durable workflow state.
- Retry policies.
- Operational logging.
- Monitoring and alerting.
- Human approval enforcement.
- Data retention.
- Infrastructure cost controls.
- Production security assessment.
- Operational customer validation.

These requirements will be addressed progressively as
the library moves from development to deployment.

---

## 28. Current Project Scorecard

| Engineering metric | Current result |
|---|---|
| Planned agents | 13 |
| Developed agents | 5 |
| Remaining planned agents | 8 |
| Agent development progress | 38.46% |
| Complete repository automated tests | 1,070 passing |
| Agent #5 automated tests | 691 passing |
| Agent #5 product configurations | 2 |
| Agent #5 synthetic scenarios | 16 |
| Agent #5 controlled live experiments | 2 |
| Agent #5 live hybrid execution | Demonstrated |
| Agent #5 live fallback | Demonstrated |
| Individual agent technical documentation | 5 developed agents |
| Production deployment | Pending |
| Fully autonomous customer lifecycle workflow | Not implemented |
| Production business outcome measurement | Pending |

This scorecard reflects the current development milestone.

It will evolve as additional agents are implemented and
validated.

---

## 29. Known Limitations

The current library has the following limitations:

1. Eight of the thirteen planned agents remain undeveloped.
2. The complete multi-agent system is not deployed.
3. Production scheduling and event orchestration are pending.
4. Operational customer validation is limited.
5. Customer Activation Agent live AI testing is limited to
   two experiments using one fictional CRM scenario.
6. Structural AI validation does not guarantee semantic
   correctness.
7. Restricted outbound data is not guaranteed to be anonymous.
8. Production authentication and tenant isolation require
   additional implementation.
9. Operational monitoring and approval enforcement remain
   future development tasks.
10. Clean-environment installation has not been independently
    validated.
11. Broader Python runtime compatibility remains unverified.
12. Production cost and Customer Success outcome improvements
    have not been measured.
13. Formal Python packaging remains incomplete.
14. Comprehensive security and privacy audits remain pending.

The project is intentionally transparent about these
limitations.

---

## 30. Development Roadmap

### Phase 1 — Customer onboarding and activation

Status: Five agents developed.

- Sales-to-CS Handoff Agent.
- Onboarding Planning Agent.
- Onboarding Coordinator Agent.
- Customer Data Migration Agent.
- Customer Activation Agent.

### Phase 2 — Customer adoption and health intelligence

Planned:

- Customer Education Agent.
- Customer Health Agent.
- Churn Risk Investigation Agent.

### Phase 3 — Customer Success intelligence and growth

Planned:

- Customer Success Reporting Agent.
- Customer Feedback Intelligence Agent.
- Renewal Readiness Agent.
- Expansion Opportunity Agent.

### Phase 4 — Deployment and operational intelligence

Planned:

- Secure agent deployment.
- Inter-agent workflow orchestration.
- Scheduled and event-driven execution.
- Operational monitoring.
- Human approval mechanisms.
- AI Agent Deployment & Operations Agent.

Deployment experiments may take place during earlier
development phases to inform the operational architecture.

---

## 31. Documentation Index

| Agent | Documentation |
|---|---|
| Sales-to-CS Handoff Agent | [Technical README](agents/sales_handoff/README.md) |
| Onboarding Planning Agent | [Technical README](agents/onboarding_planning/README.md) |
| Onboarding Coordinator Agent | [Technical README](agents/onboarding_coordinator/README.md) |
| Customer Data Migration Agent | [Technical README](agents/customer_data_migration/README.md) |
| Customer Activation Agent | [Technical README](agents/customer_activation/README.md) |

Individual agent documentation provides more detailed
implementation information, usage instructions, testing
results and known limitations.

---

## 32. Project Vision

The long-term vision of the Customer Success AI Agent
Library is to create a modular intelligence and automation
foundation for B2B SaaS Customer Success.

The project is built around a simple engineering principle:

> Automate what can be reliably automated.
> Use AI where it adds meaningful intelligence.
> Preserve human judgement where decisions require it.

The objective is not to maximise the number of language
models, frameworks or autonomous capabilities.

The objective is to develop useful Customer Success
systems that are reliable, maintainable, cost-conscious
and aligned with real business requirements.

The library will continue to evolve through incremental
implementation, automated testing, controlled experiments,
deployment experience and transparent documentation.

---

**Current milestone: 5 of 13 agents developed.**

**Next development milestone: Customer Education Agent
using LangChain and Retrieval-Augmented Generation.**
