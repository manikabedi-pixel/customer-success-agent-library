"""
Allowlisted outbound AI advisory context.

Agent #5 - Customer Activation Agent V0.1.0

Constructs a restricted model-facing payload
from grounded deterministic assessment findings.

Does not invoke a model or authorise transmission.
"""

from dataclasses import dataclass, field
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
)

from agents.customer_activation.schemas import (
    ActivationStatus,
    MilestoneStatus,
    EvidenceType,
    ComparisonOperator,
    BlockerSeverity,
    RecommendationPriority,
)

from agents.customer_activation.reference_mapping import (
    ReferenceMapping,
    ReferenceMappingError,
    build_reference_mapping,
)

from agents.customer_activation.ai_validation import (
    AIValidationError,
)

from agents.customer_activation.prompts import (
    serialize_advisory_context,
    PromptContextError,
)


OUTBOUND_CONTEXT_VERSION = "1.0"


class OutboundContextError(ValueError):
    """Invalid restricted outbound context."""


MilestoneAlias = Annotated[
    str,
    Field(pattern=r"^MIL-[0-9]{3,}$"),
]

EvidenceAlias = Annotated[
    str,
    Field(pattern=r"^EVD-[0-9]{3,}$"),
]

BlockerAlias = Annotated[
    str,
    Field(pattern=r"^BLK-[0-9]{3,}$"),
]

RecommendationAlias = Annotated[
    str,
    Field(pattern=r"^REC-[0-9]{3,}$"),
]

Percentage = Annotated[
    float,
    Field(ge=0, le=100),
]

NonNegativeNumber = Annotated[
    float,
    Field(ge=0),
]

NonNegativeInteger = Annotated[
    int,
    Field(ge=0),
]


BlockerCategory = Literal[
    "required_milestone_incomplete",
    "missing_milestone_evidence",
    "conflicting_evidence",
    "activation_delay",
    "missing_activation_start",
    "missing_achievement_timestamp",
    "evidence_quality",
    "reported_onboarding_issue",
    "reported_dependency",
]


class OutboundBaseModel(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False,
        frozen=True,
    )


class OutboundProgress(OutboundBaseModel):

    total_milestones: NonNegativeInteger

    met_milestones: NonNegativeInteger

    not_met_milestones: NonNegativeInteger

    unknown_milestones: NonNegativeInteger

    required_milestones: NonNegativeInteger

    required_milestones_met: NonNegativeInteger

    completion_percentage: Percentage

    evidence_coverage_percentage: Percentage

    all_required_milestones_met: bool


class OutboundTimeToValue(OutboundBaseModel):

    target_days_to_activation: Annotated[
        int,
        Field(gt=0),
    ]

    elapsed_days: NonNegativeNumber | None

    actual_time_to_value_days: NonNegativeNumber | None

    target_exceeded: bool | None


class OutboundMilestone(OutboundBaseModel):

    milestone_id: MilestoneAlias

    required: bool

    status: MilestoneStatus

    evidence_type: EvidenceType

    operator: ComparisonOperator

    threshold: float

    weight: Annotated[
        float,
        Field(gt=0),
    ]

    evidence_ids: list[EvidenceAlias]


class OutboundBlocker(OutboundBaseModel):

    blocker_id: BlockerAlias

    category: BlockerCategory

    severity: BlockerSeverity

    verified: bool

    related_milestone_ids: list[MilestoneAlias]

    evidence_ids: list[EvidenceAlias]


class OutboundRecommendation(OutboundBaseModel):

    recommendation_id: RecommendationAlias

    priority: RecommendationPriority

    related_milestone_ids: list[MilestoneAlias]

    related_blocker_ids: list[BlockerAlias]

    evidence_ids: list[EvidenceAlias]


class OutboundReferenceCatalogue(OutboundBaseModel):

    milestone_ids: list[MilestoneAlias]

    evidence_ids: list[EvidenceAlias]

    blocker_ids: list[BlockerAlias]

    deterministic_recommendation_ids: list[
        RecommendationAlias
    ]

    source_references: list[str] = Field(
        default_factory=list,
        max_length=0,
    )


class OutboundEvidenceGrounding(OutboundBaseModel):

    accepted_reference_count: NonNegativeInteger

    rejected_record_count: NonNegativeInteger

    conflict_count: NonNegativeInteger

    reference_policy: Literal[
        "accepted_evidence_only"
    ] = "accepted_evidence_only"


class OutboundGovernance(OutboundBaseModel):

    deterministic_assessment_authoritative: Literal[
        True
    ] = True

    ai_insights_verified: Literal[
        False
    ] = False

    requires_human_review: Literal[
        True
    ] = True

    action_authorized: Literal[
        False
    ] = False


class OutboundAdvisoryContext(OutboundBaseModel):

    outbound_context_version: Literal[
        "1.0"
    ] = OUTBOUND_CONTEXT_VERSION

    assessment_authority: Literal[
        "deterministic_engine"
    ] = "deterministic_engine"

    activation_status: ActivationStatus

    activation_progress: OutboundProgress

    time_to_value: OutboundTimeToValue

    milestone_assessments: list[OutboundMilestone]

    blockers: list[OutboundBlocker]

    deterministic_recommendations: list[
        OutboundRecommendation
    ]

    reference_catalogue: OutboundReferenceCatalogue

    evidence_grounding: OutboundEvidenceGrounding

    governance: OutboundGovernance = Field(
        default_factory=OutboundGovernance
    )


@dataclass
class OutboundProjection:

    payload: OutboundAdvisoryContext

    reference_mapping: ReferenceMapping = field(
        repr=False
    )

    def model_facing_context(self) -> dict:

        return self.payload.model_dump(
            mode="json"
        )


def project_outbound_context(
    grounded_context: dict,
) -> OutboundProjection:
    """
    Build a new payload using explicitly
    selected fields.

    No unrestricted dictionaries or customer
    descriptions are copied into the payload.
    """

    try:

        mapping = build_reference_mapping(
            grounded_context
        )

        progress = grounded_context[
            "activation_progress"
        ]

        time_to_value = grounded_context[
            "time_to_value"
        ]

        grounding = grounded_context[
            "evidence_grounding"
        ]

        definitions = {
            item["milestone_id"]: item
            for item in grounded_context[
                "activation_definition"
            ]["milestones"]
        }

        milestones = []

        for item in grounded_context[
            "milestone_assessments"
        ]:

            definition = definitions[
                item["milestone_id"]
            ]

            milestones.append(
                OutboundMilestone(
                    milestone_id=mapping.encode(
                        "milestone_ids",
                        item["milestone_id"],
                    ),
                    required=item["required"],
                    status=item["status"],
                    evidence_type=definition[
                        "evidence_type"
                    ],
                    operator=definition["operator"],
                    threshold=definition["threshold"],
                    weight=item["weight"],
                    evidence_ids=mapping.encode_many(
                        "evidence_ids",
                        item["evidence_ids"],
                    ),
                )
            )

        blockers = []

        for item in grounded_context["blockers"]:

            blockers.append(
                OutboundBlocker(
                    blocker_id=mapping.encode(
                        "blocker_ids",
                        item["blocker_id"],
                    ),
                    category=item["category"],
                    severity=item["severity"],
                    verified=item["verified"],
                    related_milestone_ids=(
                        mapping.encode_many(
                            "milestone_ids",
                            item["related_milestone_ids"],
                        )
                    ),
                    evidence_ids=mapping.encode_many(
                        "evidence_ids",
                        item["evidence_ids"],
                    ),
                )
            )

        recommendations = []

        for item in grounded_context[
            "deterministic_recommendations"
        ]:

            recommendations.append(
                OutboundRecommendation(
                    recommendation_id=mapping.encode(
                        "deterministic_recommendation_ids",
                        item["recommendation_id"],
                    ),
                    priority=item["priority"],
                    related_milestone_ids=(
                        mapping.encode_many(
                            "milestone_ids",
                            item["related_milestone_ids"],
                        )
                    ),
                    related_blocker_ids=(
                        mapping.encode_many(
                            "blocker_ids",
                            item["related_blocker_ids"],
                        )
                    ),
                    evidence_ids=mapping.encode_many(
                        "evidence_ids",
                        item["evidence_ids"],
                    ),
                )
            )

        payload = OutboundAdvisoryContext(
            activation_status=grounded_context[
                "activation_status"
            ],
            activation_progress=OutboundProgress(
                total_milestones=progress[
                    "total_milestones"
                ],
                met_milestones=progress[
                    "met_milestones"
                ],
                not_met_milestones=progress[
                    "not_met_milestones"
                ],
                unknown_milestones=progress[
                    "unknown_milestones"
                ],
                required_milestones=progress[
                    "required_milestones"
                ],
                required_milestones_met=progress[
                    "required_milestones_met"
                ],
                completion_percentage=progress[
                    "completion_percentage"
                ],
                evidence_coverage_percentage=progress[
                    "evidence_coverage_percentage"
                ],
                all_required_milestones_met=progress[
                    "all_required_milestones_met"
                ],
            ),
            time_to_value=OutboundTimeToValue(
                target_days_to_activation=time_to_value[
                    "target_days_to_activation"
                ],
                elapsed_days=time_to_value[
                    "elapsed_days"
                ],
                actual_time_to_value_days=time_to_value[
                    "actual_time_to_value_days"
                ],
                target_exceeded=time_to_value[
                    "target_exceeded"
                ],
            ),
            milestone_assessments=milestones,
            blockers=blockers,
            deterministic_recommendations=recommendations,
            reference_catalogue=(
                OutboundReferenceCatalogue.model_validate(
                    mapping.outbound_catalogue()
                )
            ),
            evidence_grounding=OutboundEvidenceGrounding(
                accepted_reference_count=grounding[
                    "accepted_reference_count"
                ],
                rejected_record_count=grounding[
                    "rejected_record_count"
                ],
                conflict_count=grounding[
                    "conflict_count"
                ],
            ),
        )

        serialize_advisory_context(
            payload.model_dump(mode="json")
        )

    except (
        KeyError,
        TypeError,
        ValidationError,
        ReferenceMappingError,
        AIValidationError,
        PromptContextError,
    ):

        raise OutboundContextError(
            "Restricted outbound context could "
            "not be constructed."
        ) from None

    return OutboundProjection(
        payload=payload,
        reference_mapping=mapping,
    )
