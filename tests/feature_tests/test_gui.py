import uuid

import pytest
from sqlalchemy.orm import Session
from cyberfusion.RabbitMQConsumerLogServer.gui import DEFAULT_LIMIT
from cyberfusion.RabbitMQConsumerLogServer.settings import settings
from fastapi.testclient import TestClient

from typing import List
from cyberfusion.RabbitMQConsumerLogServer import database


def test_get_rpc_requests_overview(
    test_client: TestClient,
    rpc_request_logs: List[database.RPCRequestLog],
    rpc_response_logs: List[database.RPCResponseLog],
) -> None:
    response = test_client.get(
        "/rpc-requests",
        auth=("ignored", settings.gui_password),
    )

    assert response.status_code == 200
    assert rpc_request_logs[0].correlation_id in response.text


def test_get_rpc_requests_overview_limit(
    test_client: TestClient, rpc_request_logs: List[database.RPCRequestLog]
) -> None:
    correlation_ids = [
        rpc_request_log.correlation_id for rpc_request_log in rpc_request_logs
    ]

    response = test_client.get(
        "/rpc-requests",
        params={"limit": 1},
        auth=("ignored", settings.gui_password),
    )

    assert response.status_code == 200
    assert correlation_ids[0] in response.text

    for correlation_id in correlation_ids[1:]:
        assert correlation_id not in response.text


def test_get_rpc_requests_overview_offset(
    test_client: TestClient, rpc_request_logs: List[database.RPCRequestLog]
) -> None:
    correlation_ids = [
        rpc_request_log.correlation_id for rpc_request_log in rpc_request_logs
    ]

    response = test_client.get(
        "/rpc-requests",
        params={"offset": 1},
        auth=("ignored", settings.gui_password),
    )

    assert response.status_code == 200
    assert correlation_ids[0] not in response.text

    for correlation_id in correlation_ids[1:][:DEFAULT_LIMIT]:
        assert correlation_id in response.text


def test_get_rpc_requests_overview_limit_offset(
    test_client: TestClient, rpc_request_logs: List[database.RPCRequestLog]
) -> None:
    correlation_ids = [
        rpc_request_log.correlation_id for rpc_request_log in rpc_request_logs
    ]

    response = test_client.get(
        "/rpc-requests",
        params={"offset": 1, "limit": 1},
        auth=("ignored", settings.gui_password),
    )

    assert response.status_code == 200
    assert correlation_ids[1] in response.text

    del correlation_ids[1]

    for correlation_id in correlation_ids:
        assert correlation_id not in response.text


def test_get_rpc_request_detail(
    test_client: TestClient, rpc_request_logs: List[database.RPCRequestLog]
) -> None:
    response = test_client.get(
        "/rpc-requests/" + rpc_request_logs[0].correlation_id,
        auth=("ignored", settings.gui_password),
    )

    assert response.status_code == 200
    assert rpc_request_logs[0].correlation_id in response.text


@pytest.mark.parametrize("column", ["virtual_host_name", "exchange_name", "queue_name"])
def test_get_rpc_requests_overview_filter(
    test_client: TestClient,
    rpc_request_logs: List[database.RPCRequestLog],
    column: str,
) -> None:
    rows = [
        (rpc_request_log.correlation_id, getattr(rpc_request_log, column))
        for rpc_request_log in rpc_request_logs
    ]

    value = rows[0][1]

    response = test_client.get(
        "/rpc-requests",
        params={column: value, "limit": 20},
        auth=("ignored", settings.gui_password),
    )

    assert response.status_code == 200

    matching_correlation_ids = [
        correlation_id for correlation_id, row_value in rows if row_value == value
    ]

    assert matching_correlation_ids

    for correlation_id, _ in rows:
        if correlation_id in matching_correlation_ids[:20]:
            assert correlation_id in response.text
        else:
            assert correlation_id not in response.text

    assert f"({len(matching_correlation_ids)} total)" in response.text


@pytest.mark.parametrize("success", [True, False])
def test_get_rpc_requests_overview_filter_success(
    test_client: TestClient,
    rpc_request_logs: List[database.RPCRequestLog],
    rpc_response_logs: List[database.RPCResponseLog],
    success: bool,
) -> None:
    successes = {
        rpc_response_log.correlation_id: rpc_response_log.success
        for rpc_response_log in rpc_response_logs
    }

    rows = [
        (
            rpc_request_log.correlation_id,
            successes[rpc_request_log.correlation_id],
        )
        for rpc_request_log in rpc_request_logs
    ]

    response = test_client.get(
        "/rpc-requests",
        params={"success": str(success).lower(), "limit": 20},
        auth=("ignored", settings.gui_password),
    )

    assert response.status_code == 200

    matching_correlation_ids = [
        correlation_id for correlation_id, row_value in rows if row_value is success
    ]

    assert matching_correlation_ids

    for correlation_id, _ in rows:
        if correlation_id in matching_correlation_ids[:20]:
            assert correlation_id in response.text
        else:
            assert correlation_id not in response.text

    assert f"({len(matching_correlation_ids)} total)" in response.text


def test_get_rpc_requests_overview_filter_empty_means_all(
    test_client: TestClient, rpc_request_logs: List[database.RPCRequestLog]
) -> None:
    response = test_client.get(
        "/rpc-requests",
        params={
            "virtual_host_name": "",
            "exchange_name": "",
            "queue_name": "",
            "success": "",
        },
        auth=("ignored", settings.gui_password),
    )

    assert response.status_code == 200
    assert f"({len(rpc_request_logs)} total)" in response.text


def test_get_rpc_requests_overview_filter_options(
    test_client: TestClient, rpc_request_logs: List[database.RPCRequestLog]
) -> None:
    values = {
        getattr(rpc_request_log, column)
        for rpc_request_log in rpc_request_logs
        for column in ["virtual_host_name", "exchange_name", "queue_name"]
    }

    response = test_client.get(
        "/rpc-requests",
        auth=("ignored", settings.gui_password),
    )

    assert response.status_code == 200

    for value in values:
        assert f'<option value="{value}"' in response.text


def test_get_rpc_requests_overview_filter_kept_in_pagination(
    test_client: TestClient, database_session: Session
) -> None:
    for _ in range(3):
        database_session.add(
            database.RPCRequestLog(
                correlation_id=str(uuid.uuid4()),
                request_payload="{}",
                virtual_host_name="filtered",
                exchange_name="exchange",
                queue_name="queue",
                hostname="hostname",
                rabbitmq_username="username",
            )
        )

    database_session.commit()

    response = test_client.get(
        "/rpc-requests",
        params={"virtual_host_name": "filtered", "limit": 1, "offset": 1},
        auth=("ignored", settings.gui_password),
    )

    assert response.status_code == 200
    assert "virtual_host_name=filtered&amp;offset=0&amp;limit=1" in response.text
    assert "virtual_host_name=filtered&amp;offset=2&amp;limit=1" in response.text
