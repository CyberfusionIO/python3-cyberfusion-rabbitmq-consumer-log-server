from fastapi import Query
from typing import Any, Optional
from fastapi import Depends, HTTPException
from pydantic import UUID4
from sqlalchemy.orm import Session
from starlette import status
from starlette.requests import Request
from starlette.responses import HTMLResponse
from starlette.templating import Jinja2Templates

from cyberfusion.RabbitMQConsumerLogServer import database, pydantic_models
from cyberfusion.RabbitMQConsumerLogServer.dependencies import (
    validate_credentials,
    get_database_session,
)
from fastapi import APIRouter

from cyberfusion.RabbitMQConsumerLogServer.settings import settings

DEFAULT_LIMIT = 20

FILTER_COLUMNS = ["virtual_host_name", "exchange_name", "queue_name"]

router = APIRouter(dependencies=[Depends(validate_credentials)])

views = Jinja2Templates(directory=settings.views_directory)


def get_distinct_values(database_session: Session, column: str) -> list[str]:
    """Get distinct values of RPC request log column, for filter dropdown."""
    attribute = getattr(database.RPCRequestLog, column)

    return [
        value
        for (value,) in database_session.query(attribute)
        .distinct()
        .order_by(attribute)
        .all()
    ]


@router.get(  # type: ignore[untyped-decorator]
    "/rpc-requests",
    response_class=HTMLResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all RPC requests",
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Incorrect GUI password",
        },
    },
)
def rpc_requests_overview(
    request: Request,
    database_session: Session = Depends(get_database_session),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=20),
    offset: int = Query(
        default=0,
    ),
    virtual_host_name: Optional[str] = Query(default=None),
    exchange_name: Optional[str] = Query(default=None),
    queue_name: Optional[str] = Query(default=None),
    success: Optional[str] = Query(default=None, pattern="^(true|false)?$"),
) -> Any:
    filters = {
        key: value
        for key, value in {
            "virtual_host_name": virtual_host_name,
            "exchange_name": exchange_name,
            "queue_name": queue_name,
            "success": success,
        }.items()
        # Empty value means 'all' (dropdown default)
        if value
    }

    rpc_requests_query = database_session.query(database.RPCRequestLog).filter_by(
        **{key: value for key, value in filters.items() if key in FILTER_COLUMNS}
    )

    # Success is on RPC response, so RPC requests without one never match
    if success:
        rpc_requests_query = rpc_requests_query.join(database.RPCResponseLog).filter(
            database.RPCResponseLog.success == (success == "true")
        )

    rpc_requests_database_models = (
        rpc_requests_query
        # Order by ID as well, so that logs created at the same time are
        # still returned in a stable order (which pagination depends on)
        .order_by(
            database.RPCRequestLog.created_at.desc(),
            database.RPCRequestLog.id.desc(),
        )
        .limit(limit)
        .offset(offset)
        .all()
    )

    rpc_responses_database_models = (
        database_session.query(database.RPCResponseLog)
        .filter(
            database.RPCResponseLog.correlation_id.in_(
                [x.correlation_id for x in rpc_requests_database_models]
            )
        )
        .all()
    )

    rpc_requests_pydantic_models = []

    rpc_responses_pydantic_models = []

    for rpc_request in rpc_requests_database_models:
        rpc_requests_pydantic_models.append(
            pydantic_models.RPCRequestLogDatabase.model_validate(rpc_request)
        )

    for rpc_response in rpc_responses_database_models:
        rpc_responses_pydantic_models.append(
            pydantic_models.RPCResponseLogDatabase.model_validate(rpc_response)
        )

    # Get template

    return views.TemplateResponse(
        name="rpc_requests_overview.html",
        context={
            "request": request,
            "rpc_requests": rpc_requests_pydantic_models,
            "rpc_responses": {
                rpc_response.correlation_id: rpc_response
                for rpc_response in rpc_responses_pydantic_models
            },
            "total_rpc_requests": rpc_requests_query.count(),
            "offset": offset,
            "limit": limit,
            "filters": filters,
            "filter_options": {
                column: get_distinct_values(database_session, column)
                for column in FILTER_COLUMNS
            },
        },
    )


@router.get(  # type: ignore[untyped-decorator]
    "/rpc-requests/{correlation_id}",
    response_class=HTMLResponse,
    status_code=status.HTTP_200_OK,
    summary="Get single RPC request",
    responses={
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Incorrect GUI password",
        },
        status.HTTP_404_NOT_FOUND: {"description": "RPC request doesn't exist"},
    },
)
def rpc_request_detail(
    request: Request,
    correlation_id: UUID4,
    database_session: Session = Depends(get_database_session),
) -> Any:
    rpc_request_database_model = (
        database_session.query(database.RPCRequestLog)
        .filter(database.RPCRequestLog.correlation_id == str(correlation_id))
        .first()
    )

    if not rpc_request_database_model:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    rpc_request_pydantic_model = pydantic_models.RPCRequestLogDatabase.model_validate(
        rpc_request_database_model
    )

    rpc_response_database_model = (
        database_session.query(database.RPCResponseLog)
        .filter(database.RPCResponseLog.correlation_id == str(correlation_id))
        .first()
    )

    if rpc_response_database_model:
        rpc_response_pydantic_model = (
            pydantic_models.RPCResponseLogDatabase.model_validate(
                rpc_response_database_model
            )
        )
    else:
        rpc_response_pydantic_model = None

    return views.TemplateResponse(
        name="rpc_request_detail.html",
        context={
            "request": request,
            "rpc_request": rpc_request_pydantic_model,
            "rpc_response": rpc_response_pydantic_model,
        },
    )
