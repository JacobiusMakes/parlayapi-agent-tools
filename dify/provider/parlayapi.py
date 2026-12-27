from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError
from parlayapi_client import ApiError, fetch


class ParlayAPIProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        # /usage costs no credits. Only a refused key is a bad key: a used-up plan or a rate limit
        # still proves that the key is real.
        try:
            fetch(credentials, "/usage", kind=dict)
        except ApiError as exc:
            if exc.status in (402, 429):
                return
            raise ToolProviderCredentialValidationError(str(exc)) from exc
