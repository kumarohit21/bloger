/* Good Table SPA — Multi-tenant with Google OAuth & Roles */
var $ = function(id) { return document.getElementById(id); };

var PAGES = ['home', 'recipes', 'search', 'recipe', 'admin'];

/* Role hierarchy helper */
var ROLE_LEVELS = { owner: 4, admin: 3, editor: 2, viewer: 1 };
function hasRole(userRole, requiredRole) {
  return (ROLE_LEVELS[userRole] || 0) >= (ROLE_LEVELS[requiredRole] || 0);
}

var app = {
  user: null,
  recipes: [],
  current: null,
  quill: null,

  init: function() {
    var self = this;
    document.querySelectorAll('[data-page]').forEach(function(el) {
      el.addEventListener('click', function(e) {
        e.preventDefault();
        self.go(el.dataset.page);
      });
    });

    var si = $('search-input');
    if (si) si.addEventListener('input', debounce(function() { self.doSearch(); }, 300));

    window.addEventListener('hashchange', function() { self.route(); });

    self.checkAuth().then(function() { self.route(); });
  },

  go: function(page, param) {
    window.location.hash = param ? page + '/' + param : page;
  },

  route: function() {
    var raw = location.hash.replace(/^#\/?/, '') || 'home';
    var slash = raw.indexOf('/');
    var page  = slash > -1 ? raw.slice(0, slash) : raw;
    var param = slash > -1 ? raw.slice(slash + 1) : null;

    if (page !== 'admin' && this.quill) {
      this.quill = null;
    }

    PAGES.forEach(function(p) {
      var el = $('page-' + p);
      if (el) el.style.display = 'none';
    });

    document.querySelectorAll('.nav-link').forEach(function(l) {
      if (l.dataset.page === page) {
        l.classList.add('active');
      } else {
        l.classList.remove('active');
      }
    });

    switch (page) {
      case 'home':    this.showHome();        break;
      case 'recipes': this.showRecipes();     break;
      case 'search':  this.showSearch();      break;
      case 'recipe':  this.showRecipe(param); break;
      case 'admin':   this.showAdmin();       break;
      default:        this.go('home');
    }

    window.scrollTo(0, 0);
  },

  /* ── Home ───────────────────────────────────── */
  showHome: function() {
    var self = this;
    $('page-home').style.display = 'block';
    api('/api/recipes?per=6').then(function(data) {
      var recipes = data.recipes || [];
      self.renderCards($('home-grid'), recipes);
      if (recipes.length) self.renderFeatured(recipes[0]);
    }).catch(function(e) { console.error(e); });
  },

  renderFeatured: function(r) {
    var fc = $('featured-card');
    if (!fc) return;
    fc.innerHTML =
      '<div class="card-top">' +
        '<span class="tag">Featured</span>' +
        '<span class="time">' + (r.cook_time || '') + '</span>' +
      '</div>' +
      '<h3>' + esc(r.title) + '</h3>' +
      '<p>' + esc(r.summary || '') + '</p>' +
      '<div class="card-footer">' +
        '<div>' +
          '<span class="stat">' + (r.servings || '') + '</span>' +
          '<span class="stat">' + (r.tags ? r.tags.split(',')[0] : '') + '</span>' +
        '</div>' +
        '<button class="text-btn" onclick="app.go(\'recipe\',\'' + r.slug + '\')">See recipe &rarr;</button>' +
      '</div>';
  },

  /* ── All Recipes ────────────────────────────── */
  showRecipes: function() {
    var self = this;
    $('page-recipes').style.display = 'block';
    api('/api/recipes?per=50').then(function(data) {
      self.recipes = data.recipes || [];
      self.renderCards($('recipes-grid'), self.recipes);
    }).catch(function(e) { console.error(e); });
  },

  /* ── Search ─────────────────────────────────── */
  showSearch: function() {
    $('page-search').style.display = 'block';
    var si = $('search-input');
    if (si) setTimeout(function() { si.focus(); }, 50);
  },

  doSearch: function() {
    var si = $('search-input');
    var q = si ? si.value.trim() : '';
    var grid = $('search-grid');
    if (!q || q.length < 2) { grid.innerHTML = ''; return; }
    var self = this;
    api('/api/search?q=' + encodeURIComponent(q)).then(function(data) {
      var recipes = data.recipes || [];
      if (!recipes.length) {
        grid.innerHTML = '<p class="no-results">No recipes found.</p>';
      } else {
        self.renderCards(grid, recipes);
      }
    }).catch(function() {
      grid.innerHTML = '<p class="no-results">Search failed.</p>';
    });
  },

  /* ── Recipe Detail ──────────────────────────── */
  showRecipe: function(slug) {
    var page = $('page-recipe');
    var box  = $('recipe-detail');
    var self = this;
    page.style.display = 'block';
    box.innerHTML = '<p style="text-align:center;padding:4rem">Loading&hellip;</p>';

    if (!slug) { self.go('recipes'); return; }

    api('/api/recipes/' + encodeURIComponent(slug)).then(function(recipe) {
      self.current = recipe;
      self.renderRecipeDetail(box, recipe);
      self.loadComments(recipe.id);
    }).catch(function(e) {
      console.error(e);
      box.innerHTML = '<p class="no-results">Recipe not found.</p>';
    });
  },

  renderRecipeDetail: function(box, r) {
    var html = '<button class="back-button" onclick="app.go(\'recipes\')">&larr; Back to Recipes</button>';
    html += '<article class="recipe-article">';

    if (r.image_url) {
      html += '<div class="recipe-hero" style="background-image:url(\'' + r.image_url + '\')"></div>';
    }

    html += '<h1 class="recipe-title">' + esc(r.title) + '</h1>';

    html += '<div class="recipe-meta">';
    if (r.cook_time) html += '<span>&#x1F551; ' + esc(r.cook_time) + '</span>';
    if (r.servings)  html += '<span>&#x1F465; ' + esc(r.servings) + '</span>';
    if (r.tags) {
      r.tags.split(',').forEach(function(t) {
        html += '<span class="tag-pill">' + esc(t.trim()) + '</span>';
      });
    }
    html += '</div>';

    if (r.summary) html += '<p class="recipe-summary">' + esc(r.summary) + '</p>';

    if (r.youtube_url) {
      html += '<div class="recipe-video"><iframe src="' + youtubeEmbed(r.youtube_url) + '" frameborder="0" allowfullscreen></iframe></div>';
    }

    if (r.body && r.body.trim()) {
      var safeBody = typeof DOMPurify !== 'undefined'
        ? DOMPurify.sanitize(r.body, { ADD_TAGS: ['iframe'], ADD_ATTR: ['allowfullscreen', 'frameborder', 'src', 'allow'] })
        : r.body;
      html += '<div class="recipe-body ql-editor">' + safeBody + '</div>';
    } else if (r.ingredients || r.steps) {
      html += this.legacyBody(r);
    }

    html += '</article>';
    html += '<div id="comments-area"></div>';
    box.innerHTML = html;
  },

  legacyBody: function(r) {
    var h = '';
    if (r.ingredients) {
      h += '<div class="recipe-section"><h3>Ingredients</h3><ul>';
      r.ingredients.split('\n').forEach(function(l) {
        if (l.trim()) h += '<li>' + esc(l) + '</li>';
      });
      h += '</ul></div>';
    }
    if (r.steps) {
      h += '<div class="recipe-section"><h3>Steps</h3><ol>';
      r.steps.split('\n').forEach(function(l) {
        if (l.trim()) h += '<li>' + esc(l) + '</li>';
      });
      h += '</ol></div>';
    }
    return h;
  },

  /* ── Comments ───────────────────────────────── */
  loadComments: function(recipeId) {
    var self = this;
    var area = $('comments-area');
    if (!area) return;
    api('/api/recipes/' + recipeId + '/comments').then(function(comments) {
      var arr = Array.isArray(comments) ? comments : [];
      var list = '';
      arr.forEach(function(c) {
        list += '<div class="comment">' +
          '<div class="comment-header">' +
            '<strong>' + esc(c.name || 'Anon') + '</strong>' +
            '<span class="comment-date">' + new Date(c.created_at).toLocaleDateString() + '</span>' +
          '</div>' +
          '<p>' + esc(c.body || c.content || '') + '</p>' +
        '</div>';
      });

      var canComment = self.user; // any logged in user can comment
      area.innerHTML =
        '<div class="comments-container">' +
          '<h3>Comments (' + arr.length + ')</h3>' +
          (canComment
            ? '<form onsubmit="app.postComment(event)"><textarea name="content" placeholder="Share your thoughts&hellip;" required></textarea><button class="primary" type="submit">Post comment</button></form>'
            : '<p class="login-prompt"><a href="#admin">Log in</a> to leave a comment.</p>') +
          '<div class="comments-list">' + list + '</div>' +
        '</div>';
    }).catch(function(e) { console.error(e); });
  },

  postComment: function(e) {
    e.preventDefault();
    var content = e.target.querySelector('textarea').value.trim();
    if (!content || !this.current) return;
    var self = this;
    api('/api/recipes/' + this.current.id + '/comments', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ body: content, name: this.user ? (this.user.displayName || this.user.username) : 'Anon' }),
    }).then(function() {
      self.loadComments(self.current.id);
    }).catch(function() { alert('Failed to post comment.'); });
  },

  /* ── Admin / Dashboard ──────────────────────── */
  showAdmin: function() {
    $('page-admin').style.display = 'block';
    if (this.user) { this.renderDashboard(); } else { this.renderLogin(); }
  },

  renderLogin: function() {
    var googleEnabled = true; // always show; server will 404 if not configured
    var googleBtn = googleEnabled
      ? '<a href="/auth/google" class="google-btn">' +
          '<svg viewBox="0 0 24 24" width="18" height="18" style="margin-right:8px"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/><path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/></svg>' +
          'Sign in with Google' +
        '</a>' +
        '<div class="divider"><span>or sign in with password</span></div>'
      : '';

    $('admin-content').innerHTML =
      '<div class="admin-grid"><div class="panel">' +
        '<h3>Sign in</h3>' +
        '<p>Sign in to create, edit, and manage recipes.</p>' +
        googleBtn +
        '<form onsubmit="app.login(event)">' +
          '<label>Username <input type="text" name="username" required /></label>' +
          '<label>Password <input type="password" name="password" required /></label>' +
          '<button class="primary" type="submit">Log in</button>' +
          '<p class="hint" id="login-hint"></p>' +
        '</form>' +
      '</div></div>';
  },

  login: function(e) {
    e.preventDefault();
    var fd = new FormData(e.target);
    var self = this;
    api('/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: fd.get('username'), password: fd.get('password') }),
    }).then(function(data) {
      self.user = data;
      self.updateAuthPill();
      self.renderDashboard();
    }).catch(function() {
      var hint = $('login-hint');
      if (hint) hint.textContent = 'Login failed. Check credentials.';
    });
  },

  logout: function() {
    var self = this;
    api('/api/auth/logout', { method: 'POST' }).catch(function() {}).then(function() {
      self.user = null;
      self.updateAuthPill();
      self.renderLogin();
    });
  },

  renderDashboard: function() {
    var u = this.user;
    var role = u.role || 'viewer';
    var displayName = u.displayName || u.username || 'User';
    var avatarHtml = u.avatarUrl
      ? '<img src="' + u.avatarUrl + '" class="avatar-sm" />'
      : '<span class="avatar-placeholder">' + displayName.charAt(0).toUpperCase() + '</span>';

    var roleBadge = '<span class="role-badge role-' + role + '">' + role + '</span>';

    // Build action buttons based on role
    var actions = '';
    if (hasRole(role, 'editor')) {
      actions += '<button class="primary" onclick="app.renderEditor()">+ New recipe</button>';
      actions += '<button class="ghost" onclick="app.renderManage()">My recipes</button>';
    }
    if (hasRole(role, 'admin')) {
      actions += '<button class="ghost" onclick="app.renderManage()">Manage all recipes</button>';
      actions += '<button class="ghost" onclick="app.renderMembers()">Members</button>';
    }

    $('admin-content').innerHTML =
      '<div class="admin-grid"><div class="panel">' +
        '<div class="panel-head">' +
          '<div class="user-info">' + avatarHtml +
            '<div><h3>' + esc(displayName) + '</h3>' + roleBadge + '</div>' +
          '</div>' +
          '<button class="ghost" onclick="app.logout()">Log out</button>' +
        '</div>' +
        (actions ? '<div style="display:flex;gap:12px;margin:18px 0;flex-wrap:wrap">' + actions + '</div>' : '') +
        (role === 'viewer' ? '<p class="hint">You have <strong>viewer</strong> access. You can browse and comment on recipes. Contact an admin to get editor or admin access.</p>' : '') +
        '<div id="admin-workspace"></div>' +
      '</div></div>';
  },

  /* ── WYSIWYG Editor ─────────────────────────── */
  renderEditor: function(recipe) {
    var ws = $('admin-workspace');
    if (!ws) return;
    var r = recipe || {};
    var self = this;

    ws.innerHTML =
      '<form id="recipe-form" class="recipe-editor-form">' +
        '<label>Recipe title <input type="text" name="title" value="' + esc(r.title || '') + '" required /></label>' +
        '<label>Summary <textarea name="summary" rows="2">' + esc(r.summary || '') + '</textarea></label>' +

        '<div class="editor-section">' +
          '<label class="editor-label">Recipe content</label>' +
          '<p class="editor-hint">Write your recipe below — add images, format text, create ingredient lists and step-by-step instructions.</p>' +
          '<div id="quill-toolbar">' +
            '<span class="ql-formats">' +
              '<select class="ql-header"><option value="">Normal</option><option value="1">Heading 1</option><option value="2">Heading 2</option><option value="3">Heading 3</option></select>' +
            '</span>' +
            '<span class="ql-formats">' +
              '<button class="ql-bold"></button>' +
              '<button class="ql-italic"></button>' +
              '<button class="ql-underline"></button>' +
              '<button class="ql-strike"></button>' +
            '</span>' +
            '<span class="ql-formats">' +
              '<button class="ql-blockquote"></button>' +
              '<button class="ql-code-block"></button>' +
            '</span>' +
            '<span class="ql-formats">' +
              '<button class="ql-list" value="ordered"></button>' +
              '<button class="ql-list" value="bullet"></button>' +
            '</span>' +
            '<span class="ql-formats">' +
              '<button class="ql-link"></button>' +
              '<button class="ql-image"></button>' +
              '<button class="ql-video"></button>' +
            '</span>' +
            '<span class="ql-formats">' +
              '<select class="ql-align"></select>' +
            '</span>' +
            '<span class="ql-formats">' +
              '<button class="ql-clean"></button>' +
            '</span>' +
          '</div>' +
          '<div id="quill-editor"></div>' +
        '</div>' +

        '<div class="form-row">' +
          '<label>Cook time <input type="text" name="cook_time" value="' + esc(r.cook_time || '') + '" placeholder="45 min" /></label>' +
          '<label>Servings <input type="text" name="servings" value="' + esc(r.servings || '') + '" placeholder="Serves 4" /></label>' +
        '</div>' +
        '<label>Tags <input type="text" name="tags" value="' + esc(r.tags || '') + '" placeholder="weeknight, vegetarian" /></label>' +
        '<label>YouTube link <input type="url" name="youtube_url" value="' + esc(r.youtube_url || '') + '" /></label>' +
        '<label>Cover image URL <input type="url" name="image_url" value="' + esc(r.image_url || '') + '" /></label>' +
        '<label class="toggle"><input type="checkbox" name="published" ' + (r.published !== false && r.published !== 0 ? 'checked' : '') + ' /> Publish immediately</label>' +
        '<input type="hidden" name="edit_id" value="' + (r.id || '') + '" />' +
        '<div class="editor-actions">' +
          '<button class="primary" type="submit">' + (r.id ? 'Update' : 'Publish') + ' recipe</button>' +
          '<button type="button" class="ghost" onclick="app.renderDashboard()">Cancel</button>' +
        '</div>' +
        '<p class="hint" id="save-hint"></p>' +
      '</form>';

    self.quill = new Quill('#quill-editor', {
      modules: {
        toolbar: {
          container: '#quill-toolbar',
          handlers: {
            image: function() { self.quillImageHandler(); }
          }
        }
      },
      theme: 'snow',
      placeholder: 'Start writing your recipe...\n\nTip: Use headings for sections like "Ingredients" and "Instructions", bullet lists for ingredients, and numbered lists for steps.'
    });

    if (r.body && r.body.trim()) {
      self.quill.root.innerHTML = r.body;
    } else if (r.ingredients || r.steps) {
      var legacy = '';
      if (r.ingredients) {
        legacy += '<h2>Ingredients</h2><ul>';
        r.ingredients.split('\n').forEach(function(l) {
          if (l.trim()) legacy += '<li>' + esc(l.replace(/^[\-\*]\s*/, '')) + '</li>';
        });
        legacy += '</ul>';
      }
      if (r.steps) {
        legacy += '<h2>Instructions</h2><ol>';
        r.steps.split('\n').forEach(function(l) {
          if (l.trim()) legacy += '<li>' + esc(l.replace(/^\d+[\.\)]\s*/, '')) + '</li>';
        });
        legacy += '</ol>';
      }
      self.quill.root.innerHTML = legacy;
    }

    var form = $('recipe-form');
    form.addEventListener('submit', function(e) {
      e.preventDefault();
      self.saveRecipe(e);
    });
  },

  quillImageHandler: function() {
    var self = this;
    var choice = prompt('Enter image URL, or type "upload" to upload from your computer:');
    if (!choice) return;

    if (choice.toLowerCase() === 'upload') {
      var input = document.createElement('input');
      input.setAttribute('type', 'file');
      input.setAttribute('accept', 'image/*');
      input.click();
      input.onchange = function() {
        var file = input.files[0];
        if (!file) return;
        var fd = new FormData();
        fd.append('image', file);
        fetch('/api/uploads', { method: 'POST', body: fd })
          .then(function(res) { return res.json(); })
          .then(function(data) {
            if (data.url) {
              var range = self.quill.getSelection(true);
              self.quill.insertEmbed(range.index, 'image', data.url);
              self.quill.setSelection(range.index + 1);
            } else {
              alert('Upload failed.');
            }
          })
          .catch(function() { alert('Upload failed.'); });
      };
    } else {
      var range = self.quill.getSelection(true);
      self.quill.insertEmbed(range.index, 'image', choice);
      self.quill.setSelection(range.index + 1);
    }
  },

  saveRecipe: function(e) {
    if (e && e.preventDefault) e.preventDefault();
    var form = $('recipe-form');
    if (!form) return;
    var fd = new FormData(form);
    var editId = fd.get('edit_id') || null;

    var bodyHtml = this.quill ? this.quill.root.innerHTML : '';
    if (bodyHtml === '<p><br></p>') bodyHtml = '';

    var payload = {
      title: fd.get('title'),
      summary: fd.get('summary'),
      body: bodyHtml,
      ingredients: '',
      steps: '',
      cook_time: fd.get('cook_time'),
      servings: fd.get('servings'),
      tags: fd.get('tags'),
      youtube_url: fd.get('youtube_url'),
      image_url: fd.get('image_url'),
      published: fd.has('published') ? 1 : 0,
    };

    var url = editId ? '/api/recipes/' + editId : '/api/recipes';
    var method = editId ? 'PUT' : 'POST';
    var self = this;

    api(url, {
      method: method,
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }).then(function(saved) {
      var hint = $('save-hint');
      if (hint) { hint.textContent = 'Saved!'; hint.style.color = '#2a7d2a'; }
      var slug = saved.slug || (self.current && self.current.slug);
      if (slug) setTimeout(function() { self.go('recipe', slug); }, 600);
    }).catch(function(err) {
      var hint = $('save-hint');
      if (hint) { hint.textContent = 'Save failed: ' + (err.message || 'Unknown error'); hint.style.color = '#c0392b'; }
    });
  },

  /* ── Manage Recipes ─────────────────────────── */
  renderManage: function() {
    var ws = $('admin-workspace');
    if (!ws) return;
    var self = this;
    var role = this.user ? this.user.role : 'viewer';

    api('/api/recipes?per=100&all=1').then(function(data) {
      var recipes = data.recipes || [];
      var html = '<h4 style="margin-bottom:12px">' + (hasRole(role, 'admin') ? 'All Recipes' : 'My Recipes') + '</h4>';
      html += '<div class="manage-list">';
      if (!recipes.length) {
        html += '<p class="no-results">No recipes yet. Create your first one!</p>';
      }
      recipes.forEach(function(r) {
        var canEdit = hasRole(role, 'admin') || (r.author && r.author.toString() === self.user.id.toString());
        var canDelete = hasRole(role, 'admin');
        html += '<div class="manage-row">' +
          '<span>' + esc(r.title) + (r.published ? '' : ' <em>(draft)</em>') + '</span>' +
          '<div>';
        if (canEdit) html += '<button class="ghost" onclick="app.editRecipe(\'' + r.slug + '\')">Edit</button>';
        if (canDelete) html += '<button class="ghost danger" onclick="app.deleteRecipe(\'' + r.id + '\')">Delete</button>';
        html += '</div></div>';
      });
      html += '</div>';
      ws.innerHTML = html;
    }).catch(function() { ws.innerHTML = '<p>Could not load recipes.</p>'; });
  },

  editRecipe: function(slug) {
    var self = this;
    api('/api/recipes/' + slug).then(function(r) {
      self.current = r;
      self.renderEditor(r);
    }).catch(function() { alert('Failed to load recipe for editing.'); });
  },

  deleteRecipe: function(id) {
    if (!confirm('Delete this recipe?')) return;
    var self = this;
    api('/api/recipes/' + id, { method: 'DELETE' }).then(function() {
      self.renderManage();
    }).catch(function() { alert('Delete failed.'); });
  },

  /* ── Members Management ─────────────────────── */
  renderMembers: function() {
    var ws = $('admin-workspace');
    if (!ws) return;
    var self = this;

    api('/api/tenants').then(function(tenants) {
      if (!tenants || !tenants.length) {
        ws.innerHTML = '<p>No tenant found.</p>';
        return;
      }
      var tenantId = tenants[0].id;
      return api('/api/tenants/' + tenantId + '/members').then(function(members) {
        var html = '<h4 style="margin-bottom:12px">Team Members</h4>';

        /* Invite form */
        html += '<form onsubmit="app.inviteMember(event)" class="invite-form">' +
          '<input type="email" name="email" placeholder="Email to invite" required />' +
          '<select name="role"><option value="viewer">Viewer</option><option value="editor">Editor</option><option value="admin">Admin</option></select>' +
          '<button class="primary" type="submit">Invite</button>' +
        '</form>';
        html += '<p class="hint" id="invite-hint"></p>';

        html += '<div class="manage-list">';
        members.forEach(function(m) {
          html += '<div class="manage-row">' +
            '<div class="member-info">' +
              '<strong>' + esc(m.displayName || m.username || m.email || 'Unknown') + '</strong>' +
              (m.email ? ' <span class="member-email">' + esc(m.email) + '</span>' : '') +
            '</div>' +
            '<span class="role-badge role-' + m.role + '">' + m.role + '</span>' +
          '</div>';
        });
        html += '</div>';
        ws.innerHTML = html;
      });
    }).catch(function(e) { console.error(e); ws.innerHTML = '<p>Could not load members.</p>'; });
  },

  inviteMember: function(e) {
    e.preventDefault();
    var fd = new FormData(e.target);
    var self = this;
    api('/api/tenants').then(function(tenants) {
      if (!tenants || !tenants.length) return;
      var tenantId = tenants[0].id;
      return api('/api/tenants/' + tenantId + '/invite', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: fd.get('email'), role: fd.get('role') }),
      });
    }).then(function() {
      var hint = $('invite-hint');
      if (hint) { hint.textContent = 'Invitation sent!'; hint.style.color = '#2a7d2a'; }
      self.renderMembers();
    }).catch(function(err) {
      var hint = $('invite-hint');
      if (hint) { hint.textContent = 'Failed: ' + (err.message || 'Unknown error'); hint.style.color = '#c0392b'; }
    });
  },

  /* ── Auth ───────────────────────────────────── */
  checkAuth: function() {
    var self = this;
    return api('/api/auth/me').then(function(data) {
      if (data && data.id) self.user = data;
    }).catch(function() {}).then(function() {
      self.updateAuthPill();
      self.updateNavVisibility();
    });
  },

  updateAuthPill: function() {
    var pill = $('auth-pill');
    if (!pill) return;
    if (this.user) {
      var name = this.user.displayName || this.user.username || '';
      if (this.user.avatarUrl) {
        pill.innerHTML = '<img src="' + this.user.avatarUrl + '" class="avatar-xs" /> ' + esc(name);
      } else {
        pill.textContent = name;
      }
    } else {
      pill.textContent = '';
      pill.innerHTML = '';
    }
  },

  updateNavVisibility: function() {
    var adminLink = document.querySelector('.admin-link');
    if (!adminLink) return;
    // Show Dashboard link for everyone — it shows login form for non-authed users
    adminLink.style.display = '';
  },

  /* ── Card Grid ──────────────────────────────── */
  renderCards: function(container, recipes) {
    if (!container) return;
    if (!recipes || !recipes.length) {
      container.innerHTML = '<p class="no-results">No recipes yet.</p>';
      return;
    }
    var html = '';
    recipes.forEach(function(r) {
      html += '<div class="card" onclick="app.go(\'recipe\',\'' + r.slug + '\')">';
      if (r.image_url) {
        html += '<div class="card-img" style="background-image:url(\'' + r.image_url + '\')"></div>';
      } else {
        html += '<div class="card-img card-img-placeholder"></div>';
      }
      html += '<div class="card-body">';
      html += '<h3>' + esc(r.title) + '</h3>';
      html += '<p>' + esc(r.summary || '') + '</p>';
      html += '<div class="card-meta">';
      if (r.cook_time) html += '<span>&#x1F551; ' + esc(r.cook_time) + '</span>';
      if (r.servings)  html += '<span>&#x1F465; ' + esc(r.servings) + '</span>';
      html += '</div></div></div>';
    });
    container.innerHTML = html;
  },
};

/* ── Helpers ────────────────────────────────────── */

function api(url, opts) {
  return fetch(url, opts || {}).then(function(res) {
    return res.text().then(function(text) {
      var data;
      try { data = JSON.parse(text); } catch(e) { data = text; }
      if (!res.ok) throw new Error((data && data.error) || res.statusText);
      return data;
    });
  });
}

function esc(s) {
  if (!s) return '';
  var d = document.createElement('div');
  d.textContent = String(s);
  return d.innerHTML;
}

function debounce(fn, ms) {
  var t;
  return function() {
    var args = arguments;
    clearTimeout(t);
    t = setTimeout(function() { fn.apply(null, args); }, ms);
  };
}

function youtubeEmbed(url) {
  if (!url) return '';
  var m = url.match(/(?:youtu\.be\/|v=)([\w-]+)/);
  return m ? 'https://www.youtube.com/embed/' + m[1] : url;
}

document.addEventListener('DOMContentLoaded', function() { app.init(); });
