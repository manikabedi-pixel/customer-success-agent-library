"""
LLM provider configuration and initialisation.

Agent #5 - Customer Activation Agent V0.1.0

AI advisory execution is disabled by default.

This module configures a LangChain chat model.
It does not invoke the model or authorise
external actions.
"""

import os

from collections.abc import Mapping
from enum import Enum

from langchain_core.language_models.chat_models import (
    BaseChatModel,
)

from langchain_openai import ChatOpenAI

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    ValidationError,
)


class LLMConfigurationError(ValueError):
    """Invalid LLM configuration."""


class LLMUnavailableError(RuntimeError):
    """Requested LLM provider is unavailable."""


class LLMProvider(str, Enum):

    OPENAI = "openai"


class LLMConfig(BaseModel):
    """
    Validated configuration for the AI advisory layer.
    """

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True,
        validate_assignment=True,
        allow_inf_nan=False,
    )

    enabled: bool = False

    provider: LLMProvider = LLMProvider.OPENAI

    model_name: str | None = Field(
        default=None,
        min_length=1,
    )

    timeout_seconds: float = Field(
        default=30.0,
        gt=0,
        le=120,
    )

    max_retries: int = Field(
        default=1,
        ge=0,
        le=2,
    )

    max_output_tokens: int = Field(
        default=2000,
        ge=256,
        le=8000,
    )

    api_key: SecretStr | None = Field(
        default=None,
        repr=False,
        exclude=True,
    )


def parse_boolean(
    value: str,
    variable_name: str,
) -> bool:
    """
    Parse explicit environment boolean values.
    """

    normalised = value.strip().lower()

    if normalised in {
        "true",
        "1",
        "yes",
        "on",
    }:

        return True

    if normalised in {
        "false",
        "0",
        "no",
        "off",
    }:

        return False

    raise LLMConfigurationError(
        f"Invalid boolean value for {variable_name}."
    )


def load_llm_config(
    environ: Mapping[str, str] | None = None,
) -> LLMConfig:
    """
    Load and validate LLM configuration.

    An explicit environment mapping can be supplied
    for isolated automated testing.
    """

    env = (
        os.environ
        if environ is None
        else environ
    )

    enabled = parse_boolean(
        env.get(
            "ACTIVATION_AI_ENABLED",
            "false",
        ),
        "ACTIVATION_AI_ENABLED",
    )

    model_name = env.get(
        "ACTIVATION_LLM_MODEL",
        "",
    ).strip() or None

    api_key = env.get(
        "OPENAI_API_KEY",
        "",
    ).strip() or None

    try:

        return LLMConfig(
            enabled=enabled,
            provider=env.get(
                "ACTIVATION_LLM_PROVIDER",
                "openai",
            ).strip().lower(),
            model_name=model_name,
            timeout_seconds=env.get(
                "ACTIVATION_LLM_TIMEOUT_SECONDS",
                "30",
            ),
            max_retries=env.get(
                "ACTIVATION_LLM_MAX_RETRIES",
                "1",
            ),
            max_output_tokens=env.get(
                "ACTIVATION_LLM_MAX_TOKENS",
                "2000",
            ),
            api_key=(
                SecretStr(api_key)
                if api_key
                else None
            ),
        )

    except ValidationError as exc:

        # Do not include raw validation inputs because
        # configuration may contain credentials.

        fields = sorted({
            ".".join(
                str(part)
                for part in error["loc"]
            )
            for error in exc.errors(
                include_input=False,
                include_context=False,
            )
        })

        raise LLMConfigurationError(
            "Invalid LLM configuration fields: "
            + ", ".join(fields)
        ) from None


def validate_provider_readiness(
    config: LLMConfig,
) -> None:
    """
    Confirm that an explicitly requested model
    has the required local configuration.

    This does not verify remote model availability
    or authenticate credentials with the provider.
    """

    if not config.enabled:

        raise LLMUnavailableError(
            "AI advisory execution is disabled."
        )

    if not config.model_name:

        raise LLMConfigurationError(
            "ACTIVATION_LLM_MODEL must be configured "
            "when AI advisory execution is enabled."
        )

    if (
        config.api_key is None
        or not config.api_key.get_secret_value().strip()
    ):

        raise LLMUnavailableError(
            "OpenAI API credentials are unavailable."
        )


def create_chat_model(
    config: LLMConfig,
) -> BaseChatModel:
    """
    Initialise a configured LangChain chat model.

    No prompt is submitted by this function.
    """

    validate_provider_readiness(config)

    if config.provider == LLMProvider.OPENAI:

        try:

            return ChatOpenAI(
                model=config.model_name,
                api_key=config.api_key,
                timeout=config.timeout_seconds,
                max_retries=config.max_retries,
                max_tokens=config.max_output_tokens,
            )

        except Exception:

            # Provider exceptions may contain sensitive
            # configuration details. Do not propagate
            # raw exception messages.

            raise LLMUnavailableError(
                "Unable to initialise the configured "
                "OpenAI chat model."
            ) from None

    raise LLMConfigurationError(
        "Unsupported LLM provider."
    )


def get_safe_configuration_summary(
    config: LLMConfig,
) -> dict:
    """
    Return configuration metadata without credentials.
    """

    return {
        "enabled": config.enabled,
        "provider": config.provider.value,
        "model_name": config.model_name,
        "timeout_seconds": config.timeout_seconds,
        "max_retries": config.max_retries,
        "max_output_tokens": config.max_output_tokens,
        "credentials_available": bool(
            config.api_key
            and config.api_key.get_secret_value().strip()
        ),
    }
