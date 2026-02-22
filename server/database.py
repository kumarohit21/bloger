"""MongoDB connection, Beanie initialisation and admin seeding."""

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

from config import settings
from models.user import User
from models.recipe import Recipe
from models.comment import Comment


_client: AsyncIOMotorClient | None = None


async def connect_db() -> AsyncIOMotorClient:
    """Open the Motor client and initialise Beanie with all documents."""
    global _client
    _client = AsyncIOMotorClient(settings.mongo_uri)
    db = _client.get_default_database()

    await init_beanie(
        database=db,
        document_models=[User, Recipe, Comment],
        allow_index_dropping=True,
    )

    # Ensure required indexes
    recipes_col = db["recipes"]
    existing = await recipes_col.index_information()

    # Full-text search index
    if not any(
        "text" in str(v.get("key", {})) for v in existing.values()
    ):
        await recipes_col.create_index(
            [
                ("title", "text"),
                ("summary", "text"),
                ("ingredients", "text"),
                ("steps", "text"),
                ("tags", "text"),
                ("body", "text"),
            ],
            weights={"title": 10, "tags": 5, "summary": 3, "ingredients": 2, "steps": 1, "body": 1},
            name="text_search",
        )
        print("Created text search index on recipes")

    # Unique slug index
    if "slug_1" not in existing:
        await recipes_col.create_index(
            [("slug", 1)],
            unique=True,
            name="slug_1",
        )

    # Listing index
    if "published_1_createdAt_-1" not in existing:
        await recipes_col.create_index(
            [("published", 1), ("createdAt", -1)],
            name="published_1_createdAt_-1",
        )

    # Drop old tenant-based indexes if they exist
    for old_idx in ["tenant_1_slug_1", "tenant_1_published_1_createdAt_-1"]:
        if old_idx in existing:
            await recipes_col.drop_index(old_idx)
            print(f"Dropped legacy index: {old_idx}")

    print(f"Connected to MongoDB: {settings.mongo_uri}")
    return _client


async def close_db() -> None:
    global _client
    if _client:
        _client.close()
        _client = None


async def seed_admin() -> None:
    """Ensure an admin user exists (idempotent)."""
    admin = await User.find_one(User.username == settings.admin_user)
    if not admin:
        admin = User(
            username=settings.admin_user,
            display_name=settings.admin_user.capitalize(),
            role="admin",
        )
        admin.set_password(settings.admin_password)
        await admin.insert()
        print(f"Created admin user: {settings.admin_user}")
    else:
        # Ensure existing admin has admin role
        if admin.role != "admin":
            admin.role = "admin"
            await admin.save()
