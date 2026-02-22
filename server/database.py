"""MongoDB connection, Beanie initialisation and admin seeding."""

from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie

from config import settings
from models.tenant import Tenant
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
        document_models=[Tenant, User, Recipe, Comment],
        allow_index_dropping=True,
    )

    # Ensure required indexes (Mongoose normally creates these)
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

    # Compound unique: slug per tenant
    if "tenant_1_slug_1" not in existing:
        await recipes_col.create_index(
            [("tenant", 1), ("slug", 1)],
            unique=True,
            name="tenant_1_slug_1",
        )

    # Listing index
    if "tenant_1_published_1_createdAt_-1" not in existing:
        await recipes_col.create_index(
            [("tenant", 1), ("published", 1), ("createdAt", -1)],
            name="tenant_1_published_1_createdAt_-1",
        )

    print(f"Connected to MongoDB: {settings.mongo_uri}")
    return _client


async def close_db() -> None:
    global _client
    if _client:
        _client.close()
        _client = None


async def seed_admin() -> None:
    """Ensure a default tenant and admin user exist (idempotent)."""
    # Default tenant
    tenant = await Tenant.find_one(Tenant.slug == "default")
    if not tenant:
        tenant = Tenant(name="Default", slug="default")
        await tenant.insert()
        print("Created default tenant")

    # Admin user
    admin = await User.find_one(User.username == settings.admin_user)
    if not admin:
        admin = User(
            username=settings.admin_user,
            display_name=settings.admin_user.capitalize(),
            tenants=[{"tenant": tenant.id, "role": "owner"}],
        )
        admin.set_password(settings.admin_password)
        await admin.insert()
        print(f"Created admin user: {settings.admin_user}")
    else:
        # Make sure admin is owner of default tenant
        if not admin.role_in(tenant.id):
            admin.tenants.append({"tenant": tenant.id, "role": "owner"})
            await admin.save()
