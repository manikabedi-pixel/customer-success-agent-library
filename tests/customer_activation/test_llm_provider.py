"""
Automated tests for LLM provider configuration.

Agent #5 - Customer Activation Agent V0.1.0

No external API calls are performed.
"""

import json

from unittest.mock import patch

import pytest

from agents.customer_activation.llm_provider import (
    LLMConfig,
    LLMProvider,
    LLMConfigurationError,
    LLMUnavailableError,
    load_llm_config,
    create_chat_model,
    get_safe_configuration_summary,
)


def enabled_environment():

    return {
        "ACTIVATION_AI_ENABLED": "true",
        "ACTIVATION_LLM_PROVIDER": "openai",
        "ACTIVATION_LLM_MODEL": "synthetic-test-model",
        "OPENAI_API_KEY": "synthetic-test-key",
    }


# --------------------------------------------------
# Default configuration: 1 test
# --------------------------------------------------

def test_default_configuration():

    config = load_llm_config({})

    assert config.enabled is False

    assert config.provider == LLMProvider.OPENAI

    assert config.model_name is None

    assert config.api_key is None

    assert config.timeout_seconds == 30.0

    assert config.max_retries == 1

    assert config.max_output_tokens == 2000


# --------------------------------------------------
# Boolean parsing: 4 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "value,expected",
    [
        ("true", True),
        ("YES", True),
        ("false", False),
        ("0", False),
    ],
)
def test_boolean_configuration(value, expected):

    config = load_llm_config({
        "ACTIVATION_AI_ENABLED": value,
    })

    assert config.enabled is expected


# --------------------------------------------------
# Invalid configuration: 6 tests
# --------------------------------------------------

@pytest.mark.parametrize(
    "environment",
    [
        {
            "ACTIVATION_AI_ENABLED": "invalid",
        },
        {
            "ACTIVATION_LLM_PROVIDER": "unsupported",
        },
        {
            "ACTIVATION_LLM_TIMEOUT_SECONDS": "-1",
        },
        {
            "ACTIVATION_LLM_TIMEOUT_SECONDS": "nan",
        },
        {
            "ACTIVATION_LLM_MAX_RETRIES": "10",
        },
        {
            "ACTIVATION_LLM_MAX_TOKENS": "100000",
        },
    ],
)
def test_invalid_configuration(environment):

    with pytest.raises(LLMConfigurationError):

        load_llm_config(environment)


# --------------------------------------------------
# Provider readiness: 3 tests
# --------------------------------------------------

def test_disabled_model_not_created():

    config = load_llm_config({})

    with patch(
        "agents.customer_activation.llm_provider.ChatOpenAI"
    ) as constructor:

        with pytest.raises(LLMUnavailableError):

            create_chat_model(config)

        constructor.assert_not_called()


def test_missing_model_rejected():

    config = load_llm_config({
        "ACTIVATION_AI_ENABLED": "true",
    })

    with pytest.raises(
        LLMConfigurationError,
        match="ACTIVATION_LLM_MODEL",
    ):

        create_chat_model(config)


def test_missing_credentials_rejected():

    config = load_llm_config({
        "ACTIVATION_AI_ENABLED": "true",
        "ACTIVATION_LLM_MODEL": "synthetic-test-model",
    })

    with pytest.raises(
        LLMUnavailableError,
        match="credentials",
    ):

        create_chat_model(config)


# --------------------------------------------------
# Model initialisation: 3 tests
# --------------------------------------------------

def test_model_constructor_configuration():

    environment = enabled_environment()

    environment.update({
        "ACTIVATION_LLM_TIMEOUT_SECONDS": "25",
        "ACTIVATION_LLM_MAX_RETRIES": "0",
        "ACTIVATION_LLM_MAX_TOKENS": "1500",
    })

    config = load_llm_config(environment)

    with patch(
        "agents.customer_activation.llm_provider.ChatOpenAI"
    ) as constructor:

        model = create_chat_model(config)

        constructor.assert_called_once()

        arguments = constructor.call_args.kwargs

        assert arguments["model"] == config.model_name

        assert arguments["timeout"] == 25.0

        assert arguments["max_retries"] == 0

        assert arguments["max_tokens"] == 1500

        assert model is constructor.return_value

        model.invoke.assert_not_called()


def test_credentials_forwarded_to_constructor():

    config = load_llm_config(
        enabled_environment()
    )

    with patch(
        "agents.customer_activation.llm_provider.ChatOpenAI"
    ) as constructor:

        create_chat_model(config)

        key = constructor.call_args.kwargs["api_key"]

        assert (
            key.get_secret_value()
            == "synthetic-test-key"
        )


def test_provider_initialisation_error_sanitised():

    config = load_llm_config(
        enabled_environment()
    )

    with patch(
        "agents.customer_activation.llm_provider.ChatOpenAI",
        side_effect=RuntimeError(
            "Sensitive detail: synthetic-test-key"
        ),
    ):

        with pytest.raises(
            LLMUnavailableError
        ) as error:

            create_chat_model(config)

        assert "synthetic-test-key" not in str(error.value)


# --------------------------------------------------
# Credential protection: 3 tests
# --------------------------------------------------

def test_credentials_excluded_from_summary():

    config = load_llm_config(
        enabled_environment()
    )

    summary = get_safe_configuration_summary(
        config
    )

    assert summary["credentials_available"] is True

    assert "api_key" not in summary

    assert "synthetic-test-key" not in json.dumps(summary)


def test_credentials_excluded_from_serialisation():

    config = load_llm_config(
        enabled_environment()
    )

    assert "api_key" not in config.model_dump()

    assert "synthetic-test-key" not in config.model_dump_json()


def test_credentials_excluded_from_repr():

    config = load_llm_config(
        enabled_environment()
    )

    assert "synthetic-test-key" not in repr(config)
