from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response

from itime.auth.security import now
from itime.auth.session import authorized, check_ai_access
from itime.review.job_service import (
    enqueue_review_question,
    enqueue_review_report,
)
from itime.review.memory_service import (
    confirm_memory_proposal,
    create_memory,
    list_memories,
    memory_detail,
    memory_settings,
    memory_settings_result,
    reject_memory_proposal,
    restore_memory,
    search_memory_by_query,
    trash_memory,
    update_memory,
    update_memory_settings,
)
from itime.review.memory_suggestions import memory_suggestions
from itime.review.schemas import (
    MemoryCreateInput,
    MemoryKind,
    MemoryLifecycleInput,
    MemoryProposalActionInput,
    MemorySearchInput,
    MemorySettingsUpdateInput,
    MemoryUpdateInput,
    ReviewAnnotationCreateInput,
    ReviewAnnotationDeleteInput,
    ReviewAnnotationUpdateInput,
    ReviewCreateInput,
    ReviewFactsUpdateInput,
    ReviewQuestionGenerationInput,
    ReviewReportGenerationInput,
)
from itime.review.service import (
    create_annotation,
    create_or_get_review,
    delete_annotation,
    list_reviews,
    review_detail,
    review_report_detail,
    update_annotation,
    update_review_facts,
)

router = APIRouter(prefix="/api/v1", tags=["复盘与记忆"])


@router.get("/reviews")
async def get_reviews(
    request: Request,
    before_date: date | None = None,
    before_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
) -> dict:
    async with authorized(request) as identity:
        return await list_reviews(
            identity.session,
            identity.user.id,
            before_date=before_date,
            before_id=before_id,
            limit=limit,
        )


@router.post("/reviews", status_code=201)
async def create_review(
    data: ReviewCreateInput,
    request: Request,
    response: Response,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        result = await create_or_get_review(
            identity.session,
            identity.user.id,
            data,
            current_time=current_time,
        )
        if not result["created"]:
            response.status_code = 200
        return result


@router.get("/reviews/{review_id}")
async def get_review(review_id: UUID, request: Request) -> dict:
    current_time = now()
    async with authorized(request) as identity:
        return await review_detail(
            identity.session,
            identity.user.id,
            review_id,
            current_time=current_time,
        )


@router.put("/reviews/{review_id}/facts")
async def save_review_facts(
    review_id: UUID,
    data: ReviewFactsUpdateInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await update_review_facts(
            identity.session,
            identity.user.id,
            review_id,
            data,
            current_time=current_time,
        )


@router.post("/reviews/{review_id}/questions", status_code=202)
async def create_review_question(
    review_id: UUID,
    data: ReviewQuestionGenerationInput,
    request: Request,
) -> dict:
    async with authorized(request, write=True) as identity:
        check_ai_access(identity.user)
        return await enqueue_review_question(
            identity.session,
            identity.user.id,
            review_id,
            data,
            timeout_seconds=request.app.state.settings.ai_job_timeout_seconds,
        )


@router.post("/reviews/{review_id}/reports", status_code=202)
async def create_review_report(
    review_id: UUID,
    data: ReviewReportGenerationInput,
    request: Request,
) -> dict:
    async with authorized(request, write=True) as identity:
        check_ai_access(identity.user)
        return await enqueue_review_report(
            identity.session,
            identity.user.id,
            review_id,
            data,
            timeout_seconds=request.app.state.settings.ai_job_timeout_seconds,
        )


@router.get("/reviews/{review_id}/reports/{version}")
async def get_review_report(
    review_id: UUID,
    version: int,
    request: Request,
) -> dict:
    async with authorized(request) as identity:
        return await review_report_detail(
            identity.session,
            identity.user.id,
            review_id,
            version,
        )


@router.post("/review-reports/{report_id}/annotations", status_code=201)
async def add_review_annotation(
    report_id: UUID,
    data: ReviewAnnotationCreateInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await create_annotation(
            identity.session,
            identity.user.id,
            report_id,
            data,
            current_time=current_time,
        )


@router.put("/review-annotations/{annotation_id}")
async def edit_review_annotation(
    annotation_id: UUID,
    data: ReviewAnnotationUpdateInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await update_annotation(
            identity.session,
            identity.user.id,
            annotation_id,
            data,
            current_time=current_time,
        )


@router.delete("/review-annotations/{annotation_id}")
async def remove_review_annotation(
    annotation_id: UUID,
    data: ReviewAnnotationDeleteInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await delete_annotation(
            identity.session,
            identity.user.id,
            annotation_id,
            data,
            current_time=current_time,
        )


@router.post("/memory-proposals/{proposal_id}/confirm")
async def confirm_proposal(
    proposal_id: UUID,
    data: MemoryProposalActionInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await confirm_memory_proposal(
            identity.session,
            identity.user.id,
            proposal_id,
            data,
            current_time=current_time,
        )


@router.post("/memory-proposals/{proposal_id}/reject")
async def reject_proposal(
    proposal_id: UUID,
    data: MemoryProposalActionInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await reject_memory_proposal(
            identity.session,
            identity.user.id,
            proposal_id,
            data,
            current_time=current_time,
        )


@router.get("/memory-suggestions")
async def get_memory_suggestions(request: Request) -> dict:
    async with authorized(request) as identity:
        return await memory_suggestions(identity.session, identity.user.id, now())


@router.get("/memory-settings")
async def get_memory_settings(request: Request) -> dict:
    async with authorized(request) as identity:
        settings = await memory_settings(identity.session, identity.user.id)
        return {"settings": memory_settings_result(settings)}


@router.put("/memory-settings")
async def save_memory_settings(
    data: MemorySettingsUpdateInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await update_memory_settings(
            identity.session,
            identity.user.id,
            data,
            current_time=current_time,
        )


@router.get("/memories")
async def get_memories(
    request: Request,
    lifecycle: Literal["active", "trashed"] = "active",
    query: Annotated[str, Query(max_length=200)] = "",
    kind: MemoryKind | None = None,
    before_time: datetime | None = None,
    before_id: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
) -> dict:
    async with authorized(request) as identity:
        return await list_memories(
            identity.session,
            identity.user.id,
            lifecycle=lifecycle,
            query=query,
            kind=kind,
            before_time=before_time,
            before_id=before_id,
            limit=limit,
        )


@router.post("/memories", status_code=201)
async def create_manual_memory(
    data: MemoryCreateInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await create_memory(
            identity.session,
            identity.user.id,
            data,
            current_time=current_time,
        )


@router.get("/memories/{memory_id}")
async def get_memory(memory_id: UUID, request: Request) -> dict:
    async with authorized(request) as identity:
        return {
            "memory": await memory_detail(
                identity.session,
                identity.user.id,
                memory_id,
            )
        }


@router.put("/memories/{memory_id}")
async def edit_memory(
    memory_id: UUID,
    data: MemoryUpdateInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await update_memory(
            identity.session,
            identity.user.id,
            memory_id,
            data,
            current_time=current_time,
        )


@router.delete("/memories/{memory_id}")
async def delete_memory(
    memory_id: UUID,
    data: MemoryLifecycleInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await trash_memory(
            identity.session,
            identity.user.id,
            memory_id,
            data,
            current_time=current_time,
        )


@router.post("/memories/{memory_id}/restore")
async def recover_memory(
    memory_id: UUID,
    data: MemoryLifecycleInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request, write=True) as identity:
        return await restore_memory(
            identity.session,
            identity.user.id,
            memory_id,
            data,
            current_time=current_time,
        )


@router.post("/memory:search")
async def search_memory_endpoint(
    data: MemorySearchInput,
    request: Request,
) -> dict:
    current_time = now()
    async with authorized(request) as identity:
        return await search_memory_by_query(
            identity.session,
            identity.user.id,
            query=data.query,
            limit=data.limit,
            current_time=current_time,
        )
