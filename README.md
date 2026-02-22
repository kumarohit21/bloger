# Good Table Recipe Blog

A Medium-like recipe blog platform built with **Python**, **FastAPI**, **MongoDB**, and a responsive vanilla JS frontend. Features multi-tenancy, role-based access, Google OAuth, full-text search, rich-text editing, comments, RSS feeds, and optional S3 storage.

## ✨ Features

### Core Publishing
- **Rich Text Editor** — Quill.js WYSIWYG editor with image uploads and YouTube embeds
- **Draft Management** — Save drafts and publish when ready
- **Image Uploads** — Local filesystem or S3-compatible cloud storage (AWS S3, R2, MinIO)

### Multi-Tenant & Roles
- **Multi-Tenancy** — Multiple independent blogs on a single deployment
- **Role Hierarchy** — Owner → Admin → Editor → Viewer with granular permissions
- **Team Invites** — Owners and admins can invite members with specific roles

### Authentication
- **Password Login** — bcrypt-hashed passwords with signed cookie sessions
- **Google OAuth 2.0** — Social login with automatic account linking
- **Session Management** — Secure, signed session cookies stored in MongoDB

### Discovery & Engagement
- **Full-Text Search** — Weighted MongoDB text search across title, tags, summary, ingredients, and body
- **Comments** — Readers can comment on published recipes
- **Tags & Pagination** — Organize and browse recipes efficiently
- **RSS Feed** — `/rss.xml` for subscribers
- **Sitemap** — `/sitemap.xml` for search engines

### Technical
- **FastAPI** — Async Python web framework with automatic OpenAPI docs at `/docs`
- **Beanie ODM** — Async MongoDB ODM built on Pydantic for type-safe models
- **Docker** — Single `docker compose up` to run everything
- **API-First** — Full REST API, vanilla JS SPA frontend

## 🚀 Quick Start

### Option 1: Docker (Recommended)

```bash
git clone <repo-url>
cd culturevector
cp .env.example .env
# Edit .env — set ADMIN_USER, ADMIN_PASSWORD, SESSION_SECRET

docker compose up --build
```

Visit `http://localhost:8000`

### Option 2: Local Python

Requirements: Python 3.12+, MongoDB 7+

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r server/requirements.txt

# Setup environment
cp .env.example .env
# Edit .env — set ADMIN_USER, ADMIN_PASSWORD, SESSION_SECRET, MONGO_URI

# Run the server
cd server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## 📖 Usage

### Admin Features
1. **Log In** — Use credentials from `.env` to access admin mode
2. **Create Recipe** — Rich text editor with image uploads, YouTube embeds, tags
3. **Manage** — Edit, publish/unpublish, or delete recipes
4. **Team** — Invite editors and admins to your tenant

### Visitor Features
1. **Browse** — View all published recipes with pagination
2. **Search** — Full-text search by ingredients, title, tags, or content
3. **Read** — View full recipes with formatted rich text
4. **Comment** — Leave comments on published recipes

## 🔧 Configuration

### Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `PORT` | No | `8000` | Server listen port |
| `ADMIN_USER` | Yes | — | Initial admin username |
| `ADMIN_PASSWORD` | Yes | — | Initial admin password |
| `SESSION_SECRET` | Yes | — | Secret for signing session cookies |
| `MONGO_URI` | No | `mongodb://localhost:27017/goodtable` | MongoDB connection string |
| `DEBUG` | No | `false` | Enable debug mode / auto-reload |
| `GOOGLE_CLIENT_ID` | No | — | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | No | — | Google OAuth client secret |
| `GOOGLE_CALLBACK_URL` | No | — | Google OAuth callback URL |
| `S3_BUCKET` | No | — | S3 bucket name (enables cloud storage) |
| `S3_ENDPOINT` | No | — | S3 endpoint URL |
| `S3_REGION` | No | `auto` | S3 region |
| `S3_ACCESS_KEY_ID` | No | — | S3 access key |
| `S3_SECRET_ACCESS_KEY` | No | — | S3 secret key |
| `S3_PUBLIC_BASE_URL` | No | — | Public URL prefix for uploaded images |
| `SITE_URL` | No | `http://localhost:8000` | Site URL for RSS/sitemap links |

### Storage Options
- **Local** — Images stored in `public/uploads/` (default)
- **S3** — Set S3 environment variables for cloud storage
- **Compatible with** — AWS S3, DigitalOcean Spaces, Cloudflare R2, MinIO

## 🗄️ Database

Uses MongoDB 7 with automatic index creation on startup:

### Collections
| Collection | Purpose |
|-----------|---------|
| `tenants` | Blog instances with name, slug, settings |
| `users` | Accounts with password hashes, OAuth info, tenant memberships |
| `recipes` | Recipe content with title, body, ingredients, steps, metadata |
| `comments` | Reader comments linked to recipes |
| `sessions` | Authentication sessions |

### Key Indexes
- `recipes` — Full-text search index (title×10, tags×5, summary×3, ingredients×2, steps×1, body×1)
- `recipes` — Compound unique `(tenant, slug)`, listing `(tenant, published, createdAt)`
- `tenants` — Unique `slug`

## 🛠️ Project Structure

```
├── server/
│   ├── main.py               # FastAPI app, lifespan, middleware, routers
│   ├── config.py              # Pydantic Settings (env vars)
│   ├── database.py            # Motor/Beanie init, index creation, admin seeding
│   ├── auth.py                # Session cookie signing, Google OAuth helpers
│   ├── dependencies.py        # FastAPI Depends: auth, tenant resolution, RBAC
│   ├── storage.py             # Local / S3 file upload abstraction
│   ├── requirements.txt       # Python dependencies
│   ├── models/
│   │   ├── tenant.py          # Tenant Beanie document
│   │   ├── user.py            # User document with roles and password methods
│   │   ├── recipe.py          # Recipe document
│   │   └── comment.py         # Comment document
│   ├── schemas/
│   │   └── schemas.py         # Pydantic request/response models
│   └── routes/
│       ├── auth_routes.py     # Login, logout, /me, Google OAuth
│       ├── recipe_routes.py   # CRUD recipes
│       ├── comment_routes.py  # CRUD comments
│       ├── search_routes.py   # Full-text search
│       ├── tenant_routes.py   # List/create tenants
│       ├── member_routes.py   # Invite/manage team members
│       ├── upload_routes.py   # Image upload
│       └── feed_routes.py     # RSS and sitemap
├── public/
│   ├── index.html             # SPA shell
│   ├── app.js                 # Frontend JavaScript (hash routing)
│   └── styles.css             # Responsive CSS
├── docs/
│   └── ARCHITECTURE.md        # Full architectural design document
├── Dockerfile                 # Python 3.12 container
├── docker-compose.yml         # App + MongoDB
└── .env.example               # Environment variable template
```

## 📡 API Endpoints

Interactive API docs available at `/docs` (Swagger UI) and `/redoc` (ReDoc).

```
Authentication:
  POST /api/auth/login              # Login with username/password
  POST /api/auth/logout             # Logout
  GET  /api/auth/me                 # Current user (or null)
  GET  /api/auth/google-enabled     # Google OAuth availability
  GET  /auth/google                 # Start Google OAuth flow
  GET  /auth/google/callback        # Google OAuth callback

Recipes:
  GET    /api/recipes               # List recipes (paginated, filtered)
  GET    /api/recipes/:slug         # Get single recipe by slug
  POST   /api/recipes               # Create recipe (editor+)
  PUT    /api/recipes/:id           # Update recipe (editor+)
  DELETE /api/recipes/:id           # Delete recipe (admin+)

Search:
  GET  /api/search?q=term           # Full-text search

Comments:
  GET  /api/recipes/:id/comments    # List comments
  POST /api/recipes/:id/comments    # Add comment
  DELETE /api/recipes/:id/comments/:cid  # Delete comment (admin+)

Tenants:
  GET  /api/tenants                 # List user's tenants
  POST /api/tenants                 # Create tenant

Members:
  GET    /api/tenants/:id/members          # List members (admin+)
  POST   /api/tenants/:id/members/invite   # Invite member (admin+)
  PUT    /api/tenants/:id/members/:uid     # Update role (owner)
  DELETE /api/tenants/:id/members/:uid     # Remove member (admin+)

Uploads:
  POST /api/uploads                 # Upload image (editor+)

Feeds:
  GET  /rss.xml                     # RSS 2.0 feed
  GET  /sitemap.xml                 # XML sitemap
```

## 🚀 Deployment

### Docker Production

```bash
docker compose up -d --build
```

### Production Checklist
- [ ] Set strong `ADMIN_PASSWORD` and `SESSION_SECRET`
- [ ] Configure `SITE_URL` for RSS/sitemap
- [ ] Set up S3 storage for images (optional)
- [ ] Enable HTTPS via reverse proxy (nginx, Caddy, Traefik)
- [ ] Regular MongoDB backups

---

**Built with:** Python 3.12, FastAPI, Beanie, Motor, MongoDB 7, Pydantic, Docker
