# Good Table Recipe Blog

A Medium-like recipe blog with admin and viewer modes, built with Node.js, Express, SQLite, and a responsive frontend. Features full-text search, Markdown editing, comments, RSS feeds, and optional cloud storage.

## ✨ Features

### Core Publishing
- **Admin Dashboard**: Create, edit, delete, and publish recipes
- **Markdown Editor**: Rich text editing with live preview for recipes
- **Draft Management**: Save drafts and publish when ready
- **Image Uploads**: Local storage or S3-compatible cloud storage

### Discovery & Engagement
- **Full-Text Search**: SQLite FTS5-powered search across all recipe content
- **Comments System**: Readers can comment on recipes, admins can moderate
- **Tag Support**: Organize recipes by tags (weeknight, vegetarian, etc.)
- **Pagination**: Browse large collections efficiently

### Publishing & SEO
- **RSS Feed**: `/rss.xml` for subscribers
- **Sitemap**: `/sitemap.xml` for search engines  
- **Responsive Design**: Works on desktop, tablet, and mobile
- **YouTube Integration**: Embed cooking videos

### Technical
- **SQLite Database**: Zero-config, file-based storage with migrations
- **Docker Support**: Run anywhere with Docker
- **Session Authentication**: Secure admin access
- **API-First**: REST endpoints for all functionality

## 🚀 Quick Start

### Option 1: Docker (Recommended)

```bash
# Clone and setup
git clone <repo-url>
cd culturevector
cp .env.example .env

# Edit .env and set ADMIN_USER and ADMIN_PASSWORD
# Then build and run
docker-compose up --build

# Seed sample data
docker-compose exec app npm run seed
```

Visit `http://localhost:3000`

### Option 2: Local Node.js

Requirements: Node.js 18+ (due to better-sqlite3 compatibility)

```bash
# Install dependencies
nvm use 18  # or switch to Node 18+
npm install

# Setup environment
cp .env.example .env
# Edit .env and set ADMIN_USER and ADMIN_PASSWORD

# Run the server
npm run dev

# In another terminal, seed sample data
npm run seed
```

## 📖 Usage

### Admin Features
1. **Log In**: Use credentials from `.env` to access admin mode
2. **Create Recipe**: 
   - Write in Markdown (ingredients as list, steps as numbered list)
   - Use the Preview button to see formatted output
   - Upload images or paste URLs
   - Add YouTube links for video content
3. **Manage**: Edit existing recipes or delete them
4. **Drafts**: Uncheck "Publish immediately" to save as draft

### Visitor Features  
1. **Browse**: View all published recipes
2. **Search**: Use the search box to find recipes by ingredients, title, or content
3. **Read**: Click any recipe to view full details with Markdown formatting
4. **Comment**: Leave comments on recipes (name optional)

## 🔧 Configuration

### Environment Variables

```bash
# Server
PORT=3000
NODE_ENV=development

# Admin Account (required)
ADMIN_USER=admin
ADMIN_PASSWORD=change-me

# Optional: S3-Compatible Storage
S3_BUCKET=my-bucket
S3_ENDPOINT=https://s3.amazonaws.com
S3_REGION=us-east-1
S3_ACCESS_KEY_ID=your-key
S3_SECRET_ACCESS_KEY=your-secret
S3_PUBLIC_BASE_URL=https://my-bucket.s3.amazonaws.com

# Optional: Custom site URL for RSS/sitemap
SITE_URL=https://recipes.example.com
```

### Storage Options
- **Local**: Images stored in `public/uploads/` (default)
- **S3**: Set S3 environment variables for cloud storage
- **Compatible with**: AWS S3, DigitalOcean Spaces, Cloudflare R2, MinIO

## 🗄️ Database

Uses SQLite with automatic migrations:
- `data/recipes.db` - main database file
- `public/uploads/` - local image storage
- Both directories are Docker volume-mounted for persistence

### Schema
- `recipes` - title, content, metadata, author_id
- `users` - admin accounts with roles and profiles  
- `comments` - reader comments on recipes
- `tags` + `recipe_tags` - tagging system
- `recipes_fts` - full-text search index (FTS5)
- `sessions` - authentication sessions

## 🛠️ Development

### Project Structure
```
├── server/
│   ├── server.js     # Express app and routes
│   ├── db.js         # Database setup and migrations  
│   ├── storage.js    # File upload handling
│   └── seed.js       # Sample data for testing
├── public/
│   ├── index.html    # Single-page frontend
│   ├── app.js        # Frontend JavaScript
│   └── styles.css    # Responsive CSS
├── data/             # SQLite database (auto-created)
├── Dockerfile        # Node 18 container setup
└── docker-compose.yml
```

### API Endpoints
```
GET  /api/recipes              # List recipes (paginated)
POST /api/recipes              # Create recipe (admin)
GET  /api/recipes/:slug        # Get single recipe
PUT  /api/recipes/:id          # Update recipe (admin)
DELETE /api/recipes/:id        # Delete recipe (admin)

GET  /api/search?q=pasta       # Search recipes
GET  /api/recipes/:id/comments # Get comments
POST /api/recipes/:id/comments # Add comment

POST /api/auth/login           # Admin login
POST /api/auth/logout          # Logout
GET  /api/auth/me              # Current user

POST /api/uploads              # Upload image (admin)

GET  /rss.xml                  # RSS feed
GET  /sitemap.xml              # Sitemap
```

### Adding Features
1. **New Migration**: Add to `migrations` array in `server/db.js`
2. **API Routes**: Add to `server/server.js`
3. **Frontend**: Update `public/app.js` and `public/styles.css`
4. **Test**: Use `npm run seed` for sample data

## 🚀 Deployment

### Docker Production
```bash
# Build for production
docker build -t recipe-blog .
docker run -p 3000:3000 --env-file .env \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/uploads:/app/public/uploads \
  recipe-blog
```

### Platform Deployment
- **Heroku**: Add Heroku Postgres addon and update `server/db.js`
- **Railway/Render**: Works out of the box with SQLite
- **VPS**: Use docker-compose or systemd service

### Production Checklist
- [ ] Set strong `ADMIN_PASSWORD`
- [ ] Configure `SITE_URL` for RSS/sitemap
- [ ] Setup S3 storage for images (optional)
- [ ] Enable HTTPS 
- [ ] Regular database backups (`data/recipes.db`)

## 🎯 What's Built (Medium-like Features)

✅ **Core Publishing Platform**
- Rich Markdown editor with preview
- Draft and publish workflow  
- Admin dashboard for content management
- Image upload and management

✅ **Reader Experience**
- Full-text search across all content
- Responsive, mobile-friendly design
- Comments and engagement
- RSS feed for subscribers

✅ **Technical Foundation**
- RESTful API design
- SQLite with FTS5 search
- Session-based authentication
- Docker containerization
- Database migrations

## 🎨 Customization

### Styling
Edit `public/styles.css` to customize:
- Color scheme (CSS variables at top)
- Typography and spacing
- Card layouts and hover effects
- Mobile responsiveness

### Content
- Update site title/description in `public/index.html`
- Modify hero section and copy
- Add/remove sections as needed

### Functionality  
- Add new recipe fields in database migration
- Extend search with filters
- Add user registration (currently admin-only)
- Implement recipe ratings/favorites

## 📝 Next Steps

The blog is fully functional as a Medium-style recipe platform. Consider adding:

- [ ] **User Accounts**: Let readers create accounts, save favorites
- [ ] **Recipe Collections**: Curated lists and seasonal menus  
- [ ] **Advanced Search**: Filter by cook time, difficulty, dietary restrictions
- [ ] **Social Features**: Recipe sharing, print-friendly views
- [ ] **Analytics**: Track popular recipes and search terms
- [ ] **Performance**: Add caching, image optimization
- [ ] **Security**: Rate limiting, input validation, CSP headers

---

**Built with:** Node.js, Express, SQLite, better-sqlite3, Marked, DOMPurify, Docker
# bloger
