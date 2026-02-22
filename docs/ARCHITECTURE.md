# Good Table — Architectural Design Document

> **Version:** 3.0  
> **Date:** February 22, 2026  
> **Author:** Software Architecture Team  
> **Status:** Living Document  
>
> **Note:** The backend was ported from Node.js/Express to **Python/FastAPI** with **Beanie** (async MongoDB ODM). The API contract, database schema, and frontend are unchanged. Some diagrams below reference the original Node.js stack for historical context.

---

## Table of Contents

1. [Problem Statement](#1-problem-statement)
2. [Solution Overview](#2-solution-overview)
3. [System Architecture (draw.io)](#3-system-architecture-drawio)
4. [Software Components (PlantUML)](#4-software-components-plantuml)
5. [Use Cases](#5-use-cases)
6. [Use Case Dependencies](#6-use-case-dependencies)
7. [Use Case Diagrams (PlantUML)](#7-use-case-diagrams-plantuml)
8. [Database Design](#8-database-design)
9. [Database Entity-Relationship Diagram (PlantUML)](#9-database-entity-relationship-diagram-plantuml)
10. [API Contracts](#10-api-contracts)
11. [Authentication & Authorization](#11-authentication--authorization)
12. [Multi-Tenancy](#12-multi-tenancy)
13. [Role-Based Access Control (RBAC)](#13-role-based-access-control-rbac)
14. [Deployment Architecture](#14-deployment-architecture)

> 🖼️ **[View All Diagrams Gallery →](DIAGRAMS.md)** — A standalone page with every diagram rendered, alternative rendering links, and embedding instructions.

---

## 1. Problem Statement

### Context

Content creators, food bloggers, and culinary communities need a modern, self-hosted recipe publishing platform that supports:

- **Rich content creation** — Writing recipes with formatted text, embedded images, videos, structured ingredients, and step-by-step instructions (similar to Medium's editing experience).
- **Multi-tenant isolation** — Multiple independent food blogs (tenants) running on a single deployment, each with their own recipes, members, and branding.
- **Team collaboration** — Blog owners need to invite writers (editors), moderate content (admins), and have readers (viewers) — all with different permission levels.
- **Modern authentication** — Social login (Google OAuth 2.0) alongside traditional username/password, with seamless account linking.
- **SEO & syndication** — RSS feeds, XML sitemaps, and clean URL structures for discoverability.
- **Flexible media storage** — Support for both local filesystem storage and S3-compatible cloud storage (Cloudflare R2, AWS S3, MinIO).

### Existing Gaps (Why Build This)

| Gap | Impact |
|-----|--------|
| Medium / Substack don't support structured recipe formats (ingredients, cook time, servings) | Recipe content loses structure, readers can't scan quickly |
| WordPress recipe plugins are heavyweight and require PHP hosting | High operational complexity, slow performance |
| Most recipe platforms are single-tenant SaaS | No data ownership, no white-labeling, no self-hosting |
| No role hierarchy in simple blog tools | Can't differentiate between owner, admin, editor, and viewer |
| Existing solutions don't combine OAuth + password auth with account linking | Poor user experience for teams using mixed auth methods |

### Goals

1. Provide a **Medium-like WYSIWYG editing experience** tailored for recipe content
2. Support **multi-tenancy** with complete data isolation between tenants
3. Implement **hierarchical RBAC** (Owner → Admin → Editor → Viewer)
4. Offer **dual authentication** (password + Google OAuth) with account linking
5. Enable **full-text search** with weighted relevance across recipe fields
6. Be **self-hostable** via Docker with minimal configuration
7. Maintain a **lightweight footprint** — vanilla JS frontend, no heavy frameworks

### Non-Goals

- Real-time collaborative editing (out of scope for v2)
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
│  Express Server (Node.js)                                 │          │
│  ┌─────────────┐  ┌────────────┐  ┌────────────┐  ┌──────┴───────┐  │
│  │ Passport.js  │  │ Tenant MW  │  │ RBAC MW    │  │ Route Layer  │  │
│  │ (Google+Pwd) │  │            │  │            │  │              │  │
│  └──────┬──────┘  └─────┬──────┘  └─────┬──────┘  └──────┬───────┘  │
│         │               │               │                │          │
│  ┌──────┴───────────────┴───────────────┴────────────────┴───────┐  │
│  │                    Mongoose ODM (Models)                       │  │
│  │   Tenant    User    Recipe    Comment                         │  │
│  └──────────────────────────────┬────────────────────────────────┘  │
│                                 │                                    │
│  ┌──────────────────────────────┴────────────────────────────────┐  │
│  │                  Pluggable Storage                             │  │
│  │   Local FS (/public/uploads)  │  S3-Compatible (R2/AWS/MinIO) │  │
│  └───────────────────────────────┴───────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │   MongoDB 7            │
                    │   ┌──────────────────┐ │
                    │   │ goodtable DB     │ │
                    │   │  tenants         │ │
                    │   │  users           │ │
                    │   │  recipes (FTS)   │ │
                    │   │  comments        │ │
                    │   │  sessions        │ │
                    │   └──────────────────┘ │
                    └────────────────────────┘
```

---

## 3. System Architecture (draw.io)

The following draw.io XML file can be imported directly into [app.diagrams.net](https://app.diagrams.net) or any draw.io-compatible tool.

> **File:** [`docs/diagrams/system-architecture.drawio`](diagrams/system-architecture.drawio)

[![Open in draw.io](https://img.shields.io/badge/Open%20in-draw.io-orange?logo=diagramsdotnet)](https://app.diagrams.net/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fkumarohit21%2Fbloger%2Fmain%2Fdocs%2Fdiagrams%2Fsystem-architecture.drawio)

> **Embed (iframe):**
> ```html
> <iframe src="https://viewer.diagrams.net/?url=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/system-architecture.drawio" width="100%" height="600" frameborder="0"></iframe>
> ```

The diagram visualizes:
- **Client Tier:** Browser SPA with Quill.js, DOMPurify, Hash Router
- **Application Tier:** FastAPI server with dependency injection pipeline (Session → Auth → Tenant Resolver → RBAC)
- **Data Tier:** MongoDB collections, session store, full-text search indexes
- **Storage Tier:** Pluggable local / S3 file storage
- **External Services:** Google OAuth 2.0, Unsplash CDN (images)

---

## 4. Software Components (PlantUML)

### 4.1 Layered Component Diagram

> **File:** [`docs/diagrams/components.puml`](diagrams/components.puml)

![Component Diagram](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/components.puml&fmt=svg)

<details>
<summary>📋 PlantUML source</summary>

```plantuml
@startuml components
!theme plain
skinparam componentStyle uml2
skinparam backgroundColor #FEFEFE
title Good Table — Software Component Diagram

package "Client Tier" <<Cloud>> #E8F4FD {
    [SPA Shell\n(index.html)] as SPA
    [Hash Router\n(app.js)] as Router
    [Quill.js 2.0\nWYSIWYG Editor] as Quill
    [DOMPurify\nHTML Sanitizer] as Purify
    [API Client\n(fetch)] as APIClient
}

package "Application Tier" <<Node>> #FFF3E0 {

    package "Middleware Pipeline" #FFECB3 {
        [express-session\n+ connect-mongo] as SessionMW
        [Passport.js\n(serialize/deserialize)] as PassportMW
        [Tenant Resolver\nMiddleware] as TenantMW
        [RBAC Middleware\n(requireRole)] as RBACMW
    }

    package "Auth Module" #E8F5E9 {
        [Password Auth\n(bcryptjs)] as PwdAuth
        [Google OAuth 2.0\n(passport-google-oauth20)] as GoogleAuth
    }

    package "Route Layer" #E3F2FD {
        [Auth Routes\n(/api/auth/*)] as AuthRoutes
        [Recipe Routes\n(/api/recipes/*)] as RecipeRoutes
        [Comment Routes\n(/api/recipes/:id/comments)] as CommentRoutes
        [Tenant Routes\n(/api/tenants/*)] as TenantRoutes
        [Member Routes\n(/api/tenants/:id/members)] as MemberRoutes
        [Upload Route\n(/api/uploads)] as UploadRoute
        [Feed Routes\n(/rss.xml, /sitemap.xml)] as FeedRoutes
    }

    package "Data Access Layer" #F3E5F5 {
        [Mongoose ODM] as ODM
        [Tenant Model] as TenantModel
        [User Model\n(+ membership sub-doc)] as UserModel
        [Recipe Model\n(+ FTS index)] as RecipeModel
        [Comment Model] as CommentModel
    }

    package "Storage Abstraction" #FCE4EC {
        [Storage Factory\n(createStorage)] as StorageFactory
        [Local FS Adapter] as LocalFS
        [S3 Adapter\n(@aws-sdk/client-s3)] as S3Adapter
    }
}

package "Data Tier" <<Database>> #EFEBE9 {
    database "MongoDB 7" as Mongo {
        [goodtable DB] as DB
        [sessions collection] as SessionsColl
    }
}

package "External Services" <<Cloud>> #F3E5F5 {
    [Google OAuth 2.0\nProvider] as GoogleProvider
    [Unsplash CDN\n(recipe images)] as Unsplash
}

' ── Client → Server ──
SPA --> Router
Router --> APIClient
Quill --> APIClient : "submit HTML"
APIClient --> Purify : "sanitize render"

APIClient ---> SessionMW : "HTTP + Cookies"

' ── Middleware Chain ──
SessionMW --> PassportMW
PassportMW --> TenantMW
TenantMW --> RBACMW
RBACMW --> AuthRoutes
RBACMW --> RecipeRoutes
RBACMW --> CommentRoutes
RBACMW --> TenantRoutes
RBACMW --> MemberRoutes
RBACMW --> UploadRoute
TenantMW --> FeedRoutes

' ── Auth ──
AuthRoutes --> PwdAuth
AuthRoutes --> GoogleAuth
GoogleAuth ...> GoogleProvider : "OAuth 2.0 flow"

' ── Routes → Models ──
RecipeRoutes --> ODM
CommentRoutes --> ODM
TenantRoutes --> ODM
MemberRoutes --> ODM
AuthRoutes --> ODM

ODM --> TenantModel
ODM --> UserModel
ODM --> RecipeModel
ODM --> CommentModel

' ── Models → DB ──
TenantModel --> DB
UserModel --> DB
RecipeModel --> DB
CommentModel --> DB
SessionMW --> SessionsColl : "connect-mongo"

' ── Upload ──
UploadRoute --> StorageFactory
StorageFactory --> LocalFS
StorageFactory --> S3Adapter

' ── External ──
SPA ..> Unsplash : "image URLs"

@enduml
```

</details>

### 4.2 Middleware Pipeline (Sequence)

> **File:** [`docs/diagrams/middleware-pipeline.puml`](diagrams/middleware-pipeline.puml)

![Middleware Pipeline](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/middleware-pipeline.puml&fmt=svg)

<details>
<summary>📋 PlantUML source</summary>

```plantuml
@startuml middleware-pipeline
!theme plain
title Request Processing Pipeline

participant "Browser" as B
participant "Express" as E
participant "express-session\n+ connect-mongo" as S
participant "Passport\ndeserializeUser" as P
participant "Tenant\nMiddleware" as T
participant "RBAC\nMiddleware" as R
participant "Route\nHandler" as H
participant "MongoDB" as DB

B -> E : HTTP Request + session cookie
E -> S : Load session from MongoDB
S -> DB : Find session by sid
DB --> S : Session data
S -> P : req.session.passport.user
P -> DB : User.findById().populate('tenants.tenant')
DB --> P : User document
P -> T : req.user populated
T -> T : Resolve tenant from:\n1. X-Tenant-Id header\n2. ?tenant query param\n3. user.tenants[0]\n4. "default" tenant
T -> R : req.tenantId set
R -> R : Check user.hasRole(tenantId, requiredRole)\nvia role hierarchy (owner=4 > admin=3 > editor=2 > viewer=1)
alt Authorized
    R -> H : Next()
    H -> DB : Mongoose query (tenant-scoped)
    DB --> H : Results
    H --> B : 200 JSON Response
else Unauthorized
    R --> B : 401/403 Error
end

@enduml
```

</details>

---

## 5. Use Cases

### 5.1 Actor Definitions

| Actor | Description |
|-------|-------------|
| **Anonymous User** | Unauthenticated visitor. Can browse published recipes, read comments, access RSS/sitemap. |
| **Viewer** | Authenticated user with `viewer` role. Can do everything anonymous can, plus post comments with identity. |
| **Editor** | Authenticated user with `editor` role. Can create, edit own recipes, upload images. |
| **Admin** | Authenticated user with `admin` role. Can edit/delete any recipe, moderate comments, manage members. |
| **Owner** | Authenticated user with `owner` role. Full control: all admin capabilities plus changing member roles and managing the tenant. |
| **Google OAuth Provider** | External system providing authentication tokens. |
| **S3 Storage** | External storage backend (optional). |

### 5.2 Use Case Catalog

| ID | Use Case | Primary Actor | Description |
|----|----------|---------------|-------------|
| **UC-01** | Browse Recipes | Anonymous User | View paginated list of published recipes |
| **UC-02** | View Recipe Detail | Anonymous User | Read a single recipe with full content |
| **UC-03** | Search Recipes | Anonymous User | Full-text search across recipe titles, ingredients, tags, body |
| **UC-04** | Filter by Tag | Anonymous User | Filter recipe list by tag keyword |
| **UC-05** | Subscribe RSS | Anonymous User | Subscribe to tenant's RSS feed |
| **UC-06** | Register/Login (Password) | Viewer | Authenticate with username + password |
| **UC-07** | Login with Google | Viewer | Authenticate via Google OAuth 2.0 |
| **UC-08** | Link Google Account | Viewer | Link Google identity to existing email-matched account |
| **UC-09** | Post Comment | Viewer | Add a comment on a recipe |
| **UC-10** | Create Recipe | Editor | Write and publish a new recipe using Quill WYSIWYG |
| **UC-11** | Edit Own Recipe | Editor | Modify a recipe the editor authored |
| **UC-12** | Upload Image | Editor | Upload image for recipe body or cover photo |
| **UC-13** | Edit Any Recipe | Admin | Modify any recipe in the tenant |
| **UC-14** | Delete Recipe | Admin | Remove a recipe and its associated comments |
| **UC-15** | Delete Comment | Admin | Remove inappropriate comments |
| **UC-16** | View Members | Admin | List all tenant members with roles |
| **UC-17** | Invite Member | Admin | Invite a user by email with a specific role |
| **UC-18** | Change Member Role | Owner | Promote or demote a member's role |
| **UC-19** | Create Tenant | Owner | Create a new tenant (blog) |
| **UC-20** | View All Recipes (incl. drafts) | Editor | See unpublished drafts alongside published recipes |

---

## 6. Use Case Dependencies

```
UC-01 Browse Recipes
  └── (no dependencies)

UC-02 View Recipe Detail
  └── depends on UC-01 (navigate from list)

UC-03 Search Recipes
  └── depends on MongoDB Full-Text Search index

UC-04 Filter by Tag
  └── depends on UC-01 (subset of browse)

UC-05 Subscribe RSS
  └── depends on UC-01 (same data, different format)

UC-06 Register/Login (Password)
  └── depends on: Password seeded via ADMIN_USER/ADMIN_PASSWORD or invitation

UC-07 Login with Google
  ├── depends on: Google OAuth configured (GOOGLE_CLIENT_ID/SECRET)
  └── extends UC-08 (auto-links if email matches)

UC-08 Link Google Account
  └── depends on: UC-06 (existing user), UC-07 (Google login attempt)

UC-09 Post Comment
  ├── depends on: UC-02 (viewing a recipe)
  └── optional: UC-06 or UC-07 (authenticated comment has identity)

UC-10 Create Recipe
  ├── depends on: UC-06 or UC-07 (authenticated as editor+)
  └── includes: UC-12 (Upload Image) — optional

UC-11 Edit Own Recipe
  ├── depends on: UC-10 (recipe exists, same author)
  └── includes: UC-12 (Upload Image) — optional

UC-12 Upload Image
  └── depends on: UC-06 or UC-07 (authenticated as editor+)

UC-13 Edit Any Recipe
  ├── depends on: UC-06 or UC-07 (authenticated as admin+)
  └── extends: UC-11 (removes ownership restriction)

UC-14 Delete Recipe
  └── depends on: UC-06 or UC-07 (authenticated as admin+)

UC-15 Delete Comment
  └── depends on: UC-06 or UC-07 (authenticated as admin+)

UC-16 View Members
  └── depends on: UC-06 or UC-07 (authenticated as admin+)

UC-17 Invite Member
  ├── depends on: UC-16 (view members context)
  └── creates: placeholder User if email not found

UC-18 Change Member Role
  ├── depends on: UC-16 (view members context)
  └── depends on: UC-06 or UC-07 (authenticated as owner)

UC-19 Create Tenant
  └── depends on: UC-06 or UC-07 (any authenticated user)

UC-20 View All Recipes (incl. drafts)
  ├── depends on: UC-06 or UC-07 (authenticated as editor+)
  └── extends: UC-01 (adds ?all=1 filter parameter)
```

---

## 7. Use Case Diagrams (PlantUML)

### 7.1 Full Use Case Diagram

> **File:** [`docs/diagrams/usecases.puml`](diagrams/usecases.puml)

![Use Case Diagram](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/usecases.puml&fmt=svg)

<details>
<summary>📋 PlantUML source</summary>

```plantuml
@startuml usecases
!theme plain
left to right direction
skinparam actorStyle awesome
skinparam packageStyle frame
title Good Table — Use Case Diagram

actor "Anonymous\nUser" as Anon #LightGray
actor "Viewer" as Viewer #LightBlue
actor "Editor" as Editor #LightGreen
actor "Admin" as Admin #Orange
actor "Owner" as Owner #Red
actor "Google\nOAuth" as Google #White

Viewer --|> Anon : inherits
Editor --|> Viewer : inherits
Admin  --|> Editor : inherits
Owner  --|> Admin  : inherits

rectangle "Good Table Recipe Platform" {

    package "Public Access" #F5F5F5 {
        usecase "UC-01\nBrowse Recipes" as UC01
        usecase "UC-02\nView Recipe Detail" as UC02
        usecase "UC-03\nSearch Recipes" as UC03
        usecase "UC-04\nFilter by Tag" as UC04
        usecase "UC-05\nSubscribe RSS" as UC05
    }

    package "Authentication" #E3F2FD {
        usecase "UC-06\nLogin (Password)" as UC06
        usecase "UC-07\nLogin (Google)" as UC07
        usecase "UC-08\nLink Google Account" as UC08
    }

    package "Reader Actions" #E8F5E9 {
        usecase "UC-09\nPost Comment" as UC09
    }

    package "Content Management" #FFF3E0 {
        usecase "UC-10\nCreate Recipe" as UC10
        usecase "UC-11\nEdit Own Recipe" as UC11
        usecase "UC-12\nUpload Image" as UC12
        usecase "UC-20\nView Drafts" as UC20
    }

    package "Administration" #FFEBEE {
        usecase "UC-13\nEdit Any Recipe" as UC13
        usecase "UC-14\nDelete Recipe" as UC14
        usecase "UC-15\nDelete Comment" as UC15
        usecase "UC-16\nView Members" as UC16
        usecase "UC-17\nInvite Member" as UC17
    }

    package "Ownership" #F3E5F5 {
        usecase "UC-18\nChange Member Role" as UC18
        usecase "UC-19\nCreate Tenant" as UC19
    }
}

' ── Anonymous ──
Anon --> UC01
Anon --> UC02
Anon --> UC03
Anon --> UC04
Anon --> UC05

' ── Viewer ──
Viewer --> UC06
Viewer --> UC07
Viewer --> UC09

' ── Editor ──
Editor --> UC10
Editor --> UC11
Editor --> UC12
Editor --> UC20

' ── Admin ──
Admin --> UC13
Admin --> UC14
Admin --> UC15
Admin --> UC16
Admin --> UC17

' ── Owner ──
Owner --> UC18
Owner --> UC19

' ── Relationships ──
UC07 ..> UC08 : <<extends>>
UC10 ..> UC12 : <<includes>>
UC11 ..> UC12 : <<includes>>
UC13 ..> UC11 : <<extends>>
UC04 ..> UC01 : <<extends>>
UC20 ..> UC01 : <<extends>>

' ── External ──
Google --> UC07

@enduml
```

</details>

### 7.2 Authentication Use Case Detail

> **File:** [`docs/diagrams/auth-flows.puml`](diagrams/auth-flows.puml)

![Auth Flows](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/auth-flows.puml&fmt=svg)

<details>
<summary>📋 PlantUML source</summary>

```plantuml
@startuml auth-usecase-detail
!theme plain
title Authentication Flow — Use Case Detail

actor "User" as U
actor "Google OAuth\nProvider" as G

rectangle "Authentication Subsystem" {
    usecase "Enter Username\n& Password" as Step1
    usecase "Verify Password\n(bcrypt)" as Step2
    usecase "Create Session\n(express-session)" as Step3
    usecase "Initiate Google\nOAuth Flow" as Step4
    usecase "Google Consent\nScreen" as Step5
    usecase "Receive OAuth\nCallback" as Step6
    usecase "Find/Create User\nby Google ID" as Step7
    usecase "Link Account\n(email match)" as Step8
    usecase "Assign Default\nTenant (viewer)" as Step9
}

U --> Step1
Step1 --> Step2
Step2 --> Step3 : "valid"

U --> Step4
Step4 --> G
G --> Step5
Step5 --> Step6
Step6 --> Step7
Step7 ..> Step8 : <<extends>>\nemail match found
Step7 ..> Step9 : <<extends>>\nnew user

Step7 --> Step3
Step8 --> Step3

@enduml
```

</details>

---

## 8. Database Design

### 8.1 Collections Overview

| Collection | Description | Key Indexes |
|-----------|-------------|-------------|
| **tenants** | Isolated blog instances | `slug` (unique) |
| **users** | User accounts with multi-tenant memberships | `username` (unique sparse), `email` (unique sparse), `googleId` (unique sparse), `tenants.tenant` (compound) |
| **recipes** | Recipe content documents | `(tenant, slug)` compound unique, `(tenant, published, createdAt)` compound, `author`, Full-text (weighted) |
| **comments** | Recipe comments | `(recipe, createdAt)` compound |
| **sessions** | Server-side session data (connect-mongo) | `expires` (TTL) |

### 8.2 Document Schemas

#### Tenant Document

```json
{
  "_id": "ObjectId",
  "name": "String (required, trimmed)",
  "slug": "String (required, unique, lowercase)",
  "description": "String (default: '')",
  "logoUrl": "String (default: '')",
  "settings": {
    "allowPublicComments": "Boolean (default: true)",
    "recipesPerPage": "Number (default: 10)"
  },
  "createdAt": "Date (auto)",
  "updatedAt": "Date (auto)"
}
```

#### User Document

```json
{
  "_id": "ObjectId",
  "username": "String (sparse unique, trimmed)",
  "email": "String (sparse unique, trimmed, lowercase)",
  "passwordHash": "String (bcrypt, 12 rounds)",
  "googleId": "String (sparse unique)",
  "displayName": "String (default: '')",
  "avatarUrl": "String (default: '')",
  "bio": "String (default: '')",
  "tenants": [
    {
      "tenant": "ObjectId → Tenant (required)",
      "role": "enum['owner','admin','editor','viewer'] (default: 'viewer')"
    }
  ],
  "createdAt": "Date (auto)",
  "updatedAt": "Date (auto)"
}
```

**Instance Methods:**
- `setPassword(plaintext)` — Hashes and stores via bcryptjs (12 rounds)
- `checkPassword(plaintext)` — Compares against stored hash
- `roleIn(tenantId)` — Returns user's role string for a tenant, or `null`
- `hasRole(tenantId, requiredRole)` — Checks hierarchy: owner(4) > admin(3) > editor(2) > viewer(1)
- `toPublic()` — Returns safe representation (no passwordHash)

#### Recipe Document

```json
{
  "_id": "ObjectId",
  "tenant": "ObjectId → Tenant (required)",
  "author": "ObjectId → User (required)",
  "title": "String (required, trimmed)",
  "slug": "String (required, unique per tenant)",
  "summary": "String",
  "body": "String (rich HTML from Quill.js)",
  "ingredients": "String",
  "steps": "String",
  "cookTime": "String",
  "servings": "String",
  "tags": "String (comma-separated)",
  "imageUrl": "String (cover image)",
  "youtubeUrl": "String (embedded video)",
  "published": "Boolean (default: false)",
  "createdAt": "Date (auto)",
  "updatedAt": "Date (auto)"
}
```

**Indexes:**
| Index | Type | Purpose |
|-------|------|---------|
| `{ tenant: 1, slug: 1 }` | Compound Unique | URL uniqueness per tenant |
| `{ tenant: 1, published: 1, createdAt: -1 }` | Compound | Optimized public listing query |
| `{ author: 1 }` | Single | Author's recipe lookup |
| `{ title: 'text', tags: 'text', summary: 'text', ingredients: 'text', steps: 'text', body: 'text' }` | Full-Text (weighted) | Search with relevance: title(10), tags(5), summary(3), ingredients(2), steps(1), body(1) |

#### Comment Document

```json
{
  "_id": "ObjectId",
  "recipe": "ObjectId → Recipe (required)",
  "user": "ObjectId → User (nullable)",
  "name": "String (default: 'Anonymous')",
  "email": "String (default: '')",
  "body": "String (required)",
  "createdAt": "Date (auto)",
  "updatedAt": "Date (auto)"
}
```

**Index:** `{ recipe: 1, createdAt: 1 }` — Efficient chronological comment loading per recipe.

---

## 9. Database Entity-Relationship Diagram (PlantUML)

> **File:** [`docs/diagrams/er-diagram.puml`](diagrams/er-diagram.puml)

![ER Diagram](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/er-diagram.puml&fmt=svg)

<details>
<summary>📋 PlantUML source</summary>

```plantuml
@startuml er-diagram
!theme plain
skinparam linetype ortho
title Good Table — Entity Relationship Diagram

entity "Tenant" as tenant #FFECB3 {
    * _id : ObjectId <<PK>>
    --
    * name : String
    * slug : String <<unique>>
    description : String
    logoUrl : String
    settings.allowPublicComments : Boolean
    settings.recipesPerPage : Number
    createdAt : Date
    updatedAt : Date
}

entity "User" as user #E3F2FD {
    * _id : ObjectId <<PK>>
    --
    username : String <<unique sparse>>
    email : String <<unique sparse>>
    passwordHash : String
    googleId : String <<unique sparse>>
    displayName : String
    avatarUrl : String
    bio : String
    createdAt : Date
    updatedAt : Date
}

entity "Membership" as membership #E8F5E9 {
    (embedded in User.tenants[])
    --
    * tenant : ObjectId <<FK → Tenant>>
    * role : enum [owner|admin|editor|viewer]
}

entity "Recipe" as recipe #FFF3E0 {
    * _id : ObjectId <<PK>>
    --
    * tenant : ObjectId <<FK → Tenant>>
    * author : ObjectId <<FK → User>>
    * title : String
    * slug : String <<unique per tenant>>
    summary : String
    body : String (rich HTML)
    ingredients : String
    steps : String
    cookTime : String
    servings : String
    tags : String
    imageUrl : String
    youtubeUrl : String
    published : Boolean
    createdAt : Date
    updatedAt : Date
}

entity "Comment" as comment #FCE4EC {
    * _id : ObjectId <<PK>>
    --
    * recipe : ObjectId <<FK → Recipe>>
    user : ObjectId <<FK → User>> (nullable)
    name : String
    email : String
    * body : String
    createdAt : Date
    updatedAt : Date
}

entity "Session" as session #EFEBE9 {
    * _id : String <<PK>>
    --
    session : JSON
    expires : Date <<TTL index>>
}

' ── Relationships ──
tenant ||--o{ recipe : "owns (1:N)"
tenant ||--o{ membership : "has members (1:N)"

user ||--o{ membership : "belongs to tenants (1:N)"
user ||--o{ recipe : "authors (1:N)"
user ||--o{ comment : "writes (1:N, nullable)"

recipe ||--o{ comment : "has (1:N)"

note right of membership
  **Embedded sub-document**
  inside User.tenants[]
  Links User ↔ Tenant with a role.
  This is the multi-tenancy pivot.
end note

note bottom of recipe
  **Full-Text Search Index**
  Weighted: title(10), tags(5),
  summary(3), ingredients(2),
  steps(1), body(1)
end note

@enduml
```

</details>

### 9.1 Cardinality Summary

| Relationship | Type | Description |
|-------------|------|-------------|
| Tenant → Recipe | 1:N | Each tenant owns many recipes |
| Tenant → Membership → User | M:N (via embedded) | Users can belong to multiple tenants; tenants have many users |
| User → Recipe | 1:N | Each user can author many recipes |
| Recipe → Comment | 1:N | Each recipe can have many comments |
| User → Comment | 1:N (nullable) | Authenticated users link to comments; anonymous comments have `user: null` |

---

## 10. API Contracts

### 10.1 Base URL & Conventions

- **Base URL:** `http://localhost:3000`
- **Content-Type:** `application/json` (except uploads: `multipart/form-data`, feeds: `application/rss+xml` / `application/xml`)
- **Authentication:** Session cookie (`connect.sid`) — set on login
- **Tenant Resolution:** Via `X-Tenant-Id` header, `?tenant=` query param, user's first tenant, or `"default"` fallback
- **Error Format:** `{ "error": "Human-readable message" }`

### 10.2 Authentication Endpoints

#### `POST /api/auth/login`

Login with username and password.

| | Details |
|--|---------|
| **Auth Required** | No |
| **Request Body** | `{ "username": "string", "password": "string" }` |
| **Success (200)** | `{ "id": "ObjectId", "username": "string", "displayName": "string", "role": "string", "tenants": [...], "googleLinked": false }` |
| **Errors** | `400` — Missing credentials · `401` — Invalid credentials |
| **Side Effect** | Sets `connect.sid` session cookie |

#### `GET /api/auth/me`

Get current authenticated user.

| | Details |
|--|---------|
| **Auth Required** | No (returns `null` if unauthenticated) |
| **Success (200)** | `{ "id", "username", "displayName", "email", "avatarUrl", "role", "tenants": [...], "googleLinked": bool }` or `null` |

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
| **Auth Required** | No |
| **Success (200)** | `{ "enabled": true|false }` |

#### `GET /auth/google`

Initiate Google OAuth 2.0 flow (redirects to Google).

| | Details |
|--|---------|
| **Auth Required** | No |
| **Scopes** | `profile`, `email` |
| **Redirect** | Google consent screen → `/auth/google/callback` → `/#admin` |

#### `GET /auth/google/callback`

Google OAuth callback (handled by Passport).

### 10.3 Recipe Endpoints

#### `GET /api/recipes`

List recipes (paginated, tenant-scoped).

| | Details |
|--|---------|
| **Auth Required** | No (shows published only); Editor+ with `?all=1` sees drafts |
| **Query Params** | `page` (default: 1), `per` (default: 10, max: 50), `tag` (filter), `all` (include drafts) |
| **Success (200)** | `{ "page": 1, "per": 10, "total": 42, "recipes": [ RecipeJSON, ... ] }` |

**RecipeJSON shape:**
```json
{
  "id": "ObjectId",
  "title": "string",
  "slug": "string",
  "summary": "string",
  "body": "string (HTML)",
  "ingredients": "string",
  "steps": "string",
  "cook_time": "string",
  "servings": "string",
  "tags": "string",
  "image_url": "string",
  "youtube_url": "string",
  "published": true,
  "created_at": 1708000000000,
  "updated_at": 1708000000000,
  "author": "ObjectId",
  "tenant": "ObjectId"
}
```

#### `GET /api/recipes/:slug`

Get a single recipe by slug.

| | Details |
|--|---------|
| **Auth Required** | No (published only); Editor+ can see drafts |
| **Success (200)** | `RecipeJSON` |
| **Errors** | `404` — Not found or unpublished |

#### `POST /api/recipes`

Create a new recipe.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Editor+** |
| **Request Body** | `{ "title", "summary", "body", "ingredients", "steps", "cook_time", "servings", "tags", "image_url", "youtube_url", "published" }` |
| **Success (200)** | `{ "id": "ObjectId", "slug": "generated-slug" }` |
| **Errors** | `400` — Missing title/summary · `401` — Not authenticated · `403` — Insufficient role |

#### `PUT /api/recipes/:id`

Update an existing recipe.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Editor** (own recipes) / **Admin+** (any recipe) |
| **Request Body** | Same as POST (partial updates applied) |
| **Success (200)** | `{ "ok": true }` |
| **Errors** | `403` — Editors can only edit own · `404` — Not found |

#### `DELETE /api/recipes/:id`

Delete a recipe and its comments.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Admin+** |
| **Success (200)** | `{ "ok": true }` |
| **Side Effect** | Cascading delete of associated comments |

#### `GET /api/search`

Full-text search across recipes.

| | Details |
|--|---------|
| **Auth Required** | No (published only); Editor+ includes drafts |
| **Query Params** | `q` (required — search query), `page`, `per` |
| **Success (200)** | `{ "q": "string", "page": 1, "per": 10, "total": 5, "recipes": [ RecipeJSON, ... ] }` |
| **Sort** | MongoDB `$text` score (relevance-based) |

### 10.4 Comment Endpoints

#### `GET /api/recipes/:id/comments`

List comments for a recipe.

| | Details |
|--|---------|
| **Auth Required** | No |
| **Success (200)** | `[ { "id", "name", "body", "created_at" }, ... ]` (chronological) |

#### `POST /api/recipes/:id/comments`

Add a comment.

| | Details |
|--|---------|
| **Auth Required** | No (anonymous allowed with name/email); authenticated users auto-populate identity |
| **Request Body** | `{ "name": "optional", "email": "optional", "body": "required" }` |
| **Success (200)** | `{ "id", "recipe_id", "name", "body", "created_at" }` |

#### `DELETE /api/recipes/:id/comments/:cid`

Delete a comment.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Admin+** |
| **Success (200)** | `{ "ok": true }` |

### 10.5 Tenant Endpoints

#### `GET /api/tenants`

List current user's tenant memberships.

| | Details |
|--|---------|
| **Auth Required** | Yes |
| **Success (200)** | `[ { "id", "name", "slug", "role" }, ... ]` |

#### `POST /api/tenants`

Create a new tenant. Creating user becomes owner.

| | Details |
|--|---------|
| **Auth Required** | Yes |
| **Request Body** | `{ "name": "string" }` |
| **Success (200)** | `{ "id", "name", "slug", "role": "owner" }` |
| **Errors** | `400` — Name required · `409` — Slug already exists |

### 10.6 Member Management Endpoints

#### `GET /api/tenants/:tenantId/members`

List all members of a tenant.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Admin+** |
| **Success (200)** | `[ { "id", "username", "email", "displayName", "avatarUrl", "role" }, ... ]` |

#### `POST /api/tenants/:tenantId/invite`

Invite a user to a tenant by email.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Admin+** |
| **Request Body** | `{ "email": "string", "role": "viewer|editor|admin" }` |
| **Success (200)** | `{ "id", "email", "role" }` |
| **Behavior** | If email exists → adds membership. If not → creates placeholder user. |
| **Errors** | `409` — Already a member |

#### `PUT /api/tenants/:tenantId/members/:userId`

Change a member's role.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Owner only** |
| **Request Body** | `{ "role": "viewer|editor|admin" }` |
| **Success (200)** | `{ "ok": true }` |

### 10.7 Upload Endpoint

#### `POST /api/uploads`

Upload an image file.

| | Details |
|--|---------|
| **Auth Required** | Yes — **Editor+** |
| **Content-Type** | `multipart/form-data` |
| **Field** | `image` (max 5MB, must be image/*) |
| **Success (200)** | `{ "url": "/uploads/abc123.jpg", "storage": "local|s3" }` |

### 10.8 Feed Endpoints

#### `GET /rss.xml`

RSS 2.0 feed of latest 20 published recipes.

#### `GET /sitemap.xml`

XML Sitemap of all published recipes.

---

## 11. Authentication & Authorization

### 11.1 Authentication Strategies

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Authentication Flow                             │
├──────────────────────────┬──────────────────────────────────────────┤
│  Password Authentication │  Google OAuth 2.0                       │
├──────────────────────────┼──────────────────────────────────────────┤
│  1. POST /api/auth/login │  1. GET /auth/google                    │
│  2. Lookup User by       │  2. Redirect → Google consent           │
│     username             │  3. User grants access                  │
│  3. bcrypt.compare()     │  4. GET /auth/google/callback           │
│  4. req.login(user)      │  5. Passport GoogleStrategy:            │
│  5. Set session cookie   │     a. Find by googleId → login         │
│                          │     b. Find by email → link account     │
│                          │     c. No match → create user           │
│                          │        (default tenant, viewer role)    │
│                          │  6. req.login(user)                     │
│                          │  7. Redirect → /#admin                  │
└──────────────────────────┴──────────────────────────────────────────┘
```

### 11.2 Session Management

| Aspect | Implementation |
|--------|---------------|
| **Storage** | MongoDB via `connect-mongo` (separate `sessions` collection) |
| **Cookie** | `connect.sid`, HttpOnly, SameSite=Lax, Secure in production |
| **TTL** | 7 days (`maxAge: 604800000ms`) |
| **Serialization** | Stores `user._id` in session; `deserializeUser` hydrates full User with populated tenants |

### 11.3 Graceful OAuth Degradation

If `GOOGLE_CLIENT_ID` / `GOOGLE_CLIENT_SECRET` are not configured:
- `GET /api/auth/google-enabled` returns `{ enabled: false }`
- Frontend hides the Google sign-in button
- `GET /auth/google` redirects to `/#admin?error=google-not-configured`
- No Google strategy is registered with Passport

---

## 12. Multi-Tenancy

![Multi-Tenancy Architecture](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/multitenancy.puml&fmt=svg)

> 📂 [View source](diagrams/multitenancy.puml) · [![Open in Kroki](https://img.shields.io/badge/Kroki-alternative%20render-blue)](https://kroki.io/plantuml/svg/https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/multitenancy.puml)

### 12.1 Multi-Tenancy Model

Good Table uses a **shared database, shared schema** multi-tenancy pattern with **logical tenant isolation via document-level filtering**.

```
┌─────────────────────────────────────────────────────────┐
│                    MongoDB (goodtable)                    │
│                                                          │
│   ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│   │ Tenant A │  │ Tenant B │  │ Tenant C │  ...          │
│   │ (slug:   │  │ (slug:   │  │ (slug:   │              │
│   │ default) │  │ italian) │  │ vegan)   │              │
│   └────┬─────┘  └────┬─────┘  └────┬─────┘              │
│        │              │              │                    │
│   All queries scoped by { tenant: <tenantId> }           │
│        │              │              │                    │
│   ┌────┴──┐     ┌────┴──┐     ┌────┴──┐                 │
│   │Recipes│     │Recipes│     │Recipes│                  │
│   │Unique │     │Unique │     │Unique │                  │
│   │slugs  │     │slugs  │     │slugs  │                  │
│   └───────┘     └───────┘     └───────┘                  │
│                                                          │
│   Users can be members of MULTIPLE tenants               │
│   (each with a different role)                           │
└──────────────────────────────────────────────────────────┘
```

### 12.2 Tenant Resolution Order

The `tenantMiddleware` resolves the active tenant for every request:

| Priority | Source | Example |
|----------|--------|---------|
| 1 (highest) | `X-Tenant-Id` header | `X-Tenant-Id: 65a1b2c3...` or `X-Tenant-Id: italian` |
| 2 | `?tenant` query parameter | `/api/recipes?tenant=italian` |
| 3 | User's first tenant membership | `user.tenants[0].tenant` |
| 4 (fallback) | Default tenant | `Tenant.findOne({ slug: 'default' })` |

### 12.3 Data Isolation Guarantees

| Scope | Mechanism |
|-------|-----------|
| **Recipe isolation** | All recipe queries filter by `{ tenant: req.tenantId }` |
| **Slug uniqueness** | Compound unique index `(tenant, slug)` — same slug allowed across tenants |
| **RSS/Sitemap** | Scoped to resolved tenant's recipes only |
| **Search** | `$text` queries are scoped with `{ tenant: req.tenantId }` filter |
| **Comment cascade** | Deleting a recipe deletes its comments (same tenant scope) |

### 12.4 Cross-Tenant Capabilities

Users can belong to multiple tenants with different roles:

```json
{
  "username": "alice",
  "tenants": [
    { "tenant": "<italian-blog-id>", "role": "owner" },
    { "tenant": "<vegan-blog-id>", "role": "editor" },
    { "tenant": "<default-id>", "role": "viewer" }
  ]
}
```

---

## 13. Role-Based Access Control (RBAC)

![RBAC Role Hierarchy](https://www.plantuml.com/plantuml/proxy?cache=no&src=https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/rbac.puml&fmt=svg)

> 📂 [View source](diagrams/rbac.puml) · [![Open in Kroki](https://img.shields.io/badge/Kroki-alternative%20render-blue)](https://kroki.io/plantuml/svg/https://raw.githubusercontent.com/kumarohit21/bloger/main/docs/diagrams/rbac.puml)

### 13.1 Role Hierarchy

```
        ┌─────────┐
        │  Owner  │  Level 4 — Full control
        │ (4)     │
        └────┬────┘
             │ inherits all below
        ┌────┴────┐
        │  Admin  │  Level 3 — Content + member management
        │ (3)     │
        └────┬────┘
             │
        ┌────┴────┐
        │ Editor  │  Level 2 — Content creation
        │ (2)     │
        └────┬────┘
             │
        ┌────┴────┐
        │ Viewer  │  Level 1 — Read + comment
        │ (1)     │
        └────┴────┘
             │
        ┌────┴────┐
        │Anonymous│  Level 0 — Public read only
        │ (0)     │
        └─────────┘
```

### 13.2 Permission Matrix

| Action | Anonymous | Viewer | Editor | Admin | Owner |
|--------|:---------:|:------:|:------:|:-----:|:-----:|
| Browse published recipes | ✅ | ✅ | ✅ | ✅ | ✅ |
| View recipe detail | ✅ | ✅ | ✅ | ✅ | ✅ |
| Search recipes | ✅ | ✅ | ✅ | ✅ | ✅ |
| Subscribe RSS | ✅ | ✅ | ✅ | ✅ | ✅ |
| Post comment (anonymous) | ✅ | ✅ | ✅ | ✅ | ✅ |
| Post comment (identified) | ❌ | ✅ | ✅ | ✅ | ✅ |
| View draft recipes | ❌ | ❌ | ✅ | ✅ | ✅ |
| Create recipe | ❌ | ❌ | ✅ | ✅ | ✅ |
| Edit own recipe | ❌ | ❌ | ✅ | ✅ | ✅ |
| Upload image | ❌ | ❌ | ✅ | ✅ | ✅ |
| Edit any recipe | ❌ | ❌ | ❌ | ✅ | ✅ |
| Delete recipe | ❌ | ❌ | ❌ | ✅ | ✅ |
| Delete comment | ❌ | ❌ | ❌ | ✅ | ✅ |
| View members | ❌ | ❌ | ❌ | ✅ | ✅ |
| Invite members | ❌ | ❌ | ❌ | ✅ | ✅ |
| Change member roles | ❌ | ❌ | ❌ | ❌ | ✅ |
| Create new tenant | ❌ | ✅ | ✅ | ✅ | ✅ |

### 13.3 RBAC Implementation

**Server-side enforcement** via Express middleware:

```javascript
// Middleware factory — used in route definitions
function requireRole(role) {
  return (req, res, next) => {
    if (!req.user) return res.status(401).json({ error: "Authentication required." });
    if (!req.tenantId) return res.status(400).json({ error: "No tenant selected." });
    if (!req.user.hasRole(req.tenantId, role)) {
      return res.status(403).json({ error: `Requires at least '${role}' role.` });
    }
    return next();
  };
}

// User model method — hierarchical check
userSchema.methods.hasRole = function (tenantId, requiredRole) {
  const hierarchy = { owner: 4, admin: 3, editor: 2, viewer: 1 };
  const userRole = this.roleIn(tenantId);
  return (hierarchy[userRole] || 0) >= (hierarchy[requiredRole] || 0);
};
```

**Route-level application:**

| Route | Middleware | Minimum Role |
|-------|-----------|-------------|
| `POST /api/recipes` | `requireRole('editor')` | Editor |
| `PUT /api/recipes/:id` | `requireRole('editor')` + ownership check | Editor (own) / Admin (any) |
| `DELETE /api/recipes/:id` | `requireRole('admin')` | Admin |
| `POST /api/uploads` | `requireRole('editor')` | Editor |
| `DELETE /api/recipes/:id/comments/:cid` | `requireRole('admin')` | Admin |
| `GET /api/tenants/:id/members` | `requireRole('admin')` | Admin |
| `POST /api/tenants/:id/invite` | `requireRole('admin')` | Admin |
| `PUT /api/tenants/:id/members/:uid` | `requireRole('owner')` | Owner |

---

## 14. Deployment Architecture

### 14.1 Docker Compose Topology

```
┌─────────────────────────────────────────────────────────┐
│  Docker Compose Network                                  │
│                                                          │
│  ┌──────────────────────────┐                            │
│  │  app (Node.js 18 Alpine) │                            │
│  │  ┌────────────────────┐  │   Port 3000                │
│  │  │ Express Server     │◄─┼──── Host :3000             │
│  │  │ + Passport         │  │                            │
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
│  │  │  - tenants         │  │                            │
│  │  │  - users           │  │                            │
│  │  │  - recipes         │  │                            │
│  │  │  - comments        │  │                            │
│  │  │  - sessions        │  │                            │
│  │  └────────────────────┘  │                            │
│  │                          │                            │
│  │  Volume: mongo-data      │                            │
│  └──────────────────────────┘                            │
└─────────────────────────────────────────────────────────┘
```

### 14.2 Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `PORT` | No | `3000` | Express listen port |
| `MONGO_URI` | No | `mongodb://mongo:27017/goodtable` | MongoDB connection string |
| `SESSION_SECRET` | **Yes** | `dev-secret-change-me` | Session signing secret |
| `ADMIN_USER` | No | — | Initial admin username (seed only) |
| `ADMIN_PASSWORD` | No | — | Initial admin password (seed only) |
| `GOOGLE_CLIENT_ID` | No | — | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | No | — | Google OAuth client secret |
| `GOOGLE_CALLBACK_URL` | No | `http://localhost:3000/auth/google/callback` | OAuth callback URL |
| `S3_BUCKET` | No | — | S3 bucket name |
| `S3_ENDPOINT` | No | — | S3 endpoint URL |
| `S3_REGION` | No | `auto` | S3 region |
| `S3_ACCESS_KEY_ID` | No | — | S3 access key |
| `S3_SECRET_ACCESS_KEY` | No | — | S3 secret key |
| `S3_PUBLIC_BASE_URL` | No | — | Public URL base for S3 objects |
| `SITE_URL` | No | `http://localhost:3000` | Used in RSS/sitemap URLs |
| `NODE_ENV` | No | — | `production` enables secure cookies |

---

## Appendix A: File Structure

```
good-table-recipes/
├── Dockerfile                    # Node 18 Alpine container
├── docker-compose.yml            # app + mongo services
├── package.json                  # Dependencies & scripts
├── .env                          # Environment configuration
│
├── server/
│   ├── server.js                 # Express app, routes, middleware
│   ├── db.js                     # MongoDB connection + admin seeding
│   ├── auth.js                   # Passport config, Google strategy, RBAC middleware
│   ├── storage.js                # Pluggable storage (local FS / S3)
│   └── models/
│       ├── index.js              # Model barrel export
│       ├── Tenant.js             # Tenant schema
│       ├── User.js               # User schema + membership + auth methods
│       ├── Recipe.js             # Recipe schema + FTS index
│       └── Comment.js            # Comment schema
│
├── public/
│   ├── index.html                # SPA shell (Quill, DOMPurify CDN)
│   ├── app.js                    # Full SPA logic (router, API client, render)
│   ├── styles.css                # Complete styling
│   └── uploads/                  # Local image uploads (Docker volume)
│
├── scripts/
│   ├── seed-guacamole.js         # Sample recipe seed
│   └── seed-indian-breakfast.js  # 20 Indian breakfast recipes seed
│
├── data/                         # Legacy/data directory
│
└── docs/
    ├── ARCHITECTURE.md           # This document
    └── diagrams/
        ├── system-architecture.drawio
        ├── components.puml
        ├── usecases.puml
        └── er-diagram.puml
```

---

## Appendix B: Glossary

| Term | Definition |
|------|-----------|
| **Tenant** | An isolated blog instance within the platform. Each tenant has its own recipes, members, and branding. |
| **Membership** | The association between a User and a Tenant, including the user's role within that tenant. |
| **RBAC** | Role-Based Access Control — permissions determined by the user's assigned role. |
| **FTS** | Full-Text Search — MongoDB's built-in text index with weighted fields for relevance scoring. |
| **SPA** | Single-Page Application — the frontend loads once and uses hash-based routing (`#page`) for navigation. |
| **WYSIWYG** | "What You See Is What You Get" — the Quill.js editor renders formatted text as it will appear. |
| **ODM** | Object-Document Mapper — Mongoose maps JavaScript objects to MongoDB documents. |
| **MCT** | Medium-Chain Triglycerides — fats found in coconut oil (referenced in health benefits content). |

---

*This document is auto-generated from source code analysis. Last updated: February 22, 2026.*
