"""Comment routes (list / create / delete)."""

from datetime import datetime
from typing import List, Optional

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, Path

from dependencies import (
    get_current_user_optional,
    require_role,
)
from models.comment import Comment
from models.user import User
from schemas.schemas import CommentCreate, CommentCreatedOut, CommentOut, OkOut

router = APIRouter(prefix="/api/recipes/{recipe_id}/comments", tags=["comments"])

_admin_dep = require_role("admin")


@router.get("", response_model=List[CommentOut])
async def list_comments(recipe_id: str = Path(...)):
    rid = PydanticObjectId(recipe_id)
    comments = await Comment.find(Comment.recipe == rid).sort("+created_at").to_list()

    return [
        CommentOut(
            id=str(c.id),
            name=c.name,
            body=c.body,
            created_at=int(c.created_at.timestamp() * 1000) if c.created_at else 0,
        )
        for c in comments
    ]


@router.post("", response_model=CommentCreatedOut)
async def create_comment(
    body: CommentCreate,
    recipe_id: str = Path(...),
    user: Optional[User] = Depends(get_current_user_optional),
):
    if not body.body:
        raise HTTPException(400, "Comment body is required.")

    rid = PydanticObjectId(recipe_id)

    name = body.name
    if not name:
        if user:
            name = user.display_name or user.username or "Anonymous"
        else:
            name = "Anonymous"

    email = body.email or ""
    if not email and user:
        email = user.email or ""

    comment = Comment(
        recipe=rid,
        user=user.id if user else None,
        name=name,
        email=email,
        body=body.body,
    )
    await comment.insert()

    created = int(comment.created_at.timestamp() * 1000) if comment.created_at else int(
        datetime.utcnow().timestamp() * 1000
    )

    return CommentCreatedOut(
        id=str(comment.id),
        recipe_id=recipe_id,
        name=comment.name,
        body=comment.body,
        created_at=created,
    )


@router.delete("/{comment_id}", response_model=OkOut)
async def delete_comment(
    recipe_id: str = Path(...),
    comment_id: str = Path(...),
    _user: User = Depends(_admin_dep),
):
    cid = PydanticObjectId(comment_id)
    await Comment.find(Comment.id == cid).delete()
    return OkOut()
