import httpx

from sidebyside.models import CapturedResponse, TestRequest


def send_request(client: httpx.Client, request: TestRequest) -> CapturedResponse:
    try:
        response = client.request(request.method, request.path, json=request.body)
    except httpx.HTTPError as error:
        return CapturedResponse(error=f"{type(error).__name__}: {error}")

    return CapturedResponse(status_code=response.status_code, body=response.text)