from litellm.integrations.custom_logger import CustomLogger
from litellm.router_utils.add_retry_fallback_headers import get_hidden_params_dict

PROVIDER_PREFIX = "llm_provider-"
FORWARDED_PREFIX = "anthropic-ratelimit-unified-"


class RateLimitHeaderPassthrough(CustomLogger):
    async def async_post_call_response_headers_hook(
        self, data, user_api_key_dict, response, request_headers=None
    ):
        upstream = get_hidden_params_dict(response).get("additional_headers") or {}
        forwarded = {
            key[len(PROVIDER_PREFIX):]: str(value)
            for key, value in upstream.items()
            if key.startswith(PROVIDER_PREFIX + FORWARDED_PREFIX)
        }
        return forwarded or None


ratelimit_headers = RateLimitHeaderPassthrough()
