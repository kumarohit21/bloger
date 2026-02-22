# CultureVector — Architectural Design Document

> **Version:** 4.0
> **Date:** February 22, 2026
> **Author:** Rohit Kumar
> **Status:** Living Document
>
> Personal recipe blog built with **Python/FastAPI** and **Beanie** (async MongoDB ODM). Simplified single-tenant architecture with two-tier RBAC (admin / viewer).

---

## Table of Contents

1. [Problem Statement](#1-problem-statement)
2. [Solution Overview](#2-solution-overview)
3. [System Architecture (draw.io)](#3-system-architecture-drawio)
4. [Software Components (PlantUML)](#4-software-components-plantuml)
5. [Use Cases](#5-use-cases)
6. [Use Case Diagrams (PlantUML)](#6-use-case-diagrams-plantuml)
7. [Database Design](#7-database-design)
8. [Database Entity-Relationship Diagram (PlantUML)](#8-database-entity-relationship-diagram-plantuml)
9. [API Contracts](#9-api-contracts)
10. [Authentication & Authorization](#10-authentication--authorization)
11. [Role-Based Access Control (RBAC)](#11-role-based-access-control-rbac)
12. [Deployment Architecture](#12-deployment-architecture)

> 🖼️ **[View All Diagrams Gallery →](DIAGRAMS.md)** — A standalone page with every diagram rendered, alternative rendering links, and embedding instructions.

---

## 1. Problem Statement

### Context

A personal recipe blog needs a modern, self-hosted publishing platform that supports:

- **Rich content creation** — Writing recipes with formatted text, embedded images, videos, structured ingredients, and step-by-step instructions (similar to Medium's editing experience).
- **Simple admin control** — A single admin manages all content; visitors can browse and comment.
- **Modern authentication** — Google OAuth 2.0 for reader comments, alongside admin username/password login.
- **SEO & syndication** — RSS feeds, XML sitemaps, and clean URL structures for discoverability.
- **Flexible media storage** — Support for both local filesystem storage and S3-compatible cloud storage (Cloudflare R2, AWS S3, MinIO).

### Goals

1. Provide a **Medium-like WYSIWYG editing experience** tailored for recipe content
2. Implement **simple two-tier RBAC** (Admin → Viewer)
3. Offer **dual authentication** (password + Google OAuth) with account linking
4. Enable **full-text search** with weighted relevance across recipe fields
5. Require **Google sign-in for comments** to prevent spam
6. Be **self-hostable** via Docker with minimal configuration
7. Maintain a **lightweight footprint** — vanilla JS frontend, no heavy frameworks

### Non-Goals

- Multi-tenancy / multiple blogs on one deployment
- Real-time collaborative editing
- Recipe import from external sources (scraping)
- Payment / subscription management
- Native mobile applications

---

## 2. Solution Overview

### Tech Stack

| Layer | Technology | Rationale |
|-------|-----------|-----------|
| **Runtime** | Python 3.12 | Modern async support, rich ecosystem |
| **Framework** | FastAPI 0.115 | High-performance async web framework with auto OpenAPI docs |
| **ODM** | Beanie (Motor) | Async MongoDB ODM built on Pydantic, native validation |
| **Database** | MongoDB 7 | Schema-flexible document store ideal for recipe content; built-in full-text search |
| **Validation** | Pydantic v2 | Fast data validation and serialization |
| **Authentication** | itsdangerous (signed cookies) + Authlib (Google OAuth) | Lightweight session management |
| **Password Hashing** | passlib[bcrypt] (12 rounds) | Industry-standard adaptive hashing |
| **Rich Text Editor** | Quill.js 2.0.3 | Clean WYSIWYG, Delta format, image handling |
| **HTML Sanitization** | DOMPurify | Prevents XSS from user-generated rich HTML |
| **File Upload** | FastAPI UploadFile → Local or S3 (boto3) | Pluggable storage backend |
| **Frontend** | Vanilla JS SPA, hash-based routing | Zero build step, fast load, no framework lock-in |
| **Containerization** | Docker + Docker Compose | Reproducible builds, easy deployment |

### High-Level Data Flow
```
┌──────────────────────────────────────────────────────────────────────┐
│  Browser (SPA)                                                       │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────┐  ┌───────────────┐  │
│  │ Hash Router  │  │ Quill.js    │  │ DOMPurify│  │ API Client    │  │
│  └─────────────┘  └─────────────┘  └──────────┘  └───────┬───────┘  │
└───────────────────────────────────────────────────────────┼──────────┘
                                                            │ HTTPS/HTTP
┌───────────────────────────────────────────────────────────┼──────────┐
│  FastAPI Server (Python 3.12)                             │          │
│  ┌─────────────┐  ┌────────────┐  ┌────────────────────┐ │          │
│  │ itsdangerous │  │ Auth Deps  │  │ Route Layer        │ │          │
│  │ (sessions)   │  │ (RBAC)     │  │                    │ │          │
│  └──────┬──────┘  └─────┬──────┘  └──────┬─────────────┘ │          │
│         │               │                │                │          │
│  ┌──────┴───────────────┴────────────────┴───────────────┐│          │
│  │                    Beanie ODM (Models)                  ││          │
│  │   User    Recipe    Comment                            ││          │
│  └──────────────────────────────┬─────────────────────────┘│          │
│                                 │                          │          │
│  ┌──────────────────────────────┴────────────────────────┐ │          │
│  │                  Pluggable Storage                     │ │          │
│  │   Local FS (/public/uploads)  │  S3-Compatible (boto3)│ │          │
│  └───────────────────────────────┴───────────────────────┘ │          │
└──────────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │   MongoDB 7            │
                    │   ┌──────────────────┐ │
                    │   │ goodtable DB     │ │
                    │   │  users           │ │
                    │   │  recipes (FTS)   │ │
                    │   │  comments        │ │
                    │   └──────────────────┘ │
                    └────────────────────────┘
```

---

## 3. System Architecture (draw.io)

> **File:** [`docs/diagrams/system-architecture.drawio`](diagrams/system-architecture.drawio)

[![Open in draw.io](https://img.shields.io/badge/Open%20in-draw.io-orange?logo=diagramsdotnet)](https://app.diagrams.net/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fkumarohit21%2Fbloger%2Fmain%2Fdocs%2Fdiagrams%2Fsystem-architecture.drawio)

The diagram visualizes:
- **Client Tier:** Browser SPA with Quill.js, DOMPurify, Hash Router
- **Application Tier:** FastAPI server with dependency injection pipeline (Session → Auth → RBAC)
- **Data Tier:** MongoDB collections, full-text search indexes
- **Storage Tier:** Pluggable local / S3 file storage
- **External Services:** Google OAuth 2.0

---

## 4. Software Components (PlantUML)

### 4.1 Layered Component Diagram

> **File:** [`docs/diagrams/components.puml`](diagrams/components.puml)

![Component Diagram](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/components.puml&fmt=svg)

### 4.2 Request Processing Pipeline (Sequence)

> **File:** [`docs/diagrams/middleware-pipeline.puml`](diagrams/middleware-pipeline.puml)

![Middleware Pipeline](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/middleware-pipeline.puml&fmt=svg)

---

## 5. Use Cases

### 5.1 Actor Definitions

| Actor | Description |
|-------|-------------|
| **Anonymous User** | Unauthenticated visitor. Can browse published recipes, read comments, access RSS/sitemap. |
| **Viewer** | Authenticated user (via Google OAuth) with `viewer` role. Can do everything anonymous can, plus post comments. |
| **Admin** | Authenticated user with `admin` role. Full control: create, edit, delete any recipe; upload images; moderate comments; view drafts. |
| **Google OAuth Provider** | External system providing authentication tokens. |
| **S3 Storage** | External storage backend (optional). |

### 5.2 Use Case Catalog

| ID | Use Case | Primary Actor | Description |
|----|----------|---------------|-------------|
| **UC-01** | Browse Recipes | Anonymous User | View paginated list of published recipes |
| **UC-02** | View Recipe Detail | Anonymous User | Read a single recipe with full content |
| **UC-03** | Search Recipes | Anonymous User | Full-text search across recipe titles, ingredients, tags, body |
| **UC-04** | Filter by Tag | Anonymous User | Filter recipe list by tag keyword |
| **UC-05** | Subscribe RSS | Anonymous User | Subscribe to RSS feed |
| **UC-06** | Login (Password) | Admin | Authenticate with username + password |
| **UC-07** | Login with Google | Viewer | Authenticate via Google OAuth 2.0 |
| **UC-08** | Link Google Account | Viewer | Link Google identity to existing email-matched account |
| **UC-09** | Post Comment | Viewer | Add a comment on a recipe (requires sign-in) |
| **UC-10** | Create Recipe | Admin | Write and publish a new recipe using Quill WYSIWYG |
| **UC-11** | Edit Recipe | Admin | Modify any recipe |
| **UC-12** | Upload Image | Admin | Upload image for recipe body or cover photo |
| **UC-13** | Delete Recipe | Admin | Remove a recipe and its associated comments |
| **UC-14** | Delete Comment | Admin | Remove inappropriate comments |
| **UC-15** | View Drafts | Admin | See unpublished drafts alongside published recipes |

---

## 6. Use Case Diagrams (PlantUML)

### 6.1 Full Use Case Diagram

> **File:** [`docs/diagrams/usecases.puml`](diagrams/usecases.puml)

![Use Case Diagram](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/usecases.puml&fmt=svg)

### 6.2 Authentication Flow Detail

> **File:** [`docs/diagrams/auth-flows.puml`](diagrams/auth-flows.puml)

![Auth Flows](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/auth-flows.puml&fmt=svg)

---

## 7. Database Design

### 7.1 Collections Overview

| Collection | Description | Key Indexes |
|-----------|-------------|-------------|
| **users** | User accounts with role (admin or viewer) | `username` (unique sparse), `email` (unique sparse), `google_id` (unique sparse) |
| **recipes** | Recipe content documents | `slug` (unique), `(published, created_at)` compound, Full-text (weighted) |
| **comments** | Authenticated reader comments | `(recipe, created_at)` compound |

### 7.2 Document Schemas

#### User Document

```json
{
  "_id": "ObjectId",
  "username": "String (sparse unique)",
  "email": "String (sparse unique, lowercase)",
  "password_hash": "String (bcrypt, 12 rounds)",
  "google_id": "String (sparse unique)",
  "display_name": "String (default: '')",
  "avatar_url": "String (default: '')",
  "bio": "String (default: '')",
  "role": "enum['admin','viewer'] (default: 'viewer')",
  "created_at": "DateTime (auto)",
  "updated_at": "DateTime (auto)"
}
```

**Instance Methods:**
- `set_password(plaintext)` — Hashes and stores via passlib/bcrypt (12 rounds)
- `check_password(plaintext)` — Compares against stored hash
- `has_role(required_role)` — Checks hierarchy: admin(2) > viewer(1)
- `to_public()` — Returns safe representation (no password_hash)

#### Recipe Document

```json
{
  "_id": "ObjectId",
  "author": "ObjectId → User (required)",
  "title": "String (required, trimmed)",
  "slug": "String (required, globally unique)",
  "summary": "String",
  "body": "String (rich HTML from Quill.js)",
  "ingredients": "String",
  "steps": "String",
  "cook_time": "String",
  "servings": "String",
  "tags": "String (comma-separated)",
  "image_url": "String (cover image)",
  "youtube_url": "String (embedded video)",
  "published": "Boolean (default: false)",
  "created_at": "DateTime (auto)",
  "updated_at": "DateTime (auto)"
}
```

**Indexes:**
| Index | Type | Purpose |
|-------|------|---------|
| `{ slug: 1 }` | Unique | Globally unique URL slugs |
| `{ published: 1, created_at: -1 }` | Compound | Optimized public listing query |
| `{ author: 1 }` | Single | Author's recipe lookup |
| `{ title: 'text', tags: 'text', summary: 'text', ingredients: 'text', steps: 'text', body: 'text' }` | Full-Text (weighted) | Search with relevance: title(10), tags(5), summary(3), ingredients(2), steps(1), body(1) |

#### Comment Document

```json
{
  "_id": "ObjectId",
  "recipe": "ObjectId → Recipe (required)",
  "user": "ObjectId → User (required)",
  "name": "String (from user's display_name)",
  "email": "String",
  "body": "String (required)",
  "created_at": "DateTime (auto)"
}
```

**Index:** `{ recipe: 1, created_at: 1 }` — Efficient chronological comment loading per recipe.

---

## 8. Database Entity-Relationship Diagram (PlantUML)

> **File:** [`docs/diagrams/er-diagram.puml`](diagrams/er-diagram.puml)

![ER Diagram](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/er-diagram.puml&fmt=svg)

### 8.1 Cardinality Summary

| Relationship | Type | Description |
|-------------|------|-------------|
| User → Recipe | 1:N | Each user (admin) can author many recipes |
| Recipe → Comment | 1:N | Each recipe can have many comments |
| User → Comment | 1:N | Authenticated users link to comments |

---

## 9. API Contracts

### 9.1 Base URL & Conventions

- **Base URL:** `http://localhost:8000`
- **Content-Type:** `application/json` (except uploads: `multipart/form-data`, feeds: `application/rss+xml` / `application/xml`)
- **Authentication:** Signed session cookie (`session`) — set on login
- **Error Format:** `{ "detail": "Human-readable message" }`
- **Docs:** Interactive Swagger UI at `/docs`, ReDoc at `/redoc`

### 9.2 Authentication Endpoints

#### `POST /api/auth/login`

Login with username and password.

| | Details |
|--|---------|
| **Auth Required** | No |
| **Request Body** | `{ "username": "string", "password": "string" }` |
| **Success (200)** | `{ "id", "username", "displayName", "role", "googleLinked" }` |
| **Errors** | `400` — Missing credentials · `401` — Invalid credentials |
| **Side Effect** | Sets `session` signed cookie |

#### `GET /api/auth/me`

Get current authenticated user.

| | Details |
|--|---------|
| **Auth Required** | No (returns `null` if unauthenticated) |
| **Success (200)** | `{ "id", "username", "displayName", "email", "avatarUrl", "role", "googleLinked" }` or `null` |

#### `POST /api/auth/logout`

Destroy session.

| | Details |
|--|---------|
| **Auth Required** | No |
| **Success (200)** | `{ "ok": true }` |

#### `GET /api/auth/google-enabled`

Check if Google OAuth is configured.

| | Details |
|--|---------|
| **Success (200)** | `{ "enabled": true|false }` |

#### `GET /auth/google`

Initiate Google OAuth 2.0 flow (redirects to Google).

#### `GET /auth/google/callback`

Google OAuth callback — creates/links user, sets session, redirects to `/#admin`.

### 9.3 Recipe Endpoints

#### `GET /api/recipes`

List recipes (paginated).

| | Details |
|--|---------|
| **Auth Required** | No (shows published only); Admin with `?all=1` sees drafts |
| **Query Params** | `page` (default: 1), `per` (default: 10, max: 50), `tag` (filter), `all` (include drafts) |
| **Success (200)** | `{ "page", "per", "total", "recipes": [ RecipeJSON, ... ] }` |

#### `GET /api/recipes/:slug`

Get a single recipe by slug.

| | Details |
|--|---------|
| **Auth Required** | No (published only); Admin can see drafts |
| **Success (200)** | `RecipeJSON` |
| **Errors** | `404` — Not found or unpublished |

#### `POST /api/recipes`

Create a new recipe.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Admin only** |
| **Request Body** | `{ "title", "summary", "body", "ingredients", "steps", "cook_time", "servings", "tags", "image_url", "youtube_url", "published" }` |
| **Success (200)** | `{ "id", "slug" }` |
| **Errors** | `401` — Not authenticated · `403` — Not admin |

#### `PUT /api/recipes/:id`

Update an existing recipe.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Admin only** |
| **Success (200)** | `{ "ok": true }` |
| **Errors** | `403` — Not admin · `404` — Not found |

#### `DELETE /api/recipes/:id`

Delete a recipe and its comments.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Admin only** |
| **Success (200)** | `{ "ok": true }` |

#### `GET /api/search`

Full-text search across recipes.

| | Details |
|--|---------|
| **Auth Required** | No (published only); Admin includes drafts |
| **Query Params** | `q` (required), `page`, `per` |
| **Success (200)** | `{ "q", "page", "per", "total", "recipes": [...] }` |

### 9.4 Comment Endpoints

#### `GET /api/recipes/:id/comments`

List comments for a recipe.

| | Details |
|--|---------|
| **Auth Required** | No |
| **Success (200)** | `[ { "id", "name", "body", "created_at" }, ... ]` |

#### `POST /api/recipes/:id/comments`

Add a comment (requires Google sign-in).

| | Details |
|--|---------|
| **Auth Required** | Yes (any authenticated user) |
| **Request Body** | `{ "body": "required" }` |
| **Success (200)** | `{ "id", "recipe_id", "name", "body", "created_at" }` |

#### `DELETE /api/recipes/:id/comments/:cid`

Delete a comment.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Admin only** |
| **Success (200)** | `{ "ok": true }` |

### 9.5 Upload Endpoint

#### `POST /api/uploads`

Upload an image file.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Admin only** |
| **Content-Type** | `multipart/form-data` |
| **Field** | `image` (max 5MB, must be image/*) |
| **Success (200)** | `{ "url": "/uploads/abc123.jpg", "storage": "local|s3" }` |

### 9.6 Feed Endpoints

#### `GET /rss.xml`

RSS 2.0 feed of latest 20 published recipes.

#### `GET /sitemap.xml`

XML Sitemap of all published recipes.

---

## 10. Authentication & Authorization

### 10.1 Authentication Strategies

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Authentication Flow                             │
├──────────────────────────┬──────────────────────────────────────────┤
│  Password Authentication │  Google OAuth 2.0                       │
├──────────────────────────┼──────────────────────────────────────────┤
│  1. POST /api/auth/login │  1. GET /auth/google                    │
│  2. Lookup User by       │  2. Redirect → Google consent           │
│     username             │  3. User grants access                  │
│  3. bcrypt.verify()      │  4. GET /auth/google/callback           │
│  4. Create session token │  5. Authlib callback:                   │
│     (itsdangerous)       │     a. Find by google_id → login        │
│  5. Set session cookie   │     b. Find by email → link account     │
│                          │     c. No match → create user           │
│                          │        (role = "viewer")                │
│                          │  6. Create session token                │
│                          │  7. Redirect → /#admin                  │
└──────────────────────────┴──────────────────────────────────────────┘
```

### 10.2 Session Management

| Aspect | Implementation |
|--------|---------------|
| **Storage** | Signed cookie (itsdangerous `URLSafeTimedSerializer`) |
| **Cookie** | `session`, HttpOnly, SameSite=Lax |
| **TTL** | 7 days (`max_age: 604800`) |
| **Payload** | User `_id` string — `get_current_user` dependency hydrates full User document |

### 10.3 Graceful OAuth Degradation

If `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` are not configured:
- `GET /api/auth/google-enabled` returns `{ enabled: false }`
- Frontend hides the Google sign-in button
- `GET /auth/google` redirects to `/#admin?error=google-not-configured`
- Commenting is disabled (requires Google sign-in)

---

## 11. Role-Based Access Control (RBAC)

![RBAC Role Hierarchy](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/rbac.puml&fmt=svg)

### 11.1 Role Hierarchy

```
        ┌─────────┐
        │  Admin  │  Level 2 — Full control
        │ (2)     │
        └────┬────┘
             │ inherits all below
        ┌────┴────┐
        │ Viewer  │  Level 1 — Read + comment
        │ (1)     │
        └────┬────┘
             │
        ┌────┴────┐
        │Anonymous│  Level 0 — Public read only
        │ (0)     │
        └─────────┘
```

### 11.2 Permission Matrix

| Action | Anonymous | Viewer | Admin |
|--------|:---------:|:------:|:-----:|
| Browse published recipes | ✅ | ✅ | ✅ |
| View recipe detail | ✅ | ✅ | ✅ |
| Search recipes | ✅ | ✅ | ✅ |
| Subscribe RSS | ✅ | ✅ | ✅ |
| Post comment | ❌ | ✅ | ✅ |
| View draft recipes | ❌ | ❌ | ✅ |
| Create recipe | ❌ | ❌ | ✅ |
| Edit any recipe | ❌ | ❌ | ✅ |
| Delete recipe | ❌ | ❌ | ✅ |
| Upload image | ❌ | ❌ | ✅ |
| Delete comment | ❌ | ❌ | ✅ |

### 11.3 RBAC Implementation

**Server-side enforcement** via FastAPI dependencies:

```python
# Dependency factory — used in route definitions
def require_role(min_role: str):
    async def _dep(user: User = Depends(get_current_user)):
        if not user.has_role(min_role):
            raise HTTPException(403, f"Requires at least '{min_role}' role.")
        return user
    return Depends(_dep)

# User model method — hierarchical check
ROLE_HIERARCHY = {"admin": 2, "viewer": 1}

def has_role(self, required_role: str) -> bool:
    return ROLE_HIERARCHY.get(self.role, 0) >= ROLE_HIERARCHY.get(required_role, 0)
```

**Route-level application:**

| Route | Dependency | Minimum Role |
|-------|-----------|-------------|
| `POST /api/recipes` | `require_role('admin')` | Admin |
| `PUT /api/recipes/:id` | `require_role('admin')` | Admin |
| `DELETE /api/recipes/:id` | `require_role('admin')` | Admin |
| `POST /api/uploads` | `require_role('admin')` | Admin |
| `POST /api/recipes/:id/comments` | `get_current_user` | Any authenticated |
| `DELETE /api/recipes/:id/comments/:cid` | `require_role('admin')` | Admin |

---

## 12. Deployment Architecture

### 12.1 Docker Compose Topology

```
┌─────────────────────────────────────────────────────────┐
│  Docker Compose Network                                  │
│                                                          │
│  ┌──────────────────────────┐                            │
│  │  app (Python 3.12)       │                            │
│  │  ┌────────────────────┐  │   Port 8000                │
│  │  │ FastAPI + Uvicorn  │◄─┼──── Host :8000             │
│  │  │ + Static Files     │  │                            │
│  │  └────────┬───────────┘  │                            │
│  │           │              │                            │
│  │  Volume: ./public/       │                            │
│  │    uploads:/app/public/  │                            │
│  │    uploads               │                            │
│  └──────────┼───────────────┘                            │
│             │ mongo:27017                                 │
│  ┌──────────┴───────────────┐                            │
│  │  mongo (MongoDB 7)       │                            │
│  │  ┌────────────────────┐  │   Port 27017               │
│  │  │ goodtable DB       │◄─┼──── Host :27017            │
│  │  │  - users           │  │                            │
│  │  │  - recipes         │  │                            │
│  │  │  - comments        │  │                            │
│  │  └────────────────────┘  │                            │
│  │                          │                            │
│  │  Volume: mongo-data      │                            │
│  └──────────────────────────┘                            │
└─────────────────────────────────────────────────────────┘
```

### 12.2 Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `PORT` | No | `8000` | Uvicorn listen port |
| `MONGO_URI` | No | `mongodb://mongo:27017/goodtable` | MongoDB connection string |
| `SESSION_SECRET` | **Yes** | `dev-secret-change-me` | Session signing secret (itsdangerous) |
| `ADMIN_USER` | No | `admin` | Initial admin username (seed only) |
| `ADMIN_PASSWORD` | No | `change-me` | Initial admin password (seed only) |
| `GOOGLE_CLIENT_ID` | No | — | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | No | — | Google OAuth client secret |
| `GOOGLE_CALLBACK_URL` | No | `http://localhost:8000/auth/google/callback` | OAuth callback URL |
| `S3_BUCKET` | No | — | S3 bucket name |
| `S3_ENDPOINT` | No | — | S3 endpoint URL |
| `S3_REGION` | No | `auto` | S3 region |
| `S3_ACCESS_KEY_ID` | No | — | S3 access key |
| `S3_SECRET_ACCESS_KEY` | No | — | S3 secret key |
| `S3_PUBLIC_BASE_URL` | No | — | Public URL base for S3 objects |
| `SITE_URL` | No | `http://localhost:8000` | Used in RSS/sitemap URLs |

---

## Appendix A: File Structure

```
culturevector/
├── Dockerfile                    # Python 3.12 container
├── docker-compose.yml            # app + mongo services
├── .env.example                  # Environment configuration template
│
├── server/
│   ├── main.py                   # FastAPI app, lifespan, middleware, routers
│   ├── config.py                 # Pydantic Settings (env vars)
│   ├── database.py               # Motor/Beanie init, index creation, admin seeding
│   ├── auth.py                   # Session cookie signing, Google OAuth helpers
│   ├── dependencies.py           # FastAPI Depends: auth, RBAC
│   ├── storage.py                # Pluggable storage (local FS / S3)
│   ├── requirements.txt          # Python dependencies
│   ├── models/
│   │   ├── user.py               # User document with role and auth methods
│   │   ├── recipe.py             # Recipe document
│   │   └── comment.py            # Comment document
│   ├── schemas/
│   │   └── schemas.py            # Pydantic request/response models
│   └── routes/
│       ├── auth_routes.py        # Login, logout, /me, Google OAuth
│       ├── recipe_routes.py      # CRUD recipes (admin only)
│       ├── comment_routes.py     # List/create comments, delete (admin)
│       ├── search_routes.py      # Full-text search
│       ├── upload_routes.py      # Image upload (admin only)
│       └── feed_routes.py        # RSS and sitemap
│
├── public/
│   ├── index.html                # SPA shell (Quill, DOMPurify CDN)
│   ├── app.js                    # Full SPA logic (router, API client, render)
│   ├── styles.css                # Complete styling
│   └── uploads/                  # Local image uploads (Docker volume)
│
└── docs/
    ├── ARCHITECTURE.md           # This document
    ├── DIAGRAMS.md               # Diagram gallery
    └── diagrams/
        ├── system-architecture.drawio
        ├── components.puml
        ├── middleware-pipeline.puml
        ├── usecases.puml
        ├── auth-flows.puml
        ├── er-diagram.puml
        └── rbac.puml
```

---

## Appendix B: Glossary

| Term | Definition |
|------|-----------|
| **RBAC** | Role-Based Access Control — permissions determined by the user's assigned role (admin or viewer). |
| **FTS** | Full-Text Search — MongoDB's built-in text index with weighted fields for relevance scoring. |
| **SPA** | Single-Page Application — the frontend loads once and uses hash-based routing (`#page`) for navigation. |
| **WYSIWYG** | "What You See Is What You Get" — the Quill.js editor renders formatted text as it will appear. |
| **ODM** | Object-Document Mapper — Beanie maps Python objects to MongoDB documents (async, via Motor driver). |

---

*Last updated: February 22, 2026.*
